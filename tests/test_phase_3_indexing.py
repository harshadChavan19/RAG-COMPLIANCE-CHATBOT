"""Unit and integration tests for Phase 3 — Indexing."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
import pytest

from phase_0_foundation.config.settings import Settings
from phase_0_foundation.schemas.models import (
    ChunkRecord,
    ComplianceDomain,
    ProcessingManifest,
)
from phase_3_indexing.embedders import LocalEmbedder
from phase_3_indexing.chroma_store import ChromaStore
from phase_3_indexing.run import main


def test_local_embedder() -> None:
    # We use the default lightweight MiniLM model
    embedder = LocalEmbedder("all-MiniLM-L6-v2")
    texts = ["Compliance standards for trade.", "Sanction list waiver details."]
    
    embeddings = embedder.embed_documents(texts)
    assert len(embeddings) == 2
    assert len(embeddings[0]) == 384  # MiniLM outputs 384 dimensions
    assert isinstance(embeddings[0][0], float)


def test_chroma_store_upsert(tmp_path: Path) -> None:
    settings = Settings(
        repo_root=tmp_path,
        data_dir=tmp_path,
        chroma_persist_dir=tmp_path / "chroma",
    )
    
    store = ChromaStore(settings)
    
    chunks = [
        ChunkRecord(
            chunk_id="chunk_1",
            document_id="doc_1",
            tenant_id="test_store_tenant",
            text="This is a test policy chunk.",
            compliance_domain=ComplianceDomain.GENERAL,
            jurisdiction="US",
            document_type="policy",
            metadata={"supplier_ids": ["sup_001", "sup_002"]},
        )
    ]
    
    # 384 dimensions representation for testing
    embeddings = [[0.1] * 384]
    
    store.upsert_chunks("test_store_tenant", chunks, embeddings)
    
    # Query Chroma directly to verify
    collection_name = settings.chroma_collection_name("test_store_tenant")
    collection = store.client.get_collection(collection_name)
    results = collection.get(ids=["chunk_1"])
    
    assert len(results["ids"]) == 1
    assert results["documents"][0] == "This is a test policy chunk."
    assert results["metadatas"][0]["document_type"] == "policy"
    # Verify flattened metadata
    assert results["metadatas"][0]["supplier_ids"] == "sup_001,sup_002"


def test_cli_run_indexing(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # Mock settings
    settings = Settings(
        repo_root=tmp_path,
        data_dir=tmp_path,
        raw_data_dir=tmp_path / "raw",
        processed_data_dir=tmp_path / "processed",
        manifests_dir=tmp_path / "manifests",
        tenants_dir=tmp_path / "tenants",
        chroma_persist_dir=tmp_path / "chroma",
    )
    settings.ensure_data_dirs()

    # Write tenant config
    tenant_yaml = """
tenant_id: test_index_tenant
display_name: Test Indexing Tenant
jurisdictions:
  - US
compliance_domains:
  - general
document_sources:
  - raw/test_index_tenant/policies
enabled: true
"""
    tenant_config_path = tmp_path / "tenants" / "test_index_tenant.yaml"
    tenant_config_path.parent.mkdir(parents=True, exist_ok=True)
    tenant_config_path.write_text(tenant_yaml, encoding="utf-8")

    # Create chunks file
    chunks_dir = settings.processed_data_dir / "test_index_tenant"
    chunks_dir.mkdir(parents=True)
    chunks_file = chunks_dir / "chunks_run_123.jsonl"
    
    chunk = ChunkRecord(
        chunk_id="chunk_1",
        document_id="doc_abc",
        tenant_id="test_index_tenant",
        text="Hello compliance world in chunks.",
        compliance_domain=ComplianceDomain.GENERAL,
        jurisdiction="US",
        document_type="policy",
    )
    with chunks_file.open("w", encoding="utf-8") as f:
        f.write(chunk.model_dump_json() + "\n")

    # Create processing manifest
    proc_manifest = ProcessingManifest(
        run_id="run_123",
        tenant_id="test_index_tenant",
        ingestion_run_id="ing_123",
        created_at=datetime.now(),
        chunk_count=1,
        chunks_path=str(chunks_file.relative_to(tmp_path)).replace("\\", "/"),
    )
    manifest_file_path = settings.manifests_dir / "processing_run_123.json"
    manifest_file_path.write_text(proc_manifest.model_dump_json(), encoding="utf-8")

    # Patch settings and load functions
    monkeypatch.setattr("phase_3_indexing.run.get_settings", lambda: settings)
    monkeypatch.setattr("phase_3_indexing.chroma_store.Settings", lambda *a, **kw: settings)
    monkeypatch.setattr("phase_0_foundation.config.tenant_loader.get_settings", lambda: settings)

    # Run CLI programmatically
    monkeypatch.setattr("sys.argv", ["run.py", "--tenant", "test_index_tenant", "--processing-run-id", "run_123"])

    exit_code = main()
    assert exit_code == 0

    # Verify index manifest created
    manifests = list(settings.manifests_dir.glob("index_run_*.json"))
    assert len(manifests) == 1

    with manifests[0].open(encoding="utf-8") as f:
        manifest_data = json.load(f)

    assert manifest_data["tenant_id"] == "test_index_tenant"
    assert len(manifest_data["entries"]) == 1
    assert manifest_data["entries"][0]["chunk_id"] == "chunk_1"
