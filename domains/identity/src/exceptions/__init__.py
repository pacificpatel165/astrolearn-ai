"""
Identity Domain Exceptions.
"""

from .invalid_identity_id import InvalidIdentityIdError
from .invalid_email import InvalidEmailError

__all__ = [
    "InvalidIdentityIdError",
    "InvalidEmailError",
]
