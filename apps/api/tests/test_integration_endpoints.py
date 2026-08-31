"""Integration tests for GET /integration/apod and
POST /integration/apod/refresh against a real FastAPI app (Batch 19).
Same non-hermetic, skip-if-Postgres-unreachable pattern as the other
apps/api integration tests; fixtures live in conftest.py.

**Why these tests can assert on exact response content, unlike
test_assessment_endpoints.py's own LLM-backed endpoints:** `.env.test`
forces `INTEGRATION__SKIP_APOD_CALLS=true`, which wires `StubApodClient`
instead of `NasaApodClient` (see `IntegrationSettings`'s own
docstring). Unlike `StubLLMClient`'s canned response (which fails
`GenerateQuizQuestion`'s own "?" validation and gets silently skipped),
`StubApodClient`'s canned `ApodEntry` always satisfies
`GetAstronomyPictureOfTheDay`/`RefreshAstronomyPictureOfTheDay` — there
is no domain validation on `ApodEntry`'s fields to fail — so these
tests can assert on the exact stub title/explanation deterministically.
"""

from __future__ import annotations

from fastapi.testclient import TestClient

_PASSWORD = "a-strong-password"
_STUB_TITLE = "[SKIP_APOD_CALLS=true] No APOD was fetched."


def _admin_headers(admin_token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {admin_token}"}


def _login_a_fresh_student(client: TestClient, admin_token: str, *, email: str) -> str:
    """Same helper as test_assessment_endpoints.py's own — register +
    Admin-activate + log in a brand-new Student.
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


class TestGetAstronomyPictureOfTheDayEndpoint:
    def test_rejects_a_missing_token_with_401(self, client: TestClient) -> None:
        response = client.get("/integration/apod")

        assert response.status_code == 401

    def test_any_authenticated_identity_can_read_it(
        self, client: TestClient, admin_token: str
    ) -> None:
        student_token = _login_a_fresh_student(
            client, admin_token, email="student.apod@example.com"
        )

        response = client.get(
            "/integration/apod", headers=_admin_headers(student_token)
        )

        assert response.status_code == 200, response.text
        body = response.json()
        assert body["title"] == _STUB_TITLE
        assert "date" in body
        assert "explanation" in body
        assert "url" in body
        assert "media_type" in body

    def test_a_second_call_serves_the_same_cached_entry(
        self, client: TestClient, admin_token: str
    ) -> None:
        first = client.get("/integration/apod", headers=_admin_headers(admin_token))
        second = client.get("/integration/apod", headers=_admin_headers(admin_token))

        assert first.status_code == 200, first.text
        assert second.status_code == 200, second.text
        assert first.json() == second.json()


class TestRefreshAstronomyPictureOfTheDayEndpoint:
    def test_rejects_a_missing_token_with_401(self, client: TestClient) -> None:
        response = client.post("/integration/apod/refresh")

        assert response.status_code == 401

    def test_rejects_a_non_admin_with_403(
        self, client: TestClient, admin_token: str
    ) -> None:
        student_token = _login_a_fresh_student(
            client, admin_token, email="student.refresh@example.com"
        )

        response = client.post(
            "/integration/apod/refresh", headers=_admin_headers(student_token)
        )

        assert response.status_code == 403

    def test_admin_can_force_a_refresh(
        self, client: TestClient, admin_token: str
    ) -> None:
        response = client.post(
            "/integration/apod/refresh", headers=_admin_headers(admin_token)
        )

        assert response.status_code == 200, response.text
        assert response.json()["title"] == _STUB_TITLE

    def test_refresh_overwrites_an_existing_cached_entry(
        self, client: TestClient, admin_token: str
    ) -> None:
        get_response = client.get(
            "/integration/apod", headers=_admin_headers(admin_token)
        )
        assert get_response.status_code == 200, get_response.text

        refresh_response = client.post(
            "/integration/apod/refresh", headers=_admin_headers(admin_token)
        )
        assert refresh_response.status_code == 200, refresh_response.text

        # A follow-up GET still sees exactly one entry for today (the
        # refreshed one, not a duplicate) — proves save() overwrote in
        # place rather than inserting a second row for the same date.
        second_get = client.get(
            "/integration/apod", headers=_admin_headers(admin_token)
        )
        assert second_get.status_code == 200, second_get.text
        assert second_get.json() == refresh_response.json()
