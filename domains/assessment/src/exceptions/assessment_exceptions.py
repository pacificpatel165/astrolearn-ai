"""Assessment Domain Exceptions — base and general-purpose errors.

One base (`AssessmentDomainError`), same shape as Identity's
`IdentityDomainError`/Knowledge's `KnowledgeDomainError` — a single class
every Assessment exception inherits from, so callers can catch broadly
or narrowly, and so `apps/api` has one exception hierarchy to register a
handler against once Assessment gets HTTP endpoints.
"""

from __future__ import annotations


class AssessmentDomainError(Exception):
    """Base exception for all Assessment Domain errors."""
