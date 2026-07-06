"""Geocoding client: city name -> geographic coordinates."""

from __future__ import annotations

import httpx

from weather_dashboard.clients.base import BaseAPIClient
from weather_dashboard.config import settings
from weather_dashboard.constants import GEOCODING_URL
from weather_dashboard.decorators import log_calls
from weather_dashboard.exceptions import GeocodingError
from weather_dashboard.models import GeocodingResponse, Location


class GeocodingClient(BaseAPIClient):
    """Resolves a city name to a `Location` via the Open-Meteo geocoding API."""

    @log_calls
    async def geocode(self, city: str, country: str = "") -> Location:
        """Return the best-match `Location` for a city name.

        Raises `CityNotFoundError` if the API returns no results, or
        `GeocodingError` if the request itself fails.
        """
        params = {
            "name": city,
            "count": settings.geocoding_count,
            "language": "en",
            "format": "json",
        }
        try:
            payload = await self._get_json(GEOCODING_URL, params)
        except httpx.HTTPError as exc:
            raise GeocodingError(f"Geocoding request failed for {city!r}: {exc}") from exc

        response = GeocodingResponse.model_validate(payload)
        location = Location.from_geocoding(city, country, response.best_match(city))
        self._log.debug(
            "Geocoding %s -> lat=%.4f, lon=%.4f",
            city,
            location.latitude,
            location.longitude,
        )
        return location