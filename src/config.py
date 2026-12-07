import os
from pathlib import Path
# pyrefly: ignore[missing-import]
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

# Load secret keys and optional overrides from .env
load_dotenv(BASE_DIR / ".env")

# Paths
DATA_DIR = BASE_DIR / "data"
VECTORSTORE_DIR = BASE_DIR / "vectorstore"

# ChromaDB collection name
COLLECTION_NAME = "fastapi_docs"

# Embedding settings (FastEmbed + BGE small)
EMBEDDING_MODEL_NAME = "BAAI/bge-small-en-v1.5"
BGE_QUERY_PREFIX = "Represent this sentence for searching relevant passages: "

# Chunking settings (in characters)
CHUNK_SIZE = 900
CHUNK_OVERLAP = 150

# Retrieval & Generation settings
TOP_K = 5

# Hybrid retrieval settings
CANDIDATE_K = 20  # chunks fetched by dense and BM25 each, and sent to the reranker
RRF_K = 60  # Reciprocal Rank Fusion constant (standard value)
RERANKER_MODEL = "Xenova/ms-marco-MiniLM-L-6-v2"

GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")


def get_groq_api_key() -> str:
    """Return the Groq API key from environment variables or raise a clear error."""
    api_key = os.getenv("GROQ_API_KEY", "").strip()
    if not api_key:
        raise ValueError(
            "GROQ_API_KEY is missing. Add your real key to the .env file."
        )
    return api_key
