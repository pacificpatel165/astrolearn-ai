"""In-memory fake implementing ApodClient, for tests only.

Not a production adapter — same purpose `FakeLLMClient` serves for AI
Intelligence: proves the port's contract is usable, and lets
apps/integration's use-case tests run without ever calling NASA's real
API (no network, no quota, deterministic).
"""

from __future__ import annotations

from domains.integration.src.exceptions import ApodProviderError
from domains.integration.src.ports import ApodEntry


class FakeApodClient:
    """Queue-backed stand-in for the ApodClient port.

    Two modes, chosen by which constructor argument is set:
    - `entries`: a queue of canned `ApodEntry` values, returned in
      order, one per `fetch_today()` call.
    - `raises`: every call raises this instead.
    Records how many times it was called (`call_count`), so a test can
    assert a cache hit actually avoided a second call.
    """

    def __init__(
        self,
        *,
        entries: list[ApodEntry] | None = None,
        raises: Exception | None = None,
    ) -> None:
        self._entries = list(entries) if entries is not None else []
        self._raises = raises
        self.call_count = 0

    def fetch_today(self) -> ApodEntry:
        self.call_count += 1

        if self._raises is not None:
            raise self._raises

        if not self._entries:
            raise ApodProviderError(
                "FakeApodClient has no queued entries left for this call."
            )

        return self._entries.pop(0)
