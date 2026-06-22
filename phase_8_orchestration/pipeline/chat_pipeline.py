"""End-to-end Chat Pipeline Orchestration using TelemetryFacade."""

from __future__ import annotations

import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import structlog

from phase_0_foundation.config.settings import Settings
from phase_0_foundation.shared.ids import new_run_id
from phase_0_foundation.shared.logging import get_logger
from phase_0_foundation.schemas.models import (
    ChatRequest,
    ChatResponse,
    GuardrailFlag,
    GuardrailDecision,
    RetrievalResult,
    GenerationResult,
    AuditEvent,
)
from phase_3_indexing.chroma_store import ChromaStore
from phase_3_indexing.embedders import get_embedder
from phase_4_retrieval.retriever import ComplianceRetriever
from phase_5_generation.generator import ComplianceGenerator
from phase_6_input_guardrails.input_guard import InputGuard
from phase_7_output_guardrails.output_guard import OutputGuard
from phase_7_output_guardrails.validators import HallucinationChecker
from phase_9_telemetry.telemetry import TelemetryFacade

logger = get_logger(__name__)


class ChatPipeline:
    """Orchestrates input guardrails, retrieval, generation, output guardrails, and Telemetry logging."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        
        # Initialize dependencies
        self.chroma_store = ChromaStore(settings)
        self.embedder = get_embedder(settings)
        self.retriever = ComplianceRetriever(settings, self.chroma_store, self.embedder)
        self.generator = ComplianceGenerator(settings)
        
        # Guardrails
        self.input_guard = InputGuard()
        self.output_guard = OutputGuard(
            pii_detector=self.input_guard.pii_detector,
            hallucination_checker=HallucinationChecker(llm_provider=self.generator.provider)
        )

    def run(self, request: ChatRequest) -> ChatResponse:
        """Runs the complete E2E pipeline for a ChatRequest."""
        run_id = new_run_id()
        correlation_id = request.correlation_id or f"corr_{run_id}"
        tenant_id = request.tenant_id

        # Keep track of events for trace-back
        events: list[AuditEvent] = []
        start_time = datetime.now(timezone.utc)

        def add_event(phase: str, event_name: str, duration_ms: float | None = None, metadata: dict[str, Any] | None = None) -> None:
            evt = TelemetryFacade.log_event(
                phase=phase,
                event=event_name,
                run_id=run_id,
                correlation_id=correlation_id,
                tenant_id=tenant_id,
                duration_ms=duration_ms,
                metadata=metadata,
            )
            events.append(evt)

        # Tracing E2E span
        trace_span = TelemetryFacade.start_span("chat_pipeline_e2e", run_id, f"span_{run_id}")
        trace_span.__enter__()

        # Record Metric: request start
        TelemetryFacade.record_counter("chat_requests_total", 1.0, {"tenant_id": tenant_id})
        add_event("pipeline", "started", metadata={"query_len": len(request.query)})

        try:
            # 1. Input Guardrails
            guard_start = datetime.now(timezone.utc)
            input_decision = self.input_guard.validate(request.query)
            guard_duration = (datetime.now(timezone.utc) - guard_start).total_seconds() * 1000.0

            add_event(
                "phase_6_input_guardrails",
                "completed",
                duration_ms=guard_duration,
                metadata={
                    "allowed": input_decision.allowed,
                    "flags": [f.value for f in input_decision.flags],
                    "reason": input_decision.reason,
                },
            )

            if not input_decision.allowed:
                TelemetryFacade.record_counter("guardrail_blocks_total", 1.0, {"type": "input", "reason": input_decision.reason or "unknown"})
                response = ChatResponse(
                    answer=input_decision.reason or "Query blocked by input guardrails.",
                    citations=[],
                    run_id=run_id,
                    correlation_id=correlation_id,
                    guardrail_flags=input_decision.flags,
                    blocked=True,
                )
                trace_span.__exit__(None, None, None)
                TelemetryFacade.write_audit_log(run_id, correlation_id, tenant_id, request.query, events)
                return response

            query_to_use = input_decision.sanitized_text or request.query

            # 2. Retrieval
            retrieval_start = datetime.now(timezone.utc)
            retrieval_result = self.retriever.retrieve(
                query=query_to_use,
                tenant_id=tenant_id,
                jurisdiction=request.jurisdiction,
                compliance_domains=request.compliance_domains,
            )
            retrieval_duration = (datetime.now(timezone.utc) - retrieval_start).total_seconds() * 1000.0

            # Record retrieval latency metric (convert ms to seconds)
            TelemetryFacade.record_histogram("retrieval_latency_seconds", retrieval_duration / 1000.0, {"tenant_id": tenant_id})

            add_event(
                "phase_4_retrieval",
                "completed",
                duration_ms=retrieval_duration,
                metadata={
                    "chunks_found": len(retrieval_result.chunks),
                    "chunk_ids": [c.chunk_id for c in retrieval_result.chunks],
                },
            )

            # 3. Generation
            generation_start = datetime.now(timezone.utc)
            generation_result = self.generator.generate(
                query=query_to_use,
                chunks=retrieval_result.chunks,
            )
            generation_duration = (datetime.now(timezone.utc) - generation_start).total_seconds() * 1000.0

            # Record generation latency metric (convert ms to seconds)
            TelemetryFacade.record_histogram("generation_latency_seconds", generation_duration / 1000.0, {"tenant_id": tenant_id})

            # Record token usage metrics
            token_usage = generation_result.token_usage or {}
            for k_usage, v_usage in token_usage.items():
                TelemetryFacade.record_counter("llm_tokens_total", float(v_usage), {"type": k_usage, "model": generation_result.model})

            add_event(
                "phase_5_generation",
                "completed",
                duration_ms=generation_duration,
                metadata={
                    "model": generation_result.model,
                    "provider": generation_result.provider,
                    "token_usage": generation_result.token_usage,
                    "citation_count": len(generation_result.citations),
                },
            )

            # 4. Output Guardrails
            output_guard_start = datetime.now(timezone.utc)
            output_decision = self.output_guard.validate(
                answer=generation_result.draft_answer,
                chunks=retrieval_result.chunks,
            )
            output_guard_duration = (datetime.now(timezone.utc) - output_guard_start).total_seconds() * 1000.0

            all_flags = list(set(input_decision.flags + output_decision.flags))

            add_event(
                "phase_7_output_guardrails",
                "completed",
                duration_ms=output_guard_duration,
                metadata={
                    "allowed": output_decision.allowed,
                    "flags": [f.value for f in output_decision.flags],
                    "reason": output_decision.reason,
                },
            )

            if not output_decision.allowed:
                TelemetryFacade.record_counter("guardrail_blocks_total", 1.0, {"type": "output", "reason": output_decision.reason or "unknown"})
                response = ChatResponse(
                    answer=output_decision.reason or "Response blocked by output guardrails.",
                    citations=[],
                    run_id=run_id,
                    correlation_id=correlation_id,
                    guardrail_flags=all_flags,
                    blocked=True,
                )
                trace_span.__exit__(None, None, None)
                TelemetryFacade.write_audit_log(run_id, correlation_id, tenant_id, request.query, events)
                return response

            # Valid response
            response = ChatResponse(
                answer=output_decision.sanitized_text or generation_result.draft_answer,
                citations=generation_result.citations,
                run_id=run_id,
                correlation_id=correlation_id,
                guardrail_flags=all_flags,
                blocked=False,
            )

            total_duration = (datetime.now(timezone.utc) - start_time).total_seconds() * 1000.0
            
            # Record total pipeline latency metric
            TelemetryFacade.record_histogram("pipeline_latency_seconds", total_duration / 1000.0, {"tenant_id": tenant_id})
            
            add_event("pipeline", "completed", duration_ms=total_duration)
            trace_span.__exit__(None, None, None)
            
            TelemetryFacade.write_audit_log(run_id, correlation_id, tenant_id, request.query, events)
            return response

        except Exception as e:
            logger.exception("pipeline_failed", run_id=run_id, error=str(e))
            add_event("pipeline", "failed", metadata={"error": str(e)})
            trace_span.__exit__(type(e), e, None)
            response = ChatResponse(
                answer="An internal server error occurred while processing your request.",
                citations=[],
                run_id=run_id,
                correlation_id=correlation_id,
                guardrail_flags=[],
                blocked=True,
            )
            TelemetryFacade.write_audit_log(run_id, correlation_id, tenant_id, request.query, events)
            return response
