"""FastAPI Application bootstrap and lifetime configurations."""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import AsyncGenerator

import structlog
from fastapi import FastAPI

from phase_0_foundation.config.settings import get_settings
from phase_0_foundation.shared.logging import configure_logging
from phase_8_orchestration.api.middleware import CorrelationIDMiddleware
from phase_8_orchestration.api.routes import router
from phase_8_orchestration.pipeline.chat_pipeline import ChatPipeline

logger = structlog.get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    # 1. Startup phase
    settings = get_settings()
    configure_logging(settings)
    
    logger.info("api_startup_initiating")
    
    # Instantiate the end-to-end ChatPipeline if not already present (allows test overrides)
    if not hasattr(app.state, "pipeline"):
        pipeline = ChatPipeline(settings)
        app.state.pipeline = pipeline
    
    logger.info("api_startup_complete")
    yield
    
    # 2. Shutdown phase
    logger.info("api_shutdown_complete")


def create_app() -> FastAPI:
    """Builds and configures the FastAPI application instance."""
    app = FastAPI(
        title="RAG Compliance Chatbot API",
        description="Phase 8 Orchestration Service",
        version="0.1.0",
        lifespan=lifespan,
    )

    # Register middlewares
    app.add_middleware(CorrelationIDMiddleware)

    # Mount routes
    app.include_router(router)

    return app


# Single application instance
app = create_app()
