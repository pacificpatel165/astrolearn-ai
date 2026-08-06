"""Bcrypt-backed PasswordHasher adapter."""

from __future__ import annotations

import bcrypt

from domains.identity.src.value_objects.password_hash import PasswordHash
from infrastructure.exceptions.translation import translate_bcrypt_exception


class BcryptPasswordHasher:
    """Bcrypt implementation of the Identity domain's PasswordHasher port.

    Lives in infrastructure/, not domains/identity/ or apps/identity/ — it's
    a security capability, not identity-specific business logic, matching
    how the other infrastructure capabilities (persistence, logging,
    config) are organized generically rather than per-domain.

    It satisfies domains.identity.src.repositories.PasswordHasher
    structurally (Protocol matching): note that this class never imports
    or references that Protocol. That's deliberate — conforming to a
    domain's port is a promise this adapter keeps, not a dependency it
    declares. The dependency arrow still only ever points from
    infrastructure toward the domain, never the reverse.

    Scoping note: this currently returns the Identity domain's own
    PasswordHash value object, so it's honestly Identity-specific for now
    despite living in a generically-named folder. Fine while Identity is
    the only consumer; would need generalizing if a second domain ever
    needs password hashing with its own value object type.
    """

    def hash(self, plain_password: str) -> PasswordHash:
        """Hash a plaintext password using bcrypt."""
        hashed = bcrypt.hashpw(plain_password.encode("utf-8"), bcrypt.gensalt())
        return PasswordHash.from_string(hashed.decode("utf-8"))

    def verify(self, plain_password: str, password_hash: PasswordHash) -> bool:
        """Return True if plain_password matches password_hash."""
        try:
            return bcrypt.checkpw(
                plain_password.encode("utf-8"),
                password_hash.value.encode("utf-8"),
            )
        except ValueError as exc:
            translate_bcrypt_exception(exc)
