"""Stub ApodClient adapter — the SKIP_APOD_CALLS=true equivalent.

Same reasoning `StubLLMClient` (`infrastructure/ai_provider/`) already
gives for AI Intelligence: `composition.py` wires this in when
`INTEGRATION__SKIP_APOD_CALLS=true`, rather than `NasaApodClient`
itself needing to check a flag before doing its real work. Without
this, every `pytest` run of the Integration endpoint tests would make
a real call to NASA's public `DEMO_KEY` (shared, rate-limited to
roughly 30-50 requests/hour) on every test session — the same class of
"tests touching something real by accident" mistake `.env.test`'s
`AI_PROVIDER__SKIP_LLM_CALLS` override already exists to prevent, just
for NASA's API instead of Groq/Gemini's.
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime

from domains.integration.src.ports import ApodEntry

logger = logging.getLogger(__name__)


class StubApodClient:
    """Implements `ApodClient` without ever calling NASA's real API.

    Returns a clearly-labeled placeholder `ApodEntry`, same
    "obviously not real if it leaks into a GUI or log by mistake"
    reasoning `StubLLMClient`'s own docstring gives. `entry_date` is
    still today's real date — `GetAstronomyPictureOfTheDay`'s cache
    lookup depends on that to behave the same way it would against a
    real client.
    """

    def fetch_today(self) -> ApodEntry:
        logger.warning("INTEGRATION__SKIP_APOD_CALLS=true — not calling NASA's API.")
        return ApodEntry(
            entry_date=datetime.now(UTC).date(),
            title="[SKIP_APOD_CALLS=true] No APOD was fetched.",
            explanation="No real Astronomy Picture of the Day was fetched from NASA.",
            image_url="",
            media_type="image",
        )
