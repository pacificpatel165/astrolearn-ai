"""
Identity Domain Exceptions.

This module defines exceptions related to the IdentityId value object.
"""


class InvalidIdentityIdError(ValueError):
    """
    Raised when an invalid IdentityId is provided.

    An IdentityId must always be a valid UUID.
    """

    pass
