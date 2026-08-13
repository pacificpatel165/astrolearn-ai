"""GenerateText Use Case — apps/ai_intelligence's Application layer.

The AI Intelligence Domain's first use case — same role AddFact/ListFacts
played for Knowledge and RegisterIdentity played for Identity: the
smallest real vertical slice, proving the domains/apps split and the
LLMClient port work end to end before Batch-02 builds
"generate a question from a Fact" on top of it.

Deliberately just a thin pass-through (prompt in, text out) — no
prompt-template construction, no Fact-awareness. That's Batch-02's job;
this only proves the provider plumbing works.
"""

from __future__ import annotations

from dataclasses import dataclass

from domains.ai_intelligence.src.ports import LLMClient


@dataclass(frozen=True, slots=True)
class GenerateTextRequest:
    """Input for the Generate Text use case."""

    prompt: str


@dataclass(frozen=True, slots=True)
class GenerateTextResult:
    """Output for the Generate Text use case."""

    text: str


class GenerateText:
    """Orchestrates Generate Text — start to finish.

    No validation of `prompt` here (no empty-string check, unlike
    `AddFact`'s `FactContent`/`Topic`) — there is no domain rule about
    what a prompt may contain yet; nothing has asked for one. If a real
    rule shows up (a max length, a content policy), it belongs in a new
    `Prompt` value object at that point, same "add it when something
    asks for it" discipline every other value object here follows.
    """

    def __init__(self, *, llm_client: LLMClient) -> None:
        """Initialize with the port this use case depends on."""
        self._llm_client = llm_client

    def execute(self, request: GenerateTextRequest) -> GenerateTextResult:
        """Generate text from a raw prompt."""
        text = self._llm_client.generate(request.prompt)

        return GenerateTextResult(text=text)
