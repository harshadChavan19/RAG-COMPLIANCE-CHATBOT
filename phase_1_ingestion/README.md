# Phase 1 — Ingestion

**Status:** Complete  
**Depends on:** Phase 0  
**Feeds into:** Phase 2

## Purpose

Discover and load compliance documents from configured sources for a supply chain tenant.

## Folder Layout

```
phase_1_ingestion/
├── sources/              # Source adapters (local filesystem)
│   └── local.py          # Local directory scanner + copier
├── setup_demo_data.py    # Generate sample compliance documents
├── DECISIONS.md          # Architecture decisions
├── README.md
└── run.py                # CLI entry point
```

## Supported Sources (Planned)

- Local filesystem / network share
- S3 / Azure Blob
- SharePoint / Confluence
- Regulatory API feeds (sanctions, trade updates)

## Input

- Tenant config: source paths, file patterns, compliance domains

## Output

- Raw files → `data/raw/{tenant_id}/`
- Manifest → `data/manifests/ingestion_{run_id}.json`

## Manifest Fields

```json
{
  "run_id": "ing_...",
  "tenant_id": "acme_supply_co",
  "documents": [
    {
      "document_id": "doc_...",
      "source_path": "...",
      "content_hash": "sha256:...",
      "compliance_domain": "trade",
      "ingested_at": "ISO8601"
    }
  ]
}
```
