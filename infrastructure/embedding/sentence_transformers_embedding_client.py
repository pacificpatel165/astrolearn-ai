"""SentenceTransformersEmbeddingClient — real adapter for AI
Intelligence's EmbeddingClient port (ADR-013 Decision point 5)."""

from __future__ import annotations

from sentence_transformers import SentenceTransformer

from infrastructure.exceptions import EmbeddingException

# `all-MiniLM-L6-v2` — 384-dim, ~80MB, the standard lightweight
# CPU-friendly default for exactly this use case (confirmed via
# AskUserQuestion, Batch 05 design session). Must match
# `VectorStoreSettings.vector_size` in `.env`.
_MODEL_NAME = "all-MiniLM-L6-v2"

# Loaded once per process, not per `SentenceTransformersEmbeddingClient`
# instance — composition.py builds a fresh instance per use-case call
# (same "cheap to construct" pattern every other adapter here follows),
# but loading the model itself is real, non-trivial CPU work (weight
# loading + tokenizer setup) that should happen once per worker
# process, not once per Fact/Chunk. Same lazy-module-level-singleton
# shape `process_document.py`'s own `_encoding = tiktoken.get_encoding(...)`
# already uses for the same reason.
_model: SentenceTransformer | None = None


def _get_model() -> SentenceTransformer:
    global _model

    if _model is None:
        # device="cpu" explicit, not inferred — CLAUDE.md's own
        # hard constraint ("Hardware: CPU-only"), same discipline
        # Batch 04's torch/CPU-wheel fix already committed to.
        _model = SentenceTransformer(_MODEL_NAME, device="cpu")

    return _model


class SentenceTransformersEmbeddingClient:
    """Local, CPU-only implementation of the AI Intelligence domain's
    `EmbeddingClient` port, via the `sentence-transformers` library.

    No hosted embedding API, no per-call cost, no quota to track —
    ADR-013 Decision point 5's own reasoning, mirroring LightYear-AI's
    committed approach for the same underlying $0-budget constraint.
    """

    def embed(self, text: str) -> list[float]:
        try:
            model = _get_model()
            vector = model.encode(text, convert_to_numpy=True)
            return vector.tolist()
        except Exception as exc:
            # `sentence-transformers`/`torch` don't document a narrow,
            # stable exception hierarchy for encode() failures (unlike
            # `pypdf.errors.PdfReadError` or `psycopg`'s well-defined
            # exception classes) — a broad catch here, translated into
            # this domain's own `EmbeddingException`, is the same
            # "crude on purpose" discipline `GroqLLMClient`/
            # `GeminiLLMClient` already apply to their own SDK calls.
            raise EmbeddingException(f"Failed to embed text: {exc}") from exc
