"""Unit and integration tests for Phase 1 — Ingestion."""

from __future__ import annotations

import json
from pathlib import Path
import pytest

from phase_0_foundation.config.settings import Settings
from phase_0_foundation.config.tenant_loader import TenantConfig
from phase_0_foundation.schemas.models import ComplianceDomain
from phase_0_foundation.shared.hashing import sha256_file
from phase_1_ingestion.sources.local import LocalSourceAdapter
from phase_1_ingestion.run import main


def test_local_source_adapter_scan(tmp_path: Path) -> None:
    # 1. Prepare test directories
    source_dir = tmp_path / "source_docs"
    policies_dir = source_dir / "policies"
    regulations_dir = source_dir / "regulations"
    policies_dir.mkdir(parents=True)
    regulations_dir.mkdir(parents=True)

    # 2. Write sample files
    esg_file = policies_dir / "esg_conduct.txt"
    esg_file.write_text("ESG Policy details carbon emissions", encoding="utf-8")

    waiver_file = regulations_dir / "waiver_US_license.txt"
    waiver_file.write_text("US Customs temporary waiver details", encoding="utf-8")

    # Invalid file extension (should be ignored)
    invalid_file = policies_dir / "log.tmp"
    invalid_file.write_text("temporary logs", encoding="utf-8")

    # 3. Setup mock settings and tenant config
    raw_dir = tmp_path / "raw"
    manifests_dir = tmp_path / "manifests"

    settings = Settings(
        repo_root=tmp_path,
        data_dir=tmp_path,
        raw_data_dir=raw_dir,
        manifests_dir=manifests_dir,
    )

    tenant_config = TenantConfig(
        tenant_id="test_tenant",
        display_name="Test Tenant",
        jurisdictions=["US"],
        compliance_domains=[ComplianceDomain.ESG, ComplianceDomain.TRADE],
        document_sources=[str(policies_dir), str(regulations_dir)],
    )

    # 4. Run the scanner
    adapter = LocalSourceAdapter(tenant_config, settings)
    entries = adapter.scan()

    # 5. Assertions
    # Only the txt files should be scanned (2 out of 3)
    assert len(entries) == 2

    # Check copy operation
    copied_esg = raw_dir / "test_tenant" / "policies" / "esg_conduct.txt"
    copied_waiver = raw_dir / "test_tenant" / "regulations" / "waiver_US_license.txt"

    assert copied_esg.is_file()
    assert copied_waiver.is_file()
    assert (raw_dir / "test_tenant" / "policies" / "log.tmp").exists() is False

    # Check manifest entries fields
    # Find ESG entry
    esg_entry = next(e for e in entries if "esg_conduct.txt" in e.source_path)
    assert esg_entry.compliance_domain == ComplianceDomain.ESG
    assert esg_entry.content_hash == f"sha256:{sha256_file(str(esg_file))}"

    # Find US Waiver entry
    waiver_entry = next(e for e in entries if "waiver_US_license.txt" in e.source_path)
    assert waiver_entry.jurisdiction == "US"
    assert waiver_entry.compliance_domain == ComplianceDomain.TRADE  # Inferred from 'regulations' path keyword


def test_cli_run_pipeline(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # 1. Setup mock tenant and source files
    source_dir = tmp_path / "source_docs"
    policies_dir = source_dir / "policies"
    policies_dir.mkdir(parents=True)

    test_doc = policies_dir / "supplier_policy.txt"
    test_doc.write_text("Supplier code of conduct and safety regulations", encoding="utf-8")

    # Mock settings
    settings = Settings(
        repo_root=tmp_path,
        data_dir=tmp_path,
        raw_data_dir=tmp_path / "raw",
        manifests_dir=tmp_path / "manifests",
        tenants_dir=tmp_path / "tenants",
    )
    settings.ensure_data_dirs()

    # Write tenant YAML config to the mock directory
    tenant_yaml = """
tenant_id: test_cli_tenant
display_name: Test CLI Tenant
jurisdictions:
  - US
compliance_domains:
  - esg
  - supplier_governance
document_sources:
  - {source_path}
enabled: true
""".format(source_path=str(policies_dir).replace("\\", "/"))

    tenant_config_path = tmp_path / "tenants" / "test_cli_tenant.yaml"
    tenant_config_path.parent.mkdir(parents=True, exist_ok=True)
    tenant_config_path.write_text(tenant_yaml, encoding="utf-8")

    # Patch settings and load functions
    monkeypatch.setattr("phase_1_ingestion.run.get_settings", lambda: settings)
    monkeypatch.setattr("phase_0_foundation.config.tenant_loader.get_settings", lambda: settings)


    # 2. Run CLI programmatically
    # Mock sys.argv to pass the tenant ID argument
    monkeypatch.setattr("sys.argv", ["run.py", "--tenant", "test_cli_tenant"])

    exit_code = main()
    assert exit_code == 0

    # 3. Verify output manifest was created
    manifests = list(settings.manifests_dir.glob("ingestion_ing_*.json"))
    assert len(manifests) == 1
    manifest_path = manifests[0]

    with manifest_path.open(encoding="utf-8") as f:
        data = json.load(f)

    assert data["tenant_id"] == "test_cli_tenant"
    assert len(data["documents"]) == 1
    assert "supplier_policy.txt" in data["documents"][0]["source_path"]
    assert data["documents"][0]["compliance_domain"] == "supplier_governance"
