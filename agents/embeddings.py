"""OpenAI embeddings + a tiny in-memory vector store for KPI-report RAG.

This is the OpenAI half of the dual-provider design: OpenAI produces embeddings
for the consolidated KPI documents; Claude (see claude_agent.py) does the
reasoning over the retrieved context. If no OpenAI key is present, retrieval
degrades to keyword overlap scoring so the agent still has grounded context.
"""
from __future__ import annotations

import numpy as np

from core.config import SETTINGS


def _openai_client():
    from openai import OpenAI

    return OpenAI(api_key=SETTINGS.openai_api_key)


def embed_texts(texts: list[str]) -> np.ndarray | None:
    """Return an (n, d) embedding matrix, or None if OpenAI is unavailable."""
    if not SETTINGS.openai_available:
        return None
    try:
        client = _openai_client()
        resp = client.embeddings.create(model=SETTINGS.openai_embed_model, input=texts)
        return np.array([d.embedding for d in resp.data], dtype=np.float32)
    except Exception:
        return None


def _keyword_score(query: str, text: str) -> float:
    q = {w for w in query.lower().split() if len(w) > 2}
    if not q:
        return 0.0
    t = text.lower()
    return sum(1 for w in q if w in t) / len(q)


class KPIVectorStore:
    """Builds (and caches) embeddings for KPI docs and retrieves top-k by query."""

    def __init__(self, docs: list[dict]):
        self.docs = docs
        self.texts = [d["text"] for d in docs]
        self.matrix = embed_texts(self.texts)  # None -> keyword fallback
        self.mode = "openai-embeddings" if self.matrix is not None else "keyword-fallback"

    def search(self, query: str, k: int = 6) -> list[dict]:
        if self.matrix is not None:
            qv = embed_texts([query])
            if qv is not None:
                sims = _cosine(qv[0], self.matrix)
                order = np.argsort(-sims)[:k]
                return [{**self.docs[i], "score": float(sims[i])} for i in order]
        # Fallback: keyword overlap
        scored = sorted(
            ({**d, "score": _keyword_score(query, d["text"])} for d in self.docs),
            key=lambda d: d["score"],
            reverse=True,
        )
        return scored[:k]


def _cosine(vec: np.ndarray, mat: np.ndarray) -> np.ndarray:
    v = vec / (np.linalg.norm(vec) + 1e-9)
    m = mat / (np.linalg.norm(mat, axis=1, keepdims=True) + 1e-9)
    return m @ v
