"""CLI entry point for running the document parsing and chunking pipeline."""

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
    IngestionManifest,
    ProcessingManifest,
)
from phase_0_foundation.shared.ids import new_run_id
from phase_0_foundation.shared.logging import configure_logging, get_logger
from phase_2_processing.chunkers import build_chunks
from phase_2_processing.enrichers import enrich_chunk
from phase_2_processing.parsers import parse_document


def find_latest_ingestion_manifest(manifests_dir: Path, tenant_id: str) -> Path | None:
    """Find the latest ingestion manifest for a given tenant."""
    pattern = f"ingestion_ing_*_*.json"
    manifests = list(manifests_dir.glob(pattern))
    if not manifests:
        # Check without date suffix
        manifests = list(manifests_dir.glob("ingestion_ing_*.json"))
    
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
        description="Process ingested documents into semantic chunks."
    )
    parser.add_argument(
        "--tenant",
        type=str,
        default=settings.default_tenant_id,
        help=f"Tenant ID to process (default: {settings.default_tenant_id})",
    )
    parser.add_argument(
        "--ingestion-run-id",
        type=str,
        default=None,
        help="Specific ingestion run ID to process (default: latest)",
    )
    args = parser.parse_args()

    try:
        tenant_config = load_tenant(args.tenant)
    except Exception as e:
        logger.error("Failed to load tenant configuration", tenant_id=args.tenant, error=str(e))
        return 1

    if not tenant_config.enabled:
        logger.warning("Tenant is disabled, skipping processing", tenant_id=tenant_config.tenant_id)
        return 0

    # 1. Resolve Ingestion Manifest
    if args.ingestion_run_id:
        ingestion_manifest_path = (
            settings.manifests_dir / f"ingestion_{args.ingestion_run_id}.json"
        )
    else:
        logger.info("No ingestion run ID provided, looking for latest manifest", tenant_id=tenant_config.tenant_id)
        ingestion_manifest_path = find_latest_ingestion_manifest(
            settings.manifests_dir, tenant_config.tenant_id
        )

    if not ingestion_manifest_path or not ingestion_manifest_path.exists():
        logger.error(
            "Ingestion manifest not found",
            path=str(ingestion_manifest_path) if ingestion_manifest_path else None,
            tenant_id=tenant_config.tenant_id,
        )
        return 1

    logger.info("Loading ingestion manifest", path=os.path.relpath(ingestion_manifest_path, settings.repo_root))
    try:
        with ingestion_manifest_path.open(encoding="utf-8") as f:
            ingestion_manifest = IngestionManifest.model_validate_json(f.read())
    except Exception as e:
        logger.error("Failed to parse ingestion manifest", error=str(e))
        return 1

    run_id = new_run_id()
    logger = logger.bind(tenant_id=tenant_config.tenant_id, run_id=run_id)
    logger.info("Starting processing pipeline run", ingestion_run_id=ingestion_manifest.run_id)

    # Ensure processed output directory exists
    processed_dir = settings.tenant_processed_dir(tenant_config.tenant_id)
    processed_dir.mkdir(parents=True, exist_ok=True)
    chunks_file_path = processed_dir / f"chunks_{run_id}.jsonl"

    all_chunks: list[ChunkRecord] = []

    # 2. Parse, Chunk, and Enrich each document
    for doc_entry in ingestion_manifest.documents:
        file_path = settings.repo_root / doc_entry.source_path
        if not file_path.exists():
            logger.warning("Ingested raw file not found, skipping", path=str(file_path))
            continue

        logger.info("Parsing document", file_name=file_path.name)
        try:
            body_text, front_matter, pages = parse_document(file_path)
        except Exception as e:
            logger.error("Failed to parse document", file_name=file_path.name, error=str(e))
            continue

        is_csv = file_path.suffix.lower() == ".csv"

        # Segment into raw chunk records
        doc_chunks = build_chunks(
            document_id=doc_entry.document_id,
            tenant_id=tenant_config.tenant_id,
            pages=pages,
            is_csv=is_csv,
            chunk_size=settings.chunk_size,
            chunk_overlap=settings.chunk_overlap,
            compliance_domain=doc_entry.compliance_domain,
            jurisdiction=doc_entry.jurisdiction,
            document_type=None,  # Inferred by enrich_chunk
        )

        # Enrich chunk metadata
        for chunk in doc_chunks:
            enriched = enrich_chunk(chunk, front_matter, file_path.name)
            all_chunks.append(enriched)

    if not all_chunks:
        logger.warning("No chunks were generated")
        return 0

    # 3. Write chunks to JSONL file
    try:
        with chunks_file_path.open("w", encoding="utf-8") as f:
            for chunk in all_chunks:
                f.write(chunk.model_dump_json() + "\n")
        logger.info(
            "Processed chunks written successfully",
            path=os.path.relpath(chunks_file_path, settings.repo_root),
            chunk_count=len(all_chunks),
        )
    except Exception as e:
        logger.error("Failed to write processed chunks file", error=str(e))
        return 1

    # 4. Write processing manifest
    processing_manifest = ProcessingManifest(
        run_id=run_id,
        tenant_id=tenant_config.tenant_id,
        ingestion_run_id=ingestion_manifest.run_id,
        created_at=datetime.now(timezone.utc),
        chunk_count=len(all_chunks),
        chunks_path=os.path.relpath(chunks_file_path, settings.repo_root).replace("\\", "/"),
    )

    manifest_file_path = settings.manifests_dir / f"processing_{run_id}.json"
    try:
        with manifest_file_path.open("w", encoding="utf-8") as f:
            f.write(processing_manifest.model_dump_json(indent=2))
        logger.info(
            "Processing manifest written successfully",
            path=os.path.relpath(manifest_file_path, settings.repo_root),
        )
    except Exception as e:
        logger.error("Failed to write processing manifest", error=str(e))
        return 1

    logger.info("Processing pipeline finished successfully")
    return 0


if __name__ == "__main__":
    sys.exit(main())
