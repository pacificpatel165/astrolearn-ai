"""Tests for Identity aggregate validation and invariants."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from domains.identity.src.aggregates import Identity
from domains.identity.src.exceptions import (
    IdentityMustHaveAtLeastOneRoleError,
    InvalidIdentityStateError,
)
from domains.identity.src.value_objects import IdentityId, IdentityStatus, LockMetadata


class TestIdentityValidation:
    """Tests covering Identity aggregate invariants."""

    def test_create_without_roles_raises(
        self, email, actor_type, password_hash
    ) -> None:
        """Identity must contain at least one role."""

        with pytest.raises(
            IdentityMustHaveAtLeastOneRoleError,
            match="Identity must have at least one role.",
        ):
            Identity.create(
                email=email,
                actor_type=actor_type,
                password_hash=password_hash,
                roles=set(),
            )

    def test_locked_identity_requires_lock_metadata(
        self, email, actor_type, password_hash, role
    ) -> None:
        """Locked identities require lock metadata."""

        with pytest.raises(
            InvalidIdentityStateError,
            match="Locked identities must include lock metadata.",
        ):
            Identity(
                id=IdentityId.new(),
                email=email,
                actor_type=actor_type,
                password_hash=password_hash,
                status=IdentityStatus.LOCKED,
                roles={role},
                lock_metadata=None,
                created_at=datetime.now(UTC),
                updated_at=None,
                last_login_at=None,
                version=1,
            )

    def test_non_locked_identity_cannot_have_lock_metadata(
        self, email, actor_type, password_hash, role, admin_lock_metadata
    ) -> None:
        """Only locked identities may contain lock metadata."""

        with pytest.raises(
            InvalidIdentityStateError,
            match="Only locked identities can have lock metadata.",
        ):
            Identity(
                id=IdentityId.new(),
                email=email,
                actor_type=actor_type,
                password_hash=password_hash,
                status=IdentityStatus.ACTIVE,
                roles={role},
                lock_metadata=admin_lock_metadata,
                created_at=datetime.now(UTC),
                updated_at=None,
                last_login_at=None,
                version=1,
            )

    def test_lock_pending_identity_raises(self, identity, admin_lock_metadata) -> None:
        """Pending identities cannot be locked."""

        with pytest.raises(
            InvalidIdentityStateError,
            match="Only active identities can be locked.",
        ):
            identity.lock(admin_lock_metadata)

    def test_activate_locked_identity_raises(self, locked_identity) -> None:
        """Locked identities must be unlocked first."""

        with pytest.raises(
            InvalidIdentityStateError,
            match="Locked identity must be unlocked before activation.",
        ):
            locked_identity.activate()

    def test_revoke_last_role_raises(self, identity, role) -> None:
        """Identity must always keep at least one role."""

        with pytest.raises(
            IdentityMustHaveAtLeastOneRoleError,
            match="Identity must have at least one role.",
        ):
            identity.revoke_role(role)

    def test_record_login_pending_identity_raises(self, identity) -> None:
        """Pending identities cannot record logins.

        Batch-36: message narrowed from the old generic "Only active
        identities can log in" to something specific to *this* status —
        see Identity.record_login()'s own docstring, and
        test_identity_state.py's test_record_login_*_message tests for
        the full set of per-status messages.
        """

        with pytest.raises(
            InvalidIdentityStateError,
            match="awaiting admin approval",
        ):
            identity.record_login()

    def test_record_login_deactivated_identity_raises(self, active_identity) -> None:
        """Deactivated identities cannot record logins.

        Batch-36: see test_record_login_pending_identity_raises above —
        same change, different status-specific message.
        """

        active_identity.deactivate()

        with pytest.raises(
            InvalidIdentityStateError,
            match="deactivated",
        ):
            active_identity.record_login()

    def test_unlock_non_locked_identity_is_noop(self, active_identity) -> None:
        """Unlocking an active identity is a no-op."""

        version = active_identity.version
        updated_at = active_identity.updated_at

        active_identity.unlock()

        assert active_identity.version == version
        assert active_identity.updated_at == updated_at
        assert active_identity.status == IdentityStatus.ACTIVE

    def test_deactivate_locked_identity(self, locked_identity) -> None:
        """Locked identities can be deactivated."""

        locked_identity.deactivate()

        assert locked_identity.status == IdentityStatus.DEACTIVATED
        assert locked_identity.lock_metadata is None
        assert not locked_identity.is_locked

    def test_change_email_same_value_is_noop(self, identity, email) -> None:
        """Changing to the same email is a no-op."""

        version = identity.version

        identity.change_email(email)

        assert identity.version == version

    def test_change_password_same_value_is_noop(self, identity, password_hash) -> None:
        """Changing to the same password hash is a no-op."""

        version = identity.version

        identity.change_password(password_hash)

        assert identity.version == version

    def test_duplicate_role_assignment_is_noop(self, identity, role) -> None:
        """Assigning the same role twice is ignored."""

        version = identity.version

        identity.assign_role(role)

        assert identity.version == version
        assert len(identity.roles) == 1

    def test_constructor_copies_roles(self, identity) -> None:
        """Roles collection is defensively copied."""

        roles = set(identity.roles)

        new_identity = Identity.create(
            email=identity.email,
            actor_type=identity.actor_type,
            password_hash=identity.password_hash,
            roles=roles,
        )

        roles.clear()

        assert len(new_identity.roles) == 1

    def test_lock_metadata_fixture_is_valid(
        self, admin_lock_metadata: LockMetadata
    ) -> None:
        """Sanity check for lock metadata fixture."""

        assert admin_lock_metadata.locked_by == "admin@example.com"
