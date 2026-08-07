"""ChangePassword Use Case — UC-004, apps/identity's Application layer."""

from __future__ import annotations

from dataclasses import dataclass

from domains.identity.src.aggregates import Identity
from domains.identity.src.events import DomainEvent
from domains.identity.src.exceptions import IdentityNotFoundError
from domains.identity.src.repositories import IdentityRepository
from domains.identity.src.services import PasswordChangeService
from domains.identity.src.value_objects import IdentityId, PlainPassword


@dataclass(frozen=True, slots=True)
class ChangePasswordRequest:
    """Input for the Change Password use case."""

    identity_id: str
    current_password: str
    new_password: str


@dataclass(frozen=True, slots=True)
class ChangePasswordResult:
    """Output for the Change Password use case."""

    identity: Identity
    events: list[DomainEvent]


class ChangePassword:
    """Orchestrates UC-004 — Change Password — start to finish.

    Same shape as every other use case here: find the aggregate, delegate
    the real decisions (is the current password right, is the new one
    different enough, does it satisfy policy) to the domain, then persist
    and return whatever events came out. `PasswordChangeService` decides
    *whether* the change is allowed and produces the new hash;
    `Identity.change_password()` is what actually applies it and records
    `PasswordChanged`.
    """

    def __init__(
        self,
        *,
        repository: IdentityRepository,
        password_change_service: PasswordChangeService,
    ) -> None:
        """Initialize with the port and domain service this use case needs."""
        self._repository = repository
        self._password_change_service = password_change_service

    def execute(self, request: ChangePasswordRequest) -> ChangePasswordResult:
        """Change the password of the Identity with the given id."""

        identity_id = IdentityId.from_string(request.identity_id)

        identity = self._repository.find_by_id(identity_id)

        if identity is None:
            raise IdentityNotFoundError(f"No identity found with id '{identity_id}'.")

        # Policy is enforced by construction — PlainPassword.from_string()
        # raises before PasswordChangeService ever sees an unpolicy-
        # compliant new password.
        new_password = PlainPassword.from_string(request.new_password)

        new_password_hash = self._password_change_service.prepare_new_password_hash(
            identity, request.current_password, new_password
        )

        identity.change_password(new_password_hash)

        self._repository.save(identity)

        events = identity.pull_domain_events()

        return ChangePasswordResult(identity=identity, events=events)
