from src.config import TOP_K
from src.generator import generate_answer
from src.retriever import retrieve


def ask(
    query: str,
    top_k: int = TOP_K,
    category: str | None = None,
) -> dict:
    """Run the full Naive RAG pipeline: retrieve relevant chunks, then generate an answer."""
    chunks = retrieve(query=query, top_k=top_k, category=category)
    answer = generate_answer(query=query, chunks=chunks)

    # Keep unique source file paths in the order they appeared
    sources = list(dict.fromkeys(chunk["source"] for chunk in chunks))

    return {
        "query": query,
        "answer": answer,
        "sources": sources,
        "chunks": chunks,
    }


def chat() -> None:
    """Start a simple terminal loop to ask questions about the FastAPI docs."""
    print("FastAPI Naive RAG ready! Type 'exit' or 'quit' to stop.\n")
    while True:
        try:
            query = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            break

        if not query:
            continue
        if query.lower() in {"exit", "quit"}:
            print("Goodbye!")
            break

        result = ask(query)
        print(f"\nAssistant:\n{result['answer']}\n")
        if result["sources"]:
            print("Sources:", ", ".join(result["sources"]))
        print("-" * 50)


if __name__ == "__main__":
    chat()
