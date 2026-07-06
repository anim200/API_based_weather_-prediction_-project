"""CSV storage: read the city list, persist weather results, load DataFrames.

The input city list is read with the stdlib ``csv`` module; the weather data is
written and read with Pandas since the rest of the app analyses it as DataFrames.
"""

from __future__ import annotations

import csv
from collections.abc import Sequence
from datetime import datetime
from pathlib import Path

import pandas as pd

from weather_dashboard.config import settings
from weather_dashboard.exceptions import ConfigurationError, DataStorageError
from weather_dashboard.logging_config import get_logger
from weather_dashboard.models import CityWeather

log = get_logger(__name__)


def read_cities(path: Path | None = None) -> list[tuple[str, str]]:
    """Read (city, country) pairs from cities.csv.

    Raises `ConfigurationError` if the file is missing (a CRITICAL condition).
    """
    path = path or settings.cities_csv
    if not path.exists():
        raise ConfigurationError(f"Cities file not found: {path}")

    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        cities = [
            (row["city"].strip(), row.get("country", "").strip())
            for row in reader
            if row.get("city", "").strip()
        ]
    log.debug("Loaded %d cities from %s", len(cities), path)
    return cities


def data_exists() -> bool:
    """True only if both weather CSVs are already present."""
    return settings.current_weather_csv.exists() and settings.forecast_csv.exists()


def save_weather(results: Sequence[CityWeather]) -> None:
    """Write current + forecast CSVs from fetched results."""
    settings.ensure_directories()
    current_df = pd.DataFrame([r.to_current_row() for r in results])
    forecast_df = pd.DataFrame(
        [row for r in results for row in r.iter_forecast_rows()]
    )
    try:
        log.info("Saving current weather to %s", settings.current_weather_csv)
        current_df.to_csv(settings.current_weather_csv, index=False, encoding="utf-8")
        log.info("Saving forecast data to %s", settings.forecast_csv)
        forecast_df.to_csv(settings.forecast_csv, index=False, encoding="utf-8")
    except OSError as exc:
        raise DataStorageError(f"Failed to write weather CSVs: {exc}") from exc
    log.info("Data saved successfully")


def _load_csv(path: Path) -> pd.DataFrame:
    if not path.exists():
        raise DataStorageError(f"Expected data file not found: {path}")
    try:
        df = pd.read_csv(path, encoding="utf-8")
    except (OSError, pd.errors.ParserError) as exc:
        raise DataStorageError(f"Failed to read {path}: {exc}") from exc
    log.debug("Loaded %s (%d rows, %d cols)", path.name, df.shape[0], df.shape[1])
    return df


def load_current_df() -> pd.DataFrame:
    """Load current_weather.csv into a DataFrame."""
    return _load_csv(settings.current_weather_csv)


def load_forecast_df() -> pd.DataFrame:
    """Load forecast_weather.csv into a DataFrame."""
    return _load_csv(settings.forecast_csv)


def export_dataframe(df: pd.DataFrame, prefix: str = "weather_analysis") -> Path:
    """Write a DataFrame to data/exports/ with a timestamped filename."""
    settings.exports_dir.mkdir(parents=True, exist_ok=True)
    log.debug("Creating exports directory: %s", settings.exports_dir)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_path = settings.exports_dir / f"{prefix}_{timestamp}.csv"
    try:
        df.to_csv(out_path, index=False, encoding="utf-8")
    except OSError as exc:
        raise DataStorageError(f"Failed to export to {out_path}: {exc}") from exc
    log.info("Exported %d records to %s", len(df), out_path)
    return out_path