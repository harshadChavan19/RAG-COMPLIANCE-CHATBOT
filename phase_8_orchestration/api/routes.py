"""FastAPI routing endpoints for Chat, Streaming, Health, and Traces."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import AsyncGenerator

import structlog
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.responses import StreamingResponse

from phase_0_foundation.config.settings import Settings, get_settings
from phase_0_foundation.schemas.models import ChatRequest, ChatResponse
from phase_0_foundation.shared.ids import new_run_id
from phase_8_orchestration.pipeline.chat_pipeline import ChatPipeline

logger = structlog.get_logger(__name__)

router = APIRouter(prefix="/v1")


# Dependency injection for ChatPipeline
def get_pipeline(request: Request) -> ChatPipeline:
    return request.app.state.pipeline


@router.post(
    "/chat",
    response_model=ChatResponse,
    status_code=status.HTTP_200_OK,
    summary="Synchronous Chat Endpoint",
)
async def chat(
    request_data: ChatRequest,
    request: Request,
    response: Response,
    pipeline: ChatPipeline = Depends(get_pipeline),
) -> ChatResponse:
    """Processes a user query through guardrails, retrieval, generation, and output validation."""
    # Ensure correlation ID from middleware is propagated
    if not request_data.correlation_id and hasattr(request.state, "correlation_id"):
        request_data.correlation_id = request.state.correlation_id

    # Run the E2E pipeline (offload synchronous CPU/LLM work to threadpool)
    result = await asyncio.to_thread(pipeline.run, request_data)
    
    # Sync response header with final correlation ID
    response.headers["X-Correlation-ID"] = result.correlation_id
    return result


@router.post(
    "/chat/stream",
    summary="SSE Streaming Chat Endpoint",
)
async def chat_stream(
    request_data: ChatRequest,
    request: Request,
    pipeline: ChatPipeline = Depends(get_pipeline),
) -> StreamingResponse:
    """Streams the ChatResponse pipeline events and generated tokens as Server-Sent Events (SSE)."""
    if not request_data.correlation_id and hasattr(request.state, "correlation_id"):
        request_data.correlation_id = request.state.correlation_id

    # Resolve final correlation ID before starting streaming
    correlation_id = request_data.correlation_id
    if not correlation_id:
        correlation_id = f"corr_{new_run_id()}"
        request_data.correlation_id = correlation_id

    async def event_generator() -> AsyncGenerator[str, None]:
        # Run E2E pipeline in threadpool
        response = await asyncio.to_thread(pipeline.run, request_data)

        # 1. Yield guardrails / retrieval event
        yield f"event: pipeline_info\ndata: {json.dumps({'run_id': response.run_id, 'correlation_id': response.correlation_id, 'blocked': response.blocked})}\n\n"
        await asyncio.sleep(0.1)

        if response.blocked:
            # Output blocked message as single block
            yield f"event: content\ndata: {json.dumps({'text': response.answer})}\n\n"
            yield f"event: done\ndata: {response.model_dump_json()}\n\n"
            return

        # 2. Yield text tokens incrementally to simulate real SSE streaming
        words = response.answer.split(" ")
        for i, word in enumerate(words):
            chunk = word + (" " if i < len(words) - 1 else "")
            yield f"event: content\ndata: {json.dumps({'text': chunk})}\n\n"
            # Yield quickly to simulate token generation rate
            await asyncio.sleep(0.04)

        # 3. Yield final citations and completion event
        yield f"event: done\ndata: {response.model_dump_json()}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"X-Correlation-ID": correlation_id},
    )


@router.get(
    "/health",
    status_code=status.HTTP_200_OK,
    summary="Service Health Check",
)
async def health(
    pipeline: ChatPipeline = Depends(get_pipeline),
) -> dict[str, Any]:
    """Evaluates the health of the API and vector database store connection."""
    try:
        # Check Chroma DB heartbeat or version
        heartbeat = pipeline.chroma_store.client.heartbeat()
        db_ok = heartbeat is not None
    except Exception as e:
        logger.error("database_health_check_failed", error=str(e))
        db_ok = False

    if not db_ok:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database service is unavailable",
        )

    return {
        "status": "healthy",
        "database": "connected",
        "timestamp": Path("data/manifests/audit").stat().st_mtime, # proxy or system time
    }


@router.get(
    "/trace/{run_id}",
    status_code=status.HTTP_200_OK,
    summary="Auditor Trace Route",
)
async def get_trace(
    run_id: str,
) -> dict[str, Any]:
    """Retrieves the immutable audit log for a given run ID (auditor trace-back)."""
    audit_file = Path("data/manifests/audit") / f"{run_id}.json"
    if not audit_file.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Trace log for run_id '{run_id}' not found.",
        )

    try:
        content = audit_file.read_text(encoding="utf-8")
        return json.loads(content)
    except Exception as e:
        logger.error("failed_reading_audit_file", run_id=run_id, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to parse trace log file.",
        )


@router.get(
    "/metrics",
    summary="Prometheus Metrics Endpoint",
)
async def get_metrics() -> Response:
    """Exposes structured application metrics in Prometheus exposition text format."""
    from phase_9_telemetry.telemetry import TelemetryFacade
    metrics_text = TelemetryFacade.get_prometheus_metrics()
    return Response(content=metrics_text, media_type="text/plain; version=0.0.4")
