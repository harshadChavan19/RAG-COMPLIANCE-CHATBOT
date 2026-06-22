"""Unit and integration tests for Phase 2 — Processing."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
import pytest

from phase_0_foundation.config.settings import Settings
from phase_0_foundation.config.tenant_loader import TenantConfig
from phase_0_foundation.schemas.models import (
    ChunkRecord,
    ComplianceDomain,
    IngestionManifest,
    IngestionManifestEntry,
)
from phase_2_processing.parsers import parse_document
from phase_2_processing.chunkers import chunk_text_recursive, build_chunks
from phase_2_processing.enrichers import enrich_chunk
from phase_2_processing.run import main


def test_parsers(tmp_path: Path) -> None:
    # Test TXT parser with front-matter
    txt_file = tmp_path / "test.txt"
    txt_content = """---
title: Test Title
document_type: policy
compliance_domain: esg
effective_date: 2026-06-01
---
Body content of the test file."""
    txt_file.write_text(txt_content, encoding="utf-8")

    body, metadata, pages = parse_document(txt_file)
    assert "Body content" in body
    assert metadata["title"] == "Test Title"
    assert metadata["document_type"] == "policy"
    assert metadata["compliance_domain"] == "esg"
    assert len(pages) == 1
    assert pages[0][0] == 1

    # Test CSV parser
    csv_file = tmp_path / "test.csv"
    csv_content = """supplier_id,supplier_name,country
sup_123,Test Supplier Corp,US
sup_456,Another Supplier Corp,EU"""
    csv_file.write_text(csv_content, encoding="utf-8")

    body, metadata, pages = parse_document(csv_file)
    assert "supplier_id: sup_123" in body
    assert "supplier_name: Another Supplier Corp" in body
    assert len(pages) == 1


def test_chunker() -> None:
    text = "Paragraph one is short.\n\nParagraph two is also short.\n\nParagraph three is a bit longer than the others."
    # With a small chunk size, paragraphs should not merge
    chunks = chunk_text_recursive(text, chunk_size=30, chunk_overlap=5)
    assert len(chunks) == 4
    assert chunks[0] == "Paragraph one is short."
    assert chunks[1] == "Paragraph two is also short."


def test_enricher() -> None:
    chunk = ChunkRecord(
        chunk_id="chunk_1",
        document_id="doc_1",
        tenant_id="tenant_1",
        text="Supplier sup_999 is in breach of environmental targets. Audit date is 2026-06-15.",
        compliance_domain=ComplianceDomain.ESG,
    )

    front_matter = {
        "title": "Enriched Policy Doc",
        "document_type": "policy",
        "jurisdiction": "EU",
    }

    enriched = enrich_chunk(chunk, front_matter, "policy_doc.txt")
    assert enriched.document_type == "policy"
    assert enriched.jurisdiction == "EU"
    assert enriched.metadata["document_title"] == "Enriched Policy Doc"
    assert enriched.metadata["effective_date"] == "2026-06-15T00:00:00"
    assert "sup_999" in enriched.metadata["supplier_ids"]


def test_cli_run_processing(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # Create raw file
    raw_dir = tmp_path / "raw" / "test_proc_tenant" / "policies"
    raw_dir.mkdir(parents=True)
    raw_file = raw_dir / "policy.txt"
    raw_file.write_text(
        "---\ntitle: CLI Test Policy\ndocument_type: policy\n---\nHello compliance world.",
        encoding="utf-8",
    )

    # Mock settings
    settings = Settings(
        repo_root=tmp_path,
        data_dir=tmp_path,
        raw_data_dir=tmp_path / "raw",
        manifests_dir=tmp_path / "manifests",
        tenants_dir=tmp_path / "tenants",
    )
    settings.ensure_data_dirs()

    # Write tenant config
    tenant_yaml = """
tenant_id: test_proc_tenant
display_name: Test Processing Tenant
jurisdictions:
  - US
compliance_domains:
  - general
document_sources:
  - raw/test_proc_tenant/policies
enabled: true
"""
    tenant_config_path = tmp_path / "tenants" / "test_proc_tenant.yaml"
    tenant_config_path.parent.mkdir(parents=True, exist_ok=True)
    tenant_config_path.write_text(tenant_yaml, encoding="utf-8")

    # Create ingestion manifest
    ing_manifest = IngestionManifest(
        run_id="ing_123",
        tenant_id="test_proc_tenant",
        created_at=datetime.now(timezone.utc),
        documents=[
            IngestionManifestEntry(
                document_id="doc_abc",
                source_path="raw/test_proc_tenant/policies/policy.txt",
                content_hash="sha256:fakehash",
                compliance_domain=ComplianceDomain.GENERAL,
                jurisdiction="US",
            )
        ],
    )
    manifest_file_path = settings.manifests_dir / "ingestion_ing_123.json"
    manifest_file_path.write_text(ing_manifest.model_dump_json(), encoding="utf-8")

    # Patch settings and load functions
    monkeypatch.setattr("phase_2_processing.run.get_settings", lambda: settings)
    monkeypatch.setattr("phase_0_foundation.config.tenant_loader.get_settings", lambda: settings)

    # Run CLI programmatically
    monkeypatch.setattr("sys.argv", ["run.py", "--tenant", "test_proc_tenant", "--ingestion-run-id", "ing_123"])

    exit_code = main()
    assert exit_code == 0

    # Verify processing manifest created
    manifests = list(settings.manifests_dir.glob("processing_run_*.json"))
    assert len(manifests) == 1

    with manifests[0].open(encoding="utf-8") as f:
        manifest_data = json.load(f)

    assert manifest_data["tenant_id"] == "test_proc_tenant"
    assert manifest_data["chunk_count"] == 1

    # Verify chunks file exists and content
    chunks_path = tmp_path / manifest_data["chunks_path"]
    assert chunks_path.is_file()

    with chunks_path.open(encoding="utf-8") as f:
        chunk_line = json.loads(f.readline())

    assert chunk_line["text"] == "Hello compliance world."
    assert chunk_line["metadata"]["document_title"] == "CLI Test Policy"
