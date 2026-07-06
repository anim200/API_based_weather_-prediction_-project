"""Static reference data: API endpoints, request variables, and WMO codes.

Centralising these values means a change to the API contract (a new variable,
a renamed endpoint) touches exactly one file.
"""

from __future__ import annotations

from typing import Final

# --- API endpoints (note the hyphen in geocoding-api.open-meteo.com) --------
GEOCODING_URL: Final[str] = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL: Final[str] = "https://api.open-meteo.com/v1/forecast"

# --- Variables requested from the forecast API -----------------------------
CURRENT_VARIABLES: Final[tuple[str, ...]] = (
    "temperature_2m",
    "relative_humidity_2m",
    "apparent_temperature",
    "weather_code",
    "wind_speed_10m",
    "pressure_msl",
)

DAILY_VARIABLES: Final[tuple[str, ...]] = (
    "temperature_2m_max",
    "temperature_2m_min",
    "precipitation_sum",
    "wind_speed_10m_max",
    "weather_code",
)

# --- WMO weather interpretation codes --------------------------------------
WMO_CODES: Final[dict[int, str]] = {
    0: "Clear sky",
    1: "Mainly clear",
    2: "Partly cloudy",
    3: "Overcast",
    45: "Foggy",
    48: "Depositing rime fog",
    51: "Light drizzle",
    53: "Moderate drizzle",
    55: "Dense drizzle",
    61: "Slight rain",
    63: "Moderate rain",
    65: "Heavy rain",
    71: "Slight snow fall",
    73: "Moderate snow fall",
    75: "Heavy snow fall",
    80: "Slight rain showers",
    81: "Moderate rain showers",
    82: "Violent rain showers",
    95: "Thunderstorm",
    96: "Thunderstorm with slight hail",
    99: "Thunderstorm with heavy hail",
}

UNKNOWN_CONDITION: Final[str] = "Unknown"


def describe_weather_code(code: int) -> str:
    """Return the human-readable description for a WMO weather code."""
    return WMO_CODES.get(code, UNKNOWN_CONDITION)