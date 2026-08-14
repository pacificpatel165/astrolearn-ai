"""Groq-backed LLMClient adapter — AI Intelligence Batch-01.

Mirrors LightYear-AI's `src/generation/groq_client.py` almost exactly
(same SDK, same call shape), wrapped as this domain's `LLMClient` port
implementation instead of a bare module-level function. Groq is the
intended default provider (`.env.example`) — currently `openai/gpt-oss-
20b` (migrated 2026-08-14; the prior default, llama-3.1-8b-instant, was
decommissioned by Groq on 2026-08-16). Free-tier limits dropped with
the migration — 1,000 requests/day / 200K tokens/day, down from
llama-3.1-8b-instant's 14,400 requests/day / 500K tokens/day
(console.groq.com/docs/rate-limits) — still ahead of Gemini's real
free-tier limits, but with less headroom than before.

Crude on purpose, same as the LightYear-AI original: no retries, no
rate-limit backoff, no streaming.
"""

from __future__ import annotations

import logging

from groq import Groq

from domains.ai_intelligence.src.exceptions import LLMProviderError

logger = logging.getLogger(__name__)


class GroqLLMClient:
    """Implements `LLMClient` against the real Groq API.

    Configuration (`api_key`, `model`, `timeout_seconds`) is injected via
    the constructor rather than read from `get_settings()` internally —
    same reasoning `JwtTokenService`'s own docstring gives: a
    constructor-injected dependency is a lot easier to construct with
    different values in a test than one that reaches out to global
    config itself. `apps/ai_intelligence/composition.py` is the only
    place that reads `get_settings()` and passes the values in.
    """

    def __init__(self, *, api_key: str, model: str, timeout_seconds: float) -> None:
        self._client = Groq(api_key=api_key, timeout=timeout_seconds)
        self._model = model

    def generate(self, prompt: str) -> str:
        logger.info(
            "Calling Groq model %r (prompt: %d chars)...", self._model, len(prompt)
        )

        try:
            response = self._client.chat.completions.create(
                model=self._model,
                messages=[{"role": "user", "content": prompt}],
            )
        except Exception as exc:
            # Broad catch, deliberately — see LLMProviderError's own
            # docstring for why this doesn't distinguish Groq's specific
            # exception subclasses (auth, rate limit, timeout, etc.).
            raise LLMProviderError(f"Groq call failed: {exc}") from exc

        text = response.choices[0].message.content

        if not text:
            raise LLMProviderError("Groq returned an empty response.")

        logger.info("Groq responded: %d chars", len(text))
        return text
