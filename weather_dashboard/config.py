"""Application settings and filesystem paths.

Paths are resolved relative to the project root (the parent of this package),
so the app behaves identically no matter which directory it is launched from.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

# Project root = the folder that contains the `weather_dashboard` package.
PROJECT_ROOT: Path = Path(__file__).resolve().parent.parent
DATA_DIR: Path = PROJECT_ROOT / "data"


@dataclass(frozen=True, slots=True)
class Settings:
    """Immutable application configuration.

    Frozen so settings cannot be mutated at runtime; `slots=True` keeps the
    instance lightweight and prevents accidental attribute creation.
    """

    # --- Filesystem paths ---
    data_dir: Path = DATA_DIR
    cities_csv: Path = DATA_DIR / "cities.csv"
    current_weather_csv: Path = DATA_DIR / "current_weather.csv"
    forecast_csv: Path = DATA_DIR / "forecast_weather.csv"
    exports_dir: Path = DATA_DIR / "exports"

    # --- API behaviour ---
    request_timeout: float = 10.0   # seconds allowed per HTTP request
    max_retries: int = 3
    max_concurrency: int = 5           # retry attempts on transient failures
    geocoding_count: int = 1        # keep only the best-match city
    forecast_days: int = 7          # size of the daily forecast window

    def ensure_directories(self) -> None:
        """Create the data and exports directories if they are missing."""
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.exports_dir.mkdir(parents=True, exist_ok=True)


# Single shared instance imported across the app.
settings = Settings()