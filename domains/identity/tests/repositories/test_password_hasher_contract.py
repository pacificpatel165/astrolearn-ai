"""Contract tests for the PasswordHasher port.

Written against the port's contract — hash then verify should round-trip,
and a wrong password should not verify — not against the fake's internal
implementation. A real adapter, when built, should also satisfy these
same assertions.
"""

from __future__ import annotations

from domains.identity.src.repositories import PasswordHasher

from .fake_password_hasher import FakePasswordHasher


class TestHasherSatisfiesPort:
    def test_fake_password_hasher_satisfies_password_hasher_protocol(self) -> None:
        assert isinstance(FakePasswordHasher(), PasswordHasher)


class TestHashAndVerify:
    def test_correct_password_verifies(self) -> None:
        hasher = FakePasswordHasher()

        password_hash = hasher.hash("correct horse battery staple")

        assert hasher.verify("correct horse battery staple", password_hash)

    def test_wrong_password_does_not_verify(self) -> None:
        hasher = FakePasswordHasher()

        password_hash = hasher.hash("correct horse battery staple")

        assert not hasher.verify("wrong password", password_hash)

    def test_hash_never_stores_the_plaintext_verbatim(self) -> None:
        """The stored hash should not simply equal the plaintext password."""

        hasher = FakePasswordHasher()
        plaintext = "correct horse battery staple"

        password_hash = hasher.hash(plaintext)

        assert password_hash.value != plaintext
