"""PromoteMessageToFact Use Case — apps/conversation's Application
layer.

Batch 12 (ADR-011 point 5, "the one batch that touches both
verticals"): an Admin reviews a good `/ask` answer and promotes it
into a permanent, curated Fact. Reuses Knowledge's own `AddFact` use
case (Batch-05) for the actual Fact creation + indexing enqueue,
rather than duplicating that logic here — this use case's only real
job is the two eligibility rules confirmed via AskUserQuestion:

- Only an ASSISTANT message can be promoted — a LEARNER message is a
  question, not an answer, and has no `answer_source` to reason about
  in the first place.
- An answer already sourced from an existing Fact
  (`AnswerSource.FACT`) can't be promoted again — the content it would
  produce already exists as a curated Fact, so promoting it a second
  time would just create a duplicate.

`content`/`topic` are supplied by the caller (the Admin-edited text
from the GUI's promote form), not read directly off the Message —
confirmed via AskUserQuestion: `FactContent`'s 500-character cap is
tighter than `MessageContent`'s 5000-character one, so a conversational
chat answer frequently won't fit as-is; the Admin edits/trims it in an
editable form before this use case ever sees it. This use case's own
job is verifying `message_id` names something real and eligible, not
reformatting its content.
"""

from __future__ import annotations

from dataclasses import dataclass

from apps.knowledge.use_cases import AddFact, AddFactRequest, AddFactResult
from domains.conversation.src.exceptions import (
    MessageNotFoundError,
    MessageNotPromotableError,
)
from domains.conversation.src.repositories import MessageRepository
from domains.conversation.src.value_objects import AnswerSource, MessageId, MessageRole


@dataclass(frozen=True, slots=True)
class PromoteMessageToFactRequest:
    """Input for the Promote Message To Fact use case."""

    message_id: MessageId
    content: str
    topic: str


class PromoteMessageToFact:
    """Orchestrates Promote Message To Fact — start to finish."""

    def __init__(
        self, *, message_repository: MessageRepository, add_fact: AddFact
    ) -> None:
        """Initialize with the ports/use case this depends on."""
        self._message_repository = message_repository
        self._add_fact = add_fact

    def execute(self, request: PromoteMessageToFactRequest) -> AddFactResult:
        """Promote one assistant Message into a new, permanent Fact.

        Raises:
            MessageNotFoundError: No Message exists with this id.
            MessageNotPromotableError: The Message exists, but is
                either a LEARNER message or an ASSISTANT message
                already sourced from an existing Fact.
        """
        message = self._message_repository.find_by_id(request.message_id)

        if message is None:
            raise MessageNotFoundError(
                f"No Message found with id '{request.message_id}'."
            )

        if message.role is not MessageRole.ASSISTANT:
            raise MessageNotPromotableError(
                "Only an assistant answer can be promoted to a Fact."
            )

        if message.answer_source is AnswerSource.FACT:
            raise MessageNotPromotableError(
                "An answer already sourced from a Fact cannot be promoted again."
            )

        return self._add_fact.execute(
            AddFactRequest(content=request.content, topic=request.topic)
        )
