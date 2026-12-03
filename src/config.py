import os
from pathlib import Path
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
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.1-8b-instant")


def get_groq_api_key() -> str:
    """Return the Groq API key from environment variables or raise a clear error."""
    api_key = os.getenv("GROQ_API_KEY", "").strip()
    if not api_key or api_key == "your_groq_api_key_here":
        raise ValueError(
            "GROQ_API_KEY is missing. Add your real key to the .env file."
        )
    return api_key
