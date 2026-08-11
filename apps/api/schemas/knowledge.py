"""Request/response schemas for Knowledge (Fact) endpoints — Batch-03."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from pydantic import BaseModel, Field

if TYPE_CHECKING:
    from domains.knowledge.src.aggregates import Fact


class AddFactRequestSchema(BaseModel):
    """HTTP request body for POST /facts.

    `min_length=1` only — the real rules (non-empty after stripping,
    500/100-char caps) live in `FactContent`/`Topic` and get enforced
    there regardless of what reaches this schema; this is just an early,
    cheap rejection of the obviously-empty case, same role
    `RegisterIdentityRequestSchema.password`'s `min_length=1` plays
    alongside `PlainPassword`'s own real policy check.
    """

    content: str = Field(min_length=1)
    topic: str = Field(min_length=1)


class FactResponseSchema(BaseModel):
    """HTTP response body representing one Fact.

    A thin projection (id, content, topic, created_at) — same "not the
    full aggregate" reasoning IdentityResponseSchema/RoleResponseSchema
    already give, even though today it happens to cover every field
    `Fact` has.
    """

    id: str
    content: str
    topic: str
    created_at: datetime

    @classmethod
    def from_fact(cls, fact: "Fact") -> "FactResponseSchema":
        """Build the response projection from a real Fact aggregate."""
        return cls(
            id=str(fact.id),
            content=fact.content.value,
            topic=fact.topic.value,
            created_at=fact.created_at,
        )
