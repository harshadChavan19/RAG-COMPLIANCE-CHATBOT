# Phase 4 Retrieval — Architecture Decisions

This document explains **why** each choice in the Phase 4 Retrieval pipeline was made and **what alternatives** exist.

---

## 1. Retrieval Strategy: Dense Vector Top-K

### Decision
- **Strategy:** Start with a simple Top-K dense vector search using Euclidean Distance (L2) natively supported by Chroma.
- **Filtering:** Use Chroma's metadata `$eq` and `$in` operators to pre-filter chunks by `jurisdiction` or `compliance_domain`.

### Why
- Dense vector search is extremely fast and effective for semantic RAG queries.
- Pre-filtering by metadata (like restricting a query only to "US Trade" documents) prevents irrelevant chunks from surfacing, significantly increasing compliance safety.
- **Alternatives considered:** We considered Cross-Encoder reranking or Reciprocal Rank Fusion (hybrid keyword + vector). While those increase accuracy, they also add massive latency and compute costs. We are starting with simple Top-K to establish the baseline end-to-end pipeline.

---

## 2. Distance vs Similarity

### Decision
- Keep Chroma's default L2 distance metrics and pass them through to the Generation phase.

### Why
- Chroma returns distance scores. Normalizing them to strict `[0, 1]` similarity scores isn't strictly necessary for LLM grounding; the LLM cares about the *text* of the top-k chunks, not the float values, as long as they are sorted correctly (which Chroma does).
