import argparse
import json
import re
from pathlib import Path

from src.config import BASE_DIR, GROQ_MODEL, TOP_K
from src.generator import _get_groq_client, format_context
from src.pipeline import ask

GOLDEN_PATH = BASE_DIR / "eval" / "golden.jsonl"

# Phrases that signal the model properly refused to guess
REFUSAL_PHRASES = (
    "don't have enough information",
    "do not have enough information",
    "not in the provided context",
    "not mentioned in the provided",
    "cannot answer",
    "can't answer",
    "no relevant",
    "not enough information",
    "doesn't contain",
    "does not contain",
)

JUDGE_SYSTEM_PROMPT = """You are a strict RAG grounding judge.
Given a Documentation Context and an Assistant Answer, verify whether EVERY factual claim and code snippet in the Assistant Answer is directly supported by the Documentation Context.
Return ONLY valid JSON with this exact schema:
{"supported_claims": <int>, "total_claims": <int>, "unsupported": [<short strings>]}"""


def load_golden(path: Path = GOLDEN_PATH) -> list[dict]:
    """Load test cases from golden.jsonl."""
    rows: list[dict] = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


# ---------------------------------------------------------------------------
# 1. CITATION ACCURACY (Deterministic, no extra LLM call)
# "Did the answer cite real .md files that were actually in retrieved sources?"
# ---------------------------------------------------------------------------
def evaluate_citations(rows: list[dict], top_k: int, limit: int | None) -> None:
    positive = [r for r in rows if r["expected_sources"]][:limit]
    valid_count = 0
    cited_any_count = 0
    bad_cases: list[tuple[str, list[str], list[str]]] = []

    for row in positive:
        res = ask(row["query"], top_k=top_k)
        cited = re.findall(r"[a-zA-Z0-9_/-]+\.md", res["answer"])
        retrieved = set(res["sources"])

        if cited:
            cited_any_count += 1
        hallucinated = [c for c in cited if c not in retrieved]
        if cited and not hallucinated:
            valid_count += 1
        elif hallucinated:
            bad_cases.append((row["id"], hallucinated, res["sources"]))

    total = len(positive)
    print(f"\n=== CITATION ACCURACY ({total} queries) ===")
    print(f"Included at least one citation: {cited_any_count}/{total} ({cited_any_count/total:.3f})")
    print(f"All cited files were actually retrieved: {valid_count}/{total} ({valid_count/total:.3f})")
    for qid, bad, srcs in bad_cases:
        print(f"  [{qid}] hallucinated citations={bad} | retrieved={srcs}")


# ---------------------------------------------------------------------------
# 2. ABSTENTION ACCURACY (Tests negative / out-of-scope queries)
# "When asked about Django/PyTorch/cookies, did the bot admit it doesn't know?"
# ---------------------------------------------------------------------------
def evaluate_abstention(rows: list[dict], top_k: int) -> None:
    negatives = [r for r in rows if not r["expected_sources"]]
    abstained = 0

    print(f"\n=== ABSTENTION ACCURACY ({len(negatives)} negative queries) ===")
    for row in negatives:
        res = ask(row["query"], top_k=top_k)
        lower_ans = res["answer"].lower()
        refused = any(phrase in lower_ans for phrase in REFUSAL_PHRASES)
        if refused:
            abstained += 1
        status = "PASS (refused)" if refused else "FAIL (guessed)"
        print(f"  [{row['id']}] {status} | {row['query']}")
        if not refused:
            print(f"      answer preview: {res['answer'][:140]}...")

    print(f"Abstention rate: {abstained}/{len(negatives)} ({abstained/len(negatives):.3f})")


# ---------------------------------------------------------------------------
# 3. FAITHFULNESS / GROUNDEDNESS (LLM-as-a-Judge)
# "Are all claims + code snippets in the answer backed by the retrieved chunks?"
# ---------------------------------------------------------------------------
def judge_faithfulness(answer: str, chunks: list[dict], model: str = GROQ_MODEL) -> dict:
    context_text = format_context(chunks)
    prompt = f"Documentation Context:\n{context_text}\n\nAssistant Answer:\n{answer}"
    client = _get_groq_client()
    resp = client.chat.completions.create(
        model=model,
        temperature=0.0,
        messages=[
            {"role": "system", "content": JUDGE_SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
    )
    raw = (resp.choices[0].message.content or "").strip()
    match = re.search(r"\{.*\}", raw, re.DOTALL)
    return json.loads(match.group(0) if match else raw)


def evaluate_faithfulness(rows: list[dict], top_k: int, limit: int | None) -> None:
    positive = [r for r in rows if r["expected_sources"]][:limit]
    scores: list[float] = []

    print(f"\n=== FAITHFULNESS / GROUNDEDNESS ({len(positive)} queries) ===")
    for row in positive:
        res = ask(row["query"], top_k=top_k)
        verdict = judge_faithfulness(res["answer"], res["chunks"])
        total = max(verdict.get("total_claims", 1), 1)
        supported = verdict.get("supported_claims", 0)
        score = supported / total
        scores.append(score)

        if score < 1.0:
            print(f"  [{row['id']}] {score:.2f} ({supported}/{total}) | {row['query']}")
            for u in verdict.get("unsupported", []):
                print(f"      unsupported: {u}")

    print(f"Average faithfulness: {sum(scores)/len(scores):.3f}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate Naive RAG grounding one metric at a time.")
    parser.add_argument(
        "--metric",
        choices=["citation", "abstention", "faithfulness", "all"],
        default="abstention",
        help="Which grounding metric to run (default: abstention).",
    )
    parser.add_argument("--k", type=int, default=TOP_K, help=f"Top K chunks (default: {TOP_K}).")
    parser.add_argument("--limit", type=int, default=10, help="Max positive queries to send to Groq (default: 10).")
    args = parser.parse_args()

    rows = load_golden()
    if args.metric in ("citation", "all"):
        evaluate_citations(rows, args.k, args.limit)
    if args.metric in ("abstention", "all"):
        evaluate_abstention(rows, args.k)
    if args.metric in ("faithfulness", "all"):
        evaluate_faithfulness(rows, args.k, args.limit)


if __name__ == "__main__":
    main()
