from functools import lru_cache

# pyrefly: ignore[missing-import]
from groq import Groq

from src.config import GROQ_MODEL, get_groq_api_key

SYSTEM_PROMPT = """You are a helpful FastAPI documentation assistant.
Answer the user's question using ONLY the provided documentation context.
- Be concise, accurate, and include short code examples when present in the context.
- Mention the source file paths (e.g., tutorial/path-params.md) you relied on.
- If the answer is not in the provided context, clearly say you don't have enough information in the retrieved docs rather than guessing."""


@lru_cache(maxsize=1)
def _get_groq_client() -> Groq:
    """Create and cache a single Groq API client."""
    return Groq(api_key=get_groq_api_key())


def format_context(chunks: list[dict]) -> str:
    """Turn retrieved chunk dictionaries into a numbered, readable text block for the LLM."""
    blocks: list[str] = []
    for idx, chunk in enumerate(chunks, start=1):
        source = chunk.get("source", "unknown")
        heading = chunk.get("heading", "")
        text = chunk.get("text", "").strip()
        header = f"[{idx}] Source: {source}" + (f" | Section: {heading}" if heading else "")
        blocks.append(f"{header}\n{text}")
    return "\n\n---\n\n".join(blocks)


def generate_answer(
    query: str,
    chunks: list[dict],
    model: str = GROQ_MODEL,
    temperature: float = 0.2,
) -> str:
    """Send the retrieved FastAPI chunks and user question to Groq and return the answer."""
    if not chunks:
        return "I couldn't find any relevant FastAPI documentation chunks to answer that."

    context_text = format_context(chunks)
    user_prompt = (
        f"Documentation Context:\n{context_text}\n\n"
        f"Question: {query}\n\n"
        "Answer:"
    )

    client = _get_groq_client()
    response = client.chat.completions.create(
        model=model,
        temperature=temperature,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
    )
    return (response.choices[0].message.content or "").strip()
