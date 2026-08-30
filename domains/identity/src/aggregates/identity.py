"""Identity Aggregate."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Final

from domains.identity.src.entities.role import Role
from domains.identity.src.events import (
    DisplayNameChanged,
    DomainEvent,
    EmailChanged,
    IdentityActivated,
    IdentityDeactivated,
    IdentityLocked,
    IdentityRegistered,
    IdentityUnlocked,
    PasswordChanged,
    RoleAssigned,
    RoleRevoked,
)
from domains.identity.src.exceptions import (
    IdentityMustHaveAtLeastOneRoleError,
    InvalidIdentityStateError,
)
from domains.identity.src.value_objects import (
    ActorType,
    DisplayName,
    Email,
    IdentityId,
    IdentityStatus,
    LockMetadata,
    PasswordHash,
)

# Ruff B008: a default-argument expression can't call a function directly
# (a fresh call on every invocation would be surprising for a *mutable*
# default; here `DisplayName` is frozen, so it's actually harmless, but
# the lint doesn't know that). Computed once, at import time, and reused
# as the shared default for both `__init__` and `create()` below —
# `DisplayName.empty()`'s own docstring explains what this value means
# and why it's safe to share across every caller that doesn't pass one.
_DEFAULT_DISPLAY_NAME: Final = DisplayName.empty()


class Identity:
    """Represents the Identity aggregate root."""

    __slots__: Final = (
        "_actor_type",
        "_created_at",
        "_display_name",
        "_domain_events",
        "_email",
        "_id",
        "_last_login_at",
        "_lock_metadata",
        "_password_hash",
        "_roles",
        "_status",
        "_updated_at",
        "_version",
    )

    def __init__(
        self,
        *,
        id: IdentityId,
        email: Email,
        actor_type: ActorType,
        password_hash: PasswordHash,
        status: IdentityStatus,
        roles: set[Role],
        lock_metadata: LockMetadata | None,
        created_at: datetime,
        updated_at: datetime | None,
        last_login_at: datetime | None,
        version: int,
        display_name: DisplayName = _DEFAULT_DISPLAY_NAME,
    ) -> None:
        """Initialize an existing Identity.

        `display_name` defaults to `DisplayName.empty()` — see that
        factory's own docstring (Session 3, Batch 16) for why: the real
        "must be non-empty" rule is enforced by `RegisterIdentity`/
        `RegisterIdentityRequestSchema` for actual registrations, not
        here, so every pre-existing test fixture across the codebase
        that constructs an `Identity` keeps working unchanged.
        """

        if not roles:
            raise IdentityMustHaveAtLeastOneRoleError(
                "Identity must have at least one role."
            )

        self._validate_lock_state(status, lock_metadata)

        self._id = id
        self._email = email
        self._actor_type = actor_type
        self._password_hash = password_hash
        self._status = status
        self._roles = set(roles)
        self._lock_metadata = lock_metadata
        self._created_at = created_at
        self._updated_at = updated_at
        self._last_login_at = last_login_at
        self._version = version
        self._display_name = display_name
        self._domain_events: list[DomainEvent] = []

    @classmethod
    def create(
        cls,
        *,
        email: Email,
        actor_type: ActorType,
        password_hash: PasswordHash,
        roles: set[Role],
        display_name: DisplayName = _DEFAULT_DISPLAY_NAME,
    ) -> Identity:
        """Create a new Identity."""

        identity = cls(
            id=IdentityId.new(),
            email=email,
            actor_type=actor_type,
            password_hash=password_hash,
            status=IdentityStatus.PENDING_VERIFICATION,
            roles=roles,
            lock_metadata=None,
            created_at=datetime.now(UTC),
            updated_at=None,
            last_login_at=None,
            version=1,
            display_name=display_name,
        )

        identity._record_event(
            IdentityRegistered(
                identity_id=identity.id,
                email=identity.email,
                actor_type=identity.actor_type,
            )
        )

        return identity

    # ------------------------------------------------------------------
    # Properties
    # ------------------------------------------------------------------

    @property
    def id(self) -> IdentityId:
        """Return identity identifier."""
        return self._id

    @property
    def email(self) -> Email:
        """Return email."""
        return self._email

    @property
    def display_name(self) -> DisplayName:
        """Return display name — may be `DisplayName.empty()` for an
        Identity constructed without one (test fixtures, mainly; every
        real registration since Batch 16 supplies a real one).
        """
        return self._display_name

    @property
    def actor_type(self) -> ActorType:
        """Return actor type."""
        return self._actor_type

    @property
    def password_hash(self) -> PasswordHash:
        """Return password hash."""
        return self._password_hash

    @property
    def status(self) -> IdentityStatus:
        """Return current status."""
        return self._status

    @property
    def roles(self) -> frozenset[Role]:
        """Return assigned roles."""
        return frozenset(self._roles)

    @property
    def lock_metadata(self) -> LockMetadata | None:
        """Return lock metadata."""
        return self._lock_metadata

    @property
    def created_at(self) -> datetime:
        """Return creation timestamp."""
        return self._created_at

    @property
    def updated_at(self) -> datetime | None:
        """Return last update timestamp."""
        return self._updated_at

    @property
    def last_login_at(self) -> datetime | None:
        """Return last login timestamp."""
        return self._last_login_at

    @property
    def version(self) -> int:
        """Return aggregate version."""
        return self._version

    @property
    def is_active(self) -> bool:
        """Return True when identity is active."""
        return self._status == IdentityStatus.ACTIVE

    @property
    def is_locked(self) -> bool:
        """Return True when identity is locked."""
        return self._status == IdentityStatus.LOCKED

    # ------------------------------------------------------------------
    # Private Helpers
    # ------------------------------------------------------------------

    def _touch(self) -> None:
        """Update audit fields after a state mutation."""
        self._updated_at = datetime.now(UTC)
        self._version += 1

    def _record_event(self, event: DomainEvent) -> None:
        """Record a domain event produced by this aggregate.

        Events accumulate in memory until the application layer retrieves
        them via `pull_domain_events()`. The aggregate never publishes
        events itself — see ARCHITECTURE.md's dependency rules.
        """
        self._domain_events.append(event)

    def pull_domain_events(self) -> list[DomainEvent]:
        """Return and clear all domain events recorded since the last pull.

        Intended to be called by the application layer after a use case
        completes, so it can publish whatever the aggregate produced.
        Draining (rather than just reading) the list prevents the same
        event from being published twice if this is called more than once.
        """
        events = self._domain_events
        self._domain_events = []
        return events

    @staticmethod
    def _validate_lock_state(
        status: IdentityStatus,
        lock_metadata: LockMetadata | None,
    ) -> None:
        """Validate lock state invariants."""

        if status == IdentityStatus.LOCKED and lock_metadata is None:
            raise InvalidIdentityStateError(
                "Locked identities must include lock metadata."
            )

        if status != IdentityStatus.LOCKED and lock_metadata is not None:
            raise InvalidIdentityStateError(
                "Only locked identities can have lock metadata."
            )

    # ------------------------------------------------------------------
    # State Management
    # ------------------------------------------------------------------

    def activate(self) -> None:
        """Activate the identity."""

        if self._status == IdentityStatus.ACTIVE:
            return

        if self._status == IdentityStatus.LOCKED:
            raise InvalidIdentityStateError(
                "Locked identity must be unlocked before activation."
            )

        self._status = IdentityStatus.ACTIVE
        self._lock_metadata = None
        self._touch()
        self._record_event(IdentityActivated(identity_id=self._id))

    def deactivate(self) -> None:
        """Deactivate the identity."""

        if self._status == IdentityStatus.DEACTIVATED:
            return

        self._status = IdentityStatus.DEACTIVATED
        self._lock_metadata = None
        self._touch()
        self._record_event(IdentityDeactivated(identity_id=self._id))

    def lock(
        self,
        metadata: LockMetadata,
    ) -> None:
        """Lock the identity."""

        if self._status == IdentityStatus.LOCKED:
            return

        if self._status != IdentityStatus.ACTIVE:
            raise InvalidIdentityStateError("Only active identities can be locked.")

        self._status = IdentityStatus.LOCKED
        self._lock_metadata = metadata

        self._validate_lock_state(
            self._status,
            self._lock_metadata,
        )

        self._touch()
        self._record_event(
            IdentityLocked(
                identity_id=self._id,
                reason=metadata.reason,
                locked_by=metadata.locked_by,
            )
        )

    def has_role(
        self,
        role: Role,
    ) -> bool:
        """Return True if the identity has the given role."""
        return role in self._roles

    def __eq__(self, other: object) -> bool:
        """Compare identities by identifier."""
        if not isinstance(other, Identity):
            return False

        return self.id == other.id

    def __hash__(self) -> int:
        """Return hash based on IdentityId."""
        return hash(self.id)

    def __repr__(self) -> str:
        """Return developer representation."""
        return (
            f"Identity(id={self.id!r}, email={self.email!r}, "
            f"actor_type={self.actor_type!s}, status={self.status!s})"
        )

    def unlock(self) -> None:
        """Unlock the identity."""

        if self._status != IdentityStatus.LOCKED:
            return

        self._status = IdentityStatus.ACTIVE
        self._lock_metadata = None

        self._validate_lock_state(
            self._status,
            self._lock_metadata,
        )

        self._touch()
        self._record_event(IdentityUnlocked(identity_id=self._id))

    # ------------------------------------------------------------------
    # Credential Management
    # ------------------------------------------------------------------

    def change_email(
        self,
        email: Email,
    ) -> None:
        """Change the identity email."""

        if self._email == email:
            return

        self._email = email
        self._touch()
        self._record_event(EmailChanged(identity_id=self._id, new_email=email))

    def change_display_name(
        self,
        display_name: DisplayName,
    ) -> None:
        """Change the identity's display name.

        Session 3, Batch 16. Same shape as `change_email` — a plain
        attribute swap plus an event, no domain service needed (unlike
        `change_password`, there's no "must differ from current" or
        "must verify current" rule for a display name).
        """

        if self._display_name == display_name:
            return

        self._display_name = display_name
        self._touch()
        self._record_event(
            DisplayNameChanged(identity_id=self._id, new_display_name=display_name)
        )

    def change_password(
        self,
        password_hash: PasswordHash,
    ) -> None:
        """Change the password hash."""

        if self._password_hash == password_hash:
            return

        self._password_hash = password_hash
        self._touch()
        self._record_event(PasswordChanged(identity_id=self._id))

    # ------------------------------------------------------------------
    # Authorization
    # ------------------------------------------------------------------

    def assign_role(
        self,
        role: Role,
    ) -> None:
        """Assign a role to the identity."""

        if role in self._roles:
            return

        self._roles.add(role)
        self._touch()
        self._record_event(RoleAssigned(identity_id=self._id, role_id=role.id))

    def revoke_role(
        self,
        role: Role,
    ) -> None:
        """Remove a role from the identity."""

        if role not in self._roles:
            return

        if len(self._roles) == 1:
            raise IdentityMustHaveAtLeastOneRoleError(
                "Identity must have at least one role."
            )

        self._roles.remove(role)
        self._touch()
        self._record_event(RoleRevoked(identity_id=self._id, role_id=role.id))

    # ------------------------------------------------------------------
    # Audit
    # ------------------------------------------------------------------

    def record_login(self) -> None:
        """Record a successful login.

        Batch-36: the message raised depends on *why* login isn't
        allowed right now, not just that it isn't. Previously this
        raised one generic message ("Only active identities can log in")
        regardless of status — which meant a rejected signup
        (DEACTIVATED) and a signup still awaiting review
        (PENDING_VERIFICATION) looked identical to the person trying to
        log in, with no way to tell which situation they were actually
        in or what to do about it. All three branches below still raise
        the same InvalidIdentityStateError type (still a 409 at the HTTP
        boundary — see apps/api/errors.py) and still enforce the exact
        same rule ("must be Active"); only the message differs.
        """

        if self._status == IdentityStatus.PENDING_VERIFICATION:
            raise InvalidIdentityStateError(
                "Your registration is still awaiting admin approval."
            )

        if self._status == IdentityStatus.LOCKED:
            raise InvalidIdentityStateError(
                "This identity is locked. Contact an admin to unlock it."
            )

        if self._status == IdentityStatus.DEACTIVATED:
            raise InvalidIdentityStateError(
                "This identity has been deactivated. Contact an admin."
            )

        if self._status != IdentityStatus.ACTIVE:
            # Defensive fallback, not currently reachable: every concrete
            # IdentityStatus value is handled explicitly above. Guards
            # against a future status being added to the enum without a
            # matching branch here being added too — silently falling
            # through to "success" would be far worse than a generic
            # message.
            raise InvalidIdentityStateError("Only active identities can log in.")

        now = datetime.now(UTC)

        self._last_login_at = now
        self._updated_at = now
        self._version += 1
