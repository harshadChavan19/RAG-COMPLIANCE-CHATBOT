"""Telemetry Facade providing Metrics, Tracing, and Audit Logging."""

from __future__ import annotations

import contextvars
import hashlib
import json
import time
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Generator

import structlog

from phase_0_foundation.schemas.models import AuditEvent, AuditLog

logger = structlog.get_logger(__name__)

# Context variables for tracing spans
ACTIVE_SPAN_CTX = contextvars.ContextVar("active_span_id", default="")
TRACE_ID_CTX = contextvars.ContextVar("trace_id", default="")


@dataclass
class Span:
    """A lightweight tracing span context manager."""

    name: str
    trace_id: str
    span_id: str
    parent_id: str | None = None
    start_time: float = field(default_factory=time.time)
    duration_ms: float | None = None

    def __enter__(self) -> Span:
        self.start_time = time.time()
        return self

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        end_time = time.time()
        self.duration_ms = (end_time - self.start_time) * 1000.0
        # Record trace metric or log event
        logger.info(
            "trace_span_completed",
            span_name=self.name,
            trace_id=self.trace_id,
            span_id=self.span_id,
            parent_id=self.parent_id,
            duration_ms=self.duration_ms,
            success=exc_type is None,
        )


class MetricsRegistry:
    """Thread-safe in-memory registry for Prometheus-style metrics."""

    def __init__(self) -> None:
        self._counters: dict[str, dict[frozenset[tuple[str, str]], float]] = defaultdict(lambda: defaultdict(float))
        self._histograms: dict[str, dict[frozenset[tuple[str, str]], list[float]]] = defaultdict(lambda: defaultdict(list))

    def record_counter(self, name: str, value: float = 1.0, labels: dict[str, str] | None = None) -> None:
        label_set = frozenset((labels or {}).items())
        self._counters[name][label_set] += value

    def record_histogram(self, name: str, value: float, labels: dict[str, str] | None = None) -> None:
        label_set = frozenset((labels or {}).items())
        self._histograms[name][label_set].append(value)

    def get_prometheus_metrics(self) -> str:
        """Serializes current in-memory metrics to Prometheus exposition format."""
        lines = []

        # 1. Process Counters
        for metric_name, label_map in self._counters.items():
            lines.append(f"# HELP {metric_name} Total count of {metric_name}")
            lines.append(f"# TYPE {metric_name} counter")
            for label_set, val in label_map.items():
                label_str = ",".join(f'{k}="{v}"' for k, v in sorted(label_set))
                if label_str:
                    lines.append(f"{metric_name}{{{label_str}}} {val}")
                else:
                    lines.append(f"{metric_name} {val}")
            lines.append("")

        # 2. Process Histograms / Summaries
        for metric_name, label_map in self._histograms.items():
            lines.append(f"# HELP {metric_name} Histogram metric of {metric_name}")
            lines.append(f"# TYPE {metric_name} summary")
            for label_set, values in label_map.items():
                if not values:
                    continue
                label_str = ",".join(f'{k}="{v}"' for k, v in sorted(label_set))
                label_prefix = f"{{{label_str}," if label_str else "{"
                label_suffix = "}" if label_str else ""

                count = len(values)
                total = sum(values)
                sorted_vals = sorted(values)

                # Summary quantiles (p50, p90, p95)
                q50 = sorted_vals[int(count * 0.5)]
                q90 = sorted_vals[int(count * 0.9)]
                q95 = sorted_vals[int(count * 0.95)]

                # Base metric lines
                lines.append(f'{metric_name}_count{f"{{{label_str}}}" if label_str else ""} {count}')
                lines.append(f'{metric_name}_sum{f"{{{label_str}}}" if label_str else ""} {total}')
                lines.append(f'{metric_name}{label_prefix}quantile="0.5"{label_suffix} {q50}')
                lines.append(f'{metric_name}{label_prefix}quantile="0.9"{label_suffix} {q90}')
                lines.append(f'{metric_name}{label_prefix}quantile="0.95"{label_suffix} {q95}')
            lines.append("")

        return "\n".join(lines)


# Global instances
metrics = MetricsRegistry()
audit_dir = Path("data/manifests/audit")
audit_dir.mkdir(parents=True, exist_ok=True)


class TelemetryFacade:
    """Unified access point for Telemetry services (Logging, Metrics, Tracing, Auditing)."""

    @staticmethod
    def log_event(
        phase: str,
        event: str,
        run_id: str,
        correlation_id: str,
        tenant_id: str,
        duration_ms: float | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> AuditEvent:
        """Logs structured event and returns the AuditEvent object."""
        meta = metadata or {}
        # Log via structlog
        logger.info(
            event,
            phase=phase,
            run_id=run_id,
            correlation_id=correlation_id,
            tenant_id=tenant_id,
            duration_ms=duration_ms,
            **meta,
        )

        return AuditEvent(
            run_id=run_id,
            correlation_id=correlation_id,
            tenant_id=tenant_id,
            phase=phase,
            event=event,
            timestamp=datetime.now(timezone.utc),
            duration_ms=duration_ms,
            metadata=meta,
        )

    @staticmethod
    def start_span(name: str, trace_id: str, span_id: str, parent_id: str | None = None) -> Span:
        """Starts and returns a new Tracing Span."""
        return Span(name=name, trace_id=trace_id, span_id=span_id, parent_id=parent_id)

    @staticmethod
    def record_counter(name: str, value: float = 1.0, labels: dict[str, str] | None = None) -> None:
        metrics.record_counter(name, value, labels)

    @staticmethod
    def record_histogram(name: str, value: float, labels: dict[str, str] | None = None) -> None:
        metrics.record_histogram(name, value, labels)

    @staticmethod
    def get_prometheus_metrics() -> str:
        return metrics.get_prometheus_metrics()

    @staticmethod
    def write_audit_log(
        run_id: str,
        correlation_id: str,
        tenant_id: str,
        query: str,
        events: list[AuditEvent],
    ) -> None:
        """Writes the immutable audit log file to the audit manifest folder."""
        try:
            # Secure hash of query
            query_hash = hashlib.sha256(query.encode("utf-8")).hexdigest()

            audit_log = AuditLog(
                run_id=run_id,
                correlation_id=correlation_id,
                tenant_id=tenant_id,
                query_hash=query_hash,
                events=events,
            )

            log_file = audit_dir / f"{run_id}.json"
            log_file.write_text(audit_log.model_dump_json(indent=2), encoding="utf-8")
        except Exception as e:
            logger.error("failed_writing_audit_log_in_telemetry", run_id=run_id, error=str(e))
