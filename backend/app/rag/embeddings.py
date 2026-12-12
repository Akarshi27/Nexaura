"""Deterministic local subword-hash embeddings plus optional API/SentenceTransformer adapter."""

import hashlib
import math
import re
from typing import List

from chromadb.api.types import Documents, EmbeddingFunction, Embeddings

from app.core.config import get_settings

TOKEN_RE = re.compile(r"[a-z0-9]+")


def deterministic_embed_text(text: str, dim: int = 384) -> List[float]:
    """Produce a normalized deterministic 384-d vector using word unigrams, bigrams, and char trigrams."""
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


class NexauraEmbeddingFunction(EmbeddingFunction[Documents]):
    """ChromaDB-compatible embedding function supporting deterministic local mode or SentenceTransformer."""

    def __init__(self) -> None:
        settings = get_settings()
        self.provider = settings.embedding_provider
        self._st_model = None
        if self.provider == "sentence_transformers":
            try:
                from sentence_transformers import SentenceTransformer  # type: ignore

                self._st_model = SentenceTransformer(settings.embedding_model)
            except Exception:
                self._st_model = None

    @staticmethod
    def name() -> str:
        return "nexaura_deterministic"

    def get_config(self) -> dict:
        return {"provider": self.provider}

    @staticmethod
    def build_from_config(config: dict) -> "NexauraEmbeddingFunction":
        return NexauraEmbeddingFunction()

    def __call__(self, input: Documents) -> Embeddings:
        if self._st_model is not None:
            vectors = self._st_model.encode(list(input), normalize_embeddings=True)
            return [v.tolist() for v in vectors]
        return [deterministic_embed_text(doc) for doc in input]
