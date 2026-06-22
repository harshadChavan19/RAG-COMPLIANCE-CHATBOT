"""Structured logging setup — JSON in production, readable console in dev."""

from __future__ import annotations

import logging
import sys

import structlog

from phase_0_foundation.config.settings import Settings


def configure_logging(settings: Settings) -> None:
    """
    Configure structlog + stdlib logging.

    Why structlog?
    - Emits JSON logs that Phase 9 telemetry can ingest without custom parsers.
    - Alternative: plain logging — fine for dev, harder to query in audit pipelines.
    - Alternative: loguru — nicer DX but extra dependency; structlog is stdlib-friendly.
    """
    log_level = getattr(logging, settings.log_level.upper(), logging.INFO)

    shared_processors: list[structlog.types.Processor] = [
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
    ]

    if settings.app_env == "development":
        renderer: structlog.types.Processor = structlog.dev.ConsoleRenderer()
    else:
        renderer = structlog.processors.JSONRenderer()

    structlog.configure(
        processors=[
            *shared_processors,
            structlog.processors.format_exc_info,
            renderer,
        ],
        wrapper_class=structlog.make_filtering_bound_logger(log_level),
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(file=sys.stdout),
        cache_logger_on_first_use=True,
    )

    logging.basicConfig(level=log_level, format="%(message)s", stream=sys.stdout)


def get_logger(name: str) -> structlog.stdlib.BoundLogger:
    return structlog.get_logger(name)
