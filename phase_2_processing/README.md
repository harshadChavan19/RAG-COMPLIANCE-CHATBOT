# Phase 2 — Processing

**Status:** Complete  
**Depends on:** Phase 1  
**Feeds into:** Phase 3

## Purpose

Parse raw documents, normalize text, chunk for retrieval, and enrich with supply-chain compliance metadata.

## Folder Layout

```
phase_2_processing/
├── parsers.py        # PDF, DOCX, TXT, CSV parsers
├── chunkers.py       # Recursive character chunking
├── enrichers.py      # Metadata extraction (jurisdiction, domain, dates)
├── DECISIONS.md      # Architecture decisions
├── README.md
└── run.py            # CLI entry point
```

## Metadata Enrichment

| Field | Examples |
|-------|----------|
| `compliance_domain` | trade, ESG, privacy, safety, sanctions |
| `jurisdiction` | US, EU, UK, APAC |
| `document_type` | regulation, policy, SOP, audit_report |
| `effective_date` | ISO date |
| `supplier_id` | Optional link to supplier record |

## Input

- Raw files from `data/raw/{tenant_id}/`
- Ingestion manifest from Phase 1

## Output

- `data/processed/{tenant_id}/chunks_{run_id}.jsonl`
- Processing manifest with chunk_id → document_id mapping
