"""RegisterIdentity Use Case — UC-001, apps/identity's Application layer.

This is orchestration code, not domain code: it lives under apps/, not
domains/, and unlike anything in domains/identity/src/ it is allowed to
depend on whatever it needs to get the job done. In practice today that's
still only the domain's own ports and types — there's no real
infrastructure to depend on yet — but the permission is the point: this
layer is where domain pieces get composed into a runnable business
scenario, per ADR-005's refined two-folder split.
"""

from __future__ import annotations

from dataclasses import dataclass

from domains.identity.src.aggregates import Identity
from domains.identity.src.entities import Role
from domains.identity.src.events import DomainEvent
from domains.identity.src.repositories import IdentityRepository, PasswordHasher
from domains.identity.src.services import EmailUniquenessChecker
from domains.identity.src.value_objects import (
    ActorType,
    Description,
    Email,
    PlainPassword,
    RoleName,
)


@dataclass(frozen=True, slots=True)
class RegisterIdentityRequest:
    """Input for the Register Identity use case."""

    email: str
    password: str
    actor_type: ActorType


@dataclass(frozen=True, slots=True)
class RegisterIdentityResult:
    """Output for the Register Identity use case.

    Carries the domain events produced by registration alongside the
    Identity itself because nothing downstream of this use case exists yet
    to publish them (ADR-002/003's messaging infrastructure is future
    work) — for now, whatever calls this use case is responsible for
    deciding what to do with the events it returns.
    """

    identity: Identity
    events: list[DomainEvent]


class RegisterIdentity:
    """Orchestrates UC-001 — Register Identity — start to finish.

    Contains no business rules itself. Every decision that matters (is the
    email taken, is the identity structurally valid, what invariants must
    hold) is delegated to the domain — this class's only job is calling
    the right pieces in the right order and handing back the result.
    """

    def __init__(
        self,
        *,
        repository: IdentityRepository,
        password_hasher: PasswordHasher,
        uniqueness_checker: EmailUniquenessChecker,
    ) -> None:
        """Initialize with the ports this use case depends on."""
        self._repository = repository
        self._password_hasher = password_hasher
        self._uniqueness_checker = uniqueness_checker

    def execute(self, request: RegisterIdentityRequest) -> RegisterIdentityResult:
        """Register a new Identity."""

        email = Email.from_string(request.email)

        self._uniqueness_checker.ensure_is_unique(email)

        # UC-001 has always declared "password must satisfy security
        # policy" as a business rule, but nothing enforced it until
        # PlainPassword existed (Batch-12) — any string was hashed and
        # stored as-is before this.
        plain_password = PlainPassword.from_string(request.password)
        password_hash = self._password_hasher.hash(plain_password.value)

        # NOTE: Role management doesn't exist as its own capability yet
        # (no RoleRepository, no way to look up a shared "Student" role).
        # Every self-registered identity gets a freshly constructed
        # Student role inline, as a deliberate placeholder — revisit once
        # Role/Permission management is built out as a real use case.
        default_role = Role.create(
            name=RoleName.from_string("Student"),
            description=Description.from_string(
                "Default role assigned on self-registration."
            ),
        )

        identity = Identity.create(
            email=email,
            actor_type=request.actor_type,
            password_hash=password_hash,
            roles={default_role},
        )

        self._repository.save(identity)

        events = identity.pull_domain_events()

        return RegisterIdentityResult(identity=identity, events=events)
