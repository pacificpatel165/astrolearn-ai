"""JWT-backed session token service — Batch-23.

Deliberately does **not** implement a domain port the way
`BcryptPasswordHasher` implements `PasswordHasher`. The Identity domain
has no business reason to know that sessions exist, let alone that
they're JWTs — proving "who is making this HTTP request" is a concern of
the API boundary (`apps/api/`), not of Identity's own use cases.
`AuthenticateIdentity` still only ever answers "are these credentials
valid for this identity"; issuing a token in response to a successful
authentication is `apps/api/routers/identity.py`'s job, using this
service directly, with no domain layer in between.

Stateless by design: the token itself (a signed JWT) is the only record
that a session exists — there is no session table in Postgres, nothing
to look up on every request beyond verifying the signature and expiry.
Tracked simplification: a stateless token can't be revoked before it
expires (no logout-that-actually-invalidates-anything, no "sign out all
devices"). Acceptable for a local, single-admin learning project; a real
product would likely add a server-side denylist or move to short-lived
tokens plus refresh tokens. Revisit if this ever needs to be a real
security boundary rather than a learning exercise.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import jwt


class InvalidSessionTokenError(Exception):
    """Raised when a token is malformed, expired, or signed with the
    wrong key. Deliberately not an `IdentityDomainError` — this isn't a
    business rule violation, it's an HTTP-boundary authentication
    failure. `apps/api/dependencies.py` is the only place that catches
    this, translating it directly into a 401 — no app-wide exception
    handler needed for a single call site.
    """


class JwtTokenService:
    """Issues and decodes short-lived, signed session tokens.

    Configuration (`secret_key`, `algorithm`, `expire_minutes`) is
    injected via the constructor rather than read from `get_settings()`
    internally — same reasoning as every other adapter here
    (`SqlAlchemyIdentityRepository` takes a `Session`, not a settings
    object): a constructor-injected dependency is a lot easier to
    construct with different values in a test than one that reaches out
    to global config itself.
    """

    def __init__(self, *, secret_key: str, algorithm: str, expire_minutes: int) -> None:
        self._secret_key = secret_key
        self._algorithm = algorithm
        self._expire_minutes = expire_minutes

    def issue_token(self, identity_id: str) -> str:
        """Issue a signed token asserting "this request is identity_id",
        valid for `expire_minutes` from now.
        """
        now = datetime.now(UTC)
        payload = {
            "sub": identity_id,
            "iat": now,
            "exp": now + timedelta(minutes=self._expire_minutes),
        }
        return jwt.encode(payload, self._secret_key, algorithm=self._algorithm)

    def decode_token(self, token: str) -> str:
        """Return the identity id a valid token asserts, or raise
        InvalidSessionTokenError — for any reason at all (bad signature,
        expired, malformed). The caller never needs to distinguish why a
        token is invalid, only that it is.
        """
        try:
            payload = jwt.decode(token, self._secret_key, algorithms=[self._algorithm])
        except jwt.InvalidTokenError as exc:
            raise InvalidSessionTokenError("Token is invalid or expired.") from exc

        subject = payload.get("sub")
        if not isinstance(subject, str):
            raise InvalidSessionTokenError("Token is missing its subject claim.")

        return subject
