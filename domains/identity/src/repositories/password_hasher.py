"""Password Hasher Port."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from domains.identity.src.value_objects.password_hash import PasswordHash


@runtime_checkable
class PasswordHasher(Protocol):
    """Port for turning a plaintext password into a PasswordHash, and back.

    Lives alongside IdentityRepository because it serves the identical
    architectural purpose: a dependency-inverted interface to a capability
    the domain needs but must not implement itself. The hashing algorithm
    (bcrypt, argon2, ...) is exactly the kind of third-party tool choice
    PUBLIC_API.md marks "Password Hashing" as an internal implementation
    detail rather than a business rule — and exactly the kind of tool that
    should be swappable without anything else in the domain changing
    (ADR-001).
    """

    def hash(self, plain_password: str) -> PasswordHash:
        """Hash a plaintext password."""
        ...

    def verify(self, plain_password: str, password_hash: PasswordHash) -> bool:
        """Return True if plain_password matches password_hash."""
        ...
