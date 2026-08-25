"""In-memory fake implementing EmbeddingClient, for tests only.

Not a production adapter — same purpose `FakeLLMClient` serves: proves
the port's contract is usable, and lets use-case tests run without
ever loading a real sentence-transformers model (no CPU cost, no
network, deterministic).
"""

from __future__ import annotations


class FakeEmbeddingClient:
    """Stand-in for the EmbeddingClient port.

    Returns a fixed-size zero vector by default (`vector_size`, the
    real `all-MiniLM-L6-v2` dimension of 384 unless a test needs a
    different size) — tests that only care *that* embedding happened,
    not the actual values, don't need to fake real vector math. `raises`
    switches every call to raise instead, for tests exercising failure
    handling. Records every text it was called with (`texts_received`),
    same "prove what was actually sent" pattern `FakeLLMClient` follows.
    """

    def __init__(
        self,
        *,
        vector_size: int = 384,
        raises: Exception | None = None,
    ) -> None:
        self._vector_size = vector_size
        self._raises = raises
        self.texts_received: list[str] = []

    def embed(self, text: str) -> list[float]:
        self.texts_received.append(text)

        if self._raises is not None:
            raise self._raises

        return [0.0] * self._vector_size
