# Phase 2 Processing — Architecture Decisions

This document explains **why** each choice in the Phase 2 Processing pipeline was made and **what alternatives** exist.

---

## 1. File Parsers selection

### Decision
- **Plain Text / MD:** Read file directly using Python's `Path.read_text`.
- **PDF:** PyMuPDF (`fitz`).
- **DOCX:** `python-docx`.
- **CSV:** Native `csv` module.

### Why
- PyMuPDF is extremely fast, lightweight, and tracks page numbers natively, which is critical for compliance citations.
- `python-docx` is the standard Python package for word docs.
- Tabular data (CSV) needs distinct handling: treating every row as a semantically complete text block (e.g. `Key: Value | Key: Value`) ensures structured lists like supplier registries are fully searchable at row-level.

---

## 2. Text Chunker: Recursive Character Chunking

### Decision
- Chunk text by splitting recursively on custom separators (double newlines, single newlines, spaces) to respect paragraphs and sentence boundaries.
- Respect `settings.chunk_size` and `settings.chunk_overlap`.

### Why
- Fixed-size character splitters can break words or mid-sentence, destroying the semantic meaning.
- Recursive character splitting keeps related sentences together in a single chunk.

---

## 3. Metadata Enrichment Strategy

### Decision
- Parse YAML front-matter first. Many documents include structured header keys like `title`, `document_type`, `effective_date`, `expiry_date`. Extract them, enrich the chunk's metadata, and strip the front-matter from the chunk text to keep the index clean.
- Fall back to regex parsing for date signatures (`YYYY-MM-DD` or text dates) and search for `sup_\w+` to tag supplier identifiers.

### Why
- Compliance questions are highly metadata-driven (e.g., "Show policies effective after 2025" or "Is this document expired?"). Structuring dates and classifications at ingestion-time is critical for metadata filter accuracy in the retrieval phase.
