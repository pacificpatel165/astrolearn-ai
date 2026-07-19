"""
Identity Domain Public API

Only export the public business model.

Internal implementation details remain private.
"""

from .src.aggregates.identity import Identity
from .src.entities.role import Role
from .src.entities.permission import Permission

from .src.value_objects.identity_id import IdentityId
from .src.value_objects.email import Email
from .src.value_objects.credential import Credential
from .src.value_objects.actor_type import ActorType
from .src.value_objects.identity_status import IdentityStatus

__all__ = [
    "Identity",
    "Role",
    "Permission",
    "IdentityId",
    "Email",
    "Credential",
    "ActorType",
    "IdentityStatus",
]