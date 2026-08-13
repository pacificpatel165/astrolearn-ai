"""AI Intelligence Domain Exceptions.

One base (`AIIntelligenceDomainError`), same shape as
`KnowledgeDomainError`/`IdentityDomainError` — a single class every AI
Intelligence exception inherits from, so `apps/api` (once this domain
gets an HTTP-facing use case, not yet in Batch-01) has one exception
hierarchy to register a handler against.
"""

from __future__ import annotations


class AIIntelligenceDomainError(Exception):
    """Base exception for all AI Intelligence Domain errors."""


class LLMProviderError(AIIntelligenceDomainError):
    """Raised when an LLM provider call fails, for any reason — auth,
    timeout, rate limit, malformed response, network error.

    Deliberately one exception covering every failure mode, not one per
    cause. LightYear-AI's own client wrappers are "crude on purpose: no
    retries, no rate-limit backoff" (see that project's
    `src/generation/gemini_client.py`) — this mirrors that same
    minimalism at the domain-error level: a caller of `LLMClient` needs
    to know "the call didn't work," not which of a dozen SDK-specific
    exception subclasses was responsible. `GroqLLMClient`/
    `GeminiLLMClient` each catch their own SDK's exceptions broadly and
    re-raise as this one, so nothing above the adapter layer needs to
    import `groq`/`google.genai` exception types at all.
    """


class MalformedLLMResponseError(AIIntelligenceDomainError):
    """Raised when an LLM call succeeds, but its response can't be used
    for what it was asked for — e.g. `GenerateQuizQuestion` (Batch-02)
    asks for JSON in a specific shape and gets back something that
    isn't valid JSON, or is missing the fields it needs.

    Deliberately separate from `LLMProviderError` — that one means "the
    call itself failed" (network, auth, timeout); this one means "the
    call succeeded, but what came back isn't usable," a different
    failure mode a caller may want to handle differently (e.g. retry
    once with a stricter prompt, vs. give up immediately on a real
    provider outage). No retry logic exists yet for either — same
    "crude on purpose" scope this whole domain has had since Batch-01.
    """
