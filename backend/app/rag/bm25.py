"""BM25 keyword scoring and Reciprocal Rank Fusion (RRF) for hybrid RAG retrieval."""

import math
import re
from collections import Counter
from typing import Dict, Iterable, List, Tuple

TOKEN_RE = re.compile(r"[a-z0-9]+")

STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "has", "have",
    "how", "i", "in", "is", "it", "my", "of", "on", "or", "that", "the", "this",
    "to", "was", "what", "when", "where", "which", "who", "why", "will", "with", "you",
}


def tokenize_keywords(text: str) -> List[str]:
    """Tokenize text into normalized alphanumeric terms excluding common stopwords."""
    raw = TOKEN_RE.findall((text or "").lower())
    filtered = [t for t in raw if t not in STOPWORDS and len(t) > 1]
    return filtered or raw


def bm25_search(
    query: str,
    documents: List[Tuple[str, str]],
    *,
    top_k: int = 20,
    k1: float = 1.5,
    b: float = 0.75,
) -> List[Tuple[str, float, int]]:
    """
    Score candidate (chunk_id, text) pairs using BM25Okapi.
    Returns list of (chunk_id, bm25_score, matched_unique_query_terms) sorted descending.
    """
    if not documents:
        return []
    query_terms = tokenize_keywords(query)
    if not query_terms:
        return []

    unique_q = set(query_terms)
    doc_tokens: List[Tuple[str, List[str], Counter]] = []
    df: Dict[str, int] = {}
    total_len = 0

    for chunk_id, text in documents:
        toks = tokenize_keywords(text)
        counts = Counter(toks)
        doc_tokens.append((chunk_id, toks, counts))
        total_len += len(toks)
        for term in unique_q:
            if counts.get(term, 0) > 0:
                df[term] = df.get(term, 0) + 1

    n_docs = len(doc_tokens)
    avgdl = (total_len / n_docs) if n_docs else 1.0
    if avgdl <= 0:
        avgdl = 1.0

    scored: List[Tuple[str, float, int]] = []
    for chunk_id, toks, counts in doc_tokens:
        dl = len(toks)
        score = 0.0
        matched = 0
        for term in unique_q:
            tf = counts.get(term, 0)
            if tf <= 0:
                continue
            matched += 1
            n_df = df.get(term, 0)
            idf = math.log(1.0 + (n_docs - n_df + 0.5) / (n_df + 0.5))
            denom = tf + k1 * (1.0 - b + b * (dl / avgdl))
            score += idf * ((tf * (k1 + 1.0)) / denom)
        if score > 0.0:
            scored.append((chunk_id, score, matched))

    scored.sort(key=lambda item: item[1], reverse=True)
    return scored[:top_k]


def reciprocal_rank_fusion(
    ranked_lists: Iterable[List[str]],
    *,
    rrf_k: int = 60,
    top_k: int = 20,
) -> List[Tuple[str, float]]:
    """Merge multiple ranked chunk_id lists using Reciprocal Rank Fusion."""
    scores: Dict[str, float] = {}
    for ranked in ranked_lists:
        for rank_idx, chunk_id in enumerate(ranked, start=1):
            scores[chunk_id] = scores.get(chunk_id, 0.0) + (1.0 / (rrf_k + rank_idx))

    merged = sorted(scores.items(), key=lambda item: item[1], reverse=True)
    return merged[:top_k]
