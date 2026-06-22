"""Load per-tenant supply chain compliance profiles from YAML."""

from __future__ import annotations

from pathlib import Path

import yaml
from pydantic import BaseModel, Field

from phase_0_foundation.config.settings import get_settings
from phase_0_foundation.schemas.models import ComplianceDomain
from phase_0_foundation.shared.exceptions import TenantNotFoundError


class TenantConfig(BaseModel):
    """
    Supply-chain company profile.

    Why YAML per tenant?
    - Non-developers (compliance teams) can edit domains/jurisdictions without code changes.
    - Alternative: database-backed tenant config — better at scale, heavier for Phase 0.
    - Alternative: single .env per tenant — doesn't scale beyond one company.
    """

    tenant_id: str
    display_name: str
    jurisdictions: list[str] = Field(default_factory=lambda: ["US", "EU"])
    compliance_domains: list[ComplianceDomain] = Field(
        default_factory=lambda: [ComplianceDomain.GENERAL]
    )
    document_sources: list[str] = Field(default_factory=list)
    default_disclaimer: str = (
        "This assistant provides informational guidance from your compliance corpus. "
        "It is not legal advice. Consult your compliance team for binding decisions."
    )
    enabled: bool = True


def load_tenant(tenant_id: str, tenants_dir: Path | None = None) -> TenantConfig:
    """Load tenant YAML from config/tenants/{tenant_id}.yaml."""
    settings = get_settings()
    base = tenants_dir or settings.tenants_dir
    path = base / f"{tenant_id}.yaml"

    if not path.exists():
        raise TenantNotFoundError(
            f"Tenant profile not found: {tenant_id} (expected {path})"
        )

    with path.open(encoding="utf-8") as f:
        raw = yaml.safe_load(f)

    return TenantConfig.model_validate(raw)
