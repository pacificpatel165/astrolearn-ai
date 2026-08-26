"""ConversationAccessDeniedError."""

from __future__ import annotations

from .conversation_exceptions import ConversationDomainError


class ConversationAccessDeniedError(ConversationDomainError):
    """Raised when a caller tries to resume (AskQuestion) or read the
    history of (GetConversationHistory, Batch 11) a Conversation that
    belongs to a different learner.

    Batch 11 (AskUserQuestion): resuming or reading a Conversation by
    id was previously open to any authenticated identity — nothing
    checked that a caller-supplied `conversation_id` actually belonged
    to them, only that it existed at all (`ConversationNotFoundError`).
    That gap is closed here rather than left as-is, since Batch 11 is
    already adding a new way to read a Conversation's full history
    (not just resume it for one more turn), which makes an unowned
    read a more real exposure than an unowned resume ever was.

    Distinct from `ConversationNotFoundError`: this fires for a
    conversation_id that *does* exist but isn't the caller's own —
    "known resource, wrong caller" rather than "resource doesn't
    exist." This is the first domain exception in this codebase mapped
    to 403 (see apps/api/errors.py) — every prior 403 came from
    `require_admin`'s own role check, a dependency-level guard, not a
    use-case-level ownership rule.
    """
