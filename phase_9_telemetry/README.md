# Phase 9 — Telemetry

**Status:** Complete  
**Depends on:** Phase 0  
**Used by:** All phases (especially Phase 8)

## Purpose

Structured logging, metrics, distributed tracing, and immutable audit logs for compliance trace-back.

## Folder Layout

```
phase_9_telemetry/
├── __init__.py
├── telemetry.py
├── DECISIONS.md
└── README.md
```

## Three Pillars

### 1. Logs (structlog JSON)

Logs are formatted cleanly in JSON format in non-development environments using structlog.

### 2. Metrics (Prometheus)

Exposed under `/v1/metrics`:
- `chat_requests_total`
- `guardrail_blocks_total`
- `retrieval_latency_seconds`
- `generation_latency_seconds`
- `pipeline_latency_seconds`
- `llm_tokens_total`

### 3. Traces

Span structures trace E2E pipelines and durations across pipeline stages.

## Audit Events (Immutable)

Written to `data/manifests/audit/{run_id}.json` upon run completion. Contains event hierarchies, secure query hashes, duration details, and metadata scopes.
