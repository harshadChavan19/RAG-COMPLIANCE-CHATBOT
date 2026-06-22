"""Phase 0 foundation tests — no paid API keys required."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import pytest

from phase_0_foundation.config.settings import LLMProvider, Settings
from phase_0_foundation.config.tenant_loader import load_tenant
from phase_0_foundation.providers.base import LLMMessage
from phase_0_foundation.providers.factory import get_llm_provider
from phase_0_foundation.providers.gemini_provider import GeminiProvider
from phase_0_foundation.providers.grok_provider import GrokProvider
from phase_0_foundation.schemas.models import (
    ChatRequest,
    ComplianceDomain,
    IngestionManifest,
    IngestionManifestEntry,
)
from phase_0_foundation.shared.exceptions import ConfigurationError, TenantNotFoundError
from phase_0_foundation.shared.hashing import sha256_text
from phase_0_foundation.shared.ids import new_run_id


def test_settings_defaults_and_paths(tmp_path: Path) -> None:
    settings = Settings(
        repo_root=tmp_path,
        data_dir=tmp_path / "data",
        raw_data_dir=tmp_path / "data" / "raw",
        processed_data_dir=tmp_path / "data" / "processed",
        manifests_dir=tmp_path / "data" / "manifests",
        audit_log_dir=tmp_path / "data" / "manifests" / "audit",
        chroma_persist_dir=tmp_path / "data" / "chroma",
        tenants_dir=tmp_path / "tenants",
    )
    settings.ensure_data_dirs()

    assert settings.llm_provider == LLMProvider.GEMINI
    assert settings.embedding_provider.value == "local"
    assert settings.chroma_collection_name("acme") == "compliance_acme"
    assert (tmp_path / "data" / "chroma").is_dir()


def test_load_demo_tenant() -> None:
    tenant = load_tenant("demo_supply_co")
    assert tenant.tenant_id == "demo_supply_co"
    assert ComplianceDomain.TRADE in tenant.compliance_domains
    assert "US" in tenant.jurisdictions


def test_missing_tenant_raises() -> None:
    with pytest.raises(TenantNotFoundError):
        load_tenant("nonexistent_tenant_xyz")


def test_id_generation_unique() -> None:
    a, b = new_run_id(), new_run_id()
    assert a.startswith("run_")
    assert b.startswith("run_")
    assert a != b


def test_sha256_text_stable() -> None:
    assert sha256_text("compliance") == sha256_text("compliance")
    assert len(sha256_text("compliance")) == 64


def test_ingestion_manifest_schema() -> None:
    manifest = IngestionManifest(
        run_id=new_run_id(),
        tenant_id="demo_supply_co",
        created_at=datetime.now(timezone.utc),
        documents=[
            IngestionManifestEntry(
                document_id="doc_test",
                source_path="policies/trade.pdf",
                content_hash=sha256_text("pdf-bytes"),
                compliance_domain=ComplianceDomain.TRADE,
                jurisdiction="US",
            )
        ],
    )
    assert manifest.documents[0].compliance_domain == ComplianceDomain.TRADE


def test_chat_request_validation() -> None:
    req = ChatRequest(query="What are our export controls?", tenant_id="demo_supply_co")
    assert req.compliance_domains is None


def test_gemini_provider_requires_api_key() -> None:
    settings = Settings(gemini_api_key=None, llm_provider=LLMProvider.GEMINI)
    with pytest.raises(ConfigurationError, match="GEMINI_API_KEY"):
        GeminiProvider(settings)


def test_grok_provider_requires_api_key() -> None:
    settings = Settings(grok_api_key=None, llm_provider=LLMProvider.GROK)
    with pytest.raises(ConfigurationError, match="GROK_API_KEY"):
        GrokProvider(settings)


def test_get_llm_provider_unsupported(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = Settings()

    class FakeProvider:
        value = "unknown"

    monkeypatch.setattr(settings, "llm_provider", FakeProvider())
    with pytest.raises(ConfigurationError, match="Unsupported"):
        get_llm_provider(settings)


def test_grok_provider_generate_mocked(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = Settings(
        llm_provider=LLMProvider.GROK,
        grok_api_key="test-key",
    )
    provider = GrokProvider(settings)

    class FakeResponse:
        def raise_for_status(self) -> None:
            return None

        def json(self) -> dict:
            return {
                "choices": [{"message": {"content": "PHASE_0_OK"}}],
                "usage": {"prompt_tokens": 5, "completion_tokens": 3, "total_tokens": 8},
            }

    class FakeClient:
        def __init__(self, *args, **kwargs) -> None:
            pass

        def __enter__(self) -> FakeClient:
            return self

        def __exit__(self, *args) -> None:
            return None

        def post(self, *args, **kwargs) -> FakeResponse:
            return FakeResponse()

    monkeypatch.setattr(
        "phase_0_foundation.providers.grok_provider.httpx.Client",
        FakeClient,
    )

    response = provider.generate([LLMMessage(role="user", content="ping")])
    assert response.content == "PHASE_0_OK"
    assert response.provider == "grok"
    assert response.token_usage["total_tokens"] == 8
