# Hybrid RAG: FastAPI Documentation

Retrieval-augmented generation (RAG) system over the FastAPI documentation, with an evaluation harness comparing three retrieval strategies:

1. Dense vector search
2. Hybrid search (BM25 + dense, fused with Reciprocal Rank Fusion)
3. Hybrid search with cross-encoder reranking

## Overview

Dense embedding retrieval captures semantic similarity but handles exact tokens poorly: API parameter names, CLI flags, status codes and class names. Technical documentation depends heavily on such tokens. This project implements hybrid retrieval to address that gap and measures its effect against a dense-only baseline using a labeled query set and standard ranking metrics.

## Architecture

```
query ─┬─ Dense (BGE-small, ChromaDB) → top 20 ─┐
       └─ BM25 (rank-bm25)            → top 20 ─┴─ RRF (k=60) → top 20 → Cross-encoder → top 5 → LLM
```

| Component | Implementation |
|---|---|
| Corpus | 157 FastAPI documentation pages (Markdown) |
| Chunking | Heading-aware splitting, 900 characters, 150 overlap; 1,424 chunks |
| Embeddings | `BAAI/bge-small-en-v1.5` via FastEmbed |
| Vector store | ChromaDB (persistent, cosine distance) |
| Sparse retrieval | BM25Okapi over the same chunks as the vector store |
| Tokenizer (BM25) | Lowercased `[a-z0-9_]+` tokens; snake_case identifiers indexed whole and by part |
| Fusion | Reciprocal Rank Fusion, `score = Σ 1 / (60 + rank)` |
| Reranker | `Xenova/ms-marco-MiniLM-L-6-v2` cross-encoder via FastEmbed |
| Generation | Groq API (`openai/gpt-oss-20b`), context-only answers with source citations |

The BM25 index is built in memory from the ChromaDB collection at first use, so both retrievers search an identical chunk set.

## Evaluation Methodology

### Dataset

`eval/golden.jsonl` contains 43 labeled queries:

| Type | Count | Description |
|---|---|---|
| direct | 14 | Natural-language "how do I" questions answered by one page |
| symbol | 14 | Exact API identifiers, flags and status codes |
| multi | 9 | Questions requiring two pages |
| negative | 6 | Out-of-scope questions (excluded from retrieval metrics) |

Each query lists its expected source files and a `match` mode: `all` (every listed file is required) or `any` (one listed file is sufficient).

### Metrics

Relevance is judged per source file. Retrieved chunks are deduplicated by file, preserving rank order, before scoring.

| Metric | Definition |
|---|---|
| Hit rate@k | 1 if any expected file appears in the top k |
| Recall@k | Fraction of expected files retrieved (equal to hit rate for `any` queries) |
| MRR@k | Reciprocal rank of the first relevant file |
| nDCG@k | Binary-relevance discounted cumulative gain, normalized by the ideal ranking |

### Corrections Applied During Development

| Issue | Resolution |
|---|---|
| Multiple chunks from one file counted as multiple hits | Score over unique files |
| Precision counted chunks while recall counted files | Replaced precision with nDCG@k |
| Queries with alternative valid sources were penalized by recall | Added the `match` field |
| Unverified labels | Verified every expected file against the corpus |
| LLM judge was the same model as the generator | Removed grounding evaluation pending an independent judge |

## Results

Top-k = 5, 37 scored queries.

| Metric | Dense | Hybrid (RRF) | Hybrid + Reranker |
|---|---|---|---|
| Hit rate | 0.973 | 0.946 | 1.000 |
| Recall | 0.892 | 0.919 | 0.959 |
| MRR | 0.869 | 0.912 | 0.872 |
| nDCG | 0.835 | 0.896 | 0.869 |

Recall by query type:

| Type | Dense | Hybrid (RRF) | Hybrid + Reranker |
|---|---|---|---|
| direct | 1.000 | 0.929 | 1.000 |
| symbol | 0.929 | 0.929 | 1.000 |
| multi | 0.667 | 0.889 | 0.833 |

Observations:

- Hybrid retrieval improved multi-page recall from 0.667 to 0.889.
- BM25 corrected exact-token misses, e.g. `uvicorn --forwarded-allow-ips` moved from rank 3 to rank 1.
- The reranker achieved a hit rate of 1.000 but produced lower MRR and nDCG than RRF alone.

### Statistical Significance

Paired bootstrap (20,000 resamples) over per-query MRR:

| Comparison | Δ MRR | 95% CI | Wins / Losses |
|---|---|---|---|
| Hybrid vs Dense | +0.043 | [−0.043, +0.122] | 5 / 2 |
| Reranker vs Dense | +0.002 | [−0.090, +0.095] | 6 / 6 |
| Reranker vs Hybrid | −0.041 | [−0.117, +0.032] | 4 / 5 |

All confidence intervals include zero. 24 of 37 queries are scored perfectly by all three systems, leaving 13 informative queries. Based on the observed per-query variance, detecting a 0.03 MRR difference requires an estimated 230–350 queries. The current results should be read as directional, not conclusive.

## Limitations

- The evaluation set is small and near ceiling for dense retrieval.
- Relevance is binary and file-level; chunk-level relevance is not labeled.
- API reference pages in the corpus are mostly documentation-generator stubs and add retrieval noise.
- Retrieval settings (candidate depth, RRF constant, reranker model) have not been tuned on a separate development set.

## Roadmap

1. Expand the golden set to 120–150 queries with a development/test split.
2. Add paired bootstrap confidence intervals, per-query win/loss reporting and latency measurement to the evaluation script.
3. Exclude API reference stubs from ingestion and measure the effect.
4. Compare reranker models (`ms-marco-MiniLM-L-6-v2`, `bge-reranker-base`) on the development set.

## Setup

```bash
pip install -r requirements.txt
```

Create `.env` with `GROQ_API_KEY=<key>` (required for answer generation only).

## Usage

```bash
# Build the vector index
python -m src.ingest

# Interactive question answering
python -m src.pipeline

# Retrieval evaluation (no API key required)
python -m eval.eval_retrieval --metric all --retriever dense
python -m eval.eval_retrieval --metric all --retriever hybrid
python -m eval.eval_retrieval --metric all --retriever hybrid_ce
```

| Flag | Values | Default |
|---|---|---|
| `--metric` | `hit_rate`, `recall`, `mrr`, `ndcg`, `all` | `hit_rate` |
| `--retriever` | `dense`, `hybrid`, `hybrid_ce` | `dense` |
| `--k` | integer | `5` |

## Configuration

Defined in `src/config.py`:

| Setting | Value | Purpose |
|---|---|---|
| `CHUNK_SIZE` / `CHUNK_OVERLAP` | 900 / 150 | Chunking (characters) |
| `TOP_K` | 5 | Final results returned |
| `CANDIDATE_K` | 20 | Candidates per retriever and reranker input size |
| `RRF_K` | 60 | RRF smoothing constant |
| `RERANKER_MODEL` | `Xenova/ms-marco-MiniLM-L-6-v2` | Cross-encoder |
| `GROQ_MODEL` | `openai/gpt-oss-20b` (env override) | Generation model |

## Project Structure

```
data/                     FastAPI documentation (Markdown)
src/
  config.py               Paths and settings
  ingest.py               Cleaning, chunking, embedding, indexing
  retriever.py            Dense, BM25, hybrid (RRF) and reranked retrieval
  generator.py            Context-grounded answer generation
  pipeline.py             Retrieval + generation, terminal interface
eval/
  golden.jsonl            Labeled evaluation queries
  eval_retrieval.py       Retrieval metrics by query type and retriever
results/                  Saved evaluation outputs
```
