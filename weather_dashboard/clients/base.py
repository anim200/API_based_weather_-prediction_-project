"""Base async HTTP client and the protocols the service layer depends on.

Design notes
------------
* `BaseAPIClient` owns the shared retry/timeout/logging behaviour. The two
  concrete clients inherit it, so retry logic lives in exactly one place.
* An `httpx.AsyncClient` can be *injected* so both clients share a single
  connection pool during a batch fetch; if none is given, the client creates
  and owns its own (and closes it on exit).
* `Geocoder` and `WeatherProvider` are `Protocol`s. The fetch service will
  depend on these abstractions rather than the concrete classes, which keeps
  it testable with fakes (dependency inversion).
"""

from __future__ import annotations

import asyncio
from collections.abc import Mapping
from typing import Any, Protocol, Self, runtime_checkable

import httpx

from weather_dashboard.config import settings
from weather_dashboard.logging_config import get_logger
from weather_dashboard.models import ForecastResponse, Location


@runtime_checkable
class Geocoder(Protocol):
    """Anything that can turn a city name into a `Location`."""

    async def geocode(self, city: str, country: str = "") -> Location: ...


@runtime_checkable
class WeatherProvider(Protocol):
    """Anything that can turn a `Location` into a validated forecast."""

    async def fetch_forecast(self, location: Location) -> ForecastResponse: ...


class BaseAPIClient:
    """Shared async client with retry, timeout, and logging."""

    def __init__(
        self,
        client: httpx.AsyncClient | None = None,
        *,
        max_retries: int | None = None,
    ) -> None:
        self._client = client or httpx.AsyncClient(timeout=settings.request_timeout)
        self._owns_client = client is None
        self._max_retries = max_retries if max_retries is not None else settings.max_retries
        self._log = get_logger(self.__class__.__module__)

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(self, *exc_info: object) -> None:
        await self.aclose()

    async def aclose(self) -> None:
        """Close the underlying client, but only if this instance created it."""
        if self._owns_client:
            await self._client.aclose()

    async def _get_json(self, url: str, params: Mapping[str, Any]) -> dict[str, Any]:
        """GET a URL and return parsed JSON, retrying transient failures.

        Retryable: timeouts, network errors, 5xx, and 429 (rate limited).
        Permanent: all other 4xx client errors (retrying will not help).
        A ``Retry-After`` header, when present, sets the backoff delay.
        """
        last_exc: Exception | None = None
        retry_after = 0.0
        for attempt in range(1, self._max_retries + 1):
            try:
                response = await self._client.get(url, params=dict(params))
                response.raise_for_status()
                return response.json()
            except httpx.HTTPStatusError as exc:
                status = exc.response.status_code
                # 429 (rate limited) is transient despite being a 4xx; other
                # 4xx client errors are permanent and must not be retried.
                if status != 429 and 400 <= status < 500:
                    raise
                last_exc = exc
                header = exc.response.headers.get("Retry-After", "")
                if header.isdigit():
                    retry_after = float(header)
            except (httpx.TimeoutException, httpx.TransportError) as exc:
                last_exc = exc

            self._log.debug(
                "request attempt %d/%d failed: %s", attempt, self._max_retries, last_exc
            )
            if attempt < self._max_retries:
                # Honour Retry-After when the server sends it, else back off linearly.
                await asyncio.sleep(retry_after or 0.5 * attempt)
                retry_after = 0.0

        assert last_exc is not None  # loop always sets it before reaching here
        raise last_exc