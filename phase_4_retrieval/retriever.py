"""Compliance-aware hybrid retriever."""

from __future__ import annotations

import structlog

from phase_0_foundation.config.settings import Settings
from phase_0_foundation.schemas.models import (
    ChunkRecord,
    ComplianceDomain,
    RetrievalResult,
)
from phase_0_foundation.shared.ids import new_run_id
from phase_3_indexing.chroma_store import ChromaStore
from phase_3_indexing.embedders import BaseEmbedder

logger = structlog.get_logger(__name__)


class ComplianceRetriever:
    """Retrieves document chunks from Chroma with compliance-aware filtering."""

    def __init__(
        self,
        settings: Settings,
        chroma_store: ChromaStore,
        embedder: BaseEmbedder,
    ) -> None:
        self.settings = settings
        self.store = chroma_store
        self.embedder = embedder

    def retrieve(
        self,
        query: str,
        tenant_id: str,
        top_k: int | None = None,
        jurisdiction: str | None = None,
        compliance_domains: list[ComplianceDomain] | None = None,
    ) -> RetrievalResult:
        """Embed the query and retrieve Top-K chunks with metadata filtering."""
        run_id = new_run_id()
        k = top_k or self.settings.retrieval_top_k

        logger.info(
            "retrieval_started",
            run_id=run_id,
            tenant_id=tenant_id,
            jurisdiction=jurisdiction,
            domains=[d.value for d in compliance_domains] if compliance_domains else None,
        )

        # 1. Embed query
        query_embedding = self.embedder.embed_documents([query])[0]

        # 2. Build Chroma Where filter
        where: dict = {}
        if jurisdiction or compliance_domains:
            filters = []
            if jurisdiction:
                filters.append({"jurisdiction": {"$eq": jurisdiction}})
            if compliance_domains:
                if len(compliance_domains) == 1:
                    filters.append({"compliance_domain": {"$eq": compliance_domains[0].value}})
                else:
                    filters.append(
                        {"compliance_domain": {"$in": [d.value for d in compliance_domains]}}
                    )

            if len(filters) == 1:
                where = filters[0]
            else:
                where = {"$and": filters}

        # 3. Query Chroma
        collection_name = self.settings.chroma_collection_name(tenant_id)
        collection = self.store.client.get_or_create_collection(name=collection_name)

        results = collection.query(
            query_embeddings=[query_embedding],
            n_results=k,
            where=where if where else None,
            include=["documents", "metadatas", "distances"],
        )

        chunks: list[ChunkRecord] = []
        scores: list[float] = []

        if not results["ids"] or not results["ids"][0]:
            return RetrievalResult(chunks=[], scores=[], run_id=run_id)

        # Chroma returns lists of lists since it supports batch queries
        for idx, chunk_id in enumerate(results["ids"][0]):
            meta = results["metadatas"][0][idx]
            doc_text = results["documents"][0][idx]
            dist = results["distances"][0][idx]

            # Reconstruct ChunkRecord
            # We map string domains back to the enum
            domain_val = meta.get("compliance_domain", "general")
            domain = ComplianceDomain(domain_val)

            # Reconstruct custom metadata
            custom_metadata = {}
            for k_meta, v_meta in meta.items():
                if k_meta not in [
                    "document_id", "tenant_id", "compliance_domain",
                    "jurisdiction", "document_type", "page_number", "section"
                ]:
                    # In a real app we'd parse json.loads if it looks like json, but string is fine
                    custom_metadata[k_meta] = v_meta

            chunk = ChunkRecord(
                chunk_id=chunk_id,
                document_id=meta["document_id"],
                tenant_id=meta["tenant_id"],
                text=doc_text,
                compliance_domain=domain,
                jurisdiction=meta.get("jurisdiction"),
                document_type=meta.get("document_type"),
                page_number=meta.get("page_number"),
                section=meta.get("section"),
                metadata=custom_metadata,
            )
            chunks.append(chunk)
            # Distance: Chroma L2 by default, smaller is better. We can invert or just return distance
            scores.append(dist)

        logger.info(
            "retrieval_completed",
            run_id=run_id,
            chunks_found=len(chunks),
        )

        return RetrievalResult(
            chunks=chunks,
            scores=scores,
            run_id=run_id,
        )
