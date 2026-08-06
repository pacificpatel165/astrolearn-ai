"""Composition Root for apps/identity — wires real adapters together.

Deliberately deferred twice (Batch-07, then again while only
`BcryptPasswordHasher` existed) because a composition root's entire job is
binding *real* adapters to the domain's ports — there was nothing real to
bind yet. Now that both `BcryptPasswordHasher` (Batch-08) and
`SqlAlchemyIdentityRepository` (Batch-09) exist, this is the one file in
the codebase allowed to import concrete infrastructure classes on behalf of
Identity's application layer. Everything else under `apps/identity/` —
`RegisterIdentity` included — only ever depends on the domain's ports
(`IdentityRepository`, `PasswordHasher`), never on `infrastructure/`
directly. That's the entire point of a composition root: one explicit seam
where abstract ports get bound to concrete technology, instead of that
decision being smeared across every use case.
"""

from __future__ import annotations

from sqlalchemy.orm import Session

from domains.identity.src.services import EmailUniquenessChecker
from infrastructure.persistence import SqlAlchemyIdentityRepository
from infrastructure.security import BcryptPasswordHasher

from .use_cases import RegisterIdentity


def build_register_identity(session: Session) -> RegisterIdentity:
    """Wire a fully real RegisterIdentity use case for one unit of work.

    A `Session` is passed in rather than created here — session lifecycle
    (when to open one, when to close it) belongs to whatever is handling
    one request or one script run, via `infrastructure.persistence`'s
    `get_session()`/`initialize_persistence()`. This function's only job is
    wiring ports to adapters for the session it's given.
    """
    repository = SqlAlchemyIdentityRepository(session)
    password_hasher = BcryptPasswordHasher()
    uniqueness_checker = EmailUniquenessChecker(repository)

    return RegisterIdentity(
        repository=repository,
        password_hasher=password_hasher,
        uniqueness_checker=uniqueness_checker,
    )
