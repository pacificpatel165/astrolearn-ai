"""Tests for the PlainPassword Value Object."""

from __future__ import annotations

import pytest

from domains.identity.src.exceptions import InvalidPasswordPolicyError
from domains.identity.src.value_objects import PlainPassword


class TestPlainPassword:
    def test_accepts_a_password_at_the_minimum_length(self) -> None:
        password = PlainPassword.from_string("12345678")

        assert password.value == "12345678"

    def test_accepts_a_longer_password(self) -> None:
        password = PlainPassword.from_string("correct horse battery staple")

        assert password.value == "correct horse battery staple"

    def test_rejects_a_password_shorter_than_the_minimum_length(self) -> None:
        with pytest.raises(InvalidPasswordPolicyError):
            PlainPassword.from_string("short")

    def test_rejects_an_empty_password(self) -> None:
        with pytest.raises(InvalidPasswordPolicyError):
            PlainPassword.from_string("")

    def test_repr_never_reveals_the_plaintext(self) -> None:
        password = PlainPassword.from_string("correct horse battery staple")

        assert "correct horse battery staple" not in repr(password)
        assert "correct horse battery staple" not in str(password)
