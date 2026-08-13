"""In-memory fake implementing LLMClient, for tests only.

Not a production adapter — same purpose `InMemoryFactRepository` serves
for Knowledge: proves the port's contract is usable, and lets
apps/ai_intelligence's use-case tests run without ever calling a real
LLM API (no network, no quota, deterministic).
"""

from __future__ import annotations

from domains.ai_intelligence.src.exceptions import LLMProviderError


class FakeLLMClient:
    """Queue-backed stand-in for the LLMClient port.

    Two modes, chosen by which constructor argument is set:
    - `responses`: a queue of canned strings, returned in order, one
      per `generate()` call — for tests that care what the caller does
      with the response.
    - `raises`: every call raises this instead — for tests that only
      care how a caller handles `LLMProviderError`.
    Records every prompt it was called with (`prompts_received`), so a
    test can assert on what was actually sent, not just what came back.
    """

    def __init__(
        self,
        *,
        responses: list[str] | None = None,
        raises: Exception | None = None,
    ) -> None:
        self._responses = list(responses) if responses is not None else []
        self._raises = raises
        self.prompts_received: list[str] = []

    def generate(self, prompt: str) -> str:
        self.prompts_received.append(prompt)

        if self._raises is not None:
            raise self._raises

        if not self._responses:
            raise LLMProviderError(
                "FakeLLMClient has no queued responses left for this call."
            )

        return self._responses.pop(0)
