"""Generate trace-back identifiers for pipeline and chat runs."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone


def _prefix(prefix: str) -> str:
    ts = datetime.now(timezone.utc).strftime("%Y%m%d")
    short = uuid.uuid4().hex[:8]
    return f"{prefix}_{ts}_{short}"


def new_run_id() -> str:
    return _prefix("run")


def new_correlation_id() -> str:
    return _prefix("corr")


def new_document_id() -> str:
    return _prefix("doc")


def new_chunk_id() -> str:
    return _prefix("chunk")


def new_ingestion_run_id() -> str:
    return _prefix("ing")
