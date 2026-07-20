"""
Tests for PermissionName Value Object.
"""

from __future__ import annotations

import pytest

from domains.identity.src.exceptions import InvalidPermissionNameError
from domains.identity.src.value_objects import PermissionName


class TestPermissionName:
    """Unit tests for PermissionName."""

    def test_create(self) -> None:
        permission_name = PermissionName.from_string("knowledge:read")

        assert permission_name.value == "knowledge:read"

    def test_trim_whitespace(self) -> None:
        permission_name = PermissionName.from_string("  knowledge:read  ")

        assert permission_name.value == "knowledge:read"

    def test_equal_values(self) -> None:
        first = PermissionName.from_string("knowledge:read")
        second = PermissionName.from_string("knowledge:read")

        assert first == second

    def test_hashable(self) -> None:
        permission_name = PermissionName.from_string("knowledge:read")

        permissions = {permission_name}

        assert permission_name in permissions

    def test_repr(self) -> None:
        permission_name = PermissionName.from_string("knowledge:read")

        assert repr(permission_name) == "PermissionName(value='knowledge:read')"

    def test_str(self) -> None:
        permission_name = PermissionName.from_string("knowledge:read")

        assert str(permission_name) == "knowledge:read"

    @pytest.mark.parametrize(
        "value",
        [
            "",
            "   ",
        ],
    )
    def test_empty(self, value: str) -> None:
        with pytest.raises(InvalidPermissionNameError):
            PermissionName.from_string(value)

    def test_none(self) -> None:
        with pytest.raises(InvalidPermissionNameError):
            PermissionName.from_string(None)  # type: ignore[arg-type]

    def test_non_string(self) -> None:
        with pytest.raises(InvalidPermissionNameError):
            PermissionName.from_string(123)  # type: ignore[arg-type]

    def test_max_length(self) -> None:
        with pytest.raises(InvalidPermissionNameError):
            PermissionName.from_string("a" * (PermissionName.MAX_LENGTH + 1))
