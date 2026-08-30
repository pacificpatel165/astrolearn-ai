"""
Identity Domain Events.
"""

from .display_name_changed import DisplayNameChanged
from .domain_event import DomainEvent
from .email_changed import EmailChanged
from .identity_activated import IdentityActivated
from .identity_deactivated import IdentityDeactivated
from .identity_locked import IdentityLocked
from .identity_registered import IdentityRegistered
from .identity_unlocked import IdentityUnlocked
from .password_changed import PasswordChanged
from .role_assigned import RoleAssigned
from .role_revoked import RoleRevoked

__all__ = [
    "DisplayNameChanged",
    "DomainEvent",
    "EmailChanged",
    "IdentityActivated",
    "IdentityDeactivated",
    "IdentityLocked",
    "IdentityRegistered",
    "IdentityUnlocked",
    "PasswordChanged",
    "RoleAssigned",
    "RoleRevoked",
]
