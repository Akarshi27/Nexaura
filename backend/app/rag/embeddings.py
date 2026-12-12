"""Gemini semantic embeddings with deterministic local subword-hash fallback."""

import hashlib
import math
import re
from typing import List

import httpx
from chromadb.api.types import Documents, EmbeddingFunction, Embeddings

from app.core.config import get_settings
from app.core.logging import get_logger, redact_text

logger = get_logger(__name__)

TOKEN_RE = re.compile(r"[a-z0-9]+")


def deterministic_embed_text(text: str, dim: int = 384) -> List[float]:
    """Produce a normalized deterministic vector using word unigrams, bigrams, and char trigrams."""
    vec = [0.0] * dim
    tokens = TOKEN_RE.findall(text.lower())
    if not tokens:
        vec[0] = 1.0
        return vec

    features: List[tuple[str, float]] = []
    for i, tok in enumerate(tokens):
        features.append((f"w:{tok}", 2.0))
        if i + 1 < len(tokens):
            features.append((f"bg:{tok}_{tokens[i + 1]}", 1.5))
        padded = f"<{tok}>"
        for j in range(max(1, len(padded) - 2)):
            features.append((f"tg:{padded[j:j + 3]}", 0.6))

    for feat, weight in features:
        digest = hashlib.blake2b(feat.encode("utf-8"), digest_size=8).digest()
        idx = int.from_bytes(digest[:4], "little") % dim
        sign = 1.0 if (digest[4] & 1) == 0 else -1.0
        vec[idx] += sign * weight

    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


def get_embedding_collection_name() -> str:
    """Derive a ChromaDB collection name tied to active embedding provider, model, and dimensions."""
    settings = get_settings()
    provider, model, dim, _ = settings.resolve_embedding_config()
    raw = f"nexaura_kb_{provider}_{model}_{dim}".lower()
    sanitized = re.sub(r"[^a-z0-9_-]+", "_", raw).strip("_")
    return sanitized[:60]


def _normalize_vector(values: List[float]) -> List[float]:
    norm = math.sqrt(sum(v * v for v in values)) or 1.0
    return [v / norm for v in values]


def _call_gemini_embed_batch(
    texts: List[str],
    *,
    model: str,
    api_key: str,
    dimensions: int,
    task_type: str = "RETRIEVAL_DOCUMENT",
    timeout: int = 20,
) -> List[List[float]]:
    """Call Gemini batchEmbedContents using x-goog-api-key header."""
    base_url = get_settings().llm_base_url or "https://generativelanguage.googleapis.com/v1beta"
    url = f"{base_url.rstrip('/')}/models/{model}:batchEmbedContents"
    headers = {
        "Content-Type": "application/json",
        "x-goog-api-key": api_key,
    }
    results: List[List[float]] = []
    batch_size = 50
    with httpx.Client(timeout=timeout) as client:
        for i in range(0, len(texts), batch_size):
            chunk = texts[i : i + batch_size]
            payload = {
                "requests": [
                    {
                        "model": f"models/{model}",
                        "content": {"parts": [{"text": t[:8000]}]},
                        "taskType": task_type,
                        "outputDimensionality": dimensions,
                    }
                    for t in chunk
                ]
            }
            resp = client.post(url, headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()
            for emb in data.get("embeddings", []):
                results.append(_normalize_vector(emb["values"]))
    return results


def _call_gemini_embed_single(
    text: str,
    *,
    model: str,
    api_key: str,
    dimensions: int,
    task_type: str = "RETRIEVAL_QUERY",
    timeout: int = 20,
) -> List[float]:
    """Call Gemini embedContent for a single query using x-goog-api-key header."""
    base_url = get_settings().llm_base_url or "https://generativelanguage.googleapis.com/v1beta"
    url = f"{base_url.rstrip('/')}/models/{model}:embedContent"
    headers = {
        "Content-Type": "application/json",
        "x-goog-api-key": api_key,
    }
    payload = {
        "model": f"models/{model}",
        "content": {"parts": [{"text": text[:8000]}]},
        "taskType": task_type,
        "outputDimensionality": dimensions,
    }
    with httpx.Client(timeout=timeout) as client:
        resp = client.post(url, headers=headers, json=payload)
        resp.raise_for_status()
        data = resp.json()
        return _normalize_vector(data["embedding"]["values"])


class NexauraEmbeddingFunction(EmbeddingFunction[Documents]):
    """ChromaDB-compatible embedding function supporting Gemini embeddings with deterministic fallback."""

    def __init__(self) -> None:
        settings = get_settings()
        self.provider, self.model, self.dimensions, self.api_key = settings.resolve_embedding_config()
        self.timeout = settings.llm_timeout_seconds
        self._st_model = None
        if self.provider == "sentence_transformers":
            try:
                from sentence_transformers import SentenceTransformer  # type: ignore

                self._st_model = SentenceTransformer(self.model)
            except Exception:
                self._st_model = None

    @staticmethod
    def name() -> str:
        return "nexaura_hybrid_embedder"

    def get_config(self) -> dict:
        return {"provider": self.provider, "model": self.model, "dimensions": self.dimensions}

    @staticmethod
    def build_from_config(config: dict) -> "NexauraEmbeddingFunction":
        return NexauraEmbeddingFunction()

    def embed_query_text(self, query: str) -> List[float]:
        """Embed a search query using RETRIEVAL_QUERY when Gemini is active."""
        if self.provider == "gemini" and self.api_key:
            try:
                return _call_gemini_embed_single(
                    query,
                    model=self.model,
                    api_key=self.api_key,
                    dimensions=self.dimensions,
                    task_type="RETRIEVAL_QUERY",
                    timeout=self.timeout,
                )
            except Exception as exc:
                logger.warning(
                    "Gemini query embedding failed; using deterministic fallback.",
                    extra={"extra_data": {"model": self.model, "error": redact_text(str(exc))}},
                )
        if self._st_model is not None:
            vec = self._st_model.encode([query], normalize_embeddings=True)[0]
            return vec.tolist()
        return deterministic_embed_text(query, dim=self.dimensions)

    def __call__(self, input: Documents) -> Embeddings:
        docs = list(input)
        if not docs:
            return []
        if self.provider == "gemini" and self.api_key:
            try:
                return _call_gemini_embed_batch(
                    docs,
                    model=self.model,
                    api_key=self.api_key,
                    dimensions=self.dimensions,
                    task_type="RETRIEVAL_DOCUMENT",
                    timeout=self.timeout,
                )
            except Exception as exc:
                logger.warning(
                    "Gemini batch embedding failed; using deterministic fallback.",
                    extra={"extra_data": {"model": self.model, "error": redact_text(str(exc))}},
                )
        if self._st_model is not None:
            vectors = self._st_model.encode(docs, normalize_embeddings=True)
            return [v.tolist() for v in vectors]
        return [deterministic_embed_text(doc, dim=self.dimensions) for doc in docs]
