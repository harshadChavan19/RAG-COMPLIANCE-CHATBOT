"""Metadata extraction and enrichment utilities for compliance documents."""

from __future__ import annotations

import re
from datetime import datetime
from typing import Any
from phase_0_foundation.schemas.models import ChunkRecord, ComplianceDomain

DATE_PATTERN = re.compile(
    r"\b(19|20)\d{2}[-/](0[1-9]|1[0-2])[-/](0[1-9]|[12]\d|3[01])\b"
)
SUPPLIER_ID_PATTERN = re.compile(r"\bsup_[a-zA-Z0-9_-]+\b", re.IGNORECASE)


def parse_date_string(date_str: str) -> datetime | None:
    """Helper to parse a date string into a datetime object."""
    if not date_str:
        return None
    for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%d-%m-%Y", "%d/%m/%Y"):
        try:
            return datetime.strptime(date_str.strip(), fmt)
        except ValueError:
            continue
    return None


def enrich_chunk(
    chunk: ChunkRecord,
    front_matter: dict[str, Any],
    file_name: str,
) -> ChunkRecord:
    """Enrich a ChunkRecord with metadata from front-matter and text parsing."""
    # 1. Document Type
    doc_type = front_matter.get("document_type")
    if not doc_type:
        # Infer from file name or path
        name_lower = file_name.lower()
        if "policy" in name_lower:
            doc_type = "policy"
        elif "regulation" in name_lower or "law" in name_lower:
            doc_type = "regulation"
        elif "waiver" in name_lower:
            doc_type = "waiver"
        elif "registry" in name_lower:
            doc_type = "registry"
        elif "cert" in name_lower:
            doc_type = "certification"
        elif "invoice" in name_lower:
            doc_type = "invoice"
        elif "po-" in name_lower or "purchase_order" in name_lower:
            doc_type = "po"
        else:
            doc_type = chunk.document_type or "general"

    chunk.document_type = doc_type

    # 2. Jurisdiction
    jurisdiction = front_matter.get("jurisdiction")
    if jurisdiction:
        chunk.jurisdiction = str(jurisdiction)

    # 3. Compliance Domain
    domain_val = front_matter.get("compliance_domain")
    if domain_val:
        try:
            chunk.compliance_domain = ComplianceDomain(domain_val.lower())
        except ValueError:
            pass

    # 4. Dates (Effective / Expiry)
    # Check front matter first
    eff_date_raw = front_matter.get("effective_date")
    exp_date_raw = front_matter.get("expiry_date")

    # Fallback to scanning text
    text = chunk.text

    # Extract dates from text using regex
    matches = list(DATE_PATTERN.finditer(text))
    regex_dates = [m.group(0) for m in matches]

    effective_date = None
    expiry_date = None

    if eff_date_raw:
        effective_date = parse_date_string(str(eff_date_raw))
    elif regex_dates:
        effective_date = parse_date_string(regex_dates[0])

    if exp_date_raw:
        if str(exp_date_raw).lower() != "none":
            expiry_date = parse_date_string(str(exp_date_raw))
    elif len(regex_dates) > 1:
        # Check if the second date might be the expiry date (if text has expiry words)
        expiry_match = re.search(
            r"(expiry|expire|until|valid to|valid through)\s*.*?"
            + re.escape(regex_dates[1]),
            text,
            re.IGNORECASE,
        )
        if expiry_match:
            expiry_date = parse_date_string(regex_dates[1])

    # Populate metadata dictionary
    chunk.metadata["document_title"] = front_matter.get(
        "title", file_name.split(".")[0].replace("_", " ").title()
    )

    if effective_date:
        chunk.metadata["effective_date"] = effective_date.isoformat()
    if expiry_date:
        chunk.metadata["expiry_date"] = expiry_date.isoformat()

    # 5. Supplier ID
    supplier_ids = SUPPLIER_ID_PATTERN.findall(text)
    if supplier_ids:
        # Keep unique values, lowercase
        chunk.metadata["supplier_ids"] = list(
            set(sid.lower() for sid in supplier_ids)
        )

    return chunk
