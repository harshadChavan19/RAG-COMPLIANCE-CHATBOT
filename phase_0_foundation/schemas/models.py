"""Shared Pydantic schemas for inter-phase contracts and trace-back."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class ComplianceDomain(str, Enum):
    TRADE = "trade"
    ESG = "esg"
    PRIVACY = "privacy"
    SAFETY = "safety"
    SANCTIONS = "sanctions"
    SUPPLIER_GOVERNANCE = "supplier_governance"
    GENERAL = "general"


class DocumentRecord(BaseModel):
    document_id: str
    tenant_id: str
    source_path: str
    content_hash: str
    compliance_domain: ComplianceDomain = ComplianceDomain.GENERAL
    jurisdiction: str | None = None
    document_type: str | None = None
    effective_date: datetime | None = None
    ingested_at: datetime


class ChunkRecord(BaseModel):
    chunk_id: str
    document_id: str
    tenant_id: str
    text: str
    compliance_domain: ComplianceDomain = ComplianceDomain.GENERAL
    jurisdiction: str | None = None
    document_type: str | None = None
    page_number: int | None = None
    section: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class Citation(BaseModel):
    chunk_id: str
    document_id: str
    source: str
    page_number: int | None = None
    excerpt: str | None = None


class ChatRequest(BaseModel):
    query: str
    tenant_id: str
    session_id: str | None = None
    correlation_id: str | None = None
    jurisdiction: str | None = None
    compliance_domains: list[ComplianceDomain] | None = None


class GuardrailFlag(str, Enum):
    PROMPT_INJECTION = "prompt_injection"
    PII_DETECTED = "pii_detected"
    OFF_TOPIC = "off_topic"
    RATE_LIMITED = "rate_limited"
    HALLUCINATION = "hallucination"
    CITATION_INVALID = "citation_invalid"
    PII_LEAKAGE = "pii_leakage"
    LOW_CONFIDENCE = "low_confidence"


class GuardrailDecision(BaseModel):
    allowed: bool
    reason: str | None = None
    flags: list[GuardrailFlag] = Field(default_factory=list)
    sanitized_text: str | None = None


class ChatResponse(BaseModel):
    answer: str
    citations: list[Citation] = Field(default_factory=list)
    run_id: str
    correlation_id: str
    guardrail_flags: list[GuardrailFlag] = Field(default_factory=list)
    blocked: bool = False


class RetrievalResult(BaseModel):
    chunks: list[ChunkRecord]
    scores: list[float]
    run_id: str


class GenerationResult(BaseModel):
    draft_answer: str
    citations: list[Citation] = Field(default_factory=list)
    model: str
    provider: str
    run_id: str
    token_usage: dict[str, int] = Field(default_factory=dict)


class AuditEvent(BaseModel):
    run_id: str
    correlation_id: str
    tenant_id: str
    phase: str
    event: str
    timestamp: datetime
    duration_ms: float | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class AuditLog(BaseModel):
    """Immutable audit record written by Phase 9."""

    run_id: str
    correlation_id: str
    tenant_id: str
    query_hash: str | None = None
    events: list[AuditEvent] = Field(default_factory=list)


class IngestionManifestEntry(BaseModel):
    document_id: str
    source_path: str
    content_hash: str
    compliance_domain: ComplianceDomain = ComplianceDomain.GENERAL
    jurisdiction: str | None = None


class IngestionManifest(BaseModel):
    run_id: str
    tenant_id: str
    created_at: datetime
    documents: list[IngestionManifestEntry]


class ProcessingManifest(BaseModel):
    run_id: str
    tenant_id: str
    ingestion_run_id: str
    created_at: datetime
    chunk_count: int
    chunks_path: str


class IndexManifestEntry(BaseModel):
    chunk_id: str
    vector_id: str
    document_id: str


class IndexManifest(BaseModel):
    run_id: str
    tenant_id: str
    processing_run_id: str
    created_at: datetime
    collection_name: str
    embedding_provider: str
    embedding_model: str
    entries: list[IndexManifestEntry]
