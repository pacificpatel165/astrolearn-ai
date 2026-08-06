"""Fake implementing PasswordHasher, for tests only.

Uses a trivial, deliberately insecure, reversible transformation — good
enough to prove the port's contract is coherent and usable, never to be
used outside tests. A real adapter (bcrypt/argon2-backed) will live under
infrastructure/ once that batch of work exists, and will satisfy this same
Protocol.
"""

from __future__ import annotations

from domains.identity.src.value_objects.password_hash import PasswordHash

_PREFIX = "fake-hash:"


class FakePasswordHasher:
    """Test double satisfying the PasswordHasher port."""

    def hash(self, plain_password: str) -> PasswordHash:
        """Hash a plaintext password."""
        return PasswordHash.from_string(f"{_PREFIX}{plain_password}")

    def verify(self, plain_password: str, password_hash: PasswordHash) -> bool:
        """Return True if plain_password matches password_hash."""
        return password_hash.value == f"{_PREFIX}{plain_password}"
