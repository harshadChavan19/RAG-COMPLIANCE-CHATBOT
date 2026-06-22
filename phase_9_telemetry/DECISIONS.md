# Phase 9 Telemetry — Architecture Decisions

This document explains **why** each choice in the Phase 9 Telemetry stack was made and **what alternatives** exist.

---

## 1. Metrics Registry: Lightweight, Thread-Safe In-Memory Scraping

### Decision
- **Strategy:** Maintain thread-safe dictionary structures in python (`defaultdict`) storing counters and latencies inside `MetricsRegistry`. Expose a clean `get_prometheus_metrics()` method yielding the Prometheus Text Exposition (v0.0.4) format.

### Why
- **Zero Configuration Scraper Integration**: Standard Prometheus instances can scrape this `/metrics` HTTP endpoint directly without needing push-gateways or complex collector proxies.
- **Resource Efficiency**: In-memory storage is extremely fast, uses minimal memory, and does not require complex Docker installations.
- **Alternatives considered:** The official `prometheus_client` Python SDK. While excellent, it registers metrics globally, causing potential collision issues during parallel test executions (like pytest) and adding extra package dependency overhead.

---

## 2. Distributed Tracing: Context-Local Span Helpers

### Decision
- **Strategy:** Provide a lightweight `Span` context manager to record trace and parent-child span information, storing the state inside Python's native `contextvars.ContextVar`.

### Why
- Native `contextvars` work seamlessly inside asynchronous routines (like FastAPI's async event loops) where standard thread-locals fail.
- Measures and reports execution metrics (durations, start/end timestamps, parent boundaries) cleanly without high overhead or paid APM accounts (e.g. Datadog).
- **Alternatives considered:** OpenTelemetry API / Jaeger SDK. OpenTelemetry adds a massive suite of dependencies and configuration files, which is excessive for local staging and baseline auditing.

---

## 3. Auditing integration: Unified Auditing Facade

### Decision
- **Strategy:** Relocate E2E pipeline file-writing logic into `TelemetryFacade.write_audit_log`.

### Why
- Decouples the Chat Pipeline from file system concerns. The orchestrator simply generates the trace model and delegates persistence to Telemetry, ensuring the core chatbot logic remains pure and highly maintainable.
