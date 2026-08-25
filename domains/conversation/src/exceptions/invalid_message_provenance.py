"""InvalidMessageProvenanceError."""

from __future__ import annotations

from .conversation_exceptions import ConversationDomainError


class InvalidMessageProvenanceError(ConversationDomainError):
    """Raised when a Message's `role`/`answer_source` combination
    violates ADR-012's own rule: `answer_source` must be `None` for a
    `LEARNER` message, and must be set for an `ASSISTANT` message.

    Same "should fail loudly" discipline every other invariant in this
    codebase follows (e.g. `InvalidDocumentStatusTransitionError`) — a
    bug in the caller (AskQuestion, the deferred orchestration use case)
    that mixes these up should not silently produce a Message whose
    provenance can't be trusted.
    """
