"""Fetch service: concurrent geocoding + weather for the whole city list.

Two rounds, each fanned out with ``asyncio.gather`` but throttled by a shared
``asyncio.Semaphore`` so we never exceed ``settings.max_concurrency`` in-flight
requests (which is what triggers HTTP 429 rate-limit responses).

``return_exceptions=True`` means one failing city is logged and skipped rather
than aborting the batch, matching the spec's "N/10 cities resolved" reporting.
"""

from __future__ import annotations

import asyncio
import time
from collections.abc import Sequence

import httpx

from weather_dashboard.clients import GeocodingClient, WeatherClient
from weather_dashboard.clients.base import Geocoder, WeatherProvider
from weather_dashboard.config import settings
from weather_dashboard.logging_config import get_logger
from weather_dashboard.models import CityWeather, ForecastResponse, Location

log = get_logger(__name__)


async def _geocode_all(
    geocoder: Geocoder,
    cities: Sequence[tuple[str, str]],
    semaphore: asyncio.Semaphore,
) -> list[Location | None]:
    """Round 1: resolve every city concurrently; None marks a failure."""

    async def _guarded(city: str, country: str) -> Location:
        async with semaphore:  # cap simultaneous requests to avoid 429s
            return await geocoder.geocode(city, country)

    tasks = [_guarded(city, country) for city, country in cities]
    outcomes = await asyncio.gather(*tasks, return_exceptions=True)

    locations: list[Location | None] = []
    for (city, _), outcome in zip(cities, outcomes):
        if isinstance(outcome, Exception):
            log.error("Geocoding failed for %s: %s", city, outcome)
            locations.append(None)
        else:
            locations.append(outcome)
    return locations


async def _fetch_all_weather(
    provider: WeatherProvider,
    locations: Sequence[Location | None],
    semaphore: asyncio.Semaphore,
) -> list[CityWeather]:
    """Round 2: fetch weather for every resolved location concurrently."""
    resolved = [loc for loc in locations if loc is not None]

    async def _guarded(location: Location) -> ForecastResponse:
        async with semaphore:  # cap simultaneous requests to avoid 429s
            return await provider.fetch_forecast(location)

    tasks = [_guarded(loc) for loc in resolved]
    outcomes = await asyncio.gather(*tasks, return_exceptions=True)

    results: list[CityWeather] = []
    for location, outcome in zip(resolved, outcomes):
        if isinstance(outcome, Exception):
            log.error("Weather fetch failed for %s: %s", location.city, outcome)
        else:
            results.append(CityWeather(location=location, forecast=outcome))
    return results


async def fetch_weather(
    cities: Sequence[tuple[str, str]],
    *,
    client: httpx.AsyncClient | None = None,
) -> list[CityWeather]:
    """Run both rounds and return the successfully fetched cities."""
    owns_client = client is None
    http = client or httpx.AsyncClient(timeout=settings.request_timeout)
    try:
        geocoder = GeocodingClient(http)
        provider = WeatherClient(http)
        semaphore = asyncio.Semaphore(settings.max_concurrency)

        log.info("Starting geocoding for %d cities...", len(cities))
        start = time.perf_counter()
        locations = await _geocode_all(geocoder, cities, semaphore)
        resolved = sum(loc is not None for loc in locations)
        log.info(
            "Geocoding complete. %d/%d cities resolved (%.1fs)",
            resolved, len(cities), time.perf_counter() - start,
        )

        log.info("Fetching weather data for %d cities...", resolved)
        start = time.perf_counter()
        results = await _fetch_all_weather(provider, locations, semaphore)
        log.info(
            "Weather fetch complete. %d/%d cities (%.1fs)",
            len(results), resolved, time.perf_counter() - start,
        )
        return results
    finally:
        if owns_client:
            await http.aclose()


def fetch_weather_sync(cities: Sequence[tuple[str, str]]) -> list[CityWeather]:
    """Blocking wrapper so the (synchronous) CLI can drive the async fetch."""
    return asyncio.run(fetch_weather(cities))