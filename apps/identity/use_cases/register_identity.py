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
from domains.identity.src.exceptions import RoleNotEligibleForSelfRegistrationError
from domains.identity.src.repositories import (
    IdentityRepository,
    PasswordHasher,
    RoleRepository,
)
from domains.identity.src.services import EmailUniquenessChecker
from domains.identity.src.value_objects import (
    ActorType,
    Description,
    DisplayName,
    Email,
    PlainPassword,
    RoleName,
)

# Batch-23b: the closed set of roles a self-registering identity may
# claim for itself. Admin is deliberately excluded — self-registration
# choosing its own privilege level would defeat the entire point of the
# Admin-approval model this project settled on (see MASTER_PROGRESS.md's
# "Roadmap Checkpoint — Admin-Approval Direction"). Every self-registered
# identity, regardless of claimed role, still lands in
# PENDING_VERIFICATION and needs an Admin to activate it — that approval
# step is where "is this person actually a Teacher" gets checked, not
# here. Lives on the use case, not RoleName itself: this is a UC-001-
# specific policy about self-registration, not a general constraint on
# what a role name can be (RoleName remains free text, since Admin can
# still assign arbitrary roles once real Role management exists).
SELF_SERVE_ROLES: frozenset[str] = frozenset({"Student", "Parent", "Teacher"})


@dataclass(frozen=True, slots=True)
class RegisterIdentityRequest:
    """Input for the Register Identity use case.

    `requested_role` defaults to "Student" — the behavior every caller
    got before this field existed — so no existing call site breaks by
    omitting it. Must be one of SELF_SERVE_ROLES; anything else
    (including "Admin") raises RoleNotEligibleForSelfRegistrationError.

    `display_name` (Session 3, Batch 16) has no default and is always
    validated via `DisplayName.from_string` in `execute()` — this is
    the one real entry point (alongside `scripts/seed_admin.py`) where
    "display name is required" is actually enforced; `Identity.create()`
    itself still tolerates a missing one (`DisplayName.empty()`) so
    every unrelated test fixture in the codebase keeps working. See
    `DisplayName.empty()`'s own docstring for the full reasoning.
    """

    email: str
    password: str
    actor_type: ActorType
    display_name: str
    requested_role: str = "Student"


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
        role_repository: RoleRepository,
    ) -> None:
        """Initialize with the ports this use case depends on.

        `role_repository` is new as of Batch-39c — see `execute()`'s own
        comment for what it replaces.
        """
        self._repository = repository
        self._password_hasher = password_hasher
        self._uniqueness_checker = uniqueness_checker
        self._role_repository = role_repository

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

        if request.requested_role not in SELF_SERVE_ROLES:
            raise RoleNotEligibleForSelfRegistrationError(
                f"'{request.requested_role}' cannot be self-assigned at "
                f"registration. Allowed: {sorted(SELF_SERVE_ROLES)}."
            )

        # Batch-39c: retrofits the placeholder this comment used to
        # describe ("every self-registered identity gets a freshly
        # constructed Role inline... revisit once Role management is
        # built out as a real use case"). Now looks up the shared
        # catalog row by name first (Batch-39a's RoleRepository) — two
        # Students share one "Student" Role/RoleId from here on, instead
        # of each self-registration minting its own. Find-or-create, not
        # find-or-fail: self-registration must keep working standalone,
        # without requiring an Admin to have pre-seeded "Student" in the
        # catalog first — the first person who ever registers as a
        # Student is also the one who puts "Student" in the catalog.
        # This is also what resolves the known limitation Batch-39b
        # documented (AssignRole/RevokeRole resolving a role by name
        # that didn't match a self-registered identity's own ad-hoc
        # role by id) — from this batch forward, every newly-registered
        # identity's role *is* the catalog row.
        role_name = RoleName.from_string(request.requested_role)
        requested_role = self._role_repository.find_by_name(role_name)

        if requested_role is None:
            requested_role = Role.create(
                name=role_name,
                description=Description.from_string(
                    f"{request.requested_role} role, self-registration."
                ),
            )
            self._role_repository.save(requested_role)

        display_name = DisplayName.from_string(request.display_name)

        identity = Identity.create(
            email=email,
            actor_type=request.actor_type,
            password_hash=password_hash,
            roles={requested_role},
            display_name=display_name,
        )

        self._repository.save(identity)

        events = identity.pull_domain_events()

        return RegisterIdentityResult(identity=identity, events=events)
