"""
Identity Domain Exceptions.
"""

from .invalid_identity_id import InvalidIdentityIdError
from .invalid_email import InvalidEmailError
from .invalid_password_hash import InvalidPasswordHashError
from .invalid_role_id import InvalidRoleIdError
from .invalid_permission_id import InvalidPermissionIdError
from .invalid_permission_name import InvalidPermissionNameError
from .invalid_role_name import InvalidRoleNameError
from .invalid_description_error import InvalidDescriptionError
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

__all__ = [
    "InvalidIdentityIdError",
    "InvalidEmailError",
    "InvalidPasswordHashError",
    "InvalidRoleIdError",
    "InvalidPermissionIdError",
    "InvalidPermissionNameError",
    "InvalidRoleNameError",
    "InvalidDescriptionError",
    "CurrentPasswordIncorrectError",
    "EmailAlreadyRegisteredError",
    "IdentityDomainError",
    "IdentityMustHaveAtLeastOneRoleError",
    "IdentityNotFoundError",
    "InvalidCredentialsError",
    "InvalidIdentityStateError",
    "InvalidLockMetadataError",
    "InvalidLockReasonError",
    "InvalidPasswordPolicyError",
    "NewPasswordMustDifferFromCurrentError",
    "RoleNotEligibleForSelfRegistrationError",
    "RoleNotFoundError",
]
