"""
Identity Domain Public API

Only export the public business model.

Internal implementation details remain private.
"""

from .aggregates.identity import Identity
from .entities.role import Role
from .entities.permission import Permission

from .value_objects.identity_id import IdentityId
from .value_objects.email import Email
from .value_objects.credential import Credential
from .value_objects.actor_type import ActorType
from .value_objects.identity_status import IdentityStatus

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