"""CLI entry point for running the document embedding and indexing pipeline."""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

from phase_0_foundation.config.settings import get_settings
from phase_0_foundation.config.tenant_loader import load_tenant
from phase_0_foundation.schemas.models import (
    ChunkRecord,
    IndexManifest,
    IndexManifestEntry,
    ProcessingManifest,
)
from phase_0_foundation.shared.ids import new_run_id
from phase_0_foundation.shared.logging import configure_logging, get_logger
from phase_3_indexing.chroma_store import ChromaStore
from phase_3_indexing.embedders import get_embedder


def find_latest_processing_manifest(manifests_dir: Path, tenant_id: str) -> Path | None:
    """Find the latest processing manifest for a given tenant."""
    pattern = f"processing_run_*.json"
    manifests = list(manifests_dir.glob(pattern))

    tenant_manifests: list[Path] = []
    for p in manifests:
        try:
            with p.open(encoding="utf-8") as f:
                data = json.load(f)
                if data.get("tenant_id") == tenant_id:
                    tenant_manifests.append(p)
        except Exception:
            continue

    if not tenant_manifests:
        return None

    # Sort by path name (which has timestamp)
    tenant_manifests.sort(key=lambda x: x.name)
    return tenant_manifests[-1]


def main() -> int:
    settings = get_settings()
    configure_logging(settings)
    logger = get_logger(__name__)

    parser = argparse.ArgumentParser(
        description="Index processed chunks into the vector store."
    )
    parser.add_argument(
        "--tenant",
        type=str,
        default=settings.default_tenant_id,
        help=f"Tenant ID to index (default: {settings.default_tenant_id})",
    )
    parser.add_argument(
        "--processing-run-id",
        type=str,
        default=None,
        help="Specific processing run ID to index (default: latest)",
    )
    args = parser.parse_args()

    try:
        tenant_config = load_tenant(args.tenant)
    except Exception as e:
        logger.error("Failed to load tenant configuration", tenant_id=args.tenant, error=str(e))
        return 1

    if not tenant_config.enabled:
        logger.warning("Tenant is disabled, skipping indexing", tenant_id=tenant_config.tenant_id)
        return 0

    # 1. Resolve Processing Manifest
    if args.processing_run_id:
        processing_manifest_path = (
            settings.manifests_dir / f"processing_{args.processing_run_id}.json"
        )
        if not processing_manifest_path.exists():
            # Fallback to run prefix if only run ID suffix is passed
            processing_manifest_path = (
                settings.manifests_dir / f"processing_run_{args.processing_run_id}.json"
            )
    else:
        logger.info("No processing run ID provided, looking for latest manifest", tenant_id=tenant_config.tenant_id)
        processing_manifest_path = find_latest_processing_manifest(
            settings.manifests_dir, tenant_config.tenant_id
        )

    if not processing_manifest_path or not processing_manifest_path.exists():
        logger.error(
            "Processing manifest not found",
            path=str(processing_manifest_path) if processing_manifest_path else None,
            tenant_id=tenant_config.tenant_id,
        )
        return 1

    logger.info("Loading processing manifest", path=os.path.relpath(processing_manifest_path, settings.repo_root))
    try:
        with processing_manifest_path.open(encoding="utf-8") as f:
            processing_manifest = ProcessingManifest.model_validate_json(f.read())
    except Exception as e:
        logger.error("Failed to parse processing manifest", error=str(e))
        return 1

    run_id = new_run_id()
    logger = logger.bind(tenant_id=tenant_config.tenant_id, run_id=run_id)
    logger.info("Starting indexing pipeline run", processing_run_id=processing_manifest.run_id)

    # 2. Load Chunks JSONL
    chunks_file_path = settings.repo_root / processing_manifest.chunks_path
    if not chunks_file_path.exists():
        logger.error("Chunks output file not found", path=str(chunks_file_path))
        return 1

    chunks: list[ChunkRecord] = []
    logger.info("Loading chunks file", path=os.path.relpath(chunks_file_path, settings.repo_root))
    try:
        with chunks_file_path.open(encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    chunks.append(ChunkRecord.model_validate_json(line))
    except Exception as e:
        logger.error("Failed to read chunks file", error=str(e))
        return 1

    if not chunks:
        logger.warning("No chunks found in chunks file")
        return 0

    # 3. Generate Embeddings
    embedder = get_embedder(settings)
    texts = [chunk.text for chunk in chunks]
    logger.info(
        "Generating embeddings",
        provider=settings.embedding_provider.value,
        model=settings.local_embedding_model if settings.embedding_provider.value == "local" else settings.gemini_embedding_model,
        count=len(texts),
    )
    try:
        embeddings = embedder.embed_documents(texts)
    except Exception as e:
        logger.error("Failed to generate embeddings", error=str(e))
        return 1

    # 4. Upsert to Vector Store
    logger.info("Upserting chunks to Chroma vector DB")
    try:
        store = ChromaStore(settings)
        store.upsert_chunks(tenant_config.tenant_id, chunks, embeddings)
    except Exception as e:
        logger.error("Failed to upsert to Chroma", error=str(e))
        return 1

    # 5. Write Index Manifest
    manifest_entries = [
        IndexManifestEntry(
            chunk_id=chunk.chunk_id,
            vector_id=chunk.chunk_id,  # Chroma ID matches Chunk ID
            document_id=chunk.document_id,
        )
        for chunk in chunks
    ]

    index_manifest = IndexManifest(
        run_id=run_id,
        tenant_id=tenant_config.tenant_id,
        processing_run_id=processing_manifest.run_id,
        created_at=datetime.now(timezone.utc),
        collection_name=settings.chroma_collection_name(tenant_config.tenant_id),
        embedding_provider=settings.embedding_provider.value,
        embedding_model=settings.local_embedding_model if settings.embedding_provider.value == "local" else settings.gemini_embedding_model,
        entries=manifest_entries,
    )

    manifest_file_path = settings.manifests_dir / f"index_{run_id}.json"
    try:
        with manifest_file_path.open("w", encoding="utf-8") as f:
            f.write(index_manifest.model_dump_json(indent=2))
        logger.info(
            "Index manifest written successfully",
            path=os.path.relpath(manifest_file_path, settings.repo_root),
        )
    except Exception as e:
        logger.error("Failed to write index manifest", error=str(e))
        return 1

    logger.info("Indexing pipeline finished successfully")
    return 0


if __name__ == "__main__":
    sys.exit(main())
