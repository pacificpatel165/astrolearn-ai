"""
Tests for RoleId Value Object.
"""

from __future__ import annotations

from uuid import uuid4

import pytest

from domains.identity.src.exceptions import InvalidRoleIdError
from domains.identity.src.value_objects import RoleId


class TestRoleId:
    """Unit tests for RoleId."""

    def test_new_generates_uuid(self) -> None:
        role_id = RoleId.new()

        assert role_id.value is not None

    def test_from_string(self) -> None:
        uuid = str(uuid4())

        role_id = RoleId.from_string(uuid)

        assert str(role_id) == uuid

    def test_repr(self) -> None:
        uuid = str(uuid4())

        role_id = RoleId.from_string(uuid)

        assert repr(role_id) == (f"RoleId(value='{uuid}')")

    def test_equal_values(self) -> None:
        uuid = str(uuid4())

        first = RoleId.from_string(uuid)
        second = RoleId.from_string(uuid)

        assert first == second

    def test_hashable(self) -> None:
        role_id = RoleId.new()
        ids = {role_id}
        assert role_id in ids

    @pytest.mark.parametrize(
        "value",
        [
            "",
            "abc",
            "123",
        ],
    )
    def test_invalid_uuid(
        self,
        value: str,
    ) -> None:
        with pytest.raises(InvalidRoleIdError):
            RoleId.from_string(value)

    def test_none(self) -> None:
        with pytest.raises(InvalidRoleIdError):
            RoleId.from_string(None)  # type: ignore[arg-type]
