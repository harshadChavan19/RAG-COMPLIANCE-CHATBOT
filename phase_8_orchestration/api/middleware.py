"""Middleware for correlation ID tracking in FastAPI requests."""

from __future__ import annotations

import contextvars
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from phase_0_foundation.shared.ids import new_run_id

# Context variable to hold correlation ID for logging/tracing
CORRELATION_ID_CTX = contextvars.ContextVar("correlation_id", default="")


class CorrelationIDMiddleware(BaseHTTPMiddleware):
    """Middleware that injects, validates, and propagates correlation IDs across service boundaries."""

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        # 1. Fetch from header or generate
        correlation_id = request.headers.get("X-Correlation-ID")
        if not correlation_id:
            # Generate a new unique correlation ID
            correlation_id = f"corr_{new_run_id()}"

        # 2. Attach to request state and context variable
        request.state.correlation_id = correlation_id
        token = CORRELATION_ID_CTX.set(correlation_id)

        # 3. Process request
        try:
            response = await call_next(request)
        finally:
            CORRELATION_ID_CTX.reset(token)

        # 4. Attach to response headers if not already set by endpoint
        if "X-Correlation-ID" not in response.headers:
            response.headers["X-Correlation-ID"] = correlation_id
        return response


def get_correlation_id() -> str:
    """Retrieves the current context's correlation ID."""
    return CORRELATION_ID_CTX.get()
