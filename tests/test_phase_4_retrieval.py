"""Unit tests for Phase 4 — Retrieval."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
import pytest

from phase_0_foundation.config.settings import Settings
from phase_0_foundation.schemas.models import (
    ChunkRecord,
    ComplianceDomain,
)
from phase_3_indexing.embedders import BaseEmbedder
from phase_3_indexing.chroma_store import ChromaStore
from phase_4_retrieval.retriever import ComplianceRetriever

class DummyEmbedder(BaseEmbedder):
    """A dummy embedder that returns mock embeddings of fixed dimension."""
    
    def __init__(self, dimension: int = 384) -> None:
        self.dimension = dimension

    def embed(self, texts: list[str]) -> list[list[float]]:
        return [[0.1] * self.dimension for _ in texts]

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return self.embed(texts)

    def embed_query(self, text: str) -> list[float]:
        return self.embed([text])[0]


def test_compliance_retriever(tmp_path: Path) -> None:
    settings = Settings(
        repo_root=tmp_path,
        data_dir=tmp_path,
        chroma_persist_dir=tmp_path / "chroma",
    )
    
    # 1. Initialize store and populate it with chunks
    store = ChromaStore(settings)
    
    chunks = [
        ChunkRecord(
            chunk_id="chunk_1",
            document_id="doc_1",
            tenant_id="tenant_a",
            text="This is a general privacy regulation chunk.",
            compliance_domain=ComplianceDomain.PRIVACY,
            jurisdiction="US",
            document_type="policy",
        ),
        ChunkRecord(
            chunk_id="chunk_2",
            document_id="doc_2",
            tenant_id="tenant_a",
            text="This is an ESG governance chunk.",
            compliance_domain=ComplianceDomain.ESG,
            jurisdiction="EU",
            document_type="regulation",
        )
    ]
    
    embedder = DummyEmbedder(dimension=384)
    embeddings = embedder.embed([c.text for c in chunks])
    
    store.upsert_chunks("tenant_a", chunks, embeddings)
    
    # 2. Test Retrieval
    retriever = ComplianceRetriever(settings, store, embedder)
    
    # Test no filters
    res = retriever.retrieve(
        query="privacy check",
        tenant_id="tenant_a",
        top_k=2,
    )
    assert len(res.chunks) == 2
    assert res.run_id is not None
    
    # Test filter by jurisdiction
    res_jurisdiction = retriever.retrieve(
        query="privacy check",
        tenant_id="tenant_a",
        top_k=2,
        jurisdiction="EU",
    )
    assert len(res_jurisdiction.chunks) == 1
    assert res_jurisdiction.chunks[0].chunk_id == "chunk_2"
    assert res_jurisdiction.chunks[0].compliance_domain == ComplianceDomain.ESG
    
    # Test filter by domain
    res_domain = retriever.retrieve(
        query="privacy check",
        tenant_id="tenant_a",
        top_k=2,
        compliance_domains=[ComplianceDomain.PRIVACY],
    )
    assert len(res_domain.chunks) == 1
    assert res_domain.chunks[0].chunk_id == "chunk_1"
    assert res_domain.chunks[0].compliance_domain == ComplianceDomain.PRIVACY
