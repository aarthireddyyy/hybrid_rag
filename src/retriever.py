import re
from functools import lru_cache

# pyrefly: ignore[missing-import]
import chromadb
# pyrefly: ignore[missing-import]
from fastembed import TextEmbedding
# pyrefly: ignore[missing-import]
from fastembed.rerank.cross_encoder import TextCrossEncoder
# pyrefly: ignore[missing-import]
from rank_bm25 import BM25Okapi

from src.config import (
    BGE_QUERY_PREFIX,
    CANDIDATE_K,
    COLLECTION_NAME,
    EMBEDDING_MODEL_NAME,
    RERANKER_MODEL,
    RRF_K,
    TOP_K,
    VECTORSTORE_DIR,
)


@lru_cache(maxsize=1)
def _get_embedder() -> TextEmbedding:
    """Load and cache the FastEmbed model once so repeated queries stay fast."""
    return TextEmbedding(model_name=EMBEDDING_MODEL_NAME)


def _get_collection() -> chromadb.Collection:
    """Open the persisted ChromaDB collection"""
    if not VECTORSTORE_DIR.exists():
        raise FileNotFoundError(
            f"Vectorstore not found at {VECTORSTORE_DIR}. Run 'python -m src.ingest' first."
        )
    client = chromadb.PersistentClient(path=str(VECTORSTORE_DIR))
    return client.get_collection(name=COLLECTION_NAME)


def _to_hit(chunk_id: str, doc: str, meta: dict, score: float) -> dict:
    """Build the result dict shared by every retriever."""
    return {
        "id": chunk_id,
        "text": doc,
        "source": meta.get("source", "unknown"),
        "category": meta.get("category", "unknown"),
        "heading": meta.get("heading", ""),
        "score": round(score, 4),
    }


# ---------------------------------------------------------------------------
# DENSE: BGE embeddings + ChromaDB cosine search
# ---------------------------------------------------------------------------
def retrieve(
    query: str,
    top_k: int = TOP_K,
    category: str | None = None,
) -> list[dict]:
    """Find the top_k most relevant FastAPI doc chunks for a user question."""
    cleaned_query = query.strip()
    if not cleaned_query:
        return []

    # BGE-small-en-v1.5 recommends this prefix on search queries (not on documents)
    prefixed_query = f"{BGE_QUERY_PREFIX}{cleaned_query}"
    embedder = _get_embedder()
    query_vector = next(embedder.embed([prefixed_query])).tolist()

    collection = _get_collection()
    where_filter = {"category": category} if category else None

    results = collection.query(
        query_embeddings=[query_vector],
        n_results=top_k,
        where=where_filter,
        include=["documents", "metadatas", "distances"],
    )

    return [
        _to_hit(chunk_id, doc, meta, 1.0 - dist)  # Convert cosine distance to similarity
        for chunk_id, doc, meta, dist in zip(
            results["ids"][0], results["documents"][0], results["metadatas"][0], results["distances"][0]
        )
    ]


# ---------------------------------------------------------------------------
# SPARSE: BM25 keyword search over the same chunks stored in ChromaDB
# ---------------------------------------------------------------------------
def _tokenize(text: str) -> list[str]:
    """Lowercase word tokens; snake_case identifiers kept whole plus their parts."""
    tokens: list[str] = []
    for tok in re.findall(r"[a-z0-9_]+", text.lower()):
        tokens.append(tok)
        if "_" in tok:
            tokens.extend(part for part in tok.split("_") if part)
    return tokens


@lru_cache(maxsize=1)
def _get_bm25() -> tuple[BM25Okapi, list[str], list[str], list[dict]]:
    """Build the BM25 index once from every chunk in ChromaDB, so both retrievers see identical chunks."""
    data = _get_collection().get(include=["documents", "metadatas"])
    bm25 = BM25Okapi([_tokenize(doc) for doc in data["documents"]])
    return bm25, data["ids"], data["documents"], data["metadatas"]


def retrieve_bm25(
    query: str,
    top_k: int = TOP_K,
    category: str | None = None,
) -> list[dict]:
    """Find the top_k chunks by BM25 keyword score (raw query, no BGE prefix)."""
    tokens = _tokenize(query)
    if not tokens:
        return []

    bm25, ids, docs, metas = _get_bm25()
    scores = bm25.get_scores(tokens)
    order = sorted(range(len(ids)), key=lambda i: scores[i], reverse=True)

    hits: list[dict] = []
    for i in order:
        if scores[i] <= 0 or len(hits) == top_k:
            break
        if category and metas[i].get("category") != category:
            continue
        hits.append(_to_hit(ids[i], docs[i], metas[i], float(scores[i])))
    return hits


# ---------------------------------------------------------------------------
# HYBRID: dense + BM25 fused with Reciprocal Rank Fusion, optional cross-encoder rerank
# ---------------------------------------------------------------------------
@lru_cache(maxsize=1)
def _get_reranker() -> TextCrossEncoder:
    """Load and cache the cross-encoder reranker once."""
    return TextCrossEncoder(model_name=RERANKER_MODEL)


def retrieve_hybrid(
    query: str,
    top_k: int = TOP_K,
    category: str | None = None,
    rerank: bool = True,
) -> list[dict]:
    """Fuse dense and BM25 candidates with RRF, then optionally rerank them with a cross-encoder."""
    dense_hits = retrieve(query, top_k=CANDIDATE_K, category=category)
    bm25_hits = retrieve_bm25(query, top_k=CANDIDATE_K, category=category)

    # RRF: score = sum over lists of 1 / (RRF_K + rank); uses ranks, so score scales don't matter
    fused: dict[str, float] = {}
    by_id: dict[str, dict] = {}
    for hits in (dense_hits, bm25_hits):
        for rank, hit in enumerate(hits, start=1):
            fused[hit["id"]] = fused.get(hit["id"], 0.0) + 1.0 / (RRF_K + rank)
            by_id.setdefault(hit["id"], hit)

    top_ids = sorted(fused, key=lambda cid: fused[cid], reverse=True)[:CANDIDATE_K]
    candidates = [{**by_id[cid], "score": round(fused[cid], 4)} for cid in top_ids]
    if not rerank or not candidates:
        return candidates[:top_k]

    # Cross-encoder reads (query, chunk) together -> more accurate relevance than vector similarity
    ce_scores = _get_reranker().rerank(query, [c["text"] for c in candidates])
    for cand, score in zip(candidates, ce_scores):
        cand["score"] = round(float(score), 4)
    return sorted(candidates, key=lambda c: c["score"], reverse=True)[:top_k]


if __name__ == "__main__":
    sample_query = "How do I define path parameters in FastAPI?"
    for idx, hit in enumerate(retrieve(sample_query), start=1):
        print(f"[{idx}] score={hit['score']} | {hit['source']} ({hit['heading']})")
        print(hit["text"][:200], "...\n")
