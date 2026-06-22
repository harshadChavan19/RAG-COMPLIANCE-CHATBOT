"""Unit tests for Phase 9 — Telemetry."""

from __future__ import annotations

import json
import os
from pathlib import Path
import pytest
from unittest.mock import patch

from phase_9_telemetry.telemetry import MetricsRegistry, Span, TelemetryFacade


def test_metrics_registry_counter() -> None:
    registry = MetricsRegistry()
    registry.record_counter("test_counter", 1.0, {"env": "test", "status": "ok"})
    registry.record_counter("test_counter", 2.0, {"env": "test", "status": "ok"})
    registry.record_counter("test_counter", 1.0, {"env": "test", "status": "error"})

    metrics_text = registry.get_prometheus_metrics()
    assert "# TYPE test_counter counter" in metrics_text
    assert 'test_counter{env="test",status="ok"} 3.0' in metrics_text
    assert 'test_counter{env="test",status="error"} 1.0' in metrics_text


def test_metrics_registry_histogram() -> None:
    registry = MetricsRegistry()
    registry.record_histogram("test_latency", 0.1, {"env": "test"})
    registry.record_histogram("test_latency", 0.5, {"env": "test"})
    registry.record_histogram("test_latency", 0.9, {"env": "test"})

    metrics_text = registry.get_prometheus_metrics()
    assert "# TYPE test_latency summary" in metrics_text
    assert 'test_latency_count{env="test"} 3' in metrics_text
    assert 'test_latency_sum{env="test"} 1.5' in metrics_text
    assert 'test_latency{env="test",quantile="0.5"} 0.5' in metrics_text
    assert 'test_latency{env="test",quantile="0.9"} 0.9' in metrics_text


def test_span_context_manager() -> None:
    with patch("phase_9_telemetry.telemetry.logger.info") as mock_info:
        with Span(name="test_span", trace_id="tr_123", span_id="sp_456") as span:
            assert span.name == "test_span"
            assert span.trace_id == "tr_123"
            assert span.span_id == "sp_456"
            assert span.duration_ms is None

        assert span.duration_ms is not None
        assert span.duration_ms >= 0.0
        mock_info.assert_called_once()
        args, kwargs = mock_info.call_args
        assert kwargs["span_name"] == "test_span"
        assert kwargs["trace_id"] == "tr_123"
        assert kwargs["span_id"] == "sp_456"


def test_telemetry_facade_logging_and_audit(tmp_path: Path) -> None:
    # Use a temp directory for audit logs during test
    test_audit_dir = tmp_path / "audit"
    test_audit_dir.mkdir()

    with patch("phase_9_telemetry.telemetry.audit_dir", test_audit_dir):
        # 1. Log event
        event = TelemetryFacade.log_event(
            phase="test_phase",
            event="test_event",
            run_id="run_1",
            correlation_id="corr_1",
            tenant_id="tenant_1",
            duration_ms=12.34,
            metadata={"extra": "data"},
        )
        assert event.phase == "test_phase"
        assert event.event == "test_event"
        assert event.run_id == "run_1"
        assert event.correlation_id == "corr_1"
        assert event.tenant_id == "tenant_1"
        assert event.duration_ms == 12.34
        assert event.metadata == {"extra": "data"}

        # 2. Write audit log
        TelemetryFacade.write_audit_log(
            run_id="run_1",
            correlation_id="corr_1",
            tenant_id="tenant_1",
            query="test query",
            events=[event],
        )

        expected_file = test_audit_dir / "run_1.json"
        assert expected_file.exists()

        with open(expected_file, "r", encoding="utf-8") as f:
            data = json.load(f)
            assert data["run_id"] == "run_1"
            assert data["correlation_id"] == "corr_1"
            assert data["tenant_id"] == "tenant_1"
            assert "query_hash" in data
            assert len(data["events"]) == 1
            assert data["events"][0]["event"] == "test_event"
