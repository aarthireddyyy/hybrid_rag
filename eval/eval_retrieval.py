import argparse
import json
from functools import partial
from math import log2
from pathlib import Path
from typing import Callable

from src.config import BASE_DIR, TOP_K
from src.retriever import retrieve, retrieve_hybrid

GOLDEN_PATH = BASE_DIR / "eval" / "golden.jsonl"

RETRIEVERS: dict[str, Callable[..., list[dict]]] = {
    "dense": retrieve,
    "hybrid": partial(retrieve_hybrid, rerank=False),
    "hybrid_ce": retrieve_hybrid,
}


def load_golden(path: Path = GOLDEN_PATH) -> list[dict]:
    """Load test cases from golden.jsonl."""
    rows: list[dict] = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


# All metrics take:
#   ranked   - unique source files in rank order (top-K chunks, duplicates removed)
#   expected - set of relevant source files
#   match    - "all": every expected file is needed; "any": one expected file is enough


# ---------------------------------------------------------------------------
# 1. HIT RATE @ K
# "Did we find AT LEAST ONE right file in the top K chunks?" -> 1.0 or 0.0
# ---------------------------------------------------------------------------
def hit_rate_at_k(ranked: list[str], expected: set[str], match: str) -> float:
    return 1.0 if any(src in expected for src in ranked) else 0.0


# ---------------------------------------------------------------------------
# 2. RECALL @ K
# "Out of the expected files, what fraction did we find?" ("any" rows: same as hit)
# ---------------------------------------------------------------------------
def recall_at_k(ranked: list[str], expected: set[str], match: str) -> float:
    if match == "any":
        return hit_rate_at_k(ranked, expected, match)
    return len(set(ranked) & expected) / len(expected)


# ---------------------------------------------------------------------------
# 3. MRR (Mean Reciprocal Rank) @ K
# "How close to #1 was the FIRST right file?" (1st=1.0, 2nd=0.5, 3rd=0.33...)
# ---------------------------------------------------------------------------
def reciprocal_rank_at_k(ranked: list[str], expected: set[str], match: str) -> float:
    for rank, src in enumerate(ranked, start=1):
        if src in expected:
            return 1.0 / rank
    return 0.0


# ---------------------------------------------------------------------------
# 4. nDCG @ K (binary relevance, file-level)
# "Are the relevant files ranked near the top?" Rewards good ordering (reranking).
# ---------------------------------------------------------------------------
def ndcg_at_k(ranked: list[str], expected: set[str], match: str) -> float:
    gains = [src in expected for src in ranked]
    if match == "any":
        # Only the first relevant file earns credit; extra alternatives add nothing
        first = gains.index(True) if True in gains else -1
        gains = [i == first for i in range(len(gains))]
        n_ideal = 1
    else:
        # ponytail: assumes len(expected) <= K (max is 3, K=5); cap at K if that changes
        n_ideal = len(expected)
    dcg = sum(g / log2(i + 2) for i, g in enumerate(gains))
    idcg = sum(1 / log2(i + 2) for i in range(n_ideal))
    return dcg / idcg


METRICS: dict[str, Callable[[list[str], set[str], str], float]] = {
    "hit_rate": hit_rate_at_k,
    "recall": recall_at_k,
    "mrr": reciprocal_rank_at_k,
    "ndcg": ndcg_at_k,
}


def run_retrieval(rows: list[dict], top_k: int, retriever_fn: Callable[..., list[dict]]) -> list[dict]:
    """Run the chosen retriever once per query and attach hits so all metrics reuse them."""
    evaluated: list[dict] = []
    for row in rows:
        hits = retriever_fn(query=row["query"], top_k=top_k)
        evaluated.append({**row, "hits": hits})
    return evaluated


def evaluate_metric(evaluated: list[dict], metric_name: str, top_k: int, retriever: str) -> None:
    """Compute and print one retrieval metric overall, by query type, and its misses."""
    metric_fn = METRICS[metric_name]
    positive_rows = [r for r in evaluated if r["expected_sources"]]

    by_type: dict[str, list[float]] = {}
    misses: list[dict] = []

    for row in positive_rows:
        ranked = list(dict.fromkeys(h["source"] for h in row["hits"]))
        score = metric_fn(ranked, set(row["expected_sources"]), row.get("match", "all"))
        by_type.setdefault(row["type"], []).append(score)

        if score < 1.0:
            misses.append(
                {
                    "id": row["id"],
                    "type": row["type"],
                    "score": score,
                    "query": row["query"],
                    "expected": row["expected_sources"],
                    "got": ranked,
                }
            )

    all_scores = [s for scores in by_type.values() for s in scores]
    overall = sum(all_scores) / len(all_scores)

    print(f"\n=== {metric_name.upper()} @ {top_k} ({retriever}) ===")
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


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate Naive RAG retrieval one metric at a time.")
    parser.add_argument(
        "--metric",
        choices=[*METRICS.keys(), "all"],
        default="hit_rate",
        help="Which parameter to evaluate (default: hit_rate).",
    )
    parser.add_argument("--k", type=int, default=TOP_K, help=f"Top K chunks to retrieve (default: {TOP_K}).")
    parser.add_argument(
        "--retriever",
        choices=RETRIEVERS.keys(),
        default="dense",
        help="dense | hybrid (BM25+dense RRF) | hybrid_ce (RRF + cross-encoder rerank). Default: dense.",
    )
    args = parser.parse_args()

    rows = load_golden()
    evaluated = run_retrieval(rows, top_k=args.k, retriever_fn=RETRIEVERS[args.retriever])

    if args.metric == "all":
        for name in METRICS:
            evaluate_metric(evaluated, name, args.k, args.retriever)
    else:
        evaluate_metric(evaluated, args.metric, args.k, args.retriever)


if __name__ == "__main__":
    main()
