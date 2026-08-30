"""
Identity Domain Exceptions.
"""

from .identity_exceptions import (
    CurrentPasswordIncorrectError,
    EmailAlreadyRegisteredError,
    IdentityDomainError,
    IdentityMustHaveAtLeastOneRoleError,
    IdentityNotFoundError,
    InvalidCredentialsError,
    InvalidIdentityStateError,
    InvalidLockMetadataError,
    InvalidLockReasonError,
    InvalidPasswordPolicyError,
    NewPasswordMustDifferFromCurrentError,
    RoleNotEligibleForSelfRegistrationError,
    RoleNotFoundError,
)
from .invalid_description_error import InvalidDescriptionError
from .invalid_display_name import InvalidDisplayNameError
from .invalid_email import InvalidEmailError
from .invalid_identity_id import InvalidIdentityIdError
from .invalid_password_hash import InvalidPasswordHashError
from .invalid_permission_id import InvalidPermissionIdError
from .invalid_permission_name import InvalidPermissionNameError
from .invalid_role_id import InvalidRoleIdError
from .invalid_role_name import InvalidRoleNameError

__all__ = [
    "CurrentPasswordIncorrectError",
    "EmailAlreadyRegisteredError",
    "IdentityDomainError",
    "IdentityMustHaveAtLeastOneRoleError",
    "IdentityNotFoundError",
    "InvalidCredentialsError",
    "InvalidDescriptionError",
    "InvalidDisplayNameError",
    "InvalidEmailError",
    "InvalidIdentityIdError",
    "InvalidIdentityStateError",
    "InvalidLockMetadataError",
    "InvalidLockReasonError",
    "InvalidPasswordHashError",
    "InvalidPasswordPolicyError",
    "InvalidPermissionIdError",
    "InvalidPermissionNameError",
    "InvalidRoleIdError",
    "InvalidRoleNameError",
    "NewPasswordMustDifferFromCurrentError",
    "RoleNotEligibleForSelfRegistrationError",
    "RoleNotFoundError",
]
