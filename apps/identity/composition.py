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

from domains.identity.src.services import (
    AuthenticationService,
    EmailUniquenessChecker,
    PasswordChangeService,
)
from infrastructure.persistence import (
    SqlAlchemyIdentityRepository,
    SqlAlchemyRoleRepository,
)
from infrastructure.security import BcryptPasswordHasher

from .use_cases import (
    ActivateIdentity,
    AssignRole,
    AuthenticateIdentity,
    ChangeDisplayName,
    ChangePassword,
    DeactivateIdentity,
    DeleteIdentity,
    GetIdentityDetails,
    ListAllIdentities,
    ListPendingIdentities,
    ListRoles,
    LockIdentity,
    RegisterIdentity,
    RevokeRole,
    UnlockIdentity,
)


def build_register_identity(session: Session) -> RegisterIdentity:
    """Wire a fully real RegisterIdentity use case for one unit of work.

    A `Session` is passed in rather than created here — session lifecycle
    (when to open one, when to close it) belongs to whatever is handling
    one request or one script run, via `infrastructure.persistence`'s
    `get_session()`/`initialize_persistence()`. This function's only job is
    wiring ports to adapters for the session it's given.

    Batch-39c: also wires `SqlAlchemyRoleRepository`, so registration
    looks up/creates shared catalog roles instead of the throwaway
    inline `Role` it used to build.
    """
    repository = SqlAlchemyIdentityRepository(session)
    password_hasher = BcryptPasswordHasher()
    uniqueness_checker = EmailUniquenessChecker(repository)
    role_repository = SqlAlchemyRoleRepository(session)

    return RegisterIdentity(
        repository=repository,
        password_hasher=password_hasher,
        uniqueness_checker=uniqueness_checker,
        role_repository=role_repository,
    )


def build_authenticate_identity(session: Session) -> AuthenticateIdentity:
    """Wire a fully real AuthenticateIdentity use case for one unit of work.

    Same one-Session-per-call contract as `build_register_identity`. Builds
    its own `SqlAlchemyIdentityRepository` and `BcryptPasswordHasher`
    instances rather than sharing them with `build_register_identity` —
    both are cheap, stateless (beyond the session they're given) to
    construct, and keeping each `build_*` function self-contained means
    reading one tells you everything it depends on, without needing to
    trace shared instances passed in from elsewhere.
    """
    repository = SqlAlchemyIdentityRepository(session)
    password_hasher = BcryptPasswordHasher()
    authentication_service = AuthenticationService(repository, password_hasher)

    return AuthenticateIdentity(
        repository=repository,
        authentication_service=authentication_service,
    )


def build_activate_identity(session: Session) -> ActivateIdentity:
    """Wire a fully real ActivateIdentity use case for one unit of work.

    The simplest of these `build_*` functions — ActivateIdentity has no
    domain service to wire, only the repository port.
    """
    repository = SqlAlchemyIdentityRepository(session)

    return ActivateIdentity(repository=repository)


def build_change_password(session: Session) -> ChangePassword:
    """Wire a fully real ChangePassword use case for one unit of work."""
    repository = SqlAlchemyIdentityRepository(session)
    password_hasher = BcryptPasswordHasher()
    password_change_service = PasswordChangeService(password_hasher)

    return ChangePassword(
        repository=repository,
        password_change_service=password_change_service,
    )


def build_change_display_name(session: Session) -> ChangeDisplayName:
    """Wire a fully real ChangeDisplayName use case for one unit of work.

    Session 3, Batch 16. Simplest shape again (just the repository) —
    unlike `build_change_password`, there's no domain service to wire in,
    since `Identity.change_display_name()` needs no policy check beyond
    what `DisplayName.from_string()` already enforces.
    """
    repository = SqlAlchemyIdentityRepository(session)

    return ChangeDisplayName(repository=repository)


def build_lock_identity(session: Session) -> LockIdentity:
    """Wire a fully real LockIdentity use case for one unit of work."""
    repository = SqlAlchemyIdentityRepository(session)

    return LockIdentity(repository=repository)


def build_unlock_identity(session: Session) -> UnlockIdentity:
    """Wire a fully real UnlockIdentity use case for one unit of work."""
    repository = SqlAlchemyIdentityRepository(session)

    return UnlockIdentity(repository=repository)


def build_get_identity_details(session: Session) -> GetIdentityDetails:
    """Wire a fully real GetIdentityDetails use case for one unit of work."""
    repository = SqlAlchemyIdentityRepository(session)

    return GetIdentityDetails(repository=repository)


def build_deactivate_identity(session: Session) -> DeactivateIdentity:
    """Wire a fully real DeactivateIdentity use case for one unit of work."""
    repository = SqlAlchemyIdentityRepository(session)

    return DeactivateIdentity(repository=repository)


def build_list_pending_identities(session: Session) -> ListPendingIdentities:
    """Wire a fully real ListPendingIdentities use case for one unit of work."""
    repository = SqlAlchemyIdentityRepository(session)

    return ListPendingIdentities(repository=repository)


def build_list_all_identities(session: Session) -> ListAllIdentities:
    """Wire a fully real ListAllIdentities use case for one unit of work."""
    repository = SqlAlchemyIdentityRepository(session)

    return ListAllIdentities(repository=repository)


def build_delete_identity(session: Session) -> DeleteIdentity:
    """Wire a fully real DeleteIdentity use case for one unit of work."""
    repository = SqlAlchemyIdentityRepository(session)

    return DeleteIdentity(repository=repository)


def build_assign_role(session: Session) -> AssignRole:
    """Wire a fully real AssignRole use case for one unit of work.

    Batch-39b: the first `build_*` function here that wires *two*
    repositories — `AssignRole` needs both the Identity being granted a
    role and the Role catalog it's granted from.
    """
    identity_repository = SqlAlchemyIdentityRepository(session)
    role_repository = SqlAlchemyRoleRepository(session)

    return AssignRole(
        identity_repository=identity_repository,
        role_repository=role_repository,
    )


def build_revoke_role(session: Session) -> RevokeRole:
    """Wire a fully real RevokeRole use case for one unit of work."""
    identity_repository = SqlAlchemyIdentityRepository(session)
    role_repository = SqlAlchemyRoleRepository(session)

    return RevokeRole(
        identity_repository=identity_repository,
        role_repository=role_repository,
    )


def build_list_roles(session: Session) -> ListRoles:
    """Wire a fully real ListRoles use case for one unit of work."""
    repository = SqlAlchemyRoleRepository(session)

    return ListRoles(repository=repository)
