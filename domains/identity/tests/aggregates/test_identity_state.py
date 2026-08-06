"""Tests for Identity aggregate state management."""

from __future__ import annotations

import pytest

from domains.identity.src.exceptions import InvalidIdentityStateError
from domains.identity.src.value_objects import IdentityStatus, LockMetadata


class TestIdentityState:
    """Tests covering Identity state transitions."""

    def test_activate_pending_identity(self, identity) -> None:
        """Pending identity can be activated."""

        identity.activate()

        assert identity.status == IdentityStatus.ACTIVE
        assert identity.is_active
        assert identity.updated_at is not None
        assert identity.version == 2

    def test_activate_active_identity_is_noop(self, active_identity) -> None:
        """Activating an active identity changes nothing."""

        version = active_identity.version
        updated_at = active_identity.updated_at

        active_identity.activate()

        assert active_identity.status == IdentityStatus.ACTIVE
        assert active_identity.version == version
        assert active_identity.updated_at == updated_at

    def test_deactivate_active_identity(self, active_identity) -> None:
        """Active identity can be deactivated."""

        active_identity.deactivate()

        assert active_identity.status == IdentityStatus.DEACTIVATED
        assert not active_identity.is_active
        assert active_identity.updated_at is not None
        assert active_identity.version == 3

    def test_deactivate_deactivated_identity_is_noop(self, active_identity) -> None:
        """Deactivating twice is a no-op."""

        active_identity.deactivate()

        version = active_identity.version
        updated_at = active_identity.updated_at

        active_identity.deactivate()

        assert active_identity.status == IdentityStatus.DEACTIVATED
        assert active_identity.version == version
        assert active_identity.updated_at == updated_at

    def test_lock_active_identity(
        self, active_identity, admin_lock_metadata: LockMetadata
    ) -> None:
        """Active identity can be locked."""

        active_identity.lock(admin_lock_metadata)

        assert active_identity.status == IdentityStatus.LOCKED
        assert active_identity.is_locked
        assert active_identity.lock_metadata == admin_lock_metadata
        assert active_identity.version == 3

    def test_lock_locked_identity_is_noop(self, locked_identity) -> None:
        """Locking an already locked identity changes nothing."""

        version = locked_identity.version
        metadata = locked_identity.lock_metadata

        locked_identity.lock(metadata)

        assert locked_identity.version == version
        assert locked_identity.lock_metadata == metadata

    def test_lock_pending_identity_raises(self, identity, admin_lock_metadata) -> None:
        """Pending identities cannot be locked."""

        with pytest.raises(InvalidIdentityStateError):
            identity.lock(admin_lock_metadata)

    def test_unlock_locked_identity(self, locked_identity) -> None:
        """Locked identity can be unlocked."""

        locked_identity.unlock()

        assert locked_identity.status == IdentityStatus.ACTIVE
        assert not locked_identity.is_locked
        assert locked_identity.lock_metadata is None
        assert locked_identity.version == 4

    def test_unlock_unlocked_identity_is_noop(self, active_identity) -> None:
        """Unlocking an active identity changes nothing."""

        version = active_identity.version

        active_identity.unlock()

        assert active_identity.version == version
        assert active_identity.status == IdentityStatus.ACTIVE

    def test_record_login(self, active_identity) -> None:
        """Successful login updates audit information."""

        active_identity.record_login()

        assert active_identity.last_login_at is not None
        assert active_identity.updated_at is not None
        assert active_identity.version == 3

    def test_record_login_non_active_identity_raises(self, identity) -> None:
        """Only active identities may log in."""

        with pytest.raises(InvalidIdentityStateError):
            identity.record_login()

    def test_activate_locked_identity_raises(self, locked_identity) -> None:
        """Locked identities must be unlocked first."""

        with pytest.raises(InvalidIdentityStateError):
            locked_identity.activate()
