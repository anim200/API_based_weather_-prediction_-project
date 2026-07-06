"""Interactive menu loop: the switch-based dashboard the user drives."""

from __future__ import annotations

import pandas as pd

from weather_dashboard.analytics import analyzer
from weather_dashboard.cli.rendering import MENU, render_table
from weather_dashboard.exceptions import CityNotFoundError, ConfigurationError
from weather_dashboard.logging_config import get_logger
from weather_dashboard.services import fetch_weather_sync, storage

log = get_logger(__name__)


class Dashboard:
    """Holds the loaded DataFrames and dispatches menu options."""

    def __init__(self) -> None:
        self.current_df: pd.DataFrame = pd.DataFrame()
        self.forecast_df: pd.DataFrame = pd.DataFrame()

    # --- startup: existing-data check from the flowchart -------------------
    def bootstrap(self) -> None:
        log.info("Checking for existing weather data...")
        if storage.data_exists():
            log.info("Existing data found, loading CSV...")
            self._reload()
        else:
            log.warning("No existing data found. Fetching from API...")
            self._fetch_and_store()

    def _fetch_and_store(self) -> None:
        cities = storage.read_cities()
        results = fetch_weather_sync(cities)
        if not results:
            raise ConfigurationError("No weather data could be fetched for any city.")
        storage.save_weather(results)
        self._reload()

    def _reload(self) -> None:
        self.current_df = storage.load_current_df()
        self.forecast_df = storage.load_forecast_df()

    # --- main loop --------------------------------------------------------
    def run(self) -> None:
        self.bootstrap()
        while True:
            choice = self._prompt_choice()
            if choice is None:
                continue
            if choice == 0:
                log.info("User selected option 0: Exit")
                print("\nThank you for using Weather Analytics Dashboard! Goodbye.")
                return
            self._dispatch(choice)

    def _dispatch(self, choice: int) -> None:
        match choice:
            case 1:
                self._option_summary()
            case 2:
                self._option_temperature()
            case 3:
                self._option_humidity()
            case 4:
                self._option_city_forecast()
            case 5:
                self._option_filter()
            case 6:
                self._option_refetch()
            case 7:
                self._option_export()

    # --- input helpers ----------------------------------------------------
    def _prompt_choice(self) -> int | None:
        print(MENU)
        raw = input("Enter your choice (0-7): ").strip()
        try:
            choice = int(raw)
        except ValueError:
            log.warning("Invalid menu input: %r is not a number", raw)
            print("Please enter a number between 0 and 7.")
            return None
        if not 0 <= choice <= 7:
            log.warning("Menu choice out of range: %d", choice)
            print("Please enter a number between 0 and 7.")
            return None
        return choice

    # --- options ----------------------------------------------------------
    def _option_summary(self) -> None:
        log.info("User selected option 1: Summary Table")
        render_table(analyzer.summary_table(self.current_df),
                     "Current Weather Summary")

    def _option_temperature(self) -> None:
        log.info("User selected option 2: Temperature Comparison")
        render_table(analyzer.temperature_comparison(self.current_df),
                     "Actual vs Feels-Like Temperature")

    def _option_humidity(self) -> None:
        log.info("User selected option 3: Humidity Analysis")
        table, summary = analyzer.humidity_analysis(self.current_df)
        render_table(table, "Humidity Analysis")
        print(f"\nHUMID: {summary['humid']}   "
              f"COMFORTABLE: {summary['comfortable']}   "
              f"DRY: {summary['dry']}")
        print(f"Average humidity: {summary['average']}%")

    def _option_city_forecast(self) -> None:
        log.info("User selected option 4: 7-Day Forecast")
        cities = analyzer.available_cities(self.current_df)
        print("\nAvailable cities:", ", ".join(cities))
        city = input("Enter city name: ").strip()
        log.debug("User entered city: %s", city)
        try:
            table, summary = analyzer.city_forecast(self.forecast_df, city)
        except CityNotFoundError:
            log.warning("User entered invalid city name: %s", city)
            print("City not found. Please enter a valid city name from the list.")
            return
        render_table(table, f"7-Day Forecast for {summary['city']}")
        hi_t, hi_d = summary["highest"]
        lo_t, lo_d = summary["lowest"]
        w_s, w_d = summary["max_wind"]
        print(f"\nHighest: {hi_t}°C on {hi_d}")
        print(f"Lowest:  {lo_t}°C on {lo_d}")
        print(f"Total precipitation: {summary['total_precip']}mm")
        print(f"Max wind speed: {w_s} km/h on {w_d}")

    def _option_filter(self) -> None:
        log.info("User selected option 5: Filter by Temperature")
        raw = input("Enter temperature threshold (°C): ").strip()
        try:
            threshold = float(raw)
        except ValueError:
            log.warning("Invalid input for threshold: %r is not a number", raw)
            print("Invalid input. Please enter a numeric value.")
            return
        log.debug("User entered threshold: %.1f", threshold)
        table = analyzer.filter_by_temperature(self.current_df, threshold)
        if table.empty:
            print(f"No cities found above {threshold}°C.")
            return
        render_table(table, f"Cities with temperature above {threshold}°C")
        print(f"\n{len(table)} out of {len(self.current_df)} cities match the filter.")

    def _option_refetch(self) -> None:
        log.info("User selected option 6: Re-fetch Data")
        confirm = input("This will re-fetch all weather data. Are you sure? (y/n): ").strip().lower()
        if confirm != "y":
            log.info("User cancelled re-fetch")
            print("Re-fetch cancelled. Returning to menu.")
            return
        log.info("User confirmed re-fetch")
        self._fetch_and_store()
        print("Data re-fetched and reloaded successfully.")

    def _option_export(self) -> None:
        log.info("User selected option 7: Export to CSV")
        summary = analyzer.summary_table(self.current_df)
        path = storage.export_dataframe(summary)
        print("\nAnalysis exported successfully!")
        print(f"File: {path}")
        print(f"Records: {len(summary)} cities")


def run() -> None:
    """Entry point used by ``__main__``."""
    Dashboard().run()