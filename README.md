<div align="center">

<img src="./assets/banner.png" alt="Project Banner" width="100%" />

# Skyline Weather

A small Windows desktop weather app built with Python and CustomTkinter. Search any city, see the current weather and the next five days, and switch between °C and °F with one click.

⭐ **If you find this project helpful, please consider giving this repository a Star before cloning!**

[![Live Website](https://img.shields.io/badge/Live_Website-Open-38bdf8?style=for-the-badge&logo=githubpages&logoColor=white)](https://Mi03cs.github.io/weather-app/)
[![Releases](https://img.shields.io/badge/Releases-v1.0.0-22c55e?style=for-the-badge&logo=github&logoColor=white)](https://github.com/Mi03cs/weather-app/releases)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/downloads/)
[![CustomTkinter](https://img.shields.io/badge/UI-CustomTkinter-1f6feb?style=for-the-badge)](https://github.com/TomSchimansky/CustomTkinter)
[![OpenWeatherMap](https://img.shields.io/badge/Data-OpenWeatherMap-EB6E4B?style=for-the-badge&logo=openweathermap&logoColor=white)](https://openweathermap.org/api)

[![Source](https://img.shields.io/badge/Open-main.py-0f172a?style=for-the-badge&logo=python&logoColor=38bdf8)](https://github.com/Mi03cs/weather-app/blob/main/main.py)
[![Weather Service](https://img.shields.io/badge/Open-weather__service.py-0f172a?style=for-the-badge&logo=python&logoColor=38bdf8)](https://github.com/Mi03cs/weather-app/blob/main/weather_service.py)
[![Storage](https://img.shields.io/badge/Open-storage.py-0f172a?style=for-the-badge&logo=python&logoColor=38bdf8)](https://github.com/Mi03cs/weather-app/blob/main/storage.py)
[![Assets](https://img.shields.io/badge/Open-assets%2F-0f172a?style=for-the-badge&logo=files&logoColor=38bdf8)](https://github.com/Mi03cs/weather-app/tree/main/assets)

</div>

---

## What this is

Skyline Weather is a single-window desktop app. You type a city, it asks OpenWeatherMap for the current conditions and the five-day forecast, and it draws everything on one dark screen: temperature, feels-like, humidity, wind, pressure, visibility, sunrise and sunset.

There is no web server, no database and no build step. Three Python files do all the work, and the only thing you need to supply is a free API key.

**A few things it does well**

- Search by city name, or press **Detect My Location** to use your IP address
- Five-day forecast cards with weather icons picked from the API's icon codes
- °C / °F switch that reloads the data in the unit you picked and remembers the choice
- Recent searches list (last eight cities), with a Clear button
- Weather calls run on a background thread, so the window never freezes while it waits
- Ten-minute in-memory cache, so switching units back and forth does not hammer the API
- Friendly error messages for a bad key, an unknown city, a timeout or no internet

---

## How the code is organised

The three files are layers, not chapters. If you are reading the source for the first time, go bottom-up: the storage layer is short, the service layer is where the API lives, and the UI file is the biggest one.

<details open>
<summary><b>1. Start here — <code>storage.py</code> (77 lines)</b></summary>

<br />

A tiny JSON store with no dependencies. It keeps two values: the recent search list and the temperature unit.

- Saves to `weather_data.json` next to the script
- Writes to a temporary file first, then swaps it in, so a crash cannot leave a half-written file
- Cleans up the recent list (removes duplicates, caps it at 8)
- Falls back to defaults if the file is missing or unreadable

Read this first because everything else calls it.

</details>

<details>
<summary><b>2. Then — <code>weather_service.py</code> (246 lines)</b></summary>

<br />

Everything that talks to the internet lives here. The UI never touches `requests` directly.

- `get_current()` and `get_forecast()` build the request, handle errors, and return plain dictionaries
- `detect_location()` asks `ip-api.com` for an approximate latitude and longitude
- A small dict-based cache holds each answer for 600 seconds
- HTTP errors are translated into sentences a normal person can read (401 = bad key, 404 = city not found, 429 = too many requests)
- The API key is read from `.env` through `python-dotenv`, and a placeholder key like `your_key_here` is rejected with a clear message

</details>

<details>
<summary><b>3. Finally — <code>main.py</code> (684 lines)</b></summary>

<br />

The CustomTkinter window. It is split into small builder methods so you can jump straight to the part you want to change.

| Method | What it builds |
|---|---|
| `_build_sidebar()` | Brand, search box, Detect button, recent list, unit switch |
| `_build_main()` | Hero card, four metric cards, five forecast cards, loading panel |
| `_metric_card()` / `_forecast_card()` | Reusable card widgets |
| `_load_weather()` | Starts a background thread, then applies the result on the UI thread |
| `_apply_weather()` | Copies API values into labels and refreshes the recent list |
| `_change_unit()` | Saves the new unit and reloads the last location |
| `_tick_clock()` | Updates the city's local clock once per second using the API timezone offset |

The `ICONS` dictionary near the top maps OpenWeatherMap icon codes (`01d`, `10n`, …) to emoji, so you can change how any condition looks without touching layout code.

</details>

<details>
<summary><b>Project structure</b></summary>

<br />

```text
weather-app/
├── main.py                 # CustomTkinter window and all widgets
├── weather_service.py      # OpenWeatherMap client, caching, error messages
├── storage.py              # JSON persistence for recent searches and units
├── requirements.txt        # Four dependencies, nothing exotic
├── .env.example            # Copy this to .env and paste your key
├── .gitignore              # Keeps secrets, caches and builds out of Git
├── assets/
│   ├── banner.png          # Social preview banner (1280x640)
│   └── make_banner.py      # Script that draws the banner with Pillow
├── index.html              # Interactive project site (GitHub Pages)
└── weather_data.json       # Created at runtime, ignored by Git
```

</details>

<details>
<summary><b>What happens when you search a city</b></summary>

<br />

```text
You type "Lahore" and press Enter
        │
        ▼
main.py  _search_city()  →  _load_weather(city="Lahore")
        │
        ├── shows the loading panel, disables the buttons
        └── starts a background thread
                │
                ▼
weather_service.get_current() / get_forecast()
        │
        ├── cache hit?  →  return the saved answer
        └── cache miss? →  GET api.openweathermap.org  →  parse  →  cache
                │
                ▼
main.py  _apply_weather()  (back on the UI thread)
        │
        ├── writes values into labels
        ├── storage.add_recent_search("Lahore")
        └── hides the loading panel
```

</details>

---

## Tools and executables

There is **no prebuilt executable in this repository**. It runs straight from Python, which keeps the repository small and the source readable.

If you would rather have a single `.exe` that you can double-click, build one yourself with PyInstaller:

```bash
pip install pyinstaller
pyinstaller --noconfirm --onefile --windowed --name SkylineWeather main.py
```

Your binary appears in `dist/`. That folder, along with `*.spec`, is ignored by Git on purpose. When a ready-made build exists, it is attached to the [Releases](https://github.com/Mi03cs/weather-app/releases) page instead of being committed, and the source code stays in the repository where it belongs.

The `v1.0.0` release currently holds the source snapshot only. No binaries are attached yet.

---

## Getting started

### What you need

- **Python 3.10 or newer** — `python --version` to check
- A free **OpenWeatherMap API key** from [openweathermap.org/api](https://openweathermap.org/api). New keys can take up to a couple of hours to activate.
- An internet connection. The app does nothing useful offline.

### 1. Clone the repository

```bash
git clone https://github.com/Mi03cs/weather-app.git
cd weather-app
```

### 2. Create a virtual environment

Windows (PowerShell):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

macOS or Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

If PowerShell blocks the activate script, run this once in the same window and try again:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

### 3. Install the dependencies

```bash
pip install -r requirements.txt
```

That pulls in `customtkinter`, `requests`, `Pillow` and `python-dotenv`. Nothing else is needed.

### 4. Add your API key

Copy the example file, then open the copy and paste your key:

```powershell
Copy-Item .env.example .env
```

```bash
cp .env.example .env   # macOS / Linux
```

```env
OPENWEATHER_API_KEY=your_real_key_here
```

`.env` is listed in `.gitignore`, so your key stays on your machine. If the key is missing or still says `your_key_here`, the app shows a message instead of failing silently.

### 5. Run it

```bash
python main.py
```

---

## Settings you may want to change

A few values are written directly into the code. They are all one-line edits.

| What | Where | Current value |
|---|---|---|
| City shown on first launch | `main.py`, `_load_initial_weather()` | `"Karachi"` when there is no search history |
| Cache lifetime | `weather_service.py`, `WeatherService.__init__()` | `cache_seconds=600` |
| Request timeout | `weather_service.py`, `_get_json()` | `timeout=12` seconds |
| Recent search limit | `storage.py`, `add_recent_search()` | 8 entries |
| Window size | `main.py`, `__init__()` | `1000x650`, minimum `960x620` |
| Default unit | `storage.py`, `_defaults()` | `"metric"` |

Two path notes:

- No absolute paths are hard-coded. `storage.py` and `weather_service.py` both resolve their files from the folder the script lives in, so the project runs from anywhere.
- Location detection uses `http://ip-api.com/json/`, which is the free plain-HTTP endpoint. If you are on a network that blocks it, the Detect button will fail and a normal city search will still work.

---

## Notes and limits

- The free OpenWeatherMap plan is rate limited. The ten-minute cache is there to keep you under it.
- The five-day forecast comes from the free `/forecast` endpoint, which returns three-hour steps. The app groups them by day and picks the reading closest to noon for the description.
- Location detection is IP-based, so it is city-level at best and can be wrong behind a VPN.
- The UI uses emoji for weather icons. Windows 10 and 11 render them well; older systems may show plain shapes.
- `weather_data.json` is your own runtime file. It is not committed, so a fresh clone starts with an empty history.

---

## Contributing

Small fixes and new ideas are welcome. Open an issue first if the change is large, so we can agree on the approach before you spend time on it. Keep the three-file structure as it is, and match the existing colour constants at the top of `main.py` if you add a widget.

---

<div align="center">

**Built with Python, CustomTkinter and the OpenWeatherMap API.**

⭐ If this saved you some time, a Star on the repository goes a long way.

</div>
