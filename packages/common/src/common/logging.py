"""Structured JSON logging used by every fx-ai-trader service.

Usage:

    from common import configure_logging, get_logger

    configure_logging()
    log = get_logger(__name__)
    log.info("ran", command="collect", instrument="EUR_USD", n_candles=12)

The output is one JSON object per line — easy to grep, easy to ship to
Render's log drains or any aggregator.
"""
from __future__ import annotations

import logging
import sys
from typing import Any

import structlog


def configure_logging(level: str | int = "INFO") -> None:
    """Configure stdlib logging + structlog to emit JSON lines on stdout.

    Idempotent — safe to call multiple times.
    """
    if isinstance(level, str):
        level = level.upper()

    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=level,
        force=True,
    )

    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso", utc=True),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(
            logging.getLevelNamesMapping().get(level, logging.INFO)
            if isinstance(level, str)
            else level
        ),
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True,
    )


def get_logger(name: str | None = None, **initial_context: Any) -> structlog.stdlib.BoundLogger:
    """Get a structlog logger pre-bound with the given context."""
    log = structlog.get_logger(name)
    if initial_context:
        log = log.bind(**initial_context)
    return log
