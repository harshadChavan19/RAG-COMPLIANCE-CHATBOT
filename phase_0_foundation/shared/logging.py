"""Structured logging setup — JSON in production, readable console in dev."""

from __future__ import annotations

import logging
import sys

import structlog

from phase_0_foundation.config.settings import Settings

_CONFIGURED = False


class _SafeWriter:
    """Wraps a text stream to prevent Windows cp1252 UnicodeEncodeError crashes.

    On Windows, sys.stdout defaults to cp1252, which cannot encode many Unicode
    characters returned by LLM APIs.  This wrapper catches encoding errors at
    the write() level and replaces problematic characters with '?'.
    """

    def __init__(self, stream) -> None:
        self._stream = stream

    def write(self, text: str) -> int:
        try:
            return self._stream.write(text)
        except UnicodeEncodeError:
            safe = text.encode("ascii", errors="replace").decode("ascii")
            return self._stream.write(safe)

    def flush(self) -> None:
        if hasattr(self._stream, "flush"):
            try:
                self._stream.flush()
            except (ValueError, OSError):
                pass  # stream may be closed (e.g. inside Streamlit runtime)


def configure_logging(settings: Settings) -> None:
    """
    Configure structlog + stdlib logging.

    Why structlog?
    - Emits JSON logs that Phase 9 telemetry can ingest without custom parsers.
    - Alternative: plain logging — fine for dev, harder to query in audit pipelines.
    - Alternative: loguru — nicer DX but extra dependency; structlog is stdlib-friendly.
    """
    global _CONFIGURED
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

    safe_out = _SafeWriter(sys.stdout)

    structlog.configure(
        processors=[
            *shared_processors,
            structlog.processors.format_exc_info,
            renderer,
        ],
        wrapper_class=structlog.make_filtering_bound_logger(log_level),
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(file=safe_out),
        cache_logger_on_first_use=True,
    )

    logging.basicConfig(level=log_level, format="%(message)s", stream=safe_out)
    _CONFIGURED = True


def get_logger(name: str) -> structlog.stdlib.BoundLogger:
    global _CONFIGURED
    if not _CONFIGURED:
        # Auto-configure with defaults on first use (e.g. when running inside Streamlit)
        from phase_0_foundation.config.settings import get_settings
        configure_logging(get_settings())
    return structlog.get_logger(name)
