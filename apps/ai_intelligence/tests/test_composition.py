"""Test for apps/ai_intelligence's composition root.

Only one thing is safe to assert here without a real Groq/Gemini key:
that the stub wiring actually engages. `.env.test` (repo-root
`conftest.py`) forces `AI_PROVIDER__SKIP_LLM_CALLS=true` for every test
run — this is also, therefore, a regression test for that guard itself:
if it ever stopped working, `build_llm_client()` would start returning
a real `GroqLLMClient`/`GeminiLLMClient` during `pytest`, and this test
would fail instead of some other test silently making a live network
call.
"""

from __future__ import annotations

from infrastructure.ai_provider import StubLLMClient

from apps.ai_intelligence.composition import build_llm_client


class TestBuildLLMClient:
    def test_returns_the_stub_client_under_pytest(self) -> None:
        llm_client = build_llm_client()

        assert isinstance(llm_client, StubLLMClient)
