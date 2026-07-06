"""Data models for the dashboard.

Two categories live here:

* **Pydantic models** validate the raw JSON returned by the two APIs. Anything
  that reaches Pandas has therefore already been type-checked and range-checked,
  so downstream code never has to defend against malformed API payloads.
* **Domain dataclasses** (`Location`, `DailyRecord`) are the clean internal
  shapes the rest of the app passes around, decoupled from the wire format.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from typing import Any, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from weather_dashboard.constants import describe_weather_code
from weather_dashboard.exceptions import CityNotFoundError


# ---------------------------------------------------------------------------
# Domain dataclass: one day of a forecast
# ---------------------------------------------------------------------------
@dataclass(frozen=True, slots=True)
class DailyRecord:
    """A single day extracted from the parallel daily-forecast arrays."""

    date: str
    temp_max: float
    temp_min: float
    precipitation: float
    wind_max: float
    weather_code: int

    @property
    def temp_range(self) -> float:
        """Daily temperature spread (max - min)."""
        return round(self.temp_max - self.temp_min, 1)

    @property
    def condition(self) -> str:
        """Human-readable WMO description."""
        return describe_weather_code(self.weather_code)


# ---------------------------------------------------------------------------
# Geocoding API models
# ---------------------------------------------------------------------------
class GeocodingResult(BaseModel):
    """One match from the geocoding API (extra fields are ignored)."""

    model_config = ConfigDict(extra="ignore")

    name: str
    latitude: float
    longitude: float
    country: str | None = None
    timezone: str = "auto"


class GeocodingResponse(BaseModel):
    """Top-level geocoding response. ``results`` may be absent or empty."""

    model_config = ConfigDict(extra="ignore")

    results: list[GeocodingResult] = Field(default_factory=list)

    def best_match(self, city: str) -> GeocodingResult:
        """Return the first (best) match, or raise if the city was not found."""
        if not self.results:
            raise CityNotFoundError(city)
        return self.results[0]


# ---------------------------------------------------------------------------
# Domain dataclass: a resolved city location (bridge between the two APIs)
# ---------------------------------------------------------------------------
@dataclass(frozen=True, slots=True)
class Location:
    """A geocoded city: the input the weather client needs."""

    city: str
    country: str
    latitude: float
    longitude: float
    timezone: str

    @classmethod
    def from_geocoding(cls, city: str, country: str, result: GeocodingResult) -> Self:
        """Build a Location, preferring the CSV-supplied city/country names."""
        return cls(
            city=city,
            country=country or (result.country or ""),
            latitude=result.latitude,
            longitude=result.longitude,
            timezone=result.timezone,
        )


# ---------------------------------------------------------------------------
# Weather forecast API models
# ---------------------------------------------------------------------------
class CurrentWeather(BaseModel):
    """Today's weather snapshot for a single city."""

    model_config = ConfigDict(extra="ignore")

    time: str
    temperature_2m: float
    relative_humidity_2m: int = Field(ge=0, le=100)
    apparent_temperature: float
    weather_code: int = Field(ge=0)
    wind_speed_10m: float
    pressure_msl: float

    @property
    def condition(self) -> str:
        return describe_weather_code(self.weather_code)


class DailyForecast(BaseModel):
    """Seven parallel arrays, one entry per forecast day."""

    model_config = ConfigDict(extra="ignore")

    time: list[str]
    temperature_2m_max: list[float]
    temperature_2m_min: list[float]
    precipitation_sum: list[float]
    wind_speed_10m_max: list[float]
    weather_code: list[int]

    @model_validator(mode="after")
    def _validate_equal_lengths(self) -> Self:
        """All daily arrays must share the same length, or the data is corrupt."""
        lengths = {
            len(self.time),
            len(self.temperature_2m_max),
            len(self.temperature_2m_min),
            len(self.precipitation_sum),
            len(self.wind_speed_10m_max),
            len(self.weather_code),
        }
        if len(lengths) != 1:
            raise ValueError(f"daily arrays have mismatched lengths: {sorted(lengths)}")
        return self

    def iter_days(self) -> Iterator[DailyRecord]:
        """Yield one `DailyRecord` per day (a generator over the columnar arrays)."""
        for i in range(len(self.time)):
            yield DailyRecord(
                date=self.time[i],
                temp_max=self.temperature_2m_max[i],
                temp_min=self.temperature_2m_min[i],
                precipitation=self.precipitation_sum[i],
                wind_max=self.wind_speed_10m_max[i],
                weather_code=self.weather_code[i],
            )


class ForecastResponse(BaseModel):
    """Full forecast payload: current snapshot + daily arrays."""

    model_config = ConfigDict(extra="ignore")

    latitude: float
    longitude: float
    timezone: str
    current: CurrentWeather
    daily: DailyForecast


# ---------------------------------------------------------------------------
# Domain dataclass: a city's full weather result (Location + forecast)
# ---------------------------------------------------------------------------
@dataclass(frozen=True, slots=True)
class CityWeather:
    """A resolved city paired with its validated forecast.

    Produced by the fetch service and consumed by the storage layer, which
    flattens it into CSV rows.
    """

    location: Location
    forecast: ForecastResponse

    def to_current_row(self) -> dict[str, Any]:
        """One flat row for current_weather.csv."""
        current = self.forecast.current
        return {
            "city": self.location.city,
            "country": self.location.country,
            "latitude": self.location.latitude,
            "longitude": self.location.longitude,
            "timezone": self.location.timezone,
            "time": current.time,
            "temperature_2m": current.temperature_2m,
            "apparent_temperature": current.apparent_temperature,
            "relative_humidity_2m": current.relative_humidity_2m,
            "wind_speed_10m": current.wind_speed_10m,
            "pressure_msl": current.pressure_msl,
            "weather_code": current.weather_code,
            "condition": current.condition,
        }

    def iter_forecast_rows(self) -> Iterator[dict[str, Any]]:
        """Yield one flat row per forecast day for forecast_weather.csv."""
        for day in self.forecast.daily.iter_days():
            yield {
                "city": self.location.city,
                "country": self.location.country,
                "date": day.date,
                "temp_max": day.temp_max,
                "temp_min": day.temp_min,
                "temp_range": day.temp_range,
                "precipitation": day.precipitation,
                "wind_max": day.wind_max,
                "weather_code": day.weather_code,
                "condition": day.condition,
            }