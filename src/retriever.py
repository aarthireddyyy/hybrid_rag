from functools import lru_cache

# pyrefly: ignore[missing-import]
import chromadb
# pyrefly: ignore[missing-import]
from fastembed import TextEmbedding

from src.config import (
    BGE_QUERY_PREFIX,
    COLLECTION_NAME,
    EMBEDDING_MODEL_NAME,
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

    documents = results["documents"][0]
    metadatas = results["metadatas"][0]
    distances = results["distances"][0]

    hits: list[dict] = []
    for doc, meta, dist in zip(documents, metadatas, distances):
        hits.append(
            {
                "text": doc,
                "source": meta.get("source", "unknown"),
                "category": meta.get("category", "unknown"),
                "heading": meta.get("heading", ""),
                "score": round(1.0 - dist, 4),  # Convert cosine distance to similarity
            }
        )

    return hits


if __name__ == "__main__":
    sample_query = "How do I define path parameters in FastAPI?"
    for idx, hit in enumerate(retrieve(sample_query), start=1):
        print(f"[{idx}] score={hit['score']} | {hit['source']} ({hit['heading']})")
        print(hit["text"][:200], "...\n")
