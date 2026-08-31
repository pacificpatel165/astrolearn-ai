"""Integration Domain Exceptions.

One base (`IntegrationDomainError`), same shape as
`AIIntelligenceDomainError`/`KnowledgeDomainError` — a single class
every Integration Domain exception inherits from, so `apps/api` has one
hierarchy to register a handler against once this domain gets an
HTTP-facing use case (Batch 19).
"""

from __future__ import annotations


class IntegrationDomainError(Exception):
    """Base exception for all Integration Domain errors."""


class ApodProviderError(IntegrationDomainError):
    """Raised when a call to NASA's APOD API fails, for any reason —
    auth, timeout, rate limit, malformed response, network error.

    Same "one exception, not one per cause" minimalism
    `LLMProviderError`'s own docstring explains for AI Intelligence:
    `NasaApodClient` catches whatever the HTTP client raises broadly
    and re-raises as this, so nothing above the adapter layer needs to
    import an HTTP client library's exception types at all.
    """
