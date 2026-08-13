# Run this script to verify the AI Intelligence LLM client is wired up
# correctly — either a real Groq/Gemini call, or the stub response if
# AI_PROVIDER__SKIP_LLM_CALLS=true.
# -----------------------------------------------------------------------
# uv run python -m scripts.verify_ai_provider
# -----------------------------------------------------------------------
#
# Deliberately NOT included in scripts/verify.py's VERIFICATIONS list —
# every other verifier there is free to run as often as you like
# (local Postgres, in-process checks); this one can make a real, quota-
# consuming Groq/Gemini API call if AI_PROVIDER__SKIP_LLM_CALLS=false in
# your .env. Wiring it into `scripts.verify` would mean every
# `uv run python -m scripts.verify` (and `scripts.format` + `scripts.verify`
# runs, per Prashant's own workflow) silently spent real free-tier quota.
# Run this one by hand, on purpose, when you actually want to prove the
# real provider works.

from infrastructure.logging import initialize_logging
from apps.ai_intelligence.composition import build_generate_text
from apps.ai_intelligence.use_cases import GenerateTextRequest


def verify() -> None:
    initialize_logging()

    generate_text = build_generate_text()

    result = generate_text.execute(
        GenerateTextRequest(prompt="Say hello in exactly five words.")
    )

    print(result.text)


if __name__ == "__main__":
    verify()
