"""
Persistence ORM models.

Public API — see ADR-007 (infrastructure capabilities expose a single
package-level public API; internal modules are not imported directly).
"""

from .base import Base
from .identity_model import IdentityModel

__all__ = [
    "Base",
    "IdentityModel",
]
