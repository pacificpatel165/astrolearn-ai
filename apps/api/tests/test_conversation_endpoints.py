"""Integration tests for POST /conversations/ask and (Batch 11) GET
/conversations/{id}/messages against a real FastAPI app (Conversation
Batch 07, ADR-013 point 7). Same non-hermetic, skip-if-Postgres-
unreachable pattern as the other apps/api integration tests; fixtures
live in conftest.py.

Access: any authenticated identity may start a conversation (not
Admin-only), but Batch 11 restricts resuming one or reading its
history to that same learner (routers/conversation.py's own docstring)
— a different identity gets 403, not a successful continuation.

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
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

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


def _admin_headers(admin_token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {admin_token}"}


def _login_a_fresh_student(client: TestClient, admin_token: str, *, email: str) -> str:
    """Same helper as test_facts_endpoints.py's own — register + Admin-
    activate + log in a brand-new Student.
    """
    register_response = client.post(
        "/identities",
        json={"email": email, "password": _PASSWORD, "actor_type": "USER"},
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
