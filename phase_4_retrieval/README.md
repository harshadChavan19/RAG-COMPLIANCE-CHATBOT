# Phase 4 — Retrieval

**Status:** Completed  
**Depends on:** Phase 3  
**Feeds into:** Phase 5, Phase 8

## Purpose

Retrieves the most relevant compliance document chunks for a user query from the Chroma vector database. Supports multi-tenant isolation, metadata filtering (jurisdiction and compliance domains), and structured outputs.

## Folder Layout

```
phase_4_retrieval/
├── DECISIONS.md      # Architecture and design decisions
├── README.md         # Documentation
├── __init__.py       # Package exports
└── retriever.py      # ComplianceRetriever implementation
```

## Pipeline

1. **Query Embedding**: The retriever embeds the input query using the configured embedding model via `BaseEmbedder`.
2. **Metadata Filtering**: If `jurisdiction` or `compliance_domains` are provided, the retriever constructs a Chroma-compatible `$and` operator filtering block.
3. **Chroma Query**: Queries the tenant-specific collection in Chroma with the query embedding, requesting the top-K matches.
4. **Structured Mapping**: Maps the database response to a list of `ChunkRecord` objects, preserving metadata and compliance domain enums.

## Input

- `query` (str): The search query.
- `tenant_id` (str): Tenant ID for collection isolation.
- `top_k` (int, optional): Number of chunks to retrieve.
- `jurisdiction` (str, optional): Country or jurisdiction filter (e.g., "US").
- `compliance_domains` (list[ComplianceDomain], optional): Specific domains to filter by (e.g., ESG, privacy).

## Output

```python
RetrievalResult(
    chunks: list[ChunkRecord],
    scores: list[float],
    run_id: str
)
```
