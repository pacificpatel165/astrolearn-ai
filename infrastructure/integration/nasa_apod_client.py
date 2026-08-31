"""NASA-backed ApodClient adapter — Integration Domain Batch 17.

Calls NASA's Astronomy Picture of the Day API directly over HTTP — no
official SDK exists for it, unlike Groq/Gemini (see those clients' own
docstrings). Crude on purpose, same "no retries, no rate-limit backoff"
minimalism this project's other outbound-API adapters already settled
on.
"""

from __future__ import annotations

import logging
from datetime import date

import httpx

from domains.integration.src.exceptions import ApodProviderError
from domains.integration.src.ports import ApodEntry

logger = logging.getLogger(__name__)

_APOD_URL = "https://api.nasa.gov/planetary/apod"


class NasaApodClient:
    """Implements `ApodClient` against the real NASA APOD API.

    Configuration (`api_key`, `timeout_seconds`) is injected via the
    constructor rather than read from `get_settings()` internally —
    same reasoning `GroqLLMClient`'s own docstring gives.
    `apps/integration/composition.py` is the only place that reads
    `get_settings()` and passes the value in.
    """

    def __init__(self, *, api_key: str, timeout_seconds: float) -> None:
        self._api_key = api_key
        self._timeout_seconds = timeout_seconds

    def fetch_today(self) -> ApodEntry:
        logger.info("Fetching today's NASA Astronomy Picture of the Day...")

        try:
            response = httpx.get(
                _APOD_URL,
                params={"api_key": self._api_key},
                timeout=self._timeout_seconds,
            )
            response.raise_for_status()
            body = response.json()
        except Exception as exc:
            # Broad catch, deliberately — see ApodProviderError's own
            # docstring for why this doesn't distinguish httpx's
            # specific exception subclasses (connection, timeout,
            # HTTP status, malformed JSON, etc.).
            raise ApodProviderError(f"NASA APOD call failed: {exc}") from exc

        try:
            entry = ApodEntry(
                entry_date=date.fromisoformat(body["date"]),
                title=body["title"],
                explanation=body["explanation"],
                image_url=body["url"],
                media_type=body["media_type"],
            )
        except (KeyError, ValueError) as exc:
            raise ApodProviderError(
                f"NASA APOD returned an unexpected response shape: {exc}"
            ) from exc

        logger.info(
            "Fetched APOD for %s: %r (media_type=%s)",
            entry.entry_date,
            entry.title,
            entry.media_type,
        )
        return entry
