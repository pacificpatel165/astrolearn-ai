from dataclasses import FrozenInstanceError
from datetime import datetime, timezone

import pytest

from domains.identity.src.exceptions import InvalidLockMetadataError
from domains.identity.src.value_objects.lock_metadata import LockMetadata
from domains.identity.src.value_objects.lock_reason import LockReason


class TestCreation:
    def test_create_metadata(self):
        metadata = LockMetadata(
            reason=LockReason(LockReason.SYSTEM_TOO_MANY_FAILED_LOGIN_ATTEMPTS),
            locked_at=datetime.now(timezone.utc),
            locked_by="SYSTEM",
        )

        assert metadata.locked_by == "SYSTEM"


class TestValidation:
    def test_empty_locked_by(self):
        with pytest.raises(InvalidLockMetadataError):
            LockMetadata(
                reason=LockReason(LockReason.SYSTEM_MFA_FAILURE),
                locked_at=datetime.now(timezone.utc),
                locked_by=" ",
            )

    def test_naive_datetime(self):
        with pytest.raises(InvalidLockMetadataError):
            LockMetadata(
                reason=LockReason(LockReason.SYSTEM_MFA_FAILURE),
                locked_at=datetime.now(),
                locked_by="SYSTEM",
            )

    def test_long_locked_by(self):
        with pytest.raises(InvalidLockMetadataError):
            LockMetadata(
                reason=LockReason(LockReason.SYSTEM_MFA_FAILURE),
                locked_at=datetime.now(timezone.utc),
                locked_by="A" * 256,
            )


class TestProperties:
    def test_system_lock(self):
        metadata = LockMetadata(
            reason=LockReason(LockReason.SYSTEM_MFA_FAILURE),
            locked_at=datetime.now(timezone.utc),
            locked_by="SYSTEM",
        )

        assert metadata.is_system_lock

    def test_admin_lock(self):
        metadata = LockMetadata(
            reason=LockReason(LockReason.ADMIN_SECURITY_ACTION),
            locked_at=datetime.now(timezone.utc),
            locked_by="admin@astrolearn.com",
        )

        assert metadata.is_admin_lock


class TestEquality:
    def test_equal(self):
        now = datetime.now(timezone.utc)

        left = LockMetadata(
            reason=LockReason(LockReason.SYSTEM_MFA_FAILURE),
            locked_at=now,
            locked_by="SYSTEM",
        )

        right = LockMetadata(
            reason=LockReason(LockReason.SYSTEM_MFA_FAILURE),
            locked_at=now,
            locked_by="SYSTEM",
        )

        assert left == right


class TestHash:
    def test_hash(self):
        now = datetime.now(timezone.utc)

        values = {
            LockMetadata(
                reason=LockReason(LockReason.SYSTEM_MFA_FAILURE),
                locked_at=now,
                locked_by="SYSTEM",
            ),
            LockMetadata(
                reason=LockReason(LockReason.SYSTEM_MFA_FAILURE),
                locked_at=now,
                locked_by="SYSTEM",
            ),
        }

        assert len(values) == 1


class TestImmutability:
    def test_frozen(self):
        metadata = LockMetadata(
            reason=LockReason(LockReason.SYSTEM_MFA_FAILURE),
            locked_at=datetime.now(timezone.utc),
            locked_by="SYSTEM",
        )

        with pytest.raises(FrozenInstanceError):
            metadata.locked_by = "ADMIN"


class TestRepresentation:
    def test_str(self):
        metadata = LockMetadata(
            reason=LockReason(LockReason.SYSTEM_MFA_FAILURE),
            locked_at=datetime(2026, 7, 21, tzinfo=timezone.utc),
            locked_by="SYSTEM",
        )

        text = str(metadata)

        assert "SYSTEM" in text
        assert "SYSTEM_MFA_FAILURE" in text

    def test_repr(self):
        metadata = LockMetadata(
            reason=LockReason(LockReason.SYSTEM_MFA_FAILURE),
            locked_at=datetime.now(timezone.utc),
            locked_by="SYSTEM",
        )

        assert "LockMetadata" in repr(metadata)
