"""Embedding Client Port."""

from __future__ import annotations

from typing import Protocol, runtime_checkable


@runtime_checkable
class EmbeddingClient(Protocol):
    """Port for turning a piece of text into a vector embedding.

    Named `ports/`, same reasoning `LLMClient` gives for its own
    placement: an embedding model persists no domain state, it's an
    outbound call to something outside this app's own data
    (`SentenceTransformersEmbeddingClient`, infrastructure/embedding/,
    Batch 05 — local, CPU-only, per ADR-013 Decision point 5).

    One method, deliberately singular (`embed`, not `embed_many`) —
    both `ProcessDocument` (embedding one Chunk at a time, per
    ADR-013's own chunk-then-embed ordering) and the new `IndexFact`
    use case only ever need one piece of text embedded per call; a
    batch-embedding method can be added later if a real caller needs
    the throughput, same "add it when something asks for it"
    discipline every port in this codebase already follows.
    """

    def embed(self, text: str) -> list[float]:
        """Return the embedding vector for `text`.

        Raises:
            EmbeddingException: If the model fails to produce an
                embedding for any reason.
        """
        ...
