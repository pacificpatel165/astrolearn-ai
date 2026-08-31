"""Domain-exception -> HTTP-response translation, one seam, same idea as
infrastructure/exceptions/translation.py's boundary-translator pattern.

Registered once on the FastAPI app for the whole `IdentityDomainError`
hierarchy (see main.py), rather than every router catching exceptions
itself — a router's job is orchestration, not deciding what HTTP status a
business rule violation deserves.

Status choices, and why:
- EmailAlreadyRegisteredError -> 409 Conflict: the request is well-formed,
  it conflicts with existing state.
- IdentityNotFoundError -> 404 Not Found: acting on a specific, known id
  that doesn't exist — no enumeration risk to protect (see the
  exception's own docstring), so a precise 404 is the honest answer.
- InvalidCredentialsError -> 401 Unauthorized: deliberately the *same*
  status/body regardless of whether the email exists — that collapsing
  is the whole point of this exception (see its docstring); the HTTP
  layer must not undo it by leaking a different status for "no such
  email" vs "wrong password".
- CurrentPasswordIncorrectError -> 401 Unauthorized: wrong credential
  supplied for a known identity.
- InvalidPasswordPolicyError, InvalidLockReasonError,
  NewPasswordMustDifferFromCurrentError,
  RoleNotEligibleForSelfRegistrationError -> 422 Unprocessable Entity: the
  request was well-formed JSON but the *value* fails a domain rule.
  (RoleNotEligibleForSelfRegistrationError is defense-in-depth here —
  `SelfServeRole` at the schema boundary already keeps "Admin" out with
  its own 422, so this mapping mostly matters for callers that bypass
  the schema, e.g. a future script calling RegisterIdentity directly.)
- InvalidIdentityStateError -> 409 Conflict: the operation is valid in
  general but not for this identity's current state (e.g. activating a
  Locked identity).
- Anything else under IdentityDomainError -> 400 Bad Request: a safe
  fallback so a newly added domain exception doesn't crash the app with
  an unhandled 500 before someone remembers to add it here.
"""

from __future__ import annotations

from fastapi import Request, status
from fastapi.responses import JSONResponse

from domains.analytics.src.exceptions import (
    InvalidQuizAttemptError,
    InvalidQuizAttemptIdError,
)
from domains.assessment.src.exceptions import (
    InvalidFlashcardIdError,
    InvalidQuizIdError,
    InvalidQuizQuestionIdError,
    QuizMustHaveAtLeastOneQuestionError,
)
from domains.identity.src.exceptions import (
    CurrentPasswordIncorrectError,
    EmailAlreadyRegisteredError,
    IdentityMustHaveAtLeastOneRoleError,
    IdentityNotFoundError,
    InvalidCredentialsError,
    InvalidIdentityStateError,
    InvalidLockReasonError,
    InvalidPasswordPolicyError,
    NewPasswordMustDifferFromCurrentError,
    RoleNotEligibleForSelfRegistrationError,
    RoleNotFoundError,
)
from domains.conversation.src.exceptions import (
    ConversationAccessDeniedError,
    ConversationNotFoundError,
    InvalidConversationIdError,
    InvalidMessageContentError,
    InvalidMessageIdError,
    MessageNotFoundError,
    MessageNotPromotableError,
)
from domains.integration.src.exceptions import ApodProviderError
from domains.knowledge.src.exceptions import (
    DocumentNotFoundError,
    InvalidFactContentError,
    InvalidFactIdError,
    InvalidTopicError,
    UnsupportedDocumentFormatError,
)

_STATUS_BY_EXCEPTION: dict[type[Exception], int] = {
    EmailAlreadyRegisteredError: status.HTTP_409_CONFLICT,
    IdentityNotFoundError: status.HTTP_404_NOT_FOUND,
    InvalidCredentialsError: status.HTTP_401_UNAUTHORIZED,
    CurrentPasswordIncorrectError: status.HTTP_401_UNAUTHORIZED,
    InvalidPasswordPolicyError: status.HTTP_422_UNPROCESSABLE_CONTENT,
    InvalidLockReasonError: status.HTTP_422_UNPROCESSABLE_CONTENT,
    NewPasswordMustDifferFromCurrentError: status.HTTP_422_UNPROCESSABLE_CONTENT,
    RoleNotEligibleForSelfRegistrationError: status.HTTP_422_UNPROCESSABLE_CONTENT,
    InvalidIdentityStateError: status.HTTP_409_CONFLICT,
    # Batch-39b: RoleNotFoundError is a lookup miss, same reasoning as
    # IdentityNotFoundError -> 404 (a specific, known role name an Admin
    # typed/selected, no enumeration risk to protect). Revoking the last
    # role an Identity holds is a state-invariant conflict, same family
    # as InvalidIdentityStateError -> 409, not a malformed request.
    RoleNotFoundError: status.HTTP_404_NOT_FOUND,
    IdentityMustHaveAtLeastOneRoleError: status.HTTP_409_CONFLICT,
}


async def identity_domain_error_handler(
    request: Request, exc: Exception
) -> JSONResponse:
    """Translate any IdentityDomainError into an HTTP response.

    Typed as `Exception`, not `IdentityDomainError`, purely to satisfy
    Starlette's `add_exception_handler` signature — `ExceptionHandler` is
    contravariant in its exception parameter, so a handler registered for
    a *specific* exception type is a type error even though, at runtime,
    Starlette only ever calls this with an `IdentityDomainError` (it's
    registered against that class in main.py). The body doesn't rely on
    any `IdentityDomainError`-specific attribute, so the wider type costs
    nothing here.

    Looks up the exact exception type first, falling back to 400 for any
    IdentityDomainError subclass not explicitly mapped above.
    """
    status_code = _STATUS_BY_EXCEPTION.get(type(exc), status.HTTP_400_BAD_REQUEST)

    return JSONResponse(
        status_code=status_code,
        content={"detail": str(exc) or exc.__class__.__name__},
    )


# Knowledge Batch-03: a separate hierarchy from IdentityDomainError, so a
# separate handler + status map, registered on its own in main.py —
# same "one seam per domain error hierarchy" reasoning, not one giant
# shared map across unrelated domains.
#
# Status choices, and why:
# - InvalidFactContentError, InvalidTopicError -> 422 Unprocessable
#   Entity: well-formed JSON, value fails a domain rule (empty, over the
#   length cap) — same family as InvalidPasswordPolicyError above.
# - InvalidFactIdError -> 422: not reachable through today's two
#   endpoints (neither takes a Fact id), included so a newly added
#   by-id endpoint doesn't fall through to the generic 400 fallback
#   without a real mapping decision having been made for it.
# - UnsupportedDocumentFormatError (Batch-03) -> 422: well-formed
#   multipart upload, but the filename's extension isn't one of
#   ADR-013's three supported formats — same family as
#   InvalidFactContentError above (a value fails a domain rule).
# - DocumentNotFoundError (Batch 10b) -> 404: `DELETE
#   /documents/{document_id}` is the first endpoint to take a document_id
#   from a caller — this exception's own docstring used to say it wasn't
#   reachable through HTTP at all, that's no longer true.
# - Anything else under KnowledgeDomainError -> 400 Bad Request: same
#   safe-fallback reasoning as the Identity handler.
_KNOWLEDGE_STATUS_BY_EXCEPTION: dict[type[Exception], int] = {
    DocumentNotFoundError: status.HTTP_404_NOT_FOUND,
    InvalidFactContentError: status.HTTP_422_UNPROCESSABLE_CONTENT,
    InvalidTopicError: status.HTTP_422_UNPROCESSABLE_CONTENT,
    InvalidFactIdError: status.HTTP_422_UNPROCESSABLE_CONTENT,
    UnsupportedDocumentFormatError: status.HTTP_422_UNPROCESSABLE_CONTENT,
}


async def knowledge_domain_error_handler(
    request: Request, exc: Exception
) -> JSONResponse:
    """Translate any KnowledgeDomainError into an HTTP response.

    Same `Exception`-typed signature and same reasoning as
    `identity_domain_error_handler` — required by Starlette's
    contravariant handler signature, harmless since the body never
    relies on a KnowledgeDomainError-specific attribute.
    """
    status_code = _KNOWLEDGE_STATUS_BY_EXCEPTION.get(
        type(exc), status.HTTP_400_BAD_REQUEST
    )

    return JSONResponse(
        status_code=status_code,
        content={"detail": str(exc) or exc.__class__.__name__},
    )


# Assessment Batch-03: separate hierarchy, separate handler + status map,
# same "one seam per domain error hierarchy" reasoning as the Knowledge
# handler above.
#
# Status choices, and why:
# - QuizMustHaveAtLeastOneQuestionError -> 422 Unprocessable Entity: the
#   request itself (a topic string) is well-formed, but that value
#   produces nothing generatable — either the topic has no Facts, or
#   every Fact failed generation (routers/assessment.py's own docstring).
#   Not 404: a topic isn't a resource with an id this endpoint looked up
#   and failed to find, it's an input value. Not 409: there's no
#   existing-state conflict, just an unprocessable outcome for this
#   input — same family as InvalidFactContentError above.
# - InvalidQuizIdError, InvalidQuizQuestionIdError, InvalidFlashcardIdError
#   -> 422: not reachable through today's two endpoints (neither takes an
#   id), included so a future by-id endpoint doesn't fall through to the
#   generic 400 fallback without a real mapping decision having been made.
# - Anything else under AssessmentDomainError -> 400 Bad Request: same
#   safe-fallback reasoning as the other two handlers.
_ASSESSMENT_STATUS_BY_EXCEPTION: dict[type[Exception], int] = {
    QuizMustHaveAtLeastOneQuestionError: status.HTTP_422_UNPROCESSABLE_CONTENT,
    InvalidQuizIdError: status.HTTP_422_UNPROCESSABLE_CONTENT,
    InvalidQuizQuestionIdError: status.HTTP_422_UNPROCESSABLE_CONTENT,
    InvalidFlashcardIdError: status.HTTP_422_UNPROCESSABLE_CONTENT,
}


async def assessment_domain_error_handler(
    request: Request, exc: Exception
) -> JSONResponse:
    """Translate any AssessmentDomainError into an HTTP response.

    Same `Exception`-typed signature and same reasoning as the other two
    handlers in this module.
    """
    status_code = _ASSESSMENT_STATUS_BY_EXCEPTION.get(
        type(exc), status.HTTP_400_BAD_REQUEST
    )

    return JSONResponse(
        status_code=status_code,
        content={"detail": str(exc) or exc.__class__.__name__},
    )


# Analytics Batch B: separate hierarchy, separate handler + status map,
# same "one seam per domain error hierarchy" reasoning as the other
# three handlers.
#
# Status choices, and why:
# - InvalidQuizAttemptError -> 422 Unprocessable Entity: the request body
#   is well-formed JSON (passes `Field(ge=1)`/`Field(ge=0)` individually)
#   but the combination fails the aggregate's own invariant — e.g.
#   `correct_count` above `total_questions`, a cross-field rule the
#   schema alone can't express. Same family as
#   QuizMustHaveAtLeastOneQuestionError above.
# - InvalidQuizAttemptIdError -> 422: not reachable through today's one
#   endpoint (it takes no attempt id), included so a future by-id
#   endpoint doesn't fall through to the generic 400 fallback without a
#   real mapping decision having been made.
# - Anything else under AnalyticsDomainError -> 400 Bad Request: same
#   safe-fallback reasoning as the other three handlers.
_ANALYTICS_STATUS_BY_EXCEPTION: dict[type[Exception], int] = {
    InvalidQuizAttemptError: status.HTTP_422_UNPROCESSABLE_CONTENT,
    InvalidQuizAttemptIdError: status.HTTP_422_UNPROCESSABLE_CONTENT,
}


async def analytics_domain_error_handler(
    request: Request, exc: Exception
) -> JSONResponse:
    """Translate any AnalyticsDomainError into an HTTP response.

    Same `Exception`-typed signature and same reasoning as the other
    three handlers in this module.
    """
    status_code = _ANALYTICS_STATUS_BY_EXCEPTION.get(
        type(exc), status.HTTP_400_BAD_REQUEST
    )

    return JSONResponse(
        status_code=status_code,
        content={"detail": str(exc) or exc.__class__.__name__},
    )


# Conversation Batch 07: separate hierarchy, separate handler + status
# map, same "one seam per domain error hierarchy" reasoning as the
# other four handlers.
#
# Status choices, and why:
# - ConversationNotFoundError -> 404 Not Found: acting on a specific,
#   caller-supplied conversation_id that doesn't exist — same reasoning
#   IdentityNotFoundError -> 404 gives (no enumeration risk to protect,
#   the caller already has to have received this id from an earlier
#   response to supply it at all).
# - InvalidConversationIdError -> 422 Unprocessable Entity: well-formed
#   JSON, but conversation_id isn't a valid UUID string — same family
#   as InvalidFactIdError above.
# - InvalidMessageContentError -> 422: not reachable through today's
#   one endpoint directly (the question string only becomes a
#   MessageContent inside the use case, after the 1-char schema-level
#   check already rejects empty), included so this doesn't fall through
#   to the generic 400 fallback without a real mapping decision made.
# - InvalidMessageIdError (Batch 12) -> 422: `POST
#   /messages/{message_id}/promote` is the first endpoint to take a
#   message_id from a caller — a malformed UUID in the path is a
#   well-formed request with an invalid value, same family as
#   InvalidConversationIdError above.
# - ConversationAccessDeniedError (Batch 11) -> 403 Forbidden: the
#   conversation_id is real (otherwise ConversationNotFoundError would
#   fire first), it just isn't this caller's own — the first domain
#   exception in this codebase mapped to 403, every prior 403 having
#   come from require_admin's dependency-level role check instead.
# - MessageNotFoundError (Batch 12) -> 404 Not Found: same reasoning
#   ConversationNotFoundError -> 404 gives, just for a message_id
#   instead of a conversation_id.
# - MessageNotPromotableError (Batch 12) -> 409 Conflict: the Message
#   is real (otherwise MessageNotFoundError fires first), promoting a
#   Message to a Fact is valid in general, just not for *this*
#   Message's current role/answer_source — same family as
#   InvalidIdentityStateError -> 409 above.
# - Anything else under ConversationDomainError -> 400 Bad Request:
#   same safe-fallback reasoning as the other four handlers.
_CONVERSATION_STATUS_BY_EXCEPTION: dict[type[Exception], int] = {
    ConversationNotFoundError: status.HTTP_404_NOT_FOUND,
    InvalidConversationIdError: status.HTTP_422_UNPROCESSABLE_CONTENT,
    InvalidMessageContentError: status.HTTP_422_UNPROCESSABLE_CONTENT,
    InvalidMessageIdError: status.HTTP_422_UNPROCESSABLE_CONTENT,
    ConversationAccessDeniedError: status.HTTP_403_FORBIDDEN,
    MessageNotFoundError: status.HTTP_404_NOT_FOUND,
    MessageNotPromotableError: status.HTTP_409_CONFLICT,
}


async def conversation_domain_error_handler(
    request: Request, exc: Exception
) -> JSONResponse:
    """Translate any ConversationDomainError into an HTTP response.

    Same `Exception`-typed signature and same reasoning as the other
    four handlers in this module.
    """
    status_code = _CONVERSATION_STATUS_BY_EXCEPTION.get(
        type(exc), status.HTTP_400_BAD_REQUEST
    )

    return JSONResponse(
        status_code=status_code,
        content={"detail": str(exc) or exc.__class__.__name__},
    )


# Integration Batch 19: separate hierarchy, separate handler + status
# map, same "one seam per domain error hierarchy" reasoning as the
# other five handlers.
#
# Status choices, and why:
# - ApodProviderError -> 502 Bad Gateway: the caller's request to
#   *this* API was perfectly well-formed — the failure is this
#   service's own upstream call to NASA's API failing (network error,
#   non-2xx status, malformed JSON; see `NasaApodClient`'s own
#   docstring). 502 is the first non-4xx mapping in this codebase's
#   error handlers — every prior mapped exception was a problem with
#   the caller's own request; this one is the first case where the
#   caller did nothing wrong and the fault is a downstream dependency,
#   which is exactly what 502 means.
# - Anything else under IntegrationDomainError -> 400 Bad Request: same
#   safe-fallback reasoning as the other five handlers, though there is
#   currently no other exception under this hierarchy.
_INTEGRATION_STATUS_BY_EXCEPTION: dict[type[Exception], int] = {
    ApodProviderError: status.HTTP_502_BAD_GATEWAY,
}


async def integration_domain_error_handler(
    request: Request, exc: Exception
) -> JSONResponse:
    """Translate any IntegrationDomainError into an HTTP response.

    Same `Exception`-typed signature and same reasoning as the other
    five handlers in this module.
    """
    status_code = _INTEGRATION_STATUS_BY_EXCEPTION.get(
        type(exc), status.HTTP_400_BAD_REQUEST
    )

    return JSONResponse(
        status_code=status_code,
        content={"detail": str(exc) or exc.__class__.__name__},
    )
