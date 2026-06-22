# RAG Compliance Chatbot

A phase-wise, auditable RAG chatbot for **supply chain compliance** — regulations, policies, trade, ESG, sanctions, and supplier governance.

## Architecture

See **[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)** for the full phase-wise design, guardrails, and telemetry model.

## Repository Structure

```
RAG-COMPLIANCE-CHATBOT/
├── docs/                          # Architecture & design docs
├── phase_0_foundation/            # Config, schemas, shared utilities
├── phase_1_ingestion/             # Document loading & manifests
├── phase_2_processing/            # Parse, chunk, metadata enrichment
├── phase_3_indexing/              # Embeddings & vector store
├── phase_4_retrieval/               # Hybrid search & reranking
├── phase_5_generation/            # LLM prompt & answer generation
├── phase_6_input_guardrails/      # Input validation & sanitization
├── phase_7_output_guardrails/     # Output validation & safety
├── phase_8_orchestration/         # Chat API & pipeline wiring
├── phase_9_telemetry/             # Logs, metrics, traces, audit
├── phase_10_evaluation/           # RAG & guardrail test suites
├── phase_11_deployment/           # Streamlit UI & Local App
├── data/                          # Runtime data (gitignored)
│   ├── raw/
│   ├── processed/
│   └── manifests/
└── tests/                         # Cross-phase integration tests
```

Each phase folder contains a `README.md` describing inputs, outputs, and trace-back IDs.

## Quick Start

**Phase 0 is implemented.** See [phase_0_foundation/README.md](phase_0_foundation/README.md).

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy phase_0_foundation\config\.env.example .env
python -m phase_0_foundation.bootstrap
pytest tests/test_phase_0_foundation.py -v
```

**Stack (free tier):** Gemini or Grok for LLM · local sentence-transformers for embeddings · Chroma for vectors · Streamlit for frontend (later).

## Trace-Back

Every request produces a `run_id` and `correlation_id`. Audit logs in `data/manifests/` and telemetry in Phase 9 link:

**User answer → chunks cited → source documents → ingestion manifest**
