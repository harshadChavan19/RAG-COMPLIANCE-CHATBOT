# Phase 0 — Architecture Decisions

This document explains **why** each foundation choice was made and **what alternatives** exist.

---

## 1. LLM: Gemini (default) + Grok (optional)

### Decision
- **Default:** Google Gemini (`gemini-2.0-flash`) via [Google AI Studio](https://aistudio.google.com/apikey) free API key.
- **Alternative in-repo:** xAI Grok via OpenAI-compatible REST API.
- **Switch mechanism:** `LLM_PROVIDER=gemini|grok` in `.env`.

### Why
- Both offer **free-tier API access** suitable for development and demos.
- Gemini free tier is stable, well-documented, and handles long compliance documents.
- Provider abstraction (`providers/base.py`) keeps Phase 5 generation decoupled.

### Other ways
| Option | Pros | Cons |
|--------|------|------|
| **Ollama (local)** | Fully offline, no API key | Needs GPU/RAM; slower on CPU |
| **OpenAI GPT-4o-mini** | Strong quality | Paid after free credits |
| **Azure OpenAI** | Enterprise compliance | Billing, setup overhead |
| **LangChain ChatModel** | Rich ecosystem | Heavy dependency; vendor lock-in |
| **Single provider only** | Simpler | No A/B testing between Gemini/Grok |

---

## 2. Embeddings: Local sentence-transformers (default)

### Decision
- **Default:** `all-MiniLM-L6-v2` via `sentence-transformers` running **locally**.
- **Optional:** Gemini `text-embedding-004` when `EMBEDDING_PROVIDER=gemini`.

### Why
- Indexing thousands of compliance chunks costs **$0** with local embeddings.
- No rate limits during bulk ingestion (Phase 1–3 offline pipeline).
- `all-MiniLM-L6-v2` is lightweight (~80MB) and good enough for semantic search MVP.

### Other ways
| Option | Pros | Cons |
|--------|------|------|
| **Gemini embeddings API** | No local compute | Rate limits; API cost at scale |
| **OpenAI text-embedding-3** | High quality | Paid |
| **BGE / E5 larger models** | Better retrieval | Slower, more RAM |
| **BM25 only (no vectors)** | Zero ML deps | Weak on paraphrased compliance questions |

---

## 3. Vector Store: Chroma (embedded, local)

### Decision
- **Chroma** in persistent local mode (`data/chroma/`).
- One collection per tenant: `compliance_{tenant_id}`.

### Why
- **Free**, no server process required for development.
- Native metadata filtering (jurisdiction, compliance_domain) for supply-chain scoping.
- Easy migration path to Chroma server or Pinecone later.

### Other ways
| Option | Pros | Cons |
|--------|------|------|
| **FAISS** | Very fast | Weak metadata filtering story |
| **pgvector** | SQL + vectors together | Requires Postgres ops |
| **Qdrant / Pinecone** | Production scale | Hosted costs or infra |
| **In-memory only** | Simplest dev | Data lost on restart |

---

## 4. Configuration: pydantic-settings + YAML tenants

### Decision
- **Global settings:** `.env` + `config/settings.py` (typed, validated at startup).
- **Per-company profile:** `config/tenants/{tenant_id}.yaml`.

### Why
- Fail fast if API keys or paths are misconfigured.
- Compliance teams can edit tenant YAML (domains, jurisdictions) without touching Python.
- Clear separation: secrets in `.env`, business config in YAML.

### Other ways
| Option | Pros | Cons |
|--------|------|------|
| **Raw os.environ** | Minimal deps | No validation, typo-prone |
| **Database tenant config** | Dynamic multi-tenant | Overkill for Phase 0 |
| **JSON instead of YAML** | No PyYAML dep | Harder for non-devs to edit |
| **Single monolithic config.json** | One file | Doesn't scale per tenant |

---

## 5. Schemas: Pydantic models + JSON Schema contracts

### Decision
- **Runtime:** Pydantic v2 models in `schemas/models.py`.
- **Documentation / validation:** JSON Schema in `contracts/` for manifests and audit logs.

### Why
- Pydantic gives IDE autocomplete and runtime validation across phases.
- JSON Schema lets external tools (CI, auditors) validate manifests without Python.

### Other ways
| Option | Pros | Cons |
|--------|------|------|
| **Dataclasses only** | Lighter | No JSON Schema export |
| **Protobuf / Avro** | Strong versioning | Heavier toolchain |
| **Untyped dicts** | Fast to write | Breaks trace-back guarantees |

---

## 6. Logging: structlog

### Decision
- Structured logs with `run_id`, `phase`, `tenant_id` context fields.
- Console renderer in dev; JSON in staging/production.

### Why
- Phase 9 telemetry can ingest logs without custom regex parsers.
- Open-source, no paid observability platform required for MVP.

### Other ways
| Option | Pros | Cons |
|--------|------|------|
| **stdlib logging** | Built-in | Unstructured by default |
| **loguru** | Nice API | Extra dependency |
| **Datadog / Azure Monitor only** | Rich dashboards | Paid; overkill for Phase 0 |

---

## 7. Frontend: Streamlit (planned, not in Phase 0)

### Decision
- **Streamlit** for the chat UI instead of Phase 11 deployment (Docker/K8s) for now.

### Why
- Run locally with `streamlit run` — no container infra needed during build-out.
- Fast iteration for compliance stakeholders reviewing answers.

### Other ways
| Option | Pros | Cons |
|--------|------|------|
| **FastAPI + React** | Production-grade UI | More code, two stacks |
| **Gradio** | Similar to Streamlit | Less flexible layouts |
| **Chainlit** | Chat-native | Smaller ecosystem |

---

## 8. Deployment: Deferred (Phase 11)

### Decision
- Skip Docker/CI/CD until core RAG pipeline works.
- Streamlit + local Chroma is sufficient for development and demos.

### Why
- Avoids premature infra work before ingestion/retrieval quality is proven.

### When to revisit
- Multi-user access, SLA requirements, or production audit retention policies.

---

## 9. Trace-back IDs

### Decision
- Prefixed IDs with date + short UUID: `run_20250621_a1b2c3d4`.

### Why
- Human-readable in logs; sortable by date; globally unique suffix.
- Same generator used across all phases for consistent audit trails.

### Other ways
| Option | Pros | Cons |
|--------|------|------|
| **Pure UUID** | Standard | Hard to read in logs |
| **Snowflake IDs** | Ordered, distributed | Needs ID service |
| **Auto-increment DB ids** | Simple | Not portable across phases/files |
