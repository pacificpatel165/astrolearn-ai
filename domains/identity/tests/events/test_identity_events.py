"""Tests for domain events recorded by the Identity aggregate."""

from __future__ import annotations

import dataclasses
from datetime import UTC, datetime

from domains.identity.src.aggregates import Identity
from domains.identity.src.entities import Role
from domains.identity.src.events import (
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
from domains.identity.src.value_objects import (
    Description,
    Email,
    IdentityId,
    IdentityStatus,
    PasswordHash,
    RoleName,
)


class TestPullDomainEvents:
    """Tests covering the record/drain mechanics themselves."""

    def test_create_records_identity_registered(self, identity) -> None:
        """Creating an Identity records exactly one IdentityRegistered event."""

        events = identity.pull_domain_events()

        assert len(events) == 1
        assert isinstance(events[0], IdentityRegistered)
        assert events[0].identity_id == identity.id
        assert events[0].email == identity.email
        assert events[0].actor_type == identity.actor_type

    def test_pull_drains_the_event_list(self, identity) -> None:
        """A second pull returns nothing already returned once."""

        first_pull = identity.pull_domain_events()
        second_pull = identity.pull_domain_events()

        assert len(first_pull) == 1
        assert second_pull == []

    def test_reconstruction_does_not_record_an_event(
        self, identity, email, actor_type, password_hash, role
    ) -> None:
        """Reconstructing via __init__ (not create()) records no events."""

        reconstructed = Identity(
            id=IdentityId.new(),
            email=email,
            actor_type=actor_type,
            password_hash=password_hash,
            status=IdentityStatus.PENDING_VERIFICATION,
            roles={role},
            lock_metadata=None,
            created_at=datetime.now(UTC),
            updated_at=None,
            last_login_at=None,
            version=1,
        )

        assert reconstructed.pull_domain_events() == []


class TestStateTransitionEvents:
    """Tests covering events recorded by state-changing methods."""

    def test_activate_records_identity_activated(self, identity) -> None:
        identity.pull_domain_events()  # clear IdentityRegistered

        identity.activate()

        events = identity.pull_domain_events()
        assert len(events) == 1
        assert isinstance(events[0], IdentityActivated)
        assert events[0].identity_id == identity.id

    def test_activate_noop_records_no_event(self, active_identity) -> None:
        active_identity.pull_domain_events()  # clear prior events

        active_identity.activate()

        assert active_identity.pull_domain_events() == []

    def test_deactivate_records_identity_deactivated(self, active_identity) -> None:
        active_identity.pull_domain_events()

        active_identity.deactivate()

        events = active_identity.pull_domain_events()
        assert len(events) == 1
        assert isinstance(events[0], IdentityDeactivated)
        assert events[0].identity_id == active_identity.id

    def test_lock_records_identity_locked_with_reason(
        self, active_identity, admin_lock_metadata
    ) -> None:
        active_identity.pull_domain_events()

        active_identity.lock(admin_lock_metadata)

        events = active_identity.pull_domain_events()
        assert len(events) == 1
        assert isinstance(events[0], IdentityLocked)
        assert events[0].identity_id == active_identity.id
        assert events[0].reason == admin_lock_metadata.reason
        assert events[0].locked_by == admin_lock_metadata.locked_by

    def test_unlock_records_identity_unlocked(self, locked_identity) -> None:
        locked_identity.pull_domain_events()

        locked_identity.unlock()

        events = locked_identity.pull_domain_events()
        assert len(events) == 1
        assert isinstance(events[0], IdentityUnlocked)
        assert events[0].identity_id == locked_identity.id


class TestCredentialChangeEvents:
    """Tests covering events recorded by credential-related methods."""

    def test_change_email_records_email_changed(self, identity) -> None:
        identity.pull_domain_events()

        new_email = Email.from_string("new@example.com")
        identity.change_email(new_email)

        events = identity.pull_domain_events()
        assert len(events) == 1
        assert isinstance(events[0], EmailChanged)
        assert events[0].identity_id == identity.id
        assert events[0].new_email == new_email

    def test_change_email_same_value_records_no_event(self, identity, email) -> None:
        identity.pull_domain_events()

        identity.change_email(email)

        assert identity.pull_domain_events() == []

    def test_change_password_records_password_changed(self, identity) -> None:
        identity.pull_domain_events()

        identity.change_password(PasswordHash.from_string("$2b$12$differenthashvalue"))

        events = identity.pull_domain_events()
        assert len(events) == 1
        assert isinstance(events[0], PasswordChanged)
        assert events[0].identity_id == identity.id

    def test_password_changed_event_carries_no_credential_material(self) -> None:
        """Invariant 6: credentials never leave the aggregate, not even via events."""

        field_names = {f.name for f in dataclasses.fields(PasswordChanged)}

        assert field_names == {"identity_id", "occurred_at"}


class TestRoleEvents:
    """Tests covering events recorded by role management methods."""

    def test_assign_role_records_role_assigned(self, identity) -> None:
        identity.pull_domain_events()

        new_role = Role.create(
            name=RoleName.from_string("Teacher"),
            description=Description.from_string("Teacher role."),
        )
        identity.assign_role(new_role)

        events = identity.pull_domain_events()
        assert len(events) == 1
        assert isinstance(events[0], RoleAssigned)
        assert events[0].identity_id == identity.id
        assert events[0].role_id == new_role.id

    def test_assign_duplicate_role_records_no_event(self, identity, role) -> None:
        identity.pull_domain_events()

        identity.assign_role(role)

        assert identity.pull_domain_events() == []

    def test_revoke_role_records_role_revoked(self, identity, role) -> None:
        extra_role = Role.create(
            name=RoleName.from_string("Teacher"),
            description=Description.from_string("Teacher role."),
        )
        identity.assign_role(extra_role)
        identity.pull_domain_events()  # clear registration + assignment events

        identity.revoke_role(extra_role)

        events = identity.pull_domain_events()
        assert len(events) == 1
        assert isinstance(events[0], RoleRevoked)
        assert events[0].identity_id == identity.id
        assert events[0].role_id == extra_role.id

    def test_revoke_unknown_role_records_no_event(self, identity) -> None:
        identity.pull_domain_events()

        unknown_role = Role.create(
            name=RoleName.from_string("Guest"),
            description=Description.from_string("Guest role."),
        )
        identity.revoke_role(unknown_role)

        assert identity.pull_domain_events() == []


class TestAuditEventsOutOfScope:
    """Confirms record_login() deliberately records no event yet.

    USE_CASES.md marks an authentication/login event as an "optional
    future audit event" (UC-003) — it is not part of this batch.
    """

    def test_record_login_records_no_event(self, active_identity) -> None:
        active_identity.pull_domain_events()

        active_identity.record_login()

        assert active_identity.pull_domain_events() == []
