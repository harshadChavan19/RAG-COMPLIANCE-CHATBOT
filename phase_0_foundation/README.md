# Phase 0 — Foundation (IMPLEMENTED)

**Status:** Complete  
**Depends on:** —  
**Feeds into:** All phases

## What Was Built

| Component | Path | Purpose |
|-----------|------|---------|
| Settings | `config/settings.py` | Typed env config (pydantic-settings) |
| Tenant profiles | `config/tenants/*.yaml` | Per-company compliance scope |
| Schemas | `schemas/models.py` | Cross-phase Pydantic contracts |
| JSON contracts | `contracts/*.schema.json` | Manifest & audit validation |
| LLM providers | `providers/` | Gemini + Grok swap via `LLM_PROVIDER` |
| Shared utils | `shared/` | IDs, logging, hashing, exceptions |
| Bootstrap | `bootstrap.py` | Verify Phase 0 setup |

## Free Stack Decisions

See **[DECISIONS.md](DECISIONS.md)** for full rationale and alternatives.

| Layer | Choice | Why |
|-------|--------|-----|
| LLM | Gemini (default) or Grok | Free-tier API keys; switch via env |
| Embeddings | sentence-transformers (local) | Zero API cost for indexing |
| Vector DB | Chroma (embedded) | Free, local, metadata filters |
| Frontend | Streamlit (later) | No deployment needed for dev |
| Config | pydantic-settings + YAML tenants | Typed, editable by compliance teams |

## Quick Start

```powershell
# 1. Create virtual environment
python -m venv .venv
.venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Copy env template and add your free API key
copy phase_0_foundation\config\.env.example .env
# Edit .env — set GEMINI_API_KEY (or GROK_API_KEY + LLM_PROVIDER=grok)

# 4. Verify Phase 0 (no API call)
python -m phase_0_foundation.bootstrap

# 5. Optional — smoke-test LLM connectivity
python -m phase_0_foundation.bootstrap --check-llm

# 6. Run tests
pytest tests/test_phase_0_foundation.py -v
```

## Key Trace IDs

| Field | Generator | Example |
|-------|-----------|---------|
| `run_id` | `shared/ids.py` | `run_20250621_a1b2c3d4` |
| `correlation_id` | `shared/ids.py` | `corr_20250621_e5f6g7h8` |
| `document_id` | `shared/ids.py` | `doc_20250621_...` |
| `chunk_id` | `shared/ids.py` | `chunk_20250621_...` |

## Switching LLM Provider

```env
# Gemini (default)
LLM_PROVIDER=gemini
GEMINI_API_KEY=your_key

# Grok
LLM_PROVIDER=grok
GROK_API_KEY=your_key
```

No code changes in later phases — Phase 5 calls `get_llm_provider()`.
