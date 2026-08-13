"""Gemini-backed LLMClient adapter — AI Intelligence Batch-01.

**Updated same day, before this batch was even committed:** written
first against `google.generativeai` (mirroring LightYear-AI's
`src/generation/gemini_client.py` exactly), but the very first `pytest`
run surfaced a real `FutureWarning` — Google has ended all support for
`google.generativeai`; `google-genai` (`from google import genai`, a
different import path and a real API shape change, not just a version
bump) is the replacement. Switched immediately rather than knowingly
building on a dead package from day one — LightYear-AI itself hasn't
migrated yet, so this is one real place AstroLearn-AI's own stack now
differs from the project it's mirroring, tracked here rather than
silently drifting.

Still crude on purpose, same as the LightYear-AI original this was
modeled on: no retries, no rate-limit backoff, no streaming.
"""

from __future__ import annotations

import logging

from google import genai
from google.genai import types

from domains.ai_intelligence.src.exceptions import LLMProviderError

logger = logging.getLogger(__name__)


class GeminiLLMClient:
    """Implements `LLMClient` against the real Gemini API.

    Configuration (`api_key`, `model`, `timeout_seconds`) is injected via
    the constructor — same reasoning `GroqLLMClient`'s own docstring
    gives. Unlike the old `google.generativeai` SDK (a process-wide
    `genai.configure()` call, no client object), `google-genai` gives a
    real per-instance `genai.Client`, held for this adapter's lifetime —
    closer to how `groq.Groq()` already works here, and no shared
    global state between multiple `GeminiLLMClient` instances to reason
    about.
    """

    def __init__(self, *, api_key: str, model: str, timeout_seconds: float) -> None:
        self._client = genai.Client(
            api_key=api_key,
            # HttpOptions.timeout is milliseconds, not seconds — the one
            # real gotcha in this migration; everywhere else in this
            # codebase (including this class's own constructor param)
            # timeouts are expressed in seconds.
            http_options=types.HttpOptions(timeout=int(timeout_seconds * 1000)),
        )
        self._model_name = model

    def generate(self, prompt: str) -> str:
        logger.info(
            "Calling Gemini model %r (prompt: %d chars)...",
            self._model_name,
            len(prompt),
        )

        try:
            response = self._client.models.generate_content(
                model=self._model_name,
                contents=prompt,
            )
            text = response.text
        except Exception as exc:
            # Broad catch, deliberately — see LLMProviderError's own
            # docstring for why this doesn't distinguish Gemini's
            # specific exception subclasses.
            raise LLMProviderError(f"Gemini call failed: {exc}") from exc

        if not text:
            raise LLMProviderError("Gemini returned an empty response.")

        logger.info("Gemini responded: %d chars", len(text))
        return text
