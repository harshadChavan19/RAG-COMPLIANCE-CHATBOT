# Phase 3 — Indexing

**Status:** Complete  
**Depends on:** Phase 2  
**Feeds into:** Phase 4

## Purpose

Generate embeddings and upsert chunks into the vector store with filterable metadata.

## Folder Layout

```
phase_3_indexing/
├── embedders.py      # Embedding model wrappers (local + Gemini)
├── chroma_store.py   # Chroma DB persistent vector store adapter
├── DECISIONS.md      # Architecture decisions
├── README.md
└── run.py            # CLI entry point
```

## Input

- Processed chunks JSONL from Phase 2

## Output

- Vector index (tenant-scoped collection)
- `data/manifests/index_{run_id}.json`

## Index Metadata (Filterable)

- `tenant_id`, `compliance_domain`, `jurisdiction`
- `document_type`, `effective_date`, `document_id`, `chunk_id`
