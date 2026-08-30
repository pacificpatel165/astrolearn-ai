"""Integration tests for POST/GET /facts against a real FastAPI app
(Knowledge Batch-03). Same non-hermetic, skip-if-Postgres-unreachable
pattern as the other apps/api integration tests; fixtures live in
conftest.py.

Access, decided explicitly at batch start: POST is Admin-only, GET is
open to any authenticated identity (see routers/knowledge.py's own
docstring).

Batch 05: `POST /facts` now also enqueues Fact indexing
(`build_add_fact` wires a real `CeleryFactIndexingQueue`) — same
reasoning `test_documents_endpoint.py`'s own module-scoped Redis check
gives for why this needs its own guard beyond `conftest.py`'s shared
Postgres-only one.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from kombu.exceptions import OperationalError

from infrastructure.background import celery_app

_PASSWORD = "a-strong-password"


@pytest.fixture(scope="module", autouse=True)
def _require_redis() -> None:
    try:
        with celery_app.connection() as connection:
            connection.ensure_connection(max_retries=1)
    except OperationalError:
        pytest.skip(
            "Redis is not reachable at the CACHE__* settings configured "
            "in .env — skipping POST /facts integration tests."
        )


def _admin_headers(admin_token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {admin_token}"}


class TestAddFactEndpoint:
    def test_admin_can_add_a_fact(self, client: TestClient, admin_token: str) -> None:
        response = client.post(
            "/facts",
            json={
                "content": "Mars has two moons: Phobos and Deimos.",
                "topic": "Mars",
            },
            headers=_admin_headers(admin_token),
        )

        assert response.status_code == 201, response.text
        body = response.json()
        assert body["content"] == "Mars has two moons: Phobos and Deimos."
        assert body["topic"] == "Mars"
        assert "id" in body
        assert "created_at" in body

    def test_rejects_a_missing_token_with_401(self, client: TestClient) -> None:
        response = client.post(
            "/facts", json={"content": "A fact.", "topic": "A topic."}
        )

        assert response.status_code == 401

    def test_rejects_a_non_admin_caller_with_403(
        self, client: TestClient, admin_token: str
    ) -> None:
        student_token = _login_a_fresh_student(
            client, admin_token, email="non.admin.adder@example.com"
        )

        response = client.post(
            "/facts",
            json={"content": "A fact.", "topic": "A topic."},
            headers={"Authorization": f"Bearer {student_token}"},
        )

        assert response.status_code == 403

    def test_rejects_empty_content_with_422(
        self, client: TestClient, admin_token: str
    ) -> None:
        response = client.post(
            "/facts",
            json={"content": "", "topic": "Mars"},
            headers=_admin_headers(admin_token),
        )

        assert response.status_code == 422

    def test_rejects_content_over_the_length_cap_with_422(
        self, client: TestClient, admin_token: str
    ) -> None:
        response = client.post(
            "/facts",
            json={"content": "x" * 501, "topic": "Mars"},
            headers=_admin_headers(admin_token),
        )

        assert response.status_code == 422


class TestBulkImportFactsEndpoint:
    def test_admin_can_bulk_import_facts(
        self, client: TestClient, admin_token: str
    ) -> None:
        response = client.post(
            "/facts/bulk",
            json=[
                {"content": "Mars has two moons.", "topic": "Mars"},
                {"content": "Jupiter is the largest planet.", "topic": "Jupiter"},
            ],
            headers=_admin_headers(admin_token),
        )

        assert response.status_code == 200, response.text
        body = response.json()
        assert len(body["created"]) == 2
        assert body["skipped"] == []

    def test_invalid_entries_are_skipped_and_reported_not_rejected(
        self, client: TestClient, admin_token: str
    ) -> None:
        response = client.post(
            "/facts/bulk",
            json=[
                {"content": "Mars has two moons.", "topic": "Mars"},
                {"content": "", "topic": "Mars"},
                {"content": "Jupiter is the largest planet.", "topic": ""},
            ],
            headers=_admin_headers(admin_token),
        )

        assert response.status_code == 200, response.text
        body = response.json()
        assert len(body["created"]) == 1
        assert len(body["skipped"]) == 2
        reasons = {entry["reason"] for entry in body["skipped"]}
        assert reasons == {"invalid_content", "invalid_topic"}

    def test_duplicate_of_an_existing_fact_is_skipped(
        self, client: TestClient, admin_token: str
    ) -> None:
        client.post(
            "/facts",
            json={"content": "Mars has two moons.", "topic": "Mars"},
            headers=_admin_headers(admin_token),
        )

        response = client.post(
            "/facts/bulk",
            json=[{"content": "  MARS has two moons. ", "topic": "Mars"}],
            headers=_admin_headers(admin_token),
        )

        assert response.status_code == 200, response.text
        body = response.json()
        assert body["created"] == []
        assert len(body["skipped"]) == 1
        assert body["skipped"][0]["reason"] == "duplicate"

    def test_rejects_a_missing_token_with_401(self, client: TestClient) -> None:
        response = client.post(
            "/facts/bulk", json=[{"content": "A fact.", "topic": "A topic."}]
        )

        assert response.status_code == 401

    def test_rejects_a_non_admin_caller_with_403(
        self, client: TestClient, admin_token: str
    ) -> None:
        student_token = _login_a_fresh_student(
            client, admin_token, email="non.admin.bulk-importer@example.com"
        )

        response = client.post(
            "/facts/bulk",
            json=[{"content": "A fact.", "topic": "A topic."}],
            headers={"Authorization": f"Bearer {student_token}"},
        )

        assert response.status_code == 403

    def test_returns_empty_result_for_an_empty_array(
        self, client: TestClient, admin_token: str
    ) -> None:
        response = client.post(
            "/facts/bulk", json=[], headers=_admin_headers(admin_token)
        )

        assert response.status_code == 200, response.text
        assert response.json() == {"created": [], "skipped": []}


class TestListFactsEndpoint:
    def test_admin_can_list_facts(self, client: TestClient, admin_token: str) -> None:
        add_response = client.post(
            "/facts",
            json={
                "content": "Earth has one natural satellite: the Moon.",
                "topic": "Earth",
            },
            headers=_admin_headers(admin_token),
        )
        assert add_response.status_code == 201

        response = client.get("/facts", headers=_admin_headers(admin_token))

        assert response.status_code == 200
        topics = [fact["topic"] for fact in response.json()]
        assert "Earth" in topics

    def test_a_non_admin_authenticated_caller_can_also_list_facts(
        self, client: TestClient, admin_token: str
    ) -> None:
        client.post(
            "/facts",
            json={"content": "Jupiter is the largest planet.", "topic": "Jupiter"},
            headers=_admin_headers(admin_token),
        )
        student_token = _login_a_fresh_student(
            client, admin_token, email="fact.reader@example.com"
        )

        response = client.get(
            "/facts", headers={"Authorization": f"Bearer {student_token}"}
        )

        assert response.status_code == 200

    def test_rejects_a_missing_token_with_401(self, client: TestClient) -> None:
        response = client.get("/facts")

        assert response.status_code == 401

    def test_returns_empty_list_when_nothing_added(
        self, client: TestClient, admin_token: str
    ) -> None:
        response = client.get("/facts", headers=_admin_headers(admin_token))

        assert response.status_code == 200
        assert response.json() == []


class TestListFactsByTopicEndpoint:
    def test_topic_query_param_filters_to_matching_facts(
        self, client: TestClient, admin_token: str
    ) -> None:
        client.post(
            "/facts",
            json={"content": "Mars has two moons.", "topic": "Mars"},
            headers=_admin_headers(admin_token),
        )
        client.post(
            "/facts",
            json={"content": "Jupiter is the largest planet.", "topic": "Jupiter"},
            headers=_admin_headers(admin_token),
        )

        response = client.get(
            "/facts", params={"topic": "Mars"}, headers=_admin_headers(admin_token)
        )

        assert response.status_code == 200
        body = response.json()
        assert len(body) == 1
        assert body[0]["topic"] == "Mars"

    def test_returns_empty_list_when_no_fact_matches_the_topic(
        self, client: TestClient, admin_token: str
    ) -> None:
        response = client.get(
            "/facts", params={"topic": "Saturn"}, headers=_admin_headers(admin_token)
        )

        assert response.status_code == 200
        assert response.json() == []

    def test_rejects_a_missing_token_with_401(self, client: TestClient) -> None:
        response = client.get("/facts", params={"topic": "Mars"})

        assert response.status_code == 401


class TestListTopicsEndpoint:
    def test_returns_every_distinct_topic(
        self, client: TestClient, admin_token: str
    ) -> None:
        client.post(
            "/facts",
            json={"content": "Mars has two moons.", "topic": "Mars"},
            headers=_admin_headers(admin_token),
        )
        client.post(
            "/facts",
            json={"content": "Mars has a thin atmosphere.", "topic": "Mars"},
            headers=_admin_headers(admin_token),
        )
        client.post(
            "/facts",
            json={"content": "Jupiter is the largest planet.", "topic": "Jupiter"},
            headers=_admin_headers(admin_token),
        )

        response = client.get("/topics", headers=_admin_headers(admin_token))

        assert response.status_code == 200
        assert set(response.json()) == {"Mars", "Jupiter"}

    def test_a_non_admin_authenticated_caller_can_also_list_topics(
        self, client: TestClient, admin_token: str
    ) -> None:
        student_token = _login_a_fresh_student(
            client, admin_token, email="topic.reader@example.com"
        )

        response = client.get(
            "/topics", headers={"Authorization": f"Bearer {student_token}"}
        )

        assert response.status_code == 200

    def test_rejects_a_missing_token_with_401(self, client: TestClient) -> None:
        response = client.get("/topics")

        assert response.status_code == 401

    def test_returns_empty_list_when_nothing_added(
        self, client: TestClient, admin_token: str
    ) -> None:
        response = client.get("/topics", headers=_admin_headers(admin_token))

        assert response.status_code == 200
        assert response.json() == []


def _login_a_fresh_student(client: TestClient, admin_token: str, *, email: str) -> str:
    """Register + Admin-activate + log in a brand-new Student — the
    token used to prove an endpoint's behavior for a non-Admin caller.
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
