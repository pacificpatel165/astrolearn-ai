"""Tests for BcryptPasswordHasher.

Same contract shape as domains/identity/tests/repositories/
test_password_hasher_contract.py (which tests FakePasswordHasher against
the PasswordHasher port) — this file proves the *real* adapter satisfies
the identical contract, plus a couple of bcrypt-specific properties
(salting, protocol conformance) the fake doesn't need to demonstrate.
"""

from __future__ import annotations

import pytest

from domains.identity.src.repositories import PasswordHasher
from domains.identity.src.value_objects import PasswordHash
from infrastructure.exceptions import SecurityException
from infrastructure.security import BcryptPasswordHasher


class TestSatisfiesPort:
    def test_bcrypt_password_hasher_satisfies_password_hasher_protocol(self) -> None:
        assert isinstance(BcryptPasswordHasher(), PasswordHasher)


class TestHashAndVerify:
    def test_correct_password_verifies(self) -> None:
        hasher = BcryptPasswordHasher()

        password_hash = hasher.hash("correct horse battery staple")

        assert hasher.verify("correct horse battery staple", password_hash)

    def test_wrong_password_does_not_verify(self) -> None:
        hasher = BcryptPasswordHasher()

        password_hash = hasher.hash("correct horse battery staple")

        assert not hasher.verify("wrong password", password_hash)

    def test_hash_never_stores_the_plaintext_verbatim(self) -> None:
        hasher = BcryptPasswordHasher()
        plaintext = "correct horse battery staple"

        password_hash = hasher.hash(plaintext)

        assert password_hash.value != plaintext

    def test_hashing_the_same_password_twice_produces_different_hashes(self) -> None:
        """bcrypt salts each hash, so two hashes of the same password differ."""

        hasher = BcryptPasswordHasher()

        first = hasher.hash("correct horse battery staple")
        second = hasher.hash("correct horse battery staple")

        assert first.value != second.value
        # Both still verify against the same plaintext despite differing.
        assert hasher.verify("correct horse battery staple", first)
        assert hasher.verify("correct horse battery staple", second)


class TestExceptionTranslation:
    def test_verify_against_a_malformed_hash_raises_security_exception(self) -> None:
        hasher = BcryptPasswordHasher()
        malformed_hash = PasswordHash.from_string("not-a-real-bcrypt-hash")

        with pytest.raises(SecurityException):
            hasher.verify("anything", malformed_hash)
