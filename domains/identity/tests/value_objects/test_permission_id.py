"""
Tests for PermissionId Value Object.
"""

from __future__ import annotations

from uuid import uuid4

import pytest

from domains.identity.src.exceptions import InvalidPermissionIdError
from domains.identity.src.value_objects import PermissionId


class TestPermissionId:
    """Unit tests for PermissionId."""

    def test_new_generates_uuid(self) -> None:
        permission_id = PermissionId.new()

        assert permission_id.value is not None

    def test_from_string(self) -> None:
        uuid = str(uuid4())

        permission_id = PermissionId.from_string(uuid)

        assert str(permission_id) == uuid

    def test_repr(self) -> None:
        uuid = str(uuid4())

        permission_id = PermissionId.from_string(uuid)

        assert repr(permission_id) == (f"PermissionId(value='{uuid}')")

    def test_equal_values(self) -> None:
        uuid = str(uuid4())

        first = PermissionId.from_string(uuid)
        second = PermissionId.from_string(uuid)

        assert first == second

    def test_hashable(self) -> None:
        Permission_id = PermissionId.new()
        ids = {Permission_id}
        assert Permission_id in ids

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
        with pytest.raises(InvalidPermissionIdError):
            PermissionId.from_string(value)

    def test_none(self) -> None:
        with pytest.raises(InvalidPermissionIdError):
            PermissionId.from_string(None)  # type: ignore[arg-type]
