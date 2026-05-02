"""Voyage AI embeddings. The ONLY place that imports voyageai."""

from __future__ import annotations

import voyageai

from src.config import Config

_voyage_client: voyageai.Client | None = None
MODEL = "voyage-3"
DIMENSIONS = 1024


def _client() -> voyageai.Client:
    global _voyage_client
    if _voyage_client is None:
        _voyage_client = voyageai.Client(api_key=Config.load().voyage_api_key)
    return _voyage_client


def embed(text: str) -> list[float]:
    """Embed a single string. Returns a 1024-dim vector."""
    result = _client().embed([text], model=MODEL, input_type="query")
    return result.embeddings[0]


def embed_documents(texts: list[str]) -> list[list[float]]:
    """Embed multiple corpus chunks. Voyage handles batching internally."""
    result = _client().embed(texts, model=MODEL, input_type="document")
    return result.embeddings


def diag() -> int:
    """Returns the dimension count if Voyage is alive."""
    vec = embed("diagnostic")
    if len(vec) != DIMENSIONS:
        raise RuntimeError(f"Unexpected dim: {len(vec)} (expected {DIMENSIONS})")
    return DIMENSIONS
