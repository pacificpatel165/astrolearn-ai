"""AuthenticateIdentity Use Case — UC-003, apps/identity's Application layer."""

from __future__ import annotations

from dataclasses import dataclass

from domains.identity.src.aggregates import Identity
from domains.identity.src.events import DomainEvent
from domains.identity.src.repositories import IdentityRepository
from domains.identity.src.services import AuthenticationService
from domains.identity.src.value_objects import Email


@dataclass(frozen=True, slots=True)
class AuthenticateIdentityRequest:
    """Input for the Authenticate Identity use case."""

    email: str
    password: str


@dataclass(frozen=True, slots=True)
class AuthenticateIdentityResult:
    """Output for the Authenticate Identity use case.

    `events` is expected to be empty today — `record_login()` doesn't
    record a domain event yet (see USE_CASES.md's UC-003, which marks
    IdentityAuthenticated as an "optional future audit event"). Kept on
    the result anyway for the same reason RegisterIdentityResult carries
    it: consistent shape across every use case, whether or not there's
    anything in the list right now.
    """

    identity: Identity
    events: list[DomainEvent]


class AuthenticateIdentity:
    """Orchestrates UC-003 — Authenticate Identity — start to finish.

    Contains no business rules of its own, same as RegisterIdentity.
    Credential verification (identity exists, password matches) is
    delegated to AuthenticationService; the "must be Active" rule is
    enforced by calling Identity.record_login() itself, which already
    raises InvalidIdentityStateError when the identity isn't Active. That
    rule deliberately isn't checked twice — record_login() already owned
    it before this use case existed.
    """

    def __init__(
        self,
        *,
        repository: IdentityRepository,
        authentication_service: AuthenticationService,
    ) -> None:
        """Initialize with the port and domain service this use case needs."""
        self._repository = repository
        self._authentication_service = authentication_service

    def execute(
        self, request: AuthenticateIdentityRequest
    ) -> AuthenticateIdentityResult:
        """Authenticate an Identity by email and password."""

        email = Email.from_string(request.email)

        identity = self._authentication_service.authenticate(email, request.password)

        identity.record_login()

        self._repository.save(identity)

        events = identity.pull_domain_events()

        return AuthenticateIdentityResult(identity=identity, events=events)
