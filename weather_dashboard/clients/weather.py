"""Weather client: coordinates -> current snapshot + 7-day forecast."""

from __future__ import annotations

import httpx

from weather_dashboard.clients.base import BaseAPIClient
from weather_dashboard.config import settings
from weather_dashboard.constants import CURRENT_VARIABLES, DAILY_VARIABLES, FORECAST_URL
from weather_dashboard.decorators import log_calls
from weather_dashboard.exceptions import WeatherFetchError
from weather_dashboard.models import ForecastResponse, Location


class WeatherClient(BaseAPIClient):
    """Fetches current + daily forecast for a `Location` in a single request."""

    @log_calls
    async def fetch_forecast(self, location: Location) -> ForecastResponse:
        """Return a validated `ForecastResponse` for the given location.

        Raises `WeatherFetchError` if the request fails.
        """
        params = {
            "latitude": location.latitude,
            "longitude": location.longitude,
            "current": ",".join(CURRENT_VARIABLES),
            "daily": ",".join(DAILY_VARIABLES),
            "timezone": location.timezone,
            "forecast_days": settings.forecast_days,
        }
        try:
            payload = await self._get_json(FORECAST_URL, params)
        except httpx.HTTPError as exc:
            raise WeatherFetchError(
                f"Weather request failed for {location.city!r}: {exc}"
            ) from exc

        forecast = ForecastResponse.model_validate(payload)
        self._log.debug("Weather data received for %s", location.city)
        return forecast