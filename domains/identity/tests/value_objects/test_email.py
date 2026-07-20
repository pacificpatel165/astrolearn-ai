"""
Tests for Email Value Object.
"""

from __future__ import annotations

import pytest

from domains.identity.src.exceptions import InvalidEmailError
from domains.identity.src.value_objects.email import Email


class TestEmail:
    """Unit tests for Email."""

    def test_create_valid_email(self) -> None:
        """Should create a valid email."""
        email = Email.from_string("john.doe@gmail.com")

        assert email.value == "john.doe@gmail.com"

    def test_trim_whitespace(self) -> None:
        """Should trim leading and trailing whitespace."""
        email = Email.from_string("  john.doe@gmail.com  ")

        assert email.value == "john.doe@gmail.com"

    def test_convert_to_lowercase(self) -> None:
        """Should normalize email to lowercase."""
        email = Email.from_string("John.Doe@GMAIL.COM")

        assert email.value == "john.doe@gmail.com"

    def test_string_representation(self) -> None:
        """Should return email string."""
        email = Email.from_string("john@gmail.com")

        assert str(email) == "john@gmail.com"

    def test_repr(self) -> None:
        """Should return developer representation."""
        email = Email.from_string("john@gmail.com")

        assert repr(email) == "Email('john@gmail.com')"

    def test_equal_emails(self) -> None:
        """Emails with the same value should be equal."""
        email1 = Email.from_string("john@gmail.com")
        email2 = Email.from_string("JOHN@gmail.com")

        assert email1 == email2

    def test_hash_equality(self) -> None:
        """Equal emails should have the same hash."""
        email1 = Email.from_string("john@gmail.com")
        email2 = Email.from_string("john@gmail.com")

        assert hash(email1) == hash(email2)

    @pytest.mark.parametrize(
        "invalid_emails",
        [
            "",
            " ",
            "abc",
            "abc@",
            "@gmail.com",
            "john@gmail",
            "john@@gmail.com",
            "john gmail@gmail.com",
            "john@ gmail.com",
            "john@gmail .com",
        ],
    )
    def test_invalid_email(self, invalid_emails: str) -> None:
        """Should reject invalid email addresses."""
        with pytest.raises(InvalidEmailError):
            Email.from_string(invalid_emails)

    def test_none_email(self) -> None:
        """Should reject None."""
        with pytest.raises(InvalidEmailError):
            Email.from_string(None)  # type: ignore[arg-type]

    def test_non_string_email(self) -> None:
        """Should reject non-string values."""
        with pytest.raises(InvalidEmailError):
            Email.from_string(123)  # type: ignore[arg-type]
