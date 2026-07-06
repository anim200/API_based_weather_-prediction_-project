"""Console rendering helpers: box tables and the menu text."""

from __future__ import annotations

import pandas as pd
from tabulate import tabulate

TABLE_FORMAT = "double_grid"  # ╔═╦═╗ style, matches the spec

MENU = """
============================================================
  WEATHER ANALYTICS DASHBOARD
============================================================
  1  Summary Table
  2  Temperature Comparison
  3  Humidity Analysis
  4  7-Day Forecast for a City
  5  Filter Cities by Temperature
  6  Re-fetch Fresh Data
  7  Export Analysis to CSV
  0  Exit
============================================================"""


def render_table(df: pd.DataFrame, title: str | None = None) -> None:
    """Print a DataFrame as a bordered console table."""
    if title:
        print(f"\n{title}")
    if df.empty:
        print("(no rows to display)")
        return
    print(tabulate(df, headers="keys", tablefmt=TABLE_FORMAT, showindex=False))