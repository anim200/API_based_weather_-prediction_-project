"""Reusable decorators for execution timing and call tracing.

Both decorators transparently support **sync and async** functions, which is
essential here because the API clients are coroutines. They use
``functools.wraps`` so the wrapped function keeps its name, docstring, and
module (important for logging and debugging).
"""

from __future__ import annotations

import asyncio
import functools
import logging
import time
from collections.abc import Callable
from typing import Any, TypeVar

from weather_dashboard.logging_config import get_logger

F = TypeVar("F", bound=Callable[..., Any])


def timed(label: str | None = None, *, level: int = logging.DEBUG) -> Callable[[F], F]:
    """Log how long the decorated function takes to run, in seconds.

    A *parameterised* decorator: ``@timed()`` or ``@timed("geocoding", level=logging.INFO)``.

    Example log line::

        weather_dashboard.geocoding | geocode_city finished in 0.23s
    """

    def decorator(func: F) -> F:
        name = label or func.__name__
        log = get_logger(func.__module__)

        if asyncio.iscoroutinefunction(func):

            @functools.wraps(func)
            async def async_wrapper(*args: Any, **kwargs: Any) -> Any:
                start = time.perf_counter()
                try:
                    return await func(*args, **kwargs)
                finally:
                    log.log(level, "%s finished in %.2fs", name, time.perf_counter() - start)

            return async_wrapper  # type: ignore[return-value]

        @functools.wraps(func)
        def sync_wrapper(*args: Any, **kwargs: Any) -> Any:
            start = time.perf_counter()
            try:
                return func(*args, **kwargs)
            finally:
                log.log(level, "%s finished in %.2fs", name, time.perf_counter() - start)

        return sync_wrapper  # type: ignore[return-value]

    return decorator


def log_calls(func: F) -> F:
    """Trace function entry and exit at DEBUG level.

    Exceptions are logged (with their type) and then re-raised unchanged, so the
    decorator never hides a failure.
    """
    log = get_logger(func.__module__)

    if asyncio.iscoroutinefunction(func):

        @functools.wraps(func)
        async def async_wrapper(*args: Any, **kwargs: Any) -> Any:
            log.debug("calling %s()", func.__name__)
            try:
                result = await func(*args, **kwargs)
            except Exception as exc:
                log.debug("%s() raised %s", func.__name__, exc.__class__.__name__)
                raise
            log.debug("%s() returned", func.__name__)
            return result

        return async_wrapper  # type: ignore[return-value]

    @functools.wraps(func)
    def sync_wrapper(*args: Any, **kwargs: Any) -> Any:
        log.debug("calling %s()", func.__name__)
        try:
            result = func(*args, **kwargs)
        except Exception as exc:
            log.debug("%s() raised %s", func.__name__, exc.__class__.__name__)
            raise
        log.debug("%s() returned", func.__name__)
        return result

    return sync_wrapper  # type: ignore[return-value]