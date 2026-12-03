import html
import re
from pathlib import Path

# pyrefly: ignore[missing-import]
import chromadb
# pyrefly: ignore[missing-import]
from fastembed import TextEmbedding

from src.config import (
    CHUNK_OVERLAP,
    CHUNK_SIZE,
    COLLECTION_NAME,
    DATA_DIR,
    EMBEDDING_MODEL_NAME,
    VECTORSTORE_DIR,
)


def clean_markdown(text: str) -> str:
    """Remove noisy MkDocs/HTML markup while keeping readable docs and code."""
    # Remove heading anchor tags like: # First Steps { #first-steps }
    text = re.sub(r"\s*\{\s*#[^}]+\}", "", text)

    # Remove missing external code include directives like: {* ../../docs_src/... *}
    text = re.sub(r"\{\*.*?\*\}", "", text)

    # Convert MkDocs admonition markers (/// tip, /// warning, ///) to clean labels
    text = re.sub(r"^///\s*(\w+).*$", lambda m: f"{m.group(1).upper()}:", text, flags=re.MULTILINE)
    text = re.sub(r"^///\s*$", "", text, flags=re.MULTILINE)

    # Strip HTML tags used inside terminal output blocks while keeping inner text
    text = re.sub(r"</?(?:div|span|font|b|u|i|code|pre)[^>]*>", "", text)

    # Unescape HTML entities like &apos; or &quot;
    text = html.unescape(text)

    # Collapse 3+ consecutive blank lines into 2
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def split_by_headings(text: str) -> list[tuple[str, str]]:
    """Split markdown into (heading, section_body) pairs, ignoring # inside code blocks."""
    sections: list[tuple[str, str]] = []
    current_heading = "Introduction"
    current_lines: list[str] = []
    in_code_block = False

    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("```"):
            in_code_block = not in_code_block

        # Only treat # / ## / ### as headings when not inside a code block
        if not in_code_block and re.match(r"^#{1,3}\s+", line):
            body = "\n".join(current_lines).strip()
            if body:
                sections.append((current_heading, body))
            current_heading = re.sub(r"^#{1,3}\s+", "", line).strip()
            current_lines = []
        else:
            current_lines.append(line)

    body = "\n".join(current_lines).strip()
    if body:
        sections.append((current_heading, body))

    return sections


def chunk_text(
    text: str,
    chunk_size: int = CHUNK_SIZE,
    overlap: int = CHUNK_OVERLAP,
) -> list[str]:
    """Split text into overlapping chunks, preferring clean paragraph/line/word breaks."""
    if len(text) <= chunk_size:
        return [text]

    chunks: list[str] = []
    start = 0
    text_len = len(text)

    while start < text_len:
        end = min(start + chunk_size, text_len)

        # If not at the very end, try to step back to a natural break point
        if end < text_len:
            for sep in ("\n\n", "\n", ". ", " "):
                split_pos = text.rfind(sep, start + chunk_size // 2, end)
                if split_pos != -1:
                    end = split_pos + len(sep)
                    break

        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)

        if end >= text_len:
            break

        # Move forward while keeping `overlap` characters of context
        start = max(end - overlap, start + 1)

    return chunks


def load_and_chunk_documents(data_dir: Path = DATA_DIR) -> list[dict]:
    """Load all .md files from data_dir, clean them, and return chunk records."""
    if not data_dir.exists():
        raise FileNotFoundError(f"Data directory not found: {data_dir}")

    records: list[dict] = []
    md_files = sorted(data_dir.rglob("*.md"))

    for file_path in md_files:
        raw_text = file_path.read_text(encoding="utf-8")
        cleaned = clean_markdown(raw_text)
        if not cleaned:
            continue

        rel_path = file_path.relative_to(data_dir).as_posix()
        category = rel_path.split("/")[0] if "/" in rel_path else "root"

        for sec_idx, (heading, body) in enumerate(split_by_headings(cleaned)):
            for chunk_idx, piece in enumerate(chunk_text(body)):
                # Include the heading so each chunk retains its topic context
                full_chunk = f"{heading}\n\n{piece}"
                records.append(
                    {
                        "id": f"{rel_path}::s{sec_idx}::c{chunk_idx}",
                        "text": full_chunk,
                        "metadata": {
                            "source": rel_path,
                            "category": category,
                            "heading": heading,
                        },
                    }
                )

    return records


def ingest() -> int:
    """Clean, chunk, embed, and store all FastAPI docs into ChromaDB."""
    print(f"Loading markdown files from {DATA_DIR}...")
    records = load_and_chunk_documents(DATA_DIR)
    print(f"Prepared {len(records)} chunks.")

    print(f"Loading embedding model: {EMBEDDING_MODEL_NAME}...")
    embedder = TextEmbedding(model_name=EMBEDDING_MODEL_NAME)

    VECTORSTORE_DIR.mkdir(parents=True, exist_ok=True)
    client = chromadb.PersistentClient(path=str(VECTORSTORE_DIR))

    # Rebuild collection cleanly so re-running ingest never leaves stale/duplicate chunks
    existing_names = [col.name for col in client.list_collections()]
    if COLLECTION_NAME in existing_names:
        client.delete_collection(name=COLLECTION_NAME)

    collection = client.create_collection(
        name=COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"},
    )

    batch_size = 64  # Small batch size keeps RAM usage light on laptops
    print("Embedding and storing chunks in ChromaDB...")
    for i in range(0, len(records), batch_size):
        batch = records[i : i + batch_size]
        texts = [item["text"] for item in batch]
        ids = [item["id"] for item in batch]
        metadatas = [item["metadata"] for item in batch]

        embeddings = [vec.tolist() for vec in embedder.embed(texts, batch_size=batch_size)]

        collection.add(
            ids=ids,
            documents=texts,
            embeddings=embeddings,
            metadatas=metadatas,
        )

    print(f"Done! Stored {len(records)} chunks in {VECTORSTORE_DIR}")
    return len(records)


if __name__ == "__main__":
    ingest()
