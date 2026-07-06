"""Application-specific exception hierarchy.

A single base class lets callers catch every domain error with one
`except WeatherDashboardError`, while the subclasses map cleanly onto the
spec's logging levels (e.g. a missing cities file is CRITICAL, a single
un-geocodable city is a recoverable WARNING/ERROR).
"""

from __future__ import annotations


class WeatherDashboardError(Exception):
    """Base class for all errors raised by this application."""


class ConfigurationError(WeatherDashboardError):
    """A required input or configuration is missing (e.g. cities.csv)."""


class GeocodingError(WeatherDashboardError):
    """The geocoding request failed for a city."""


class CityNotFoundError(GeocodingError):
    """The geocoding API returned no match for the requested city."""

    def __init__(self, city: str) -> None:
        self.city = city
        super().__init__(f"City not found: {city!r}")


class WeatherFetchError(WeatherDashboardError):
    """The weather forecast request failed for a set of coordinates."""


class DataStorageError(WeatherDashboardError):
    """Reading from or writing to CSV storage failed."""