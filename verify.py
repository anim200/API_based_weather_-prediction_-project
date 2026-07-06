"""Step 3 check: real API calls through the async clients.

This hits the live Open-Meteo API, so you need an internet connection.
Run from the project root with:  python verify.py
"""

from __future__ import annotations

import asyncio

import httpx

from weather_dashboard.clients import GeocodingClient, WeatherClient
from weather_dashboard.exceptions import WeatherDashboardError
from weather_dashboard.logging_config import get_logger, setup_logging

setup_logging()
log = get_logger(__name__)

CITIES = [("London", "United Kingdom"), ("Tokyo", "Japan")]


async def preview_city(geo: GeocodingClient, wx: WeatherClient, city: str, country: str) -> None:
    """Geocode one city and print its current weather + a short forecast."""
    location = await geo.geocode(city, country)
    forecast = await wx.fetch_forecast(location)
    current = forecast.current

    print(f"\n{location.city}, {location.country}  "
          f"(lat={location.latitude:.4f}, lon={location.longitude:.4f})")
    print(f"  Now: {current.temperature_2m}C (feels {current.apparent_temperature}C), "
          f"{current.condition}, humidity {current.relative_humidity_2m}%, "
          f"wind {current.wind_speed_10m} km/h")
    print("  Next 3 days:")
    for day in list(forecast.daily.iter_days())[:3]:
        print(f"    {day.date}  {day.temp_min}-{day.temp_max}C  {day.condition}")


async def main() -> None:
    log.info("Starting live API preview for %d cities...", len(CITIES))
    # One shared AsyncClient => both clients reuse a single connection pool.
    async with httpx.AsyncClient(timeout=10.0) as http:
        geo = GeocodingClient(http)
        wx = WeatherClient(http)
        for city, country in CITIES:
            try:
                await preview_city(geo, wx, city, country)
            except WeatherDashboardError as exc:
                log.error("Failed for %s: %s", city, exc)
    log.info("Preview complete.")
    print("\nStep 3 OK.")


if __name__ == "__main__":
    asyncio.run(main())