"""Stub LLMClient adapter — the SKIP_LLM_CALLS=true equivalent.

LightYear-AI implements its quota guard as an `if` branch inside
`llm_client.generate()` (see that project's own docstring: "centralizes
the SKIP_LLM_CALLS quota guard so both providers benefit identically").
Here, the same behavior is a third adapter instead: `composition.py`
wires this in when `AI_PROVIDER__SKIP_LLM_CALLS=true`, rather than
`GroqLLMClient`/`GeminiLLMClient` each needing to check a flag before
doing their real work. Same outcome (never touches the network while
iterating, doesn't burn free-tier quota), more in line with this
codebase's port/adapter discipline — the use case and every adapter stay
unaware that a "skip" mode exists at all; only the composition root
decides which adapter a given run gets.
"""

from __future__ import annotations

import logging

logger = logging.getLogger(__name__)


class StubLLMClient:
    """Implements `LLMClient` without ever calling a real provider.

    Returns a clearly-labeled placeholder, the same shape LightYear-AI's
    own stub response takes ("[SKIP_LLM_CALLS=true] No LLM was called.
    No real answer generated.") — obviously not a real answer if it ever
    leaks into a GUI or a log by mistake, never silently mistaken for
    one.
    """

    def generate(self, prompt: str) -> str:
        logger.warning(
            "AI_PROVIDER__SKIP_LLM_CALLS=true — not calling any LLM. "
            "Prompt was %d chars.",
            len(prompt),
        )
        return "[SKIP_LLM_CALLS=true] No LLM was called. No real answer generated."
