<div align="center">
# 🌦️ Weather Dashboard
 
**Fetch, store, and explore weather data for any city on Earth — straight from your terminal.**
 
A clean Python application that geocodes a city name, pulls live conditions and a 7-day forecast, and persists everything to CSV for viewing and export.
 
<br>
![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Open-Meteo](https://img.shields.io/badge/API-Open--Meteo-FF6B35?style=for-the-badge)
![License](https://img.shields.io/badge/License-MIT-4CAF50?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Active-blueviolet?style=for-the-badge)
 
</div>
---
 
## ✨ Overview
 
**Weather Dashboard** turns a plain city name into a structured weather report. Give it a location, and it resolves the best-match coordinates, retrieves current conditions and a rolling 7-day forecast, and writes clean, ready-to-analyze CSV files. Built with reliability in mind — configurable request timeouts and automatic retries handle flaky networks gracefully.
 
The whole thing is **path-independent**: launch it from any directory and it behaves identically, because every path is resolved relative to the project root.
 
---
 
## 🚀 Features
 
- 🌍 **Global city lookup** — geocodes any city name to coordinates, keeping the best match
- 🌡️ **Current conditions** — live temperature, weather state, and more
- 📅 **7-day forecast** — a rolling daily forecast window (fully configurable)
- 🔁 **Resilient API layer** — configurable timeouts + automatic retries on transient failures
- 💾 **CSV data store** — clean, structured output for cities, current weather, and forecasts
- 📤 **Export support** — dedicated exports directory for processed data
- 🧭 **Run from anywhere** — path-independent, project-root-relative configuration
- 🧊 **Immutable settings** — frozen, slotted dataclass config that can't be mutated by accident
---
 
## 🛠️ Tech Stack
 
| Layer            | Tools                                             |
| ---------------- | ------------------------------------------------- |
| **Language**     | Python 3.10+                                       |
| **Weather API**  | [Open-Meteo](https://open-meteo.com/) (no API key required) |
| **Config**       | `dataclasses` (frozen + slots)                    |
| **Filesystem**   | `pathlib`                                         |
| **Storage**      | CSV                                               |
 
---
 
## 📂 Project Structure
 
```
weather-dashboard/
├── weather_dashboard/
│   ├── __init__.py
│   ├── config.py          # Immutable settings + project-root path resolution
│   ├── ...                # API client, data handling, dashboard logic
│   └── main.py            # Entry point
├── data/
│   ├── cities.csv             # Resolved cities + coordinates
│   ├── current_weather.csv    # Latest conditions per city
│   ├── forecast_weather.csv   # 7-day daily forecasts
│   └── exports/               # Exported / processed data
├── requirements.txt
└── README.md
```
 
---
 
## ⚡ Getting Started
 
### Prerequisites
 
- Python 3.10 or higher
- `pip`
### Installation
 
```bash
# 1. Clone the repository
git clone https://github.com/anim200/weather-dashboard.git
cd weather-dashboard
 
# 2. (Recommended) create a virtual environment
python -m venv venv
source venv/bin/activate      # On Windows: venv\Scripts\activate
 
# 3. Install dependencies
pip install -r requirements.txt
```
 
### Usage
 
```bash
python -m weather_dashboard.main
```
 
> 💡 The `data/` and `data/exports/` directories are created automatically on first run — no manual setup needed.
 
---
 
## ⚙️ Configuration
 
All settings live in `weather_dashboard/config.py` as an immutable `Settings` dataclass. Tune the behavior by adjusting these defaults:
 
| Setting            | Default | Description                              |
| ------------------ | ------- | ---------------------------------------- |
| `request_timeout`  | `10.0`  | Seconds allowed per HTTP request         |
| `max_retries`      | `3`     | Retry attempts on transient failures     |
| `geocoding_count`  | `1`     | Number of geocoding matches to keep       |
| `forecast_days`    | `7`     | Size of the daily forecast window         |
 
Because the config is **frozen**, these values stay constant at runtime — no accidental mutation from elsewhere in the app.
 
---
 
## 📊 Data Output
 
| File                    | Contents                                    |
| ----------------------- | ------------------------------------------- |
| `cities.csv`            | City names with resolved coordinates        |
| `current_weather.csv`   | Current conditions for each tracked city    |
| `forecast_weather.csv`  | Daily forecast rows across the 7-day window  |
 
---
 
## 🗺️ Roadmap
 
- [ ] Interactive CLI / TUI for browsing weather
- [ ] Data visualization (temperature trends, charts)
- [ ] Historical weather archive support
- [ ] Multi-city batch tracking
---
 
## 🤝 Contributing
 
Contributions are welcome! Feel free to open an issue or submit a pull request.
 
1. Fork the project
2. Create your feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request
---
 
## 📄 License
 
Distributed under the MIT License. See `LICENSE` for details.
 
---
 
<div align="center">
Built with ☕ and Python · Weather data by [Open-Meteo](https://open-meteo.com/)
 
</div>
