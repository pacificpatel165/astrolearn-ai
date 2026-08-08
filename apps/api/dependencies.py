"""FastAPI dependencies shared across routers.

`get_db_session` — a per-request SQLAlchemy Session. Every
SqlAlchemyIdentityRepository method that mutates data (save()) already
commits internally (see infrastructure/persistence/sqlalchemy_identity_repository.py),
so this dependency's only job is opening a Session for the request and
guaranteeing it gets closed afterward — there is no request-wide
transaction to commit or roll back here, that boundary already lives one
layer down, inside the repository.

`get_current_identity` — Batch-23: resolves the real Identity making the
request from its `Authorization: Bearer <token>` header. This is the one
piece that turns "an identity_id in a URL" into "a caller who has proven
they are that identity" — see infrastructure/security/jwt_token_service.py's
own docstring for why token issuance/validation lives in infrastructure,
not in domains/identity or apps/identity.

`require_admin` — Batch-24: on top of `get_current_identity`, also
requires the caller to hold the "Admin" role. There is no HTTP endpoint
anywhere that grants "Admin" — it only ever exists on an identity seeded
directly via `scripts/seed_admin.py`, the same reason
`RegisterIdentity.SELF_SERVE_ROLES` excludes it (Batch-23b). Route
handlers use this via `dependencies=[Depends(require_admin)]`, not a
captured parameter, since the endpoints themselves don't need the Admin
Identity's value — only the gate.
"""

from __future__ import annotations

from collections.abc import Generator

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from domains.identity.src.aggregates import Identity
from domains.identity.src.exceptions import InvalidIdentityIdError
from domains.identity.src.value_objects import IdentityId
from infrastructure.config import get_settings
from infrastructure.persistence import SqlAlchemyIdentityRepository, get_session
from infrastructure.security import InvalidSessionTokenError, JwtTokenService

_bearer_scheme = HTTPBearer(auto_error=True)

# Same string RegisterIdentity's SELF_SERVE_ROLES allow-list deliberately
# excludes (Batch-23b) — kept as a separate constant here rather than
# imported from apps.identity, since "what role name means Admin" is a
# fact both the registration policy and this authorization check happen
# to need, not a real dependency between them.
_ADMIN_ROLE_NAME = "Admin"


def _unauthorized() -> HTTPException:
    """Build a fresh 401 HTTPException.

    A function, not a module-level singleton instance: `raise ... from
    exc` mutates the raised exception's `__cause__`/`__traceback__` in
    place, so a shared instance reused across concurrent async requests
    would let one request's traceback bleed into another's. Cheap enough
    to construct fresh every time.
    """
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials.",
        headers={"WWW-Authenticate": "Bearer"},
    )


def get_db_session() -> Generator[Session, None, None]:
    """Yield a Session scoped to one request, closing it afterward."""
    session = get_session()
    try:
        yield session
    finally:
        session.close()


def get_token_service() -> JwtTokenService:
    """Build a JwtTokenService from the real app settings.

    A plain function, not cached/memoized — `JwtTokenService` is cheap to
    construct and holds no state beyond the config values it was given,
    so there's nothing worth reusing across requests. `get_settings()`
    itself is already `@lru_cache`d, so this doesn't re-read `.env` on
    every call either.
    """
    settings = get_settings().auth
    return JwtTokenService(
        secret_key=settings.secret_key,
        algorithm=settings.algorithm,
        expire_minutes=settings.access_token_expire_minutes,
    )


def get_current_identity(
    credentials: HTTPAuthorizationCredentials = Depends(_bearer_scheme),
    session: Session = Depends(get_db_session),
) -> Identity:
    """Resolve the Identity that issued the request's bearer token.

    Three ways this fails, all collapsed into the same generic 401 (same
    "don't help an attacker distinguish failure reasons" principle
    InvalidCredentialsError already applies to login): the token itself
    is invalid/expired; its `sub` claim decodes fine but isn't a valid
    UUID (a forged token could put anything there — same class of gap
    Batch-19 fixed for the `{identity_id}` path param, just reachable
    from a token's payload instead of a URL); or it's a well-formed id
    for an identity that no longer exists (e.g. deleted after the token
    was issued — no such operation exists yet, but the check costs
    nothing to have ready).
    """
    token_service = get_token_service()

    try:
        subject = token_service.decode_token(credentials.credentials)
        identity_id = IdentityId.from_string(subject)
    except (InvalidSessionTokenError, InvalidIdentityIdError) as exc:
        raise _unauthorized() from exc

    repository = SqlAlchemyIdentityRepository(session)
    identity = repository.find_by_id(identity_id)

    if identity is None:
        raise _unauthorized()

    return identity


def require_admin(identity: Identity = Depends(get_current_identity)) -> Identity:
    """Require the caller to hold the "Admin" role, on top of already
    being a valid, resolvable identity (that part is `get_current_identity`'s
    job — this only adds the role check on top).

    403, not 401: by this point the caller has already proven who they
    are (a valid token that resolved to a real identity) — the problem
    isn't "who are you," it's "you're not allowed to do this." Collapsing
    that distinction back into 401 would be actively misleading, unlike
    the deliberate 401-for-everything collapsing `get_current_identity`
    does for its own two failure modes (there, the ambiguity protects
    against enumeration; here, there's nothing to protect by hiding it —
    the caller already knows exactly who they are).
    """
    is_admin = any(role.name.value == _ADMIN_ROLE_NAME for role in identity.roles)

    if not is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required.",
        )

    return identity
