"""
AnswerSource Value Object.

Represents the provenance of an assistant Message's answer.
"""

from __future__ import annotations

from enum import StrEnum


class AnswerSource(StrEnum):
    """Represents how an assistant Message's answer was produced, per
    ADR-011's confidence guard (point 3) and ADR-013's Decision point 7.

    Only meaningful on an `ASSISTANT` Message — a `LEARNER` Message's
    `answer_source` is always `None` (`Message.create()` enforces this).

    Attributes:
        FACT: The top Qdrant match was a Fact above the confidence
            threshold — the answer is grounded in a guaranteed-correct,
            curated piece of knowledge.
        CHUNK: The top Qdrant match was a Document Chunk above the
            confidence threshold — the answer is LLM-composed from
            retrieved content.
        GENERAL_KNOWLEDGE: No match cleared the confidence threshold —
            the assistant answered from its own general knowledge, the
            labeled fallback Prashant confirmed (ADR-013 point 7).
    """

    FACT = "FACT"
    CHUNK = "CHUNK"
    GENERAL_KNOWLEDGE = "GENERAL_KNOWLEDGE"

    def __str__(self) -> str:
        """Return the answer source as a string."""
        return self.value
