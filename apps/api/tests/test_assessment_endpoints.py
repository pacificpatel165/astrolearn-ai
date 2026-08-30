"""Integration tests for POST /assessments/quiz and
/assessments/flashcards against a real FastAPI app (Assessment
Batch-03). Same non-hermetic, skip-if-Postgres-unreachable pattern as
the other apps/api integration tests; fixtures live in conftest.py.

Access, decided explicitly at batch start (see routers/assessment.py's
own docstring): both endpoints are open to any authenticated identity,
not Admin-only.

**Why there's no "happy path returns real questions" test:** these
endpoints call through to AI Intelligence's real LLM client, and
`.env.test` forces `AI_PROVIDER__SKIP_LLM_CALLS=true` (same guard every
other AI Intelligence test relies on, so `pytest` never burns live
quota) — under that guard, `StubLLMClient`'s canned response never
satisfies `GenerateQuizQuestion`/`GenerateFlashcardFront`'s own "?"
validation, so every Fact is deterministically skipped as
`malformed_response`. That's exactly what
`test_flashcards_skips_every_fact_under_the_stub_llm_client` below
proves — a real quiz/flashcard with real generated content can only be
observed with a real provider key configured, i.e. a manual spot-check
(same as AI Intelligence Batch-02's own verification), not something
`pytest` can assert on.
"""

from __future__ import annotations

from fastapi.testclient import TestClient

_PASSWORD = "a-strong-password"


def _admin_headers(admin_token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {admin_token}"}


def _seed_fact(
    client: TestClient, admin_token: str, *, content: str, topic: str
) -> None:
    response = client.post(
        "/facts",
        json={"content": content, "topic": topic},
        headers=_admin_headers(admin_token),
    )
    assert response.status_code == 201, response.text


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


class TestGenerateQuizEndpoint:
    def test_rejects_a_missing_token_with_401(self, client: TestClient) -> None:
        response = client.post(
            "/assessments/quiz", json={"topic": "Mars", "max_count": 5}
        )

        assert response.status_code == 401

    def test_returns_422_when_the_topic_has_no_facts(
        self, client: TestClient, admin_token: str
    ) -> None:
        response = client.post(
            "/assessments/quiz",
            json={"topic": "A topic with no facts.", "max_count": 5},
            headers=_admin_headers(admin_token),
        )

        assert response.status_code == 422

    def test_a_non_admin_authenticated_caller_can_call_this_endpoint(
        self, client: TestClient, admin_token: str
    ) -> None:
        """Proves the access rule is "any authenticated identity," not
        Admin-only — a 422 (not 403) for a topic with no Facts is the
        deterministic way to prove a non-Admin caller reached the use
        case at all.
        """
        student_token = _login_a_fresh_student(
            client, admin_token, email="quiz.generator@example.com"
        )

        response = client.post(
            "/assessments/quiz",
            json={"topic": "A topic with no facts.", "max_count": 5},
            headers={"Authorization": f"Bearer {student_token}"},
        )

        assert response.status_code == 422

    def test_rejects_an_empty_topic_with_422(
        self, client: TestClient, admin_token: str
    ) -> None:
        response = client.post(
            "/assessments/quiz",
            json={"topic": "", "max_count": 5},
            headers=_admin_headers(admin_token),
        )

        assert response.status_code == 422

    def test_rejects_a_max_count_below_one_with_422(
        self, client: TestClient, admin_token: str
    ) -> None:
        response = client.post(
            "/assessments/quiz",
            json={"topic": "Mars", "max_count": 0},
            headers=_admin_headers(admin_token),
        )

        assert response.status_code == 422


class TestGenerateFlashcardsEndpoint:
    def test_rejects_a_missing_token_with_401(self, client: TestClient) -> None:
        response = client.post(
            "/assessments/flashcards", json={"topic": "Mars", "max_count": 5}
        )

        assert response.status_code == 401

    def test_returns_empty_result_when_the_topic_has_no_facts(
        self, client: TestClient, admin_token: str
    ) -> None:
        response = client.post(
            "/assessments/flashcards",
            json={"topic": "A topic with no facts.", "max_count": 5},
            headers=_admin_headers(admin_token),
        )

        assert response.status_code == 200, response.text
        body = response.json()
        assert body["flashcards"] == []
        assert body["skipped"] == []
        assert body["available_count"] == 0

    def test_skips_every_fact_under_the_stub_llm_client(
        self, client: TestClient, admin_token: str
    ) -> None:
        _seed_fact(
            client, admin_token, content="Mars has two moons.", topic="Mars-Flashcards"
        )

        response = client.post(
            "/assessments/flashcards",
            json={"topic": "Mars-Flashcards", "max_count": 5},
            headers=_admin_headers(admin_token),
        )

        assert response.status_code == 200, response.text
        body = response.json()
        assert body["flashcards"] == []
        assert len(body["skipped"]) == 1
        assert body["skipped"][0]["reason"] == "malformed_response"
        assert body["available_count"] == 1

    def test_a_non_admin_authenticated_caller_can_call_this_endpoint(
        self, client: TestClient, admin_token: str
    ) -> None:
        student_token = _login_a_fresh_student(
            client, admin_token, email="flashcard.generator@example.com"
        )

        response = client.post(
            "/assessments/flashcards",
            json={"topic": "A topic with no facts.", "max_count": 5},
            headers={"Authorization": f"Bearer {student_token}"},
        )

        assert response.status_code == 200

    def test_rejects_an_empty_topic_with_422(
        self, client: TestClient, admin_token: str
    ) -> None:
        response = client.post(
            "/assessments/flashcards",
            json={"topic": "", "max_count": 5},
            headers=_admin_headers(admin_token),
        )

        assert response.status_code == 422

    def test_rejects_a_max_count_below_one_with_422(
        self, client: TestClient, admin_token: str
    ) -> None:
        response = client.post(
            "/assessments/flashcards",
            json={"topic": "Mars", "max_count": 0},
            headers=_admin_headers(admin_token),
        )

        assert response.status_code == 422
