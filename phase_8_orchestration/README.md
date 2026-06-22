# Phase 8 — Orchestration

**Status:** Complete  
**Depends on:** Phases 4, 5, 6, 7, 9  
**Feeds into:** Client applications

## Purpose

Wire the full chat pipeline (input guardrails, retrieval, generation, output guardrails) and expose HTTP API endpoints.

## Folder Layout

```
phase_8_orchestration/
├── __init__.py
├── api/
│   ├── __init__.py
│   ├── main.py
│   ├── middleware.py
│   └── routes.py
├── pipeline/
│   ├── __init__.py
│   └── chat_pipeline.py
├── run.py
├── DECISIONS.md
└── README.md
```

## Request Flow

```
POST /v1/chat
  → assign run_id, correlation_id
  → Phase 6: input guardrails
  → Phase 4: retrieval
  → Phase 5: generation
  → Phase 7: output guardrails
  → Phase 8: write audit log (to data/manifests/audit/{run_id}.json)
  → return ChatResponse
```

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| POST | `/v1/chat` | Synchronous chat |
| POST | `/v1/chat/stream` | SSE streaming |
| GET | `/v1/health` | Health check |
| GET | `/v1/trace/{run_id}` | Audit trace (admin) |

## Response Shape

```json
{
  "answer": "...",
  "citations": [{"chunk_id": "...", "source": "...", "page": 3}],
  "run_id": "run_...",
  "correlation_id": "corr_...",
  "guardrail_flags": []
}
```
