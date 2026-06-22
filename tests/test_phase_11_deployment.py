"""Unit tests for Phase 11 — Streamlit UI Deployment routing."""

from __future__ import annotations

import os
from unittest.mock import patch, MagicMock
import pytest

from phase_0_foundation.schemas.models import ChatResponse, ComplianceDomain
from phase_11_deployment.app import call_backend, fetch_remote_metrics


def test_call_backend_local_dev() -> None:
    # 1. Mock the local pipeline instantiation
    mock_pipeline = MagicMock()
    mock_response = MagicMock()
    mock_response.model_dump.return_value = {
        "answer": "Grounded compliance answer.",
        "blocked": False,
        "run_id": "run_123",
        "correlation_id": "corr_456",
        "guardrail_flags": [],
        "citations": []
    }
    mock_pipeline.run.return_value = mock_response

    with patch("phase_11_deployment.app.get_local_pipeline", return_value=mock_pipeline):
        res = call_backend(
            query="test query",
            tenant_id="demo_supply_co",
            domains=["ESG"],
            jurisdiction="EU",
            backend_url=None  # Triggers local mode
        )
        assert res is not None
        assert res["answer"] == "Grounded compliance answer."
        assert res["blocked"] is False
        mock_pipeline.run.assert_called_once()


def test_call_backend_remote_api() -> None:
    # 2. Mock httpx.Client calls to simulate a remote FastAPI server response
    mock_json = {
        "answer": "Remote compliance answer.",
        "blocked": False,
        "run_id": "run_remote_123",
        "correlation_id": "corr_remote_456",
        "guardrail_flags": [],
        "citations": []
    }
    
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = mock_json

    with patch("httpx.Client.post", return_value=mock_response) as mock_post:
        res = call_backend(
            query="test query",
            tenant_id="demo_supply_co",
            domains=["ESG"],
            jurisdiction="EU",
            backend_url="http://fake-api-server.local"  # Triggers remote mode
        )
        assert res is not None
        assert res["answer"] == "Remote compliance answer."
        assert res["run_id"] == "run_remote_123"
        mock_post.assert_called_once()


def test_fetch_remote_metrics() -> None:
    # 3. Mock httpx.get for prometheus metrics
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.text = "# HELP fake_metric\n# TYPE fake_metric counter\nfake_metric 42"

    with patch("httpx.get", return_value=mock_response) as mock_get:
        res = fetch_remote_metrics("http://fake-api-server.local")
        assert "fake_metric 42" in res
        mock_get.assert_called_once()
