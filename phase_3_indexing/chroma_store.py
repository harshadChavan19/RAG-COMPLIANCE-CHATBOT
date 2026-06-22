"""Chroma persistent vector store adapter for upserting and storing document embeddings."""

from __future__ import annotations

import json
from typing import Any

import chromadb

from phase_0_foundation.config.settings import Settings
from phase_0_foundation.schemas.models import ChunkRecord


class ChromaStore:
    """Interface to read/write document chunks and embeddings in Chroma DB."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        # Initialize the persistent Chroma client
        self.client = chromadb.PersistentClient(
            path=str(settings.chroma_persist_dir)
        )

    def upsert_chunks(
        self,
        tenant_id: str,
        chunks: list[ChunkRecord],
        embeddings: list[list[float]],
    ) -> None:
        """Upsert list of ChunkRecord objects and their corresponding embeddings into Chroma."""
        if not chunks or not embeddings:
            return

        if len(chunks) != len(embeddings):
            raise ValueError(
                f"Mismatch between chunks ({len(chunks)}) and embeddings ({len(embeddings)})"
            )

        collection_name = self.settings.chroma_collection_name(tenant_id)
        collection = self.client.get_or_create_collection(name=collection_name)

        ids: list[str] = []
        documents: list[str] = []
        metadatas: list[dict[str, Any]] = []

        for chunk in chunks:
            ids.append(chunk.chunk_id)
            documents.append(chunk.text)

            # Build metadata conforming strictly to Chroma primitive types
            meta: dict[str, Any] = {
                "document_id": chunk.document_id,
                "tenant_id": chunk.tenant_id,
                "compliance_domain": chunk.compliance_domain.value,
            }
            if chunk.jurisdiction:
                meta["jurisdiction"] = chunk.jurisdiction
            if chunk.document_type:
                meta["document_type"] = chunk.document_type
            if chunk.page_number is not None:
                meta["page_number"] = chunk.page_number
            if chunk.section:
                meta["section"] = chunk.section

            # Append custom metadata and flatten complex types (lists, dicts)
            for k, v in chunk.metadata.items():
                if isinstance(v, list):
                    meta[k] = ",".join(str(x) for x in v)
                elif isinstance(v, (dict, set)):
                    meta[k] = json.dumps(v)
                else:
                    meta[k] = v

            metadatas.append(meta)

        # Upsert into Chroma
        collection.upsert(
            ids=ids,
            embeddings=embeddings,
            metadatas=metadatas,
            documents=documents,
        )
