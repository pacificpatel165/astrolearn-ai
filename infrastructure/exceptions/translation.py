"""
Exception translation utilities.

This module centralizes the translation of third-party library exceptions
(e.g., SQLAlchemy, Redis, MinIO, Qdrant) into AstroLearn infrastructure
exceptions.

Translation helpers will be introduced as additional infrastructure
capabilities are implemented.
"""

from __future__ import annotations

from typing import NoReturn

from .security import SecurityException


def translate_bcrypt_exception(exc: Exception) -> NoReturn:
    """Translate a bcrypt exception into a SecurityException.

    Technology-specific exceptions (bcrypt's ValueError on a malformed
    hash) must never leave the infrastructure layer — see
    docs/architecture/infrastructure/Persistence.md's "Failure Handling"
    section, which states this rule for persistence but applies identically
    to every infrastructure capability (ADR-008).
    """
    raise SecurityException(f"Password hashing operation failed: {exc}") from exc
