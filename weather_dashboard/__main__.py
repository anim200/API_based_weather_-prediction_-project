"""Application entry point.

Run from the project root with:  python -m weather_dashboard
"""

from __future__ import annotations

import sys

from weather_dashboard.cli import run
from weather_dashboard.exceptions import ConfigurationError, WeatherDashboardError
from weather_dashboard.logging_config import get_logger, setup_logging


def _configure_console() -> None:
    """Ensure UTF-8 output so box-drawing and ° render on any console."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            try:
                reconfigure(encoding="utf-8")
            except (ValueError, OSError):
                pass


def main() -> int:
    _configure_console()
    setup_logging()
    log = get_logger(__name__)

    log.info("Application started")
    try:
        run()
    except ConfigurationError as exc:
        log.critical("%s", exc)
        return 1
    except KeyboardInterrupt:
        print()  # move off the input line
        log.info("Interrupted by user")
    except WeatherDashboardError as exc:
        log.error("Unrecoverable error: %s", exc)
        return 1
    finally:
        log.info("Application terminated gracefully")
    return 0


if __name__ == "__main__":
    sys.exit(main())