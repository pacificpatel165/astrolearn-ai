"""
Tests for PasswordHash Value Object.
"""

from __future__ import annotations

import pytest

from domains.identity.src.exceptions import InvalidPasswordHashError
from domains.identity.src.value_objects import PasswordHash


class TestPasswordHash:
    """Unit tests for PasswordHash."""

    def test_create_password_hash(self) -> None:
        """Should create a password hash."""
        value = "$2b$12$abcdefghijklmnopqrstuv"

        password_hash = PasswordHash.from_string(value)

        assert password_hash.value == value

    def test_trim_whitespace(self) -> None:
        """Should trim surrounding whitespace."""
        password_hash = PasswordHash.from_string("  $2b$12$abcdefghijklmnopqrstuv  ")

        assert password_hash.value == "$2b$12$abcdefghijklmnopqrstuv"

    def test_string_representation(self) -> None:
        """Should return the password hash."""
        value = "$2b$12$abcdefghijklmnopqrstuv"

        password_hash = PasswordHash.from_string(value)

        assert str(password_hash) == value

    def test_repr(self) -> None:
        """Should return the developer representation."""
        value = "$2b$12$abcdefghijklmnopqrstuv"

        password_hash = PasswordHash.from_string(value)

        assert repr(password_hash) == (
            "PasswordHash(" "value='$2b$12$abcdefghijklmnopqrstuv'" ")"
        )

    def test_equal_password_hashes(self) -> None:
        """Should compare equal values."""
        value = "$2b$12$abcdefghijklmnopqrstuv"

        first = PasswordHash.from_string(value)
        second = PasswordHash.from_string(value)

        assert first == second

    def test_hashable(self) -> None:
        """Should be hashable."""
        password_hash = PasswordHash.from_string("$2b$12$abcdefghijklmnopqrstuv")

        hashes = {password_hash}

        assert password_hash in hashes

    @pytest.mark.parametrize(
        "invalid_hash",
        [
            "",
            "   ",
        ],
    )
    def test_invalid_empty_hash(
        self,
        invalid_hash: str,
    ) -> None:
        """Should reject empty password hashes."""
        with pytest.raises(InvalidPasswordHashError):
            PasswordHash.from_string(invalid_hash)

    def test_none_hash(self) -> None:
        """Should reject None."""
        with pytest.raises(InvalidPasswordHashError):
            PasswordHash.from_string(None)  # type: ignore[arg-type]

    def test_non_string_hash(self) -> None:
        """Should reject non-string values."""
        with pytest.raises(InvalidPasswordHashError):
            PasswordHash.from_string(123)  # type: ignore[arg-type]
