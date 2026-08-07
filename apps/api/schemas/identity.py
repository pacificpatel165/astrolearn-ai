"""Request/response schemas for Identity endpoints."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from pydantic import BaseModel, EmailStr, Field

from domains.identity.src.value_objects import ActorType

if TYPE_CHECKING:
    from domains.identity.src.aggregates import Identity


class RegisterIdentityRequestSchema(BaseModel):
    """HTTP request body for POST /identities."""

    email: EmailStr
    password: str = Field(min_length=1)
    actor_type: ActorType = ActorType.USER


class AuthenticateIdentityRequestSchema(BaseModel):
    """HTTP request body for POST /identities/authenticate.

    No password min_length here (unlike registration) — a login attempt
    with a too-short password should still fail as "wrong credentials"
    (401, via InvalidCredentialsError), not "malformed request" (422).
    Only the *policy* side (registering/changing to a weak password)
    belongs at the schema/domain boundary; a login attempt is just
    "does this match what's stored."
    """

    email: EmailStr
    password: str


class IdentityResponseSchema(BaseModel):
    """HTTP response body representing an Identity.

    A deliberately thin projection (id, email, actor_type, status,
    created_at) — not the full aggregate. UC-011's own docstring already
    flags that a real "Identity Summary" read-model is still owed; this
    is that projection's first, minimal shape, built here because this is
    the first place anything outside a script or pytest actually
    serializes an Identity.
    """

    id: str
    email: str
    actor_type: ActorType
    status: str
    created_at: datetime

    @classmethod
    def from_identity(cls, identity: "Identity") -> "IdentityResponseSchema":
        """Build the response projection from a real Identity aggregate."""
        return cls(
            id=str(identity.id),
            email=str(identity.email),
            actor_type=identity.actor_type,
            status=identity.status.value,
            created_at=identity.created_at,
        )
