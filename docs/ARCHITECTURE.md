# RAG Compliance Chatbot — Phase-Wise Architecture

> **Domain:** Supply chain compliance (regulations, supplier policies, trade, ESG, sanctions, ISO, GDPR, SOX, customs, etc.)  
> **Goal:** Grounded, auditable answers with input/output guardrails and full telemetry for trace-back.

---

## High-Level Flow

```mermaid
flowchart TB
    subgraph P1["Phase 1 — Ingestion"]
        A[Compliance Documents] --> B[Ingestion Pipeline]
    end

    subgraph P2["Phase 2 — Processing"]
        B --> C[Parse & Normalize]
        C --> D[Chunk & Enrich Metadata]
    end

    subgraph P3["Phase 3 — Indexing"]
        D --> E[Embed]
        E --> F[(Vector Store)]
    end

    subgraph P8["Phase 8 — Chat Orchestration"]
        U[User Query] --> IG[Input Guardrails]
        IG -->|blocked| BR[Blocked Response]
        IG -->|allowed| R[Retrieval]
        R --> G[Generation]
        G --> OG[Output Guardrails]
        OG -->|blocked| BR2[Safe Fallback]
        OG -->|allowed| OUT[Final Answer + Citations]
    end

    F --> R

    subgraph P9["Phase 9 — Telemetry"]
        IG -.-> T[Traces / Metrics / Audit Logs]
        R -.-> T
        G -.-> T
        OG -.-> T
    end
```

---

## Design Principles

| Principle | Implementation |
|-----------|----------------|
| **Phase isolation** | Each phase lives in its own folder with a defined input/output contract |
| **Trace-back** | Every artifact carries `document_id`, `chunk_id`, `run_id`, `correlation_id` |
| **Compliance-first** | No answer without citations; block PII leakage and non-compliance advice |
| **Supply-chain agnostic** | Tenant/company config drives jurisdiction, standards, and document sets |
| **Observable by default** | Structured logs, OpenTelemetry spans, and audit events on every request |

---

## Phase Overview

| Phase | Folder | Responsibility | Key Outputs |
|-------|--------|----------------|-------------|
| 0 | `phase_0_foundation/` | Config, schemas, shared utils, tenant setup | Config files, shared types |
| 1 | `phase_1_ingestion/` | Load compliance docs from sources | Raw documents + ingestion manifest |
| 2 | `phase_2_processing/` | Parse, clean, chunk, metadata | Chunked JSON/Parquet |
| 3 | `phase_3_indexing/` | Embed + upsert to vector DB | Vector index + index manifest |
| 4 | `phase_4_retrieval/` | Hybrid search, filters, rerank | Ranked context chunks |
| 5 | `phase_5_generation/` | Prompt assembly + LLM call | Draft answer + citations |
| 6 | `phase_6_input_guardrails/` | Validate & sanitize user input | Allowed/blocked decision |
| 7 | `phase_7_output_guardrails/` | Validate LLM output before delivery | Safe answer or fallback |
| 8 | `phase_8_orchestration/` | End-to-end chat pipeline | API responses |
| 9 | `phase_9_telemetry/` | Logs, metrics, traces, audit | Observability data |
| 10 | `phase_10_evaluation/` | RAG quality & compliance tests | Eval reports |
| 11 | `phase_11_deployment/` | Streamlit frontend | Interactive Chat UI |

---

## Phase 0 — Foundation

**Purpose:** Shared contracts so every phase can be traced independently.

```
phase_0_foundation/
├── config/           # env, tenant, model, vector DB settings
├── schemas/          # Pydantic/dataclass models (Document, Chunk, Query, Response)
├── contracts/        # JSON Schema for inter-phase I/O
└── shared/           # logging helpers, IDs, constants
```

**Key schemas:**
- `DocumentRecord` — source path, hash, tenant_id, compliance_domain, effective_date
- `ChunkRecord` — chunk_id, document_id, text, metadata, embedding_ref
- `ChatRequest` — query, tenant_id, session_id, correlation_id
- `ChatResponse` — answer, citations[], guardrail_flags[], run_id

---

## Phase 1 — Ingestion

**Purpose:** Pull compliance knowledge from heterogeneous supply-chain sources.

**Supported source types (extensible):**
- PDF / DOCX / HTML (internal policies, SOPs)
- CSV / Excel (supplier lists, audit results)
- API feeds (sanctions lists, regulatory updates)
- SharePoint / S3 / local folders

**Pipeline steps:**
1. Discover documents per tenant config
2. Compute content hash (dedup)
3. Assign `document_id` and write ingestion manifest
4. Store raw files in `data/raw/{tenant_id}/`

**Trace-back artifact:** `manifests/ingestion_{run_id}.json`

---

## Phase 2 — Processing

**Purpose:** Transform raw docs into retrieval-ready chunks with rich metadata.

**Steps:**
1. **Parse** — extract text (PyMuPDF, Unstructured, etc.)
2. **Normalize** — clean headers, tables, legal numbering
3. **Chunk** — semantic or fixed-size with overlap; preserve section hierarchy
4. **Enrich metadata:**
   - `compliance_domain` (trade, ESG, privacy, safety, …)
   - `jurisdiction` (US, EU, UK, …)
   - `document_type` (regulation, policy, SOP, audit)
   - `effective_date`, `version`, `supplier_id` (if applicable)

**Output:** `data/processed/{tenant_id}/chunks_{run_id}.jsonl`

---

## Phase 3 — Indexing

**Purpose:** Embed chunks and persist in vector store with metadata filters.

**Steps:**
1. Batch embed via configured model (e.g., `all-MiniLM-L6-v2` local or Gemini `text-embedding-004`)
2. Upsert to vector DB (Chroma, Pinecone, pgvector, Qdrant)
3. Write index manifest linking `chunk_id` ↔ vector id

**Metadata indexes for supply-chain filters:**
- Tenant, jurisdiction, compliance_domain, document_type, date range

---

## Phase 4 — Retrieval

**Purpose:** Fetch the most relevant, compliant context for a query.

**Strategy (hybrid):**
1. Metadata pre-filter (tenant, jurisdiction, active docs only)
2. Dense vector search (top-k)
3. Optional BM25 / keyword search
4. Reciprocal Rank Fusion (RRF)
5. Cross-encoder rerank (top-n → top-5)

**Output:** `RetrievalResult[]` with scores, chunk_ids, source citations

---

## Phase 5 — Generation

**Purpose:** Produce grounded answers strictly from retrieved context.

**Prompt structure:**
- System: compliance assistant role, citation rules, "say I don't know" policy
- Context: numbered chunks with source metadata
- User: sanitized query

**Rules:**
- Every factual claim must map to a citation
- No legal advice disclaimer when jurisdiction-specific
- Refuse if context is insufficient

---

## Phase 6 — Input Guardrails

**Purpose:** Block malicious, off-topic, or sensitive inputs before retrieval.

| Check | Action |
|-------|--------|
| Prompt injection patterns | Block + log |
| PII in query (SSN, credit card) | Redact or block |
| Off-topic (non-compliance) | Redirect or block |
| Rate / length limits | Truncate or reject |
| Tenant authorization | Reject unauthorized scope |

**Implementation layers:**
1. Rule-based (regex, keyword lists)
2. Classifier (lightweight ML or LLM judge)
3. Optional: NeMo Guardrails / Guardrails AI / custom middleware

**Output:** `GuardrailDecision { allowed, reason, sanitized_query, flags[] }`

---

## Phase 7 — Output Guardrails

**Purpose:** Ensure LLM output is safe, accurate, and compliant before user delivery.

| Check | Action |
|-------|--------|
| Hallucination vs. context | Flag / regenerate / fallback |
| Citation validation | Every claim has valid chunk_id |
| PII leakage in response | Redact |
| Prohibited content | Block |
| Compliance disclaimer missing | Append required disclaimer |
| Confidence threshold | Escalate to human review |

**Output:** `GuardrailDecision { allowed, final_answer, flags[], citations_validated }`

---

## Phase 8 — Orchestration (Chat Pipeline)

**Purpose:** Wire all phases into a single request lifecycle.

```
Request → Input Guardrails → Retrieval → Generation → Output Guardrails → Response
                ↓ blocked                              ↓ blocked
            Safe rejection                         Safe fallback
```

**API surface:**
- `POST /v1/chat` — synchronous chat
- `POST /v1/chat/stream` — SSE streaming
- `GET /v1/health` — liveness
- `GET /v1/trace/{run_id}` — audit trace (admin)

**Session memory:** Optional short-term context; never bypass retrieval for compliance facts.

---

## Phase 9 — Telemetry

**Purpose:** Full observability for debugging, SLA, and regulatory audit.

**Three pillars:**

| Pillar | What to capture |
|--------|-----------------|
| **Logs** | Structured JSON: run_id, tenant_id, phase, duration_ms, guardrail_flags |
| **Metrics** | Latency p50/p95, retrieval hit rate, block rate, token usage |
| **Traces** | OpenTelemetry spans per phase (ingest → index → retrieve → generate) |

**Audit events (immutable):**
- Query received (hashed query for privacy)
- Guardrail decisions (input + output)
- Chunks retrieved (chunk_ids)
- Final response hash
- User/session/tenant identifiers

**Tools:** OpenTelemetry + Prometheus/Grafana + structured logging (or Azure App Insights, Datadog)

---

## Phase 10 — Evaluation

**Purpose:** Continuous quality assurance for supply-chain compliance RAG.

**Eval dimensions:**
- **Faithfulness** — answer grounded in context
- **Citation accuracy** — correct source mapping
- **Coverage** — key regulations represented in corpus
- **Guardrail effectiveness** — injection / PII test suites
- **Latency & cost** — regression thresholds

**Datasets:** Golden Q&A pairs per compliance domain (trade, ESG, privacy, …)

---

## Phase 11 — Streamlit UI & Local App

**Purpose:** Local interactive chat interface built with Streamlit.

- Streamlit Web App: Interactive UI for querying compliance documents, showing citations, and tracing guardrail decisions.
- Session Management: Store conversation state and session history.
- Local execution: Launch the entire application with `streamlit run phase_11_deployment/app.py`.

---

## Request Lifecycle (Trace-Back Example)

```
correlation_id:  corr_abc123
run_id:          run_xyz789
tenant_id:       acme_supply_co

1. [phase_8]      POST /v1/chat received
2. [phase_6]      input_guardrails: ALLOW (sanitized query)
3. [phase_4]      retrieval: 5 chunks [chunk_001, chunk_042, ...]
4. [phase_5]      generation: draft answer (847 tokens)
5. [phase_7]      output_guardrails: ALLOW (citations valid)
6. [phase_9]      audit_log written → logs/audit/run_xyz789.json
7. [phase_8]      response returned with citations
```

An auditor can follow: **response → run_id → chunks → document_id → source file + page**.

---

## Technology Recommendations (Flexible)

| Layer | Suggested options |
|-------|-------------------|
| Language | Python 3.11+ |
| Vector DB | Chroma (dev), pgvector or Pinecone (prod) |
| LLM | Gemini (default) / Grok (alternative) — free-tier API keys |
| Embeddings | sentence-transformers local (default) / Gemini API |
| Guardrails | Custom + Guardrails AI or NeMo Guardrails |
| Telemetry | OpenTelemetry, structlog, Prometheus |
| Orchestration | Custom pipeline (no framework lock-in) |
| UI | Streamlit (local & Streamlit Community Cloud) |

---

## Next Steps

1. Implement Phase 0 schemas and config loading
2. Build ingestion → processing → indexing offline pipeline
3. Implement orchestration with guardrails + telemetry wired in from day one
4. Add evaluation golden set for one compliance domain (e.g., trade compliance)
5. Run the interactive Streamlit UI locally via `streamlit run phase_11_deployment/app.py`
