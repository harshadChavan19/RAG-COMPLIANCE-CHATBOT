# Phase 3 Indexing — Architecture Decisions

This document explains **why** each choice in the Phase 3 Indexing pipeline was made and **what alternatives** exist.

---

## 1. Embedding Provider abstraction

### Decision
- **Local:** `sentence-transformers` using `all-MiniLM-L6-v2`.
- **API-based:** Google Gemini `text-embedding-004`.
- **Mechanism:** `BaseEmbedder` interface with factory routing based on `embedding_provider` setting.

### Why
- Keeping embeddings local allows infinite indexing during testing and development at **$0** API cost.
- Implementing an interface ensures we can seamlessly switch to high-performance cloud APIs (like Gemini's) for production runs by editing the `.env` configuration.

---

## 2. Vector DB: Chroma Persistent Local Mode

### Decision
- Chroma initialized using `PersistentClient(path=str(settings.chroma_persist_dir))`.
- Collections scoped per tenant: `compliance_{tenant_id}`.

### Why
- Fully local and runs embedded in-process, meaning no separate server/Docker dependencies.
- Scoping collections per tenant guarantees cryptographic/logical boundaries between client data, avoiding cross-tenant leaks.

---

## 3. Metadata Normalization

### Decision
- Flatten all incoming chunk metadata (e.g. converting `supplier_ids` lists into comma-separated strings) before saving in Chroma.

### Why
- Chroma DB restricts metadata values to primitive types (`str`, `int`, `float`, `bool`). Attempting to write lists or dicts raises validation errors.
