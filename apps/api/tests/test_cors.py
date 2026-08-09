"""Integration test proving CORSMiddleware is actually wired into the
real app (Batch-27), not just configured in isolation — the settings
value being correct (see tests/infrastructure/config/test_settings.py)
doesn't prove `app.add_middleware(...)` in main.py actually applies it.
Same non-hermetic, skip-if-Postgres-unreachable pattern as the other
apps/api integration tests; `client` fixture lives in conftest.py.

Simulates a browser's CORS preflight: an OPTIONS request carrying
`Origin` and `Access-Control-Request-Method`, the same request a real
browser sends automatically before a POST from apps/web — TestClient
doesn't enforce CORS itself (only real browsers do), so this checks the
response headers the middleware attaches, not blocked/allowed behavior.
"""

from __future__ import annotations

from fastapi.testclient import TestClient


class TestCorsPreflight:
    def test_allows_the_sveltekit_dev_server_origin(self, client: TestClient) -> None:
        response = client.options(
            "/identities/authenticate",
            headers={
                "Origin": "http://localhost:5173",
                "Access-Control-Request-Method": "POST",
            },
        )

        assert response.status_code == 200
        assert (
            response.headers["access-control-allow-origin"] == "http://localhost:5173"
        )

    def test_rejects_an_origin_not_on_the_allow_list(self, client: TestClient) -> None:
        response = client.options(
            "/identities/authenticate",
            headers={
                "Origin": "http://evil.example.com",
                "Access-Control-Request-Method": "POST",
            },
        )

        # Starlette's CORSMiddleware still returns 200 for a disallowed
        # origin's preflight — the enforcement is that it omits
        # Access-Control-Allow-Origin, which is what makes a real
        # browser block the follow-up request client-side.
        assert "access-control-allow-origin" not in response.headers
