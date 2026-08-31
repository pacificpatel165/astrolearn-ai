"""FastAPI application entrypoint — Story 04's Application Foundation.

Run locally:
    uv run uvicorn apps.api.main:app --reload

Deliberately no `if __name__ == "__main__":` block calling `uvicorn.run()`
here — invoking uvicorn directly (as above) is the standard way to run a
FastAPI app and keeps this module import-safe for tests (importing `app`
must never have the side effect of starting a server).
"""

from __future__ import annotations

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from domains.analytics.src.exceptions import AnalyticsDomainError
from domains.assessment.src.exceptions import AssessmentDomainError
from domains.conversation.src.exceptions import ConversationDomainError
from domains.identity.src.exceptions import IdentityDomainError
from domains.integration.src.exceptions import IntegrationDomainError
from domains.knowledge.src.exceptions import KnowledgeDomainError
from infrastructure.bootstrap import initialize_application, shutdown_application
from infrastructure.config import get_settings

from .errors import (
    analytics_domain_error_handler,
    assessment_domain_error_handler,
    conversation_domain_error_handler,
    identity_domain_error_handler,
    integration_domain_error_handler,
    knowledge_domain_error_handler,
)
from .routers.analytics import router as analytics_router
from .routers.assessment import router as assessment_router
from .routers.conversation import router as conversation_router
from .routers.identity import router as identity_router
from .routers.integration import router as integration_router
from .routers.knowledge import router as knowledge_router
from .routers.role import router as role_router


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
    """Wire startup/shutdown to the same bootstrap every script already
    uses (infrastructure.bootstrap), so the API layer initializes logging
    and persistence exactly the same way verify_identity_vertical.py
    does — no separate, API-only initialization path.
    """
    initialize_application()
    yield
    shutdown_application()


app = FastAPI(
    title="AstroLearn AI",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_exception_handler(IdentityDomainError, identity_domain_error_handler)
app.add_exception_handler(KnowledgeDomainError, knowledge_domain_error_handler)
app.add_exception_handler(AssessmentDomainError, assessment_domain_error_handler)
app.add_exception_handler(AnalyticsDomainError, analytics_domain_error_handler)
app.add_exception_handler(ConversationDomainError, conversation_domain_error_handler)
app.add_exception_handler(IntegrationDomainError, integration_domain_error_handler)

# Batch-27: without this, apps/web's browser-based requests never even
# reach a route handler — the browser's same-origin policy blocks them
# first. `allow_credentials=False` (the default) is correct here, not an
# oversight: the GUI authenticates with a bearer token it attaches to an
# `Authorization` header itself (Batch-23), never a cookie the browser
# would need to send automatically, so there's no credentialed-request
# mode to opt into.
app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().cors.allowed_origins_list,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(identity_router)
app.include_router(role_router)
app.include_router(knowledge_router)
app.include_router(assessment_router)
app.include_router(analytics_router)
app.include_router(conversation_router)
app.include_router(integration_router)


@app.get("/health", tags=["health"])
def health_check() -> dict[str, str]:
    """Liveness check — no dependencies, doesn't touch the database."""
    return {"status": "ok"}
