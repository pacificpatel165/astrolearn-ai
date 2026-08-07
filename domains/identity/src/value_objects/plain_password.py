"""
Plain Password Value Object.

Validates a raw, not-yet-hashed password against the domain's password
policy. UC-001 (Register Identity) and UC-004 (Change Password) both
declare "password must satisfy security policy" as a business rule
(`docs/identity/USE_CASES.md`), but until this batch nothing in the
codebase actually enforced it — any string, including an empty one, was
hashed and stored as-is. This value object is where that rule now lives,
so both use cases enforce the identical policy by construction rather than
each hand-rolling their own check.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar

from domains.identity.src.exceptions import InvalidPasswordPolicyError


@dataclass(frozen=True, slots=True)
class PlainPassword:
    """Represents a raw password that has passed the password policy,
    but has not yet been hashed.

    Deliberately minimal today: a minimum length only, no arbitrary
    complexity rules (must contain a digit, a symbol, etc.). This matches
    current password-guidance consensus (e.g. NIST SP 800-63B), which
    favors length over complexity — complexity rules mostly push people
    toward predictable substitutions ("P@ssw0rd1") rather than genuinely
    stronger passwords.
    """

    MIN_LENGTH: ClassVar[int] = 8

    value: str

    @classmethod
    def from_string(cls, value: str) -> "PlainPassword":
        """Create a PlainPassword from raw input.

        Args:
            value: Raw password text, not yet hashed.

        Returns:
            A policy-validated PlainPassword.

        Raises:
            InvalidPasswordPolicyError:
                If the password doesn't satisfy the password policy.
        """
        if not isinstance(value, str):
            raise InvalidPasswordPolicyError("Password must be a string.")

        if len(value) < cls.MIN_LENGTH:
            raise InvalidPasswordPolicyError(
                f"Password must be at least {cls.MIN_LENGTH} characters long."
            )

        return cls(value)

    def __str__(self) -> str:
        """Return a masked representation — never the plaintext."""
        return "***"

    def __repr__(self) -> str:
        """Return a masked developer representation — never the plaintext.

        Unlike every other value object in this domain, printing or
        logging this one must never reveal `value`. A stray `print(request)`
        or an unguarded log statement is a realistic way plaintext
        passwords end up somewhere they shouldn't; masking `__repr__`
        closes that off at essentially no cost.
        """
        return f"{self.__class__.__name__}(value='***')"
