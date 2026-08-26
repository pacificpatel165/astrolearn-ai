"""MessageNotPromotableError."""

from __future__ import annotations

from .conversation_exceptions import ConversationDomainError


class MessageNotPromotableError(ConversationDomainError):
    """Raised when PromoteMessageToFact (Batch 12, ADR-011 point 5) is
    given a Message that exists but isn't eligible to become a Fact.

    Two real rules confirmed via AskUserQuestion: only an ASSISTANT
    message can be promoted (a LEARNER message is a question, not an
    answer, and has no `answer_source` to even reason about), and an
    answer already sourced from an existing Fact
    (`AnswerSource.FACT`) can't be promoted again — the content it
    would produce already exists as a curated Fact, so promoting it a
    second time would just create a duplicate.

    Same "known resource, wrong state" shape `InvalidIdentityStateError`
    already uses elsewhere in this codebase (e.g. activating a Locked
    identity) — the operation is valid in general, just not for this
    Message as it currently is.
    """
