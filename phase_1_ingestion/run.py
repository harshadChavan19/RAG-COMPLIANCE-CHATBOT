"""CLI entry point for running the document ingestion pipeline."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sys

from phase_0_foundation.config.settings import get_settings
from phase_0_foundation.config.tenant_loader import load_tenant
from phase_0_foundation.schemas.models import IngestionManifest
from phase_0_foundation.shared.ids import new_ingestion_run_id
from phase_0_foundation.shared.logging import configure_logging, get_logger
from phase_1_ingestion.sources.local import LocalSourceAdapter


def main() -> int:
    settings = get_settings()
    configure_logging(settings)
    logger = get_logger(__name__)

    parser = argparse.ArgumentParser(
        description="Ingest compliance documents for a specific tenant."
    )
    parser.add_argument(
        "--tenant",
        type=str,
        default=settings.default_tenant_id,
        help=f"Tenant ID to ingest (default: {settings.default_tenant_id})",
    )
    args = parser.parse_args()

    try:
        tenant_config = load_tenant(args.tenant)
    except Exception as e:
        logger.error("Failed to load tenant configuration", tenant_id=args.tenant, error=str(e))
        return 1

    if not tenant_config.enabled:
        logger.warning("Tenant is disabled, skipping ingestion", tenant_id=tenant_config.tenant_id)
        return 0

    run_id = new_ingestion_run_id()
    logger = logger.bind(tenant_id=tenant_config.tenant_id, run_id=run_id)
    logger.info("Starting ingestion pipeline run")

    adapter = LocalSourceAdapter(tenant_config, settings)
    try:
        entries = adapter.scan()
    except Exception as e:
        logger.error("Ingestion scanner failed", error=str(e))
        return 1

    if not entries:
        logger.warning("No files were discovered during ingestion")
        return 0

    # Build ingestion manifest
    manifest = IngestionManifest(
        run_id=run_id,
        tenant_id=tenant_config.tenant_id,
        created_at=datetime.now(timezone.utc),
        documents=entries,
    )

    # Ensure manifests output directory exists
    settings.manifests_dir.mkdir(parents=True, exist_ok=True)
    manifest_file_path = settings.manifests_dir / f"ingestion_{run_id}.json"

    try:
        # Write to JSON file with indentation
        with manifest_file_path.open("w", encoding="utf-8") as f:
            # We dump the dict using Pydantic serialization
            f.write(manifest.model_dump_json(indent=2))

        logger.info(
            "Ingestion manifest written successfully",
            path=os.path.relpath(manifest_file_path, settings.repo_root),
            documents_count=len(entries),
        )
    except Exception as e:
        logger.error("Failed to write ingestion manifest", error=str(e))
        return 1

    logger.info("Ingestion pipeline finished successfully")
    return 0


if __name__ == "__main__":
    sys.exit(main())
