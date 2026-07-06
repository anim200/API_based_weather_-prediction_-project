"""Logging configuration for the dashboard.

The spec requires a console logger named ``weather_dashboard`` at DEBUG level
with a fixed format. `setup_logging` configures that once; modules obtain
child loggers via `get_logger(__name__)` so log lines reveal their origin
while still rolling up to the single configured handler.
"""

from __future__ import annotations

import logging
import sys
from typing import Final

LOGGER_NAME: Final[str] = "weather_dashboard"
LOG_FORMAT: Final[str] = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
DATE_FORMAT: Final[str] = "%Y-%m-%d %H:%M:%S"


def setup_logging(level: int = logging.DEBUG) -> logging.Logger:
    """Configure the package logger with a single console handler.

    Idempotent: repeated calls will not attach duplicate handlers, which
    matters because option 6 (re-fetch) may re-enter setup paths.
    """
    logger = logging.getLogger(LOGGER_NAME)
    logger.setLevel(level)

    if not logger.handlers:
        handler = logging.StreamHandler(stream=sys.stdout)
        handler.setLevel(level)
        handler.setFormatter(logging.Formatter(fmt=LOG_FORMAT, datefmt=DATE_FORMAT))
        logger.addHandler(handler)

    # Do not let records bubble up to the root logger (avoids double printing).
    logger.propagate = False
    return logger


def get_logger(name: str | None = None) -> logging.Logger:
    """Return a logger under the ``weather_dashboard`` namespace.

    Pass ``__name__`` from a module to get a child logger such as
    ``weather_dashboard.clients.geocoding``.
    """
    if name is None or name == LOGGER_NAME:
        return logging.getLogger(LOGGER_NAME)
    # Normalise "weather_dashboard.clients.geocoding" style names.
    short = name.split(".")[-1] if name.startswith(LOGGER_NAME) else name
    return logging.getLogger(f"{LOGGER_NAME}.{short}")