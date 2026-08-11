"""
Persistence ORM models.

Public API — see ADR-007 (infrastructure capabilities expose a single
package-level public API; internal modules are not imported directly).
"""

from .base import Base
from .fact_model import FactModel
from .identity_model import IdentityModel
from .role_model import RoleModel

__all__ = [
    "Base",
    "FactModel",
    "IdentityModel",
    "RoleModel",
]
