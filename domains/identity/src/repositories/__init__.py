"""
Identity Domain Repositories.

This package holds the domain's outbound ports — dependency-inverted
interfaces to capabilities the domain needs but must not implement
itself (ADR-001). IdentityRepository is a port to persistence;
PasswordHasher is a port to a hashing algorithm. Both are satisfied by
adapters defined outside the domain layer, never the reverse.
"""

from .identity_repository import IdentityRepository
from .password_hasher import PasswordHasher

__all__ = [
    "IdentityRepository",
    "PasswordHasher",
]
