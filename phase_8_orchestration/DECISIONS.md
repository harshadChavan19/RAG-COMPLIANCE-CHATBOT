# Phase 8 Orchestration — Architecture Decisions

This document explains **why** each choice in the Phase 8 Orchestration pipeline was made and **what alternatives** exist.

---

## 1. Web Framework: FastAPI

### Decision
- **Framework:** Use FastAPI for building, documenting, and running the HTTP REST API.

### Why
- **Performance:** FastAPI is built on top of Starlette and Uvicorn, which are among the fastest Python web framework backends.
- **Data Validation:** Automatic validation using Pydantic, matching the core schemas defined in Phase 0.
- **Asynchronous Lifespan:** Easily coordinates server startup and database configurations.
- **Alternatives considered:** Flask or Django. Flask is lightweight but lacks native async features and Pydantic integration. Django is too heavy and opinionated for an API service of this scope.

---

## 2. Telemetry and Audit Integration: File-Based Audit Trace-Back

### Decision
- **Strategy:** Pipeline runs record detailed `AuditEvent` logs and write the aggregated `AuditLog` structure to `data/manifests/audit/{run_id}.json` upon completion (or failure).

### Why
- Provides immediate auditability for all guardrail decisions, user queries (securely hashed), and citations.
- Prepares for Phase 9 Telemetry by adhering strictly to the `AuditLog` database schemas from Phase 0, without requiring database writes until Phase 9 is fully implemented.
- **Alternatives considered:** Direct console logging. Console logs can get lost or rotated out. Storing individual files by `run_id` ensures durable traceback querying, making it trivial for administrators to verify pipeline decisions.

---

## 3. Propagation of Context: Correlation ID Middleware

### Decision
- **Strategy:** Implement a custom Starlette middleware that generates a unique `corr_<run_id>` correlation ID if not present in the incoming `X-Correlation-ID` header. This ID is stored in a thread/async-local `contextvars.ContextVar` and returned in response headers.

### Why
- Enables tracing requests across distributed layers (guardrails, LLM generation, telemetry systems).
- Using `contextvars` prevents having to manually pass the correlation ID to every helper function or internal logging call.
- **Alternatives considered:** Thread-local storage (`threading.local`). Thread-local variables do not propagate properly inside async tasks/event loops, which FastAPI heavily utilizes.
