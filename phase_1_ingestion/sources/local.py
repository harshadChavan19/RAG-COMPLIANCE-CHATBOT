"""Local filesystem source adapter for discovering and loading compliance documents."""

from __future__ import annotations

import logging
import os
from pathlib import Path
import shutil

from phase_0_foundation.config.settings import Settings
from phase_0_foundation.config.tenant_loader import TenantConfig
from phase_0_foundation.schemas.models import ComplianceDomain, IngestionManifestEntry
from phase_0_foundation.shared.hashing import sha256_file
from phase_0_foundation.shared.ids import new_document_id

logger = logging.getLogger(__name__)


class LocalSourceAdapter:
    """Discovers files in configured directories, hashes them, and copies them to raw storage."""

    def __init__(self, tenant_config: TenantConfig, settings: Settings) -> None:
        self.tenant_config = tenant_config
        self.settings = settings
        self.valid_extensions = {".txt", ".pdf", ".docx", ".csv", ".md"}

    def scan(self) -> list[IngestionManifestEntry]:
        """Scan document_sources, copy to raw storage, and return manifest entries."""
        entries: list[IngestionManifestEntry] = []
        tenant_id = self.tenant_config.tenant_id

        # Target raw directory for this tenant
        raw_dest_dir = self.settings.tenant_raw_dir(tenant_id)
        raw_dest_dir.mkdir(parents=True, exist_ok=True)

        for source_path_str in self.tenant_config.document_sources:
            # Resolve relative paths against repo root
            source_dir = Path(source_path_str)
            if not source_dir.is_absolute():
                source_dir = self.settings.repo_root / source_dir

            if not source_dir.exists():
                logger.warning(
                    "Configured source path does not exist: %s (skipping)",
                    source_dir,
                )
                continue

            if source_dir.is_file():
                files_to_scan = [source_dir]
                # If it's a single file, the base source directory is its parent
                base_dir = source_dir.parent
            else:
                # Scan recursively
                files_to_scan = [
                    p for p in source_dir.rglob("*") if p.is_file()
                ]
                base_dir = source_dir

            for file_path in files_to_scan:
                ext = file_path.suffix.lower()
                if ext not in self.valid_extensions:
                    continue

                # Compute content hash
                content_hash = f"sha256:{sha256_file(str(file_path))}"

                # Infer compliance domain from the directory/file path
                domain = self._infer_compliance_domain(file_path)

                # Infer jurisdiction from the directory/file path
                jurisdiction = self._infer_jurisdiction(file_path)

                # Determine target raw path
                # We preserve the name of the source folder (e.g. policies/regulations)
                # to classify raw files correctly.
                rel_path = file_path.relative_to(base_dir)
                target_folder = raw_dest_dir / base_dir.name
                target_file_path = target_folder / rel_path

                # Ensure destination folder exists
                target_file_path.parent.mkdir(parents=True, exist_ok=True)

                # Copy file if it is not already there or if it changed
                # If they are different or target doesn't exist, we copy it
                should_copy = True
                if target_file_path.exists():
                    target_hash = f"sha256:{sha256_file(str(target_file_path))}"
                    if target_hash == content_hash:
                        should_copy = False

                if should_copy:
                    shutil.copy2(file_path, target_file_path)
                    logger.info("Copied raw file: %s -> %s", file_path, target_file_path)
                else:
                    logger.debug("File already exists and matches hash: %s", target_file_path)

                # Get path relative to repository root for manifest portability
                manifest_source_path = os.path.relpath(
                    target_file_path,
                    self.settings.repo_root,
                ).replace("\\", "/")

                # Generate new document ID
                doc_id = new_document_id()

                entry = IngestionManifestEntry(
                    document_id=doc_id,
                    source_path=manifest_source_path,
                    content_hash=content_hash,
                    compliance_domain=domain,
                    jurisdiction=jurisdiction,
                )
                entries.append(entry)

        return entries

    def _infer_compliance_domain(self, file_path: Path) -> ComplianceDomain:
        """Infer compliance domain from the file name or folder structure."""
        path_str = str(file_path).lower()

        # Check path against available domains
        for domain in ComplianceDomain:
            if domain.value in path_str:
                return domain

        # Check for specific keywords
        if "policy" in path_str or "conduct" in path_str or "registry" in path_str:
            return ComplianceDomain.SUPPLIER_GOVERNANCE
        if "regulation" in path_str or "law" in path_str or "customs" in path_str:
            return ComplianceDomain.TRADE
        if "waiver" in path_str or "screen" in path_str or "ofac" in path_str:
            return ComplianceDomain.SANCTIONS

        return ComplianceDomain.GENERAL

    def _infer_jurisdiction(self, file_path: Path) -> str | None:
        """Infer jurisdiction from file name or folder structure (e.g. US, EU, UK)."""
        path_parts = [part.upper() for part in file_path.parts]
        file_name_upper = file_path.name.upper()

        # Check for standard jurisdictions
        for j in ["US", "EU", "UK"]:
            # Check if jurisdiction is a folder name or part of the filename (as a word boundary)
            if j in path_parts or f"_{j}_" in file_name_upper or file_name_upper.startswith(f"{j}_"):
                return j
            if file_name_upper.endswith(f"_{j}") or file_name_upper.split(".")[0].endswith(f"_{j}"):
                return j

        # If the file path contains "global", jurisdiction is None/Global
        if "GLOBAL" in [p.upper() for p in file_path.parts] or "GLOBAL" in file_name_upper:
            return "Global"

        # Fallback to the tenant's first configured jurisdiction if available
        if self.tenant_config.jurisdictions:
            return self.tenant_config.jurisdictions[0]

        return None
