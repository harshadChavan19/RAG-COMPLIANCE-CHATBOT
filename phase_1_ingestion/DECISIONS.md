# Phase 1 Ingestion — Architecture Decisions

This document explains **why** each choice in the Phase 1 Ingestion pipeline was made and **what alternatives** exist.

---

## 1. Discovery Scope: Local Filesystem

### Decision
- **Default:** Recurse and scan configured local directories (`data/source_docs/{tenant_id}`) for a given tenant configuration.
- **Alternatives considered:** S3 bucket polling, SharePoint crawler, Database polling.

### Why
- Keeping it local avoids cloud costs, internet dependency, and credential management during development.
- A directory-based architecture maps cleanly to cloud mounts (e.g., AWS EFS or Azure Files) in production.

---

## 2. Ingestion Deduplication: SHA-256 Content Hashing

### Decision
- Calculate the SHA-256 hash of each discovered file before copying it.
- Skip copying if the file already exists in the raw directory with the same hash.

### Why
- Prevents redundant copying, storage, and processing downstream in Phase 2.
- Provides a clear verification point that the file content hasn't changed.

---

## 3. Metadata Inference (Compliance Domain & Jurisdiction)

### Decision
- **Domain:** Infer from folder path keywords (e.g. `policies`, `regulations`) or file name keywords (e.g. `esg`, `sanctions`, `waiver`).
- **Jurisdiction:** Parse uppercase parts in path or filename (e.g., `US`, `EU`, `UK`). Fall back to the tenant's primary jurisdiction.

### Why
- Provides an automated baseline classification during bulk imports when explicit structured metadata isn't available.
- Simplifies early development by routing files to the correct domain context.

---

## 4. Manifest Format: JSON Schema

### Decision
- Output is a single `ingestion_{run_id}.json` tracking all ingested documents, their raw paths, and hashes.

### Why
- Simple, portable, and easily human-readable.
- Pydantic models serialize/deserialize it natively.
- Fits the audit-trail requirement: a single `run_id` links the raw files directly to their ingestion metadata.
