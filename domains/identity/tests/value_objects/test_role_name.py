"""
Tests for RoleName Value Object.
"""

from __future__ import annotations

import pytest

from domains.identity.src.exceptions import InvalidRoleNameError
from domains.identity.src.value_objects import RoleName


class TestRoleName:
    """Unit tests for RoleName."""

    def test_create(self) -> None:
        role_name = RoleName.from_string("Administrator")

        assert role_name.value == "Administrator"

    def test_trim_whitespace(self) -> None:
        role_name = RoleName.from_string("  Administrator  ")

        assert role_name.value == "Administrator"

    def test_equal_values(self) -> None:
        first = RoleName.from_string("Administrator")
        second = RoleName.from_string("Administrator")

        assert first == second

    def test_hashable(self) -> None:
        role_name = RoleName.from_string("Administrator")

        roles = {role_name}

        assert role_name in roles

    def test_repr(self) -> None:
        role_name = RoleName.from_string("Administrator")

        assert repr(role_name) == "RoleName(value='Administrator')"

    def test_str(self) -> None:
        role_name = RoleName.from_string("Administrator")

        assert str(role_name) == "Administrator"

    @pytest.mark.parametrize(
        "value",
        [
            "",
            "   ",
        ],
    )
    def test_empty(self, value: str) -> None:
        with pytest.raises(InvalidRoleNameError):
            RoleName.from_string(value)

    def test_none(self) -> None:
        with pytest.raises(InvalidRoleNameError):
            RoleName.from_string(None)  # type: ignore[arg-type]

    def test_non_string(self) -> None:
        with pytest.raises(InvalidRoleNameError):
            RoleName.from_string(123)  # type: ignore[arg-type]

    def test_max_length(self) -> None:
        with pytest.raises(InvalidRoleNameError):
            RoleName.from_string("a" * (RoleName.MAX_LENGTH + 1))
