"""Knowledge Domain Exceptions — base and general-purpose errors.

One base (`KnowledgeDomainError`), same shape as Identity's
`IdentityDomainError` — a single class every Knowledge exception
inherits from, so callers can catch broadly (`except KnowledgeDomainError`)
or narrowly, and so `apps/api` has one exception hierarchy to register a
handler against (see `apps/api/errors.py`'s own docstring for why that
matters).
"""

from __future__ import annotations


class KnowledgeDomainError(Exception):
    """Base exception for all Knowledge Domain errors.

    Deliberately nothing more specific here yet — this first slice
    (`AddFact`/`ListFacts`) has no lookup-by-id, state transition, or
    uniqueness rule to violate, only value-object validation (which
    raises its own narrower errors, one per value object, same pattern
    Identity's `invalid_identity_id.py`/`invalid_email.py`/etc.
    established). A `FactNotFoundError` or similar belongs here the day
    a real use case (e.g. "get one fact by id") actually needs it.
    """
