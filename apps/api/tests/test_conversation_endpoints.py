"""Integration tests for POST /conversations/ask, (Batch 11) GET
/conversations/{id}/messages, and (Batch 12)
POST /messages/{message_id}/promote against a real FastAPI app
(Conversation Batch 07, ADR-013 point 7). Same non-hermetic,
skip-if-Postgres-unreachable pattern as the other apps/api integration
tests; fixtures live in conftest.py.

Access: any authenticated identity may start a conversation (not
Admin-only), but Batch 11 restricts resuming one or reading its
history to that same learner (routers/conversation.py's own docstring)
— a different identity gets 403, not a successful continuation. Batch
12's promote endpoint is Admin-only, with no per-learner ownership
check (see that endpoint's own docstring for why).

This endpoint also calls through to AI Intelligence's real
`EmbeddingClient`/`VectorStore` (`.env.test` only stubs the LLM client,
same reasoning `test_assessment_endpoints.py`'s own docstring gives —
there is no equivalent skip flag for embedding/vector-search, both are
local/self-hosted with no quota to protect). A module-scoped Qdrant
reachability check, mirroring `test_process_document_task.py`'s own,
skips these tests if Qdrant isn't up alongside the shared
skip-if-Postgres-unreachable check `conftest.py`'s `engine` fixture
already provides. The LLM call itself is safely stubbed by `.env.test`
(`StubLLMClient`), so no real Groq/Gemini quota is touched.

Batch 12 also added a module-scoped Redis reachability check, same
reasoning `test_facts_endpoints.py`'s own gives — a successful promote
enqueues Fact indexing via a real `CeleryFactIndexingQueue`.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from kombu.exceptions import OperationalError

from infrastructure.background import celery_app
from infrastructure.config import get_settings
from infrastructure.exceptions import VectorStoreException
from infrastructure.vector_store import QdrantVectorStoreClient

_PASSWORD = "a-strong-password"


@pytest.fixture(scope="module", autouse=True)
def _require_qdrant() -> None:
    settings = get_settings().vector_store

    try:
        QdrantVectorStoreClient(
            host=settings.host,
            port=settings.port,
            collection_name=settings.collection_name,
            vector_size=settings.vector_size,
        ).list_collections()
    except VectorStoreException:
        pytest.skip(
            "Qdrant is not reachable at the VECTOR_STORE__* settings "
            "configured in .env — skipping POST /conversations/ask "
            "integration tests."
        )


@pytest.fixture(scope="module", autouse=True)
def _require_redis() -> None:
    try:
        with celery_app.connection() as connection:
            connection.ensure_connection(max_retries=1)
    except OperationalError:
        pytest.skip(
            "Redis is not reachable at the CACHE__* settings configured "
            "in .env — skipping POST /messages/{id}/promote integration "
            "tests."
        )


def _admin_headers(admin_token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {admin_token}"}


def _login_a_fresh_student(client: TestClient, admin_token: str, *, email: str) -> str:
    """Same helper as test_facts_endpoints.py's own — register + Admin-
    activate + log in a brand-new Student.
    """
    register_response = client.post(
        "/identities",
        json={
            "email": email,
            "password": _PASSWORD,
            "actor_type": "USER",
            "display_name": "Test User",
        },
    )
    assert register_response.status_code == 201, register_response.text
    identity_id = register_response.json()["id"]

    activate_response = client.post(
        f"/identities/{identity_id}/activate", headers=_admin_headers(admin_token)
    )
    assert activate_response.status_code == 200, activate_response.text

    login_response = client.post(
        "/identities/authenticate",
        json={"email": email, "password": _PASSWORD},
    )
    assert login_response.status_code == 200, login_response.text

    return login_response.json()["access_token"]


class TestAskQuestionEndpoint:
    def test_any_authenticated_identity_can_ask(
        self, client: TestClient, admin_token: str
    ) -> None:
        student_token = _login_a_fresh_student(
            client, admin_token, email="asker@example.com"
        )

        response = client.post(
            "/conversations/ask",
            json={"question": "What is Mars?"},
            headers={"Authorization": f"Bearer {student_token}"},
        )

        assert response.status_code == 200, response.text
        body = response.json()
        assert "conversation_id" in body
        assert "answer" in body
        assert body["answer_source"] in ("fact", "chunk", "general_knowledge")
        # Batch 12: needed to call POST /messages/{id}/promote without a
        # separate history fetch first.
        assert "message_id" in body

    def test_omitting_conversation_id_starts_a_new_one(
        self, client: TestClient, admin_token: str
    ) -> None:
        response = client.post(
            "/conversations/ask",
            json={"question": "What is Mars?"},
            headers=_admin_headers(admin_token),
        )

        assert response.status_code == 200, response.text
        assert response.json()["conversation_id"]

    def test_supplying_conversation_id_resumes_it(
        self, client: TestClient, admin_token: str
    ) -> None:
        first = client.post(
            "/conversations/ask",
            json={"question": "What is Mars?"},
            headers=_admin_headers(admin_token),
        )
        assert first.status_code == 200, first.text
        conversation_id = first.json()["conversation_id"]

        second = client.post(
            "/conversations/ask",
            json={
                "question": "What about its moons?",
                "conversation_id": conversation_id,
            },
            headers=_admin_headers(admin_token),
        )

        assert second.status_code == 200, second.text
        assert second.json()["conversation_id"] == conversation_id

    def test_unknown_conversation_id_returns_404(
        self, client: TestClient, admin_token: str
    ) -> None:
        response = client.post(
            "/conversations/ask",
            json={
                "question": "What is Mars?",
                "conversation_id": "11111111-1111-1111-1111-111111111111",
            },
            headers=_admin_headers(admin_token),
        )

        assert response.status_code == 404

    def test_malformed_conversation_id_returns_422(
        self, client: TestClient, admin_token: str
    ) -> None:
        response = client.post(
            "/conversations/ask",
            json={"question": "What is Mars?", "conversation_id": "not-a-uuid"},
            headers=_admin_headers(admin_token),
        )

        assert response.status_code == 422

    def test_rejects_a_missing_token_with_401(self, client: TestClient) -> None:
        response = client.post("/conversations/ask", json={"question": "What is Mars?"})

        assert response.status_code == 401

    def test_rejects_empty_question_with_422(
        self, client: TestClient, admin_token: str
    ) -> None:
        response = client.post(
            "/conversations/ask",
            json={"question": ""},
            headers=_admin_headers(admin_token),
        )

        assert response.status_code == 422

    def test_a_different_identity_cannot_resume_someone_elses_conversation(
        self, client: TestClient, admin_token: str
    ) -> None:
        """Batch 11 (AskUserQuestion): resuming a conversation_id that
        belongs to a different learner must 403, not silently continue
        it."""
        first = client.post(
            "/conversations/ask",
            json={"question": "What is Mars?"},
            headers=_admin_headers(admin_token),
        )
        assert first.status_code == 200, first.text
        conversation_id = first.json()["conversation_id"]

        other_student_token = _login_a_fresh_student(
            client, admin_token, email="resume.intruder@example.com"
        )

        response = client.post(
            "/conversations/ask",
            json={
                "question": "What about its moons?",
                "conversation_id": conversation_id,
            },
            headers={"Authorization": f"Bearer {other_student_token}"},
        )

        assert response.status_code == 403


class TestGetConversationHistoryEndpoint:
    """Batch 11 ("Resume conversation")."""

    def test_owner_can_fetch_the_full_history(
        self, client: TestClient, admin_token: str
    ) -> None:
        first = client.post(
            "/conversations/ask",
            json={"question": "What is Mars?"},
            headers=_admin_headers(admin_token),
        )
        assert first.status_code == 200, first.text
        conversation_id = first.json()["conversation_id"]

        second = client.post(
            "/conversations/ask",
            json={
                "question": "What about its moons?",
                "conversation_id": conversation_id,
            },
            headers=_admin_headers(admin_token),
        )
        assert second.status_code == 200, second.text

        response = client.get(
            f"/conversations/{conversation_id}/messages",
            headers=_admin_headers(admin_token),
        )

        assert response.status_code == 200, response.text
        body = response.json()
        assert body["conversation_id"] == conversation_id
        assert [message["role"] for message in body["messages"]] == [
            "learner",
            "assistant",
            "learner",
            "assistant",
        ]
        assert body["messages"][0]["content"] == "What is Mars?"
        assert body["messages"][0]["answer_source"] is None
        assert body["messages"][1]["answer_source"] in (
            "fact",
            "chunk",
            "general_knowledge",
        )
        # Batch 12: needed to call POST /messages/{id}/promote against a
        # message loaded from history.
        assert all("id" in message for message in body["messages"])

    def test_rejects_a_missing_token_with_401(self, client: TestClient) -> None:
        response = client.get(
            "/conversations/11111111-1111-1111-1111-111111111111/messages"
        )

        assert response.status_code == 401

    def test_unknown_conversation_id_returns_404(
        self, client: TestClient, admin_token: str
    ) -> None:
        response = client.get(
            "/conversations/11111111-1111-1111-1111-111111111111/messages",
            headers=_admin_headers(admin_token),
        )

        assert response.status_code == 404

    def test_malformed_conversation_id_returns_422(
        self, client: TestClient, admin_token: str
    ) -> None:
        response = client.get(
            "/conversations/not-a-uuid/messages",
            headers=_admin_headers(admin_token),
        )

        assert response.status_code == 422

    def test_a_different_identity_cannot_read_someone_elses_history(
        self, client: TestClient, admin_token: str
    ) -> None:
        first = client.post(
            "/conversations/ask",
            json={"question": "What is Mars?"},
            headers=_admin_headers(admin_token),
        )
        assert first.status_code == 200, first.text
        conversation_id = first.json()["conversation_id"]

        other_student_token = _login_a_fresh_student(
            client, admin_token, email="history.intruder@example.com"
        )

        response = client.get(
            f"/conversations/{conversation_id}/messages",
            headers={"Authorization": f"Bearer {other_student_token}"},
        )

        assert response.status_code == 403


class TestPromoteMessageToFactEndpoint:
    """Batch 12 (ADR-011 point 5, "the one batch that touches both
    verticals")."""

    def test_admin_can_promote_an_eligible_answer(
        self, client: TestClient, admin_token: str
    ) -> None:
        ask_response = client.post(
            "/conversations/ask",
            json={"question": "What is Mars?"},
            headers=_admin_headers(admin_token),
        )
        assert ask_response.status_code == 200, ask_response.text
        message_id = ask_response.json()["message_id"]

        response = client.post(
            f"/messages/{message_id}/promote",
            json={
                "content": "Mars is the fourth planet from the Sun.",
                "topic": "Mars",
            },
            headers=_admin_headers(admin_token),
        )

        assert response.status_code == 201, response.text
        body = response.json()
        assert body["content"] == "Mars is the fourth planet from the Sun."
        assert body["topic"] == "Mars"
        assert "id" in body

    def test_rejects_a_missing_token_with_401(self, client: TestClient) -> None:
        response = client.post(
            "/messages/11111111-1111-1111-1111-111111111111/promote",
            json={"content": "Some answer.", "topic": "Mars"},
        )

        assert response.status_code == 401

    def test_rejects_a_non_admin_caller_with_403(
        self, client: TestClient, admin_token: str
    ) -> None:
        student_token = _login_a_fresh_student(
            client, admin_token, email="promote.intruder@example.com"
        )

        response = client.post(
            "/messages/11111111-1111-1111-1111-111111111111/promote",
            json={"content": "Some answer.", "topic": "Mars"},
            headers={"Authorization": f"Bearer {student_token}"},
        )

        assert response.status_code == 403

    def test_unknown_message_id_returns_404(
        self, client: TestClient, admin_token: str
    ) -> None:
        response = client.post(
            "/messages/11111111-1111-1111-1111-111111111111/promote",
            json={"content": "Some answer.", "topic": "Mars"},
            headers=_admin_headers(admin_token),
        )

        assert response.status_code == 404

    def test_malformed_message_id_returns_422(
        self, client: TestClient, admin_token: str
    ) -> None:
        response = client.post(
            "/messages/not-a-uuid/promote",
            json={"content": "Some answer.", "topic": "Mars"},
            headers=_admin_headers(admin_token),
        )

        assert response.status_code == 422

    def test_a_learner_message_cannot_be_promoted(
        self, client: TestClient, admin_token: str
    ) -> None:
        """A LEARNER message (the question, not the answer) is not
        eligible — covers the endpoint's error-mapping wiring for
        MessageNotPromotableError -> 409. The FACT-sourced-answer
        variant of this same rule is covered at the use-case level
        (test_promote_message_to_fact.py), where a FACT-sourced
        AnswerSource can be constructed directly with a fake — setting
        one up through this real integration stack would require
        seeding a Fact confident enough for Qdrant to match it, adding
        real flakiness for no additional coverage of this endpoint's
        own wiring.
        """
        ask_response = client.post(
            "/conversations/ask",
            json={"question": "What is Mars?"},
            headers=_admin_headers(admin_token),
        )
        assert ask_response.status_code == 200, ask_response.text
        conversation_id = ask_response.json()["conversation_id"]

        history_response = client.get(
            f"/conversations/{conversation_id}/messages",
            headers=_admin_headers(admin_token),
        )
        assert history_response.status_code == 200, history_response.text
        learner_message_id = history_response.json()["messages"][0]["id"]

        response = client.post(
            f"/messages/{learner_message_id}/promote",
            json={"content": "What is Mars?", "topic": "Mars"},
            headers=_admin_headers(admin_token),
        )

        assert response.status_code == 409
