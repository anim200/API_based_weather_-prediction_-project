"""Pandas analysis backing the menu options.

Every function is *pure*: it takes DataFrame(s) and returns a display-ready
DataFrame (plus a small summary dict where the option calls for one). All
rendering and I/O lives in the CLI layer, so this module has no ``print`` calls.
"""

from __future__ import annotations

from typing import Any

import pandas as pd

from weather_dashboard.exceptions import CityNotFoundError
from weather_dashboard.logging_config import get_logger

log = get_logger(__name__)


def _humidity_severity(humidity: float) -> str:
    """Map a humidity percentage to a severity label."""
    if humidity < 40:
        return "DRY"
    if humidity <= 70:
        return "COMFORTABLE"
    return "HUMID"


def _temperature_status(diff: float) -> str:
    """Describe how feels-like compares to actual temperature."""
    if diff > 0:
        return "Warmer"
    if diff < 0:
        return "Cooler"
    return "Same"


def summary_table(current: pd.DataFrame) -> pd.DataFrame:
    """Option 1: current weather for all cities."""
    view = current[[
        "city", "country", "temperature_2m", "apparent_temperature",
        "relative_humidity_2m", "wind_speed_10m", "pressure_msl", "condition",
    ]].copy()
    view.columns = [
        "City", "Country", "Temp(°C)", "Feels Like(°C)",
        "Humidity(%)", "Wind(km/h)", "Pressure(hPa)", "Condition",
    ]
    log.debug("Displaying current weather for %d cities", len(view))
    return view


def temperature_comparison(current: pd.DataFrame) -> pd.DataFrame:
    """Option 2: actual vs feels-like, sorted hottest first."""
    view = current[["city", "temperature_2m", "apparent_temperature"]].copy()
    view["diff"] = (view["apparent_temperature"] - view["temperature_2m"]).round(1)
    view["status"] = view["diff"].map(_temperature_status)
    view = view.sort_values("temperature_2m", ascending=False).reset_index(drop=True)
    view.columns = ["City", "Actual(°C)", "Feels(°C)", "Diff(°C)", "Status"]
    log.debug("Sorted %d cities by temperature (descending)", len(view))
    return view


def humidity_analysis(current: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Option 3: humidity sorted high->low with severity labels + summary."""
    view = current[["city", "relative_humidity_2m"]].copy()
    view["severity"] = view["relative_humidity_2m"].map(_humidity_severity)
    view = view.sort_values("relative_humidity_2m", ascending=False).reset_index(drop=True)

    counts = view["severity"].value_counts().to_dict()
    summary = {
        "humid": int(counts.get("HUMID", 0)),
        "comfortable": int(counts.get("COMFORTABLE", 0)),
        "dry": int(counts.get("DRY", 0)),
        "average": round(float(view["relative_humidity_2m"].mean()), 1),
    }
    view.columns = ["City", "Humidity(%)", "Severity"]
    log.debug(
        "Categorized %d cities: %d HUMID, %d COMFORTABLE, %d DRY",
        len(view), summary["humid"], summary["comfortable"], summary["dry"],
    )
    return view, summary


def available_cities(current: pd.DataFrame) -> list[str]:
    """City names available for the per-city forecast option."""
    return sorted(current["city"].tolist())


def city_forecast(
    forecast: pd.DataFrame, city: str
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Option 4: 7-day forecast for one city (case-insensitive) + summary."""
    mask = forecast["city"].str.lower() == city.strip().lower()
    subset = forecast[mask].copy()
    if subset.empty:
        raise CityNotFoundError(city)

    resolved_name = subset["city"].iloc[0]
    view = subset[[
        "date", "temp_max", "temp_min", "temp_range",
        "precipitation", "wind_max", "condition",
    ]].reset_index(drop=True)

    hi = subset.loc[subset["temp_max"].idxmax()]
    lo = subset.loc[subset["temp_min"].idxmin()]
    windy = subset.loc[subset["wind_max"].idxmax()]
    summary = {
        "city": resolved_name,
        "highest": (float(hi["temp_max"]), str(hi["date"])),
        "lowest": (float(lo["temp_min"]), str(lo["date"])),
        "total_precip": round(float(subset["precipitation"].sum()), 1),
        "max_wind": (float(windy["wind_max"]), str(windy["date"])),
    }
    view.columns = [
        "Date", "Max(°C)", "Min(°C)", "Range(°C)",
        "Precip(mm)", "Wind(km/h)", "Condition",
    ]
    log.info("Displaying 7-day forecast for %s", resolved_name)
    return view, summary


def filter_by_temperature(
    current: pd.DataFrame, threshold: float
) -> pd.DataFrame:
    """Option 5: cities whose current temperature exceeds a threshold."""
    subset = current[current["temperature_2m"] > threshold].copy()
    subset = subset.sort_values("temperature_2m", ascending=False).reset_index(drop=True)
    view = subset[["city", "country", "temperature_2m", "condition"]].copy()
    view.columns = ["City", "Country", "Temp(°C)", "Condition"]
    log.info("Found %d cities above %.1f°C", len(view), threshold)
    return view