"""
Identity Domain Exceptions.
"""

from .invalid_identity_id import InvalidIdentityIdError
from .invalid_email import InvalidEmailError
from .invalid_password_hash import InvalidPasswordHashError
from .invalid_role_id import InvalidRoleIdError
from .invalid_permission_id import InvalidPermissionIdError


__all__ = [
    "InvalidIdentityIdError",
    "InvalidEmailError",
    "InvalidPasswordHashError",
    "InvalidRoleIdError",
    "InvalidPermissionIdError",
]
