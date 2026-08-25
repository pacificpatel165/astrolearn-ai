"""Conversation Aggregate."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Final

from domains.conversation.src.value_objects import ConversationId


class Conversation:
    """Represents the Conversation aggregate root — a learner's ongoing,
    multi-turn chat session with the assistant (ADR-012).

    Deliberately minimal for this first slice: only `id`/`learner_id`/
    `started_at` — no title, no summary, no archival/closed state.
    `learner_id` is a plain opaque string, not an `IdentityId` — same
    boundary Analytics's own `QuizAttempt.learner_id` already keeps
    (this domain has no dependency on Identity's domain layer).

    No domain event fired on `create()` — same reasoning `Chunk`'s own
    docstring gives: nothing downstream reacts to a Conversation
    starting yet. AskQuestion (the deferred orchestration batch) is the
    first real consumer, and it already holds the freshly created
    aggregate directly, with no need to react to an event about it.
    """

    __slots__: Final = ("_id", "_learner_id", "_started_at")

    def __init__(
        self,
        *,
        id: ConversationId,
        learner_id: str,
        started_at: datetime,
    ) -> None:
        """Initialize an existing Conversation.

        Plain constructor, not `create()` — same split every other
        aggregate in this codebase keeps, so reconstructing a
        Conversation from a repository is always distinguishable from
        starting a new one.
        """
        self._id = id
        self._learner_id = learner_id
        self._started_at = started_at

    @classmethod
    def create(cls, *, learner_id: str) -> Conversation:
        """Start a new Conversation for the given learner."""
        return cls(
            id=ConversationId.new(),
            learner_id=learner_id,
            started_at=datetime.now(UTC),
        )

    # ------------------------------------------------------------------
    # Properties
    # ------------------------------------------------------------------

    @property
    def id(self) -> ConversationId:
        """Return the conversation's identifier."""
        return self._id

    @property
    def learner_id(self) -> str:
        """Return the id of the learner this conversation belongs to."""
        return self._learner_id

    @property
    def started_at(self) -> datetime:
        """Return when this conversation started."""
        return self._started_at

    # ------------------------------------------------------------------
    # Equality
    # ------------------------------------------------------------------

    def __eq__(self, other: object) -> bool:
        """Compare Conversations by identity, not by value — same
        convention every other aggregate in this codebase follows."""
        if not isinstance(other, Conversation):
            return False

        return self.id == other.id

    def __hash__(self) -> int:
        """Return hash based on ConversationId."""
        return hash(self.id)

    def __repr__(self) -> str:
        """Return developer representation."""
        return f"Conversation(id={self.id!r}, learner_id={self.learner_id!r})"
