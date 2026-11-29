import os
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


class WeatherServiceError(Exception):
    pass


class WeatherService:
    def __init__(self, api_key=None, cache_seconds=600):
        self.api_key = (api_key or os.getenv("OPENWEATHER_API_KEY", "")).strip()
        self.cache_seconds = cache_seconds
        self.cache = {}
        self.session = requests.Session()
        self.current_url = "https://api.openweathermap.org/data/2.5/weather"
        self.forecast_url = "https://api.openweathermap.org/data/2.5/forecast"
        self.geo_url = "http://ip-api.com/json/"

    def _require_key(self):
        if not self.api_key or self.api_key.lower().startswith("your_"):
            raise WeatherServiceError(
                "The OpenWeatherMap API key is missing. Add it to the .env file."
            )

    def _read_cache(self, key):
        item = self.cache.get(key)
        if item and time.time() - item[0] < self.cache_seconds:
            return item[1]
        return None

    def _write_cache(self, key, value):
        self.cache[key] = (time.time(), value)
        return value

    def _get_json(self, url, params):
        try:
            response = self.session.get(url, params=params, timeout=12)
        except requests.exceptions.Timeout:
            raise WeatherServiceError(
                "The weather service took too long to respond. Please try again."
            )
        except requests.exceptions.ConnectionError:
            raise WeatherServiceError(
                "No internet connection. Check your network and try again."
            )
        except requests.exceptions.RequestException:
            raise WeatherServiceError(
                "Could not reach the weather service right now. Please try again."
            )

        if response.status_code == 401:
            raise WeatherServiceError(
                "The weather API key was rejected. Please check the .env file."
            )
        if response.status_code == 404:
            raise WeatherServiceError(
                "That city could not be found. Try a different spelling."
            )
        if response.status_code == 429:
            raise WeatherServiceError(
                "Too many weather requests were made. Please wait a moment."
            )
        if not response.ok:
            try:
                detail = response.json().get("message", "Unknown service error.")
            except ValueError:
                detail = "Unknown service error."
            raise WeatherServiceError(f"Weather service error: {detail}")

        try:
            return response.json()
        except ValueError:
            raise WeatherServiceError(
                "The weather service returned an unreadable response."
            )

    def _location_key(self, city, lat, lon):
        if lat is not None and lon is not None:
            return f"{float(lat):.4f},{float(lon):.4f}"
        return (city or "").strip().lower()

    def _build_params(self, city, lat, lon, units):
        params = {"appid": self.api_key, "units": units}
        if lat is not None and lon is not None:
            params["lat"] = lat
            params["lon"] = lon
        else:
            params["q"] = city
        return params

    def get_current(self, city=None, lat=None, lon=None, units="metric"):
        self._require_key()
        location = self._location_key(city, lat, lon)
        if not location:
            raise WeatherServiceError("Enter a city name to search.")
        cache_key = f"current:{location}:{units}"
        cached = self._read_cache(cache_key)
        if cached:
            return cached

        payload = self._get_json(
            self.current_url, self._build_params(city, lat, lon, units)
        )
        return self._write_cache(cache_key, self._parse_current(payload, units))

    def get_forecast(self, city=None, lat=None, lon=None, units="metric"):
        self._require_key()
        location = self._location_key(city, lat, lon)
        if not location:
            raise WeatherServiceError("Enter a city name to search.")
        cache_key = f"forecast:{location}:{units}"
        cached = self._read_cache(cache_key)
        if cached:
            return cached

        payload = self._get_json(
            self.forecast_url, self._build_params(city, lat, lon, units)
        )
        return self._write_cache(cache_key, self._parse_forecast(payload))

    def detect_location(self):
        cache_key = "detected-location"
        cached = self._read_cache(cache_key)
        if cached:
            return cached

        try:
            response = self.session.get(
                self.geo_url,
                params={"fields": "status,message,city,country,lat,lon"},
                timeout=8,
            )
            response.raise_for_status()
            payload = response.json()
        except requests.exceptions.Timeout:
            raise WeatherServiceError(
                "Location detection timed out. Please search for a city instead."
            )
        except requests.exceptions.ConnectionError:
            raise WeatherServiceError(
                "No internet connection. Please search for a city instead."
            )
        except (requests.exceptions.RequestException, ValueError):
            raise WeatherServiceError(
                "Could not detect your location. Please search for a city instead."
            )

        if payload.get("status") != "success":
            raise WeatherServiceError(
                "Your location could not be detected. Please search for a city instead."
            )

        location = {
            "city": payload.get("city", ""),
            "country": payload.get("country", ""),
            "lat": payload.get("lat"),
            "lon": payload.get("lon"),
        }
        if location["lat"] is None or location["lon"] is None:
            raise WeatherServiceError(
                "Your location could not be detected. Please search for a city instead."
            )
        return self._write_cache(cache_key, location)

    def _parse_current(self, payload, units):
        main = payload.get("main", {})
        wind = payload.get("wind", {})
        weather = payload.get("weather") or [{}]
        condition = weather[0]
        system = payload.get("sys", {})
        offset = payload.get("timezone", 0)
        local_now = datetime.now(timezone.utc) + timedelta(seconds=offset)
        visibility_meters = payload.get("visibility", 0)
        if units == "imperial":
            visibility = visibility_meters / 1609.34
        else:
            visibility = visibility_meters / 1000

        return {
            "city": payload.get("name", "Unknown"),
            "country": system.get("country", ""),
            "temperature": round(main.get("temp", 0)),
            "feels_like": round(main.get("feels_like", 0)),
            "humidity": main.get("humidity", 0),
            "pressure": main.get("pressure", 0),
            "wind_speed": round(wind.get("speed", 0), 1),
            "description": condition.get("description", "Unknown").title(),
            "icon": condition.get("icon", "01d"),
            "visibility": round(visibility, 1),
            "sunrise": self._format_time(system.get("sunrise"), offset),
            "sunset": self._format_time(system.get("sunset"), offset),
            "local_time": local_now.strftime("%H:%M"),
            "local_date": local_now.strftime("%A, %d %B"),
            "timezone_offset": offset,
            "units": units,
        }

    def _format_time(self, stamp, offset):
        if not stamp:
            return "--:--"
        moment = datetime.fromtimestamp(stamp, timezone.utc) + timedelta(
            seconds=offset
        )
        return moment.strftime("%H:%M")

    def _parse_forecast(self, payload):
        offset = payload.get("city", {}).get("timezone", 0)
        grouped = {}
        order = []

        for entry in payload.get("list", []):
            moment = datetime.fromtimestamp(entry["dt"], timezone.utc) + timedelta(
                seconds=offset
            )
            day_key = moment.date()
            if day_key not in grouped:
                grouped[day_key] = []
                order.append(day_key)
            grouped[day_key].append((moment, entry))

        days = []
        for day_key in order[:5]:
            entries = grouped[day_key]
            lows = [item[1]["main"]["temp_min"] for item in entries]
            highs = [item[1]["main"]["temp_max"] for item in entries]
            midday = min(entries, key=lambda item: abs(item[0].hour - 12))
            condition = (midday[1].get("weather") or [{}])[0]
            days.append(
                {
                    "date": day_key,
                    "day": day_key.strftime("%a"),
                    "min": round(min(lows)),
                    "max": round(max(highs)),
                    "description": condition.get("description", "Unknown").title(),
                    "icon": condition.get("icon", "01d"),
                }
            )
        return days
