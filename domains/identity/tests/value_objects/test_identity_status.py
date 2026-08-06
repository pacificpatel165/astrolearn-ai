"""
Tests for IdentityStatus Value Object.
"""

from __future__ import annotations

import pytest

from domains.identity.src.value_objects.identity_status import IdentityStatus


class TestIdentityStatus:
    """Unit tests for IdentityStatus."""

    def test_enum_values(self) -> None:
        """Should expose the correct enum values."""
        assert IdentityStatus.PENDING_VERIFICATION.value == "PENDING_VERIFICATION"
        assert IdentityStatus.ACTIVE.value == "ACTIVE"
        assert IdentityStatus.LOCKED.value == "LOCKED"
        assert IdentityStatus.DEACTIVATED.value == "DEACTIVATED"

    def test_string_representation(self) -> None:
        """Should return the status value."""
        assert str(IdentityStatus.ACTIVE) == "ACTIVE"

    def test_enum_equality(self) -> None:
        """Should compare equal enum members."""
        assert IdentityStatus.ACTIVE == IdentityStatus.ACTIVE

    def test_enum_inequality(self) -> None:
        """Should compare different enum members."""
        assert IdentityStatus.ACTIVE != IdentityStatus.LOCKED

    def test_from_string(self) -> None:
        """Should create enum from string."""
        status = IdentityStatus("ACTIVE")

        assert status is IdentityStatus.ACTIVE

    def test_invalid_status(self) -> None:
        """Should reject invalid status values."""
        with pytest.raises(ValueError):
            IdentityStatus("UNKNOWN")

    def test_all_statuses(self) -> None:
        """Should expose all supported statuses."""
        assert list(IdentityStatus) == [
            IdentityStatus.PENDING_VERIFICATION,
            IdentityStatus.ACTIVE,
            IdentityStatus.LOCKED,
            IdentityStatus.DEACTIVATED,
        ]
