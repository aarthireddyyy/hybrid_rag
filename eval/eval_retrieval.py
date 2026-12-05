import argparse
import json
from pathlib import Path
from typing import Callable

from src.config import BASE_DIR, TOP_K
from src.retriever import retrieve

GOLDEN_PATH = BASE_DIR / "eval" / "golden.jsonl"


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
# 1. HIT RATE @ K
# "Did we find AT LEAST ONE right file in the top K chunks?" -> 1.0 or 0.0
# ---------------------------------------------------------------------------
def hit_rate_at_k(retrieved_sources: list[str], expected_sources: list[str]) -> float:
    expected = set(expected_sources)
    return 1.0 if any(src in expected for src in retrieved_sources) else 0.0


# ---------------------------------------------------------------------------
# 2. RECALL @ K
# "Out of ALL the expected files, what fraction did we find in the top K?"
# ---------------------------------------------------------------------------
def recall_at_k(retrieved_sources: list[str], expected_sources: list[str]) -> float:
    expected = set(expected_sources)
    found = set(retrieved_sources) & expected
    return len(found) / len(expected)


# ---------------------------------------------------------------------------
# 3. MRR (Mean Reciprocal Rank) @ K
# "How close to #1 was the FIRST right file?" (1st=1.0, 2nd=0.5, 3rd=0.33...)
# ---------------------------------------------------------------------------
def reciprocal_rank_at_k(retrieved_sources: list[str], expected_sources: list[str]) -> float:
    expected = set(expected_sources)
    for rank, src in enumerate(retrieved_sources, start=1):
        if src in expected:
            return 1.0 / rank
    return 0.0


# ---------------------------------------------------------------------------
# 4. PRECISION @ K (chunk-level)
# "Out of the K chunks returned, how many actually came from expected files?"
# ---------------------------------------------------------------------------
def precision_at_k(retrieved_sources: list[str], expected_sources: list[str]) -> float:
    if not retrieved_sources:
        return 0.0
    expected = set(expected_sources)
    relevant_chunks = sum(1 for src in retrieved_sources if src in expected)
    return relevant_chunks / len(retrieved_sources)


METRICS: dict[str, Callable[[list[str], list[str]], float]] = {
    "hit_rate": hit_rate_at_k,
    "recall": recall_at_k,
    "mrr": reciprocal_rank_at_k,
    "precision": precision_at_k,
}


def run_retrieval(rows: list[dict], top_k: int) -> list[dict]:
    """Run retrieve() once per query and attach hits so all metrics reuse them."""
    evaluated: list[dict] = []
    for row in rows:
        hits = retrieve(query=row["query"], top_k=top_k)
        evaluated.append({**row, "hits": hits})
    return evaluated


def evaluate_metric(evaluated: list[dict], metric_name: str, top_k: int) -> None:
    """Compute and print one retrieval metric overall, by query type, and its misses."""
    metric_fn = METRICS[metric_name]
    positive_rows = [r for r in evaluated if r["expected_sources"]]

    by_type: dict[str, list[float]] = {}
    misses: list[dict] = []

    for row in positive_rows:
        retrieved_sources = [h["source"] for h in row["hits"]]
        score = metric_fn(retrieved_sources, row["expected_sources"])
        by_type.setdefault(row["type"], []).append(score)

        if score < 1.0:
            misses.append(
                {
                    "id": row["id"],
                    "type": row["type"],
                    "score": score,
                    "query": row["query"],
                    "expected": row["expected_sources"],
                    "got": list(dict.fromkeys(retrieved_sources)),
                }
            )

    all_scores = [s for scores in by_type.values() for s in scores]
    overall = sum(all_scores) / len(all_scores)

    print(f"\n=== {metric_name.upper()} @ {top_k} ===")
    print(f"Overall ({len(all_scores)} queries): {overall:.3f}")
    for qtype, scores in by_type.items():
        avg = sum(scores) / len(scores)
        print(f"  - {qtype:<8} ({len(scores):>2} queries): {avg:.3f}")

    if misses:
        print(f"\nNon-perfect cases ({len(misses)}):")
        for m in misses[:10]:
            print(f"  [{m['id']}] ({m['type']}) {metric_name}={m['score']:.2f} | {m['query']}")
            print(f"      expected: {m['expected']}")
            print(f"      got:      {m['got']}")


def evaluate_score_gap(evaluated: list[dict], top_k: int) -> None:
    """Check whether real FastAPI questions get higher similarity scores than out-of-scope ones."""
    pos_top1 = [r["hits"][0]["score"] for r in evaluated if r["expected_sources"] and r["hits"]]
    neg_top1 = [r["hits"][0]["score"] for r in evaluated if not r["expected_sources"] and r["hits"]]

    print(f"\n=== SCORE GAP @ {top_k} (Top-1 Cosine Similarity) ===")
    print(f"Positive queries ({len(pos_top1)}): avg={sum(pos_top1)/len(pos_top1):.3f}, min={min(pos_top1):.3f}, max={max(pos_top1):.3f}")
    print(f"Negative queries ({len(neg_top1)}): avg={sum(neg_top1)/len(neg_top1):.3f}, min={min(neg_top1):.3f}, max={max(neg_top1):.3f}")

    gap = (sum(pos_top1) / len(pos_top1)) - (sum(neg_top1) / len(neg_top1))
    print(f"Average separation gap: {gap:+.3f}")
    for r in evaluated:
        if not r["expected_sources"]:
            top = r["hits"][0]
            print(f"  [{r['id']}] score={top['score']:.3f} ({top['source']}) | {r['query']}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate Naive RAG retrieval one metric at a time.")
    parser.add_argument(
        "--metric",
        choices=[*METRICS.keys(), "score_gap", "all"],
        default="hit_rate",
        help="Which parameter to evaluate (default: hit_rate).",
    )
    parser.add_argument("--k", type=int, default=TOP_K, help=f"Top K chunks to retrieve (default: {TOP_K}).")
    args = parser.parse_args()

    rows = load_golden()
    evaluated = run_retrieval(rows, top_k=args.k)

    if args.metric == "all":
        for name in METRICS:
            evaluate_metric(evaluated, name, args.k)
        evaluate_score_gap(evaluated, args.k)
    elif args.metric == "score_gap":
        evaluate_score_gap(evaluated, args.k)
    else:
        evaluate_metric(evaluated, args.metric, args.k)


if __name__ == "__main__":
    main()
