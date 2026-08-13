"""LLM Client Port."""

from __future__ import annotations

from typing import Protocol, runtime_checkable


@runtime_checkable
class LLMClient(Protocol):
    """Port for generating text from a prompt via some LLM provider.

    Named `ports/`, not `repositories/` — a deliberate departure from
    Identity's/Knowledge's folder convention. `IdentityRepository`/
    `FactRepository` are persistence ports (save/find state this app
    owns); an LLM provider persists nothing and owns no state of this
    app's — it's an outbound call to an external service. Calling it a
    "repository" would stretch that word past what it means everywhere
    else in this codebase. `ports/` is the more accurate, still-standard
    DDD term for "any outbound dependency the domain declares and does
    not implement" (ADR-001), whether or not persistence is involved.

    One method, deliberately minimal for this first slice — no
    streaming, no message history/chat state, no function calling.
    `GroqLLMClient`/`GeminiLLMClient` (infrastructure/ai_provider/) are
    the real adapters; `FakeLLMClient` (domains/ai_intelligence/tests/
    fakes/) is the test fake. Same "add it when something asks for it"
    discipline `FactRepository`'s own docstring follows — Batch-02
    ("generate question from a Fact") is what determines whether this
    needs anything more than a single `generate()`.
    """

    def generate(self, prompt: str) -> str:
        """Return the LLM's response to `prompt`.

        Raises:
            LLMProviderError: If the call fails for any reason (auth,
                timeout, rate limit, malformed response, network error).
        """
        ...
