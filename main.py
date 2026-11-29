import threading
from datetime import datetime, timedelta, timezone

import customtkinter as ctk

from storage import Storage
from weather_service import WeatherService, WeatherServiceError

BG = "#0f172a"
SIDEBAR = "#111c33"
CARD = "#1e293b"
CARD_SOFT = "#243449"
ACCENT = "#38bdf8"
ACCENT_DARK = "#0ea5e9"
TEXT = "#e2e8f0"
MUTED = "#94a3b8"
BORDER = "#334155"
DANGER_BG = "#3f1d2e"

ICONS = {
    "01d": "☀️",
    "01n": "🌙",
    "02d": "⛅",
    "02n": "☁️",
    "03d": "☁️",
    "03n": "☁️",
    "04d": "☁️",
    "04n": "☁️",
    "09d": "🌧️",
    "09n": "🌧️",
    "10d": "🌦️",
    "10n": "🌧️",
    "11d": "⛈️",
    "11n": "⛈️",
    "13d": "❄️",
    "13n": "❄️",
    "50d": "🌫️",
    "50n": "🌫️",
}


class WeatherApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        ctk.set_appearance_mode("dark")
        self.service = WeatherService()
        self.storage = Storage()
        self.unit = self.storage.get_unit()
        self.last_location = None
        self.request_id = 0
        self.error_hide_id = 0
        self.clock_offset = None
        self.metric_values = {}
        self.forecast_cards = []

        self.title("Skyline Weather")
        self.geometry("1000x650")
        self.minsize(960, 620)
        self.configure(fg_color=BG)
        self.grid_columnconfigure(0, weight=0)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._build_sidebar()
        self._build_main()
        self._refresh_recent_searches()
        self._tick_clock()
        self.after(200, self._load_initial_weather)

    def _build_sidebar(self):
        sidebar = ctk.CTkFrame(self, width=272, corner_radius=0, fg_color=SIDEBAR)
        sidebar.grid(row=0, column=0, sticky="nsew")
        sidebar.grid_propagate(False)
        sidebar.grid_columnconfigure(0, weight=1)
        sidebar.grid_rowconfigure(4, weight=1)

        brand = ctk.CTkFrame(sidebar, fg_color="transparent")
        brand.grid(row=0, column=0, sticky="ew", padx=22, pady=(24, 18))
        ctk.CTkLabel(
            brand,
            text="SKYLINE",
            font=("Segoe UI", 22, "bold"),
            text_color=TEXT,
        ).pack(anchor="w")
        ctk.CTkLabel(
            brand,
            text="Weather intelligence",
            font=("Segoe UI", 11),
            text_color=MUTED,
        ).pack(anchor="w", pady=(1, 0))

        search_row = ctk.CTkFrame(sidebar, fg_color="transparent")
        search_row.grid(row=1, column=0, sticky="ew", padx=22)
        search_row.grid_columnconfigure(0, weight=1)

        self.search_entry = ctk.CTkEntry(
            search_row,
            placeholder_text="Search a city...",
            height=42,
            corner_radius=12,
            fg_color=CARD,
            border_color=BORDER,
            text_color=TEXT,
            placeholder_text_color=MUTED,
            font=("Segoe UI", 12),
        )
        self.search_entry.grid(row=0, column=0, sticky="ew", padx=(0, 8))
        self.search_entry.bind("<Return>", lambda event: self._search_city())

        self.search_button = ctk.CTkButton(
            search_row,
            text="Go",
            width=60,
            height=42,
            corner_radius=12,
            fg_color=ACCENT,
            hover_color=ACCENT_DARK,
            text_color="#04121f",
            font=("Segoe UI", 12, "bold"),
            command=self._search_city,
        )
        self.search_button.grid(row=0, column=1)

        self.detect_button = ctk.CTkButton(
            sidebar,
            text="📍  Detect My Location",
            height=40,
            corner_radius=12,
            fg_color="transparent",
            border_width=1,
            border_color=ACCENT,
            hover_color="#0b2b3d",
            text_color=ACCENT,
            font=("Segoe UI", 12, "bold"),
            command=self._detect_location,
        )
        self.detect_button.grid(row=2, column=0, sticky="ew", padx=22, pady=(10, 0))

        recent_header = ctk.CTkFrame(sidebar, fg_color="transparent")
        recent_header.grid(row=3, column=0, sticky="ew", padx=22, pady=(22, 8))
        recent_header.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            recent_header,
            text="RECENT SEARCHES",
            font=("Segoe UI", 9, "bold"),
            text_color=MUTED,
        ).grid(row=0, column=0, sticky="w")
        self.clear_recent_button = ctk.CTkButton(
            recent_header,
            text="Clear",
            width=44,
            height=24,
            corner_radius=8,
            fg_color="transparent",
            hover_color=CARD_SOFT,
            text_color=MUTED,
            font=("Segoe UI", 9),
            command=self._clear_recent,
        )
        self.clear_recent_button.grid(row=0, column=1, sticky="e")

        self.recent_frame = ctk.CTkScrollableFrame(
            sidebar,
            fg_color="transparent",
            scrollbar_button_color=BORDER,
            scrollbar_button_hover_color=ACCENT,
        )
        self.recent_frame.grid(row=4, column=0, sticky="nsew", padx=14)

        unit_frame = ctk.CTkFrame(sidebar, fg_color="transparent")
        unit_frame.grid(row=5, column=0, sticky="ew", padx=22, pady=(10, 8))
        ctk.CTkLabel(
            unit_frame,
            text="TEMPERATURE UNIT",
            font=("Segoe UI", 9, "bold"),
            text_color=MUTED,
        ).pack(anchor="w", pady=(0, 6))

        self.unit_switch = ctk.CTkSegmentedButton(
            unit_frame,
            values=["°C", "°F"],
            height=34,
            corner_radius=10,
            selected_color=ACCENT,
            selected_hover_color=ACCENT_DARK,
            unselected_color=CARD,
            unselected_hover_color=CARD_SOFT,
            text_color=TEXT,
            font=("Segoe UI", 12, "bold"),
            command=self._change_unit,
        )
        self.unit_switch.pack(fill="x")
        self.unit_switch.set("°C" if self.unit == "metric" else "°F")

        ctk.CTkLabel(
            sidebar,
            text="Data by OpenWeatherMap",
            font=("Segoe UI", 9),
            text_color="#64748b",
        ).grid(row=6, column=0, pady=(0, 18))

    def _build_main(self):
        main = ctk.CTkFrame(self, fg_color=BG, corner_radius=0)
        main.grid(row=0, column=1, sticky="nsew", padx=22, pady=20)
        main.grid_columnconfigure(0, weight=1)
        self.main = main

        self.error_label = ctk.CTkLabel(
            main,
            text="",
            height=36,
            corner_radius=10,
            fg_color=DANGER_BG,
            text_color="#fecdd3",
            font=("Segoe UI", 11, "bold"),
            anchor="w",
        )
        self.error_label.place_forget()

        hero = ctk.CTkFrame(main, fg_color=CARD, corner_radius=22)
        hero.grid(row=1, column=0, sticky="ew")
        hero.grid_columnconfigure(0, weight=1)

        left = ctk.CTkFrame(hero, fg_color="transparent")
        left.grid(row=0, column=0, sticky="nsew", padx=(26, 10), pady=16)
        left.grid_columnconfigure(0, weight=1)

        self.city_label = ctk.CTkLabel(
            left,
            text="Loading...",
            font=("Segoe UI", 28, "bold"),
            text_color=TEXT,
            anchor="w",
        )
        self.city_label.grid(row=0, column=0, sticky="w")
        self.country_label = ctk.CTkLabel(
            left,
            text="",
            font=("Segoe UI", 12),
            text_color=MUTED,
            anchor="w",
        )
        self.country_label.grid(row=1, column=0, sticky="w", pady=(0, 8))
        self.date_label = ctk.CTkLabel(
            left,
            text="",
            font=("Segoe UI", 11),
            text_color="#cbd5e1",
            anchor="w",
        )
        self.date_label.grid(row=2, column=0, sticky="w")
        self.time_label = ctk.CTkLabel(
            left,
            text="",
            font=("Segoe UI", 11),
            text_color=MUTED,
            anchor="w",
        )
        self.time_label.grid(row=3, column=0, sticky="w")

        badge_row = ctk.CTkFrame(left, fg_color="transparent")
        badge_row.grid(row=4, column=0, sticky="w", pady=(10, 0))
        self.condition_label = ctk.CTkLabel(
            badge_row,
            text="—",
            height=30,
            corner_radius=10,
            fg_color="#0b2b3d",
            text_color=ACCENT,
            font=("Segoe UI", 11, "bold"),
            padx=12,
        )
        self.condition_label.pack(side="left")
        self.feels_label = ctk.CTkLabel(
            badge_row,
            text="",
            font=("Segoe UI", 11),
            text_color=MUTED,
        )
        self.feels_label.pack(side="left", padx=(12, 0))

        right = ctk.CTkFrame(hero, fg_color="transparent")
        right.grid(row=0, column=1, sticky="e", padx=(0, 30), pady=16)
        self.icon_label = ctk.CTkLabel(
            right,
            text="☀️",
            font=("Segoe UI Emoji", 60),
        )
        self.icon_label.grid(row=0, column=0, padx=(0, 14))
        self.temp_label = ctk.CTkLabel(
            right,
            text="--°",
            font=("Segoe UI", 60, "bold"),
            text_color=TEXT,
        )
        self.temp_label.grid(row=0, column=1)

        metrics = ctk.CTkFrame(main, fg_color="transparent")
        metrics.grid(row=2, column=0, sticky="ew", pady=(10, 0))
        metrics.grid_columnconfigure(0, weight=1)
        metrics.grid_columnconfigure(1, weight=1)

        self.metric_values["humidity"] = self._metric_card(
            metrics, 0, 0, "💧", "HUMIDITY"
        )
        self.metric_values["wind"] = self._metric_card(
            metrics, 0, 1, "💨", "WIND SPEED"
        )
        self.metric_values["pressure"] = self._metric_card(
            metrics, 1, 0, "🧭", "PRESSURE / VISIBILITY"
        )
        self.metric_values["sun"] = self._metric_card(
            metrics, 1, 1, "🌅", "SUNRISE / SUNSET"
        )

        forecast_wrap = ctk.CTkFrame(main, fg_color="transparent")
        forecast_wrap.grid(row=3, column=0, sticky="ew", pady=(12, 0))

        forecast_header = ctk.CTkFrame(forecast_wrap, fg_color="transparent")
        forecast_header.pack(fill="x")
        ctk.CTkLabel(
            forecast_header,
            text="5-DAY FORECAST",
            font=("Segoe UI", 10, "bold"),
            text_color=MUTED,
        ).pack(side="left")
        ctk.CTkLabel(
            forecast_header,
            text="Next five days",
            font=("Segoe UI", 10),
            text_color="#64748b",
        ).pack(side="right")

        forecast_row = ctk.CTkFrame(forecast_wrap, fg_color="transparent")
        forecast_row.pack(fill="x", pady=(8, 0))
        for index in range(5):
            forecast_row.grid_columnconfigure(index, weight=1)
            self.forecast_cards.append(self._forecast_card(forecast_row, index))

        self.status_label = ctk.CTkLabel(
            main,
            text="Starting up...",
            font=("Segoe UI", 10),
            text_color=MUTED,
            anchor="w",
        )
        self.status_label.grid(row=4, column=0, sticky="ew", pady=(8, 0))

        self.loading_panel = ctk.CTkFrame(
            main,
            width=290,
            height=112,
            corner_radius=18,
            fg_color=SIDEBAR,
            border_width=1,
            border_color=BORDER,
        )
        self.loading_panel.grid_propagate(False)
        self.loading_label = ctk.CTkLabel(
            self.loading_panel,
            text="Loading weather...",
            font=("Segoe UI", 12, "bold"),
            text_color=TEXT,
        )
        self.loading_label.pack(pady=(22, 12))
        self.loading_bar = ctk.CTkProgressBar(
            self.loading_panel,
            width=220,
            height=8,
            corner_radius=4,
            mode="indeterminate",
            progress_color=ACCENT,
            fg_color=CARD_SOFT,
        )
        self.loading_bar.pack()

    def _metric_card(self, parent, row, column, icon, title):
        card = ctk.CTkFrame(parent, fg_color=CARD, corner_radius=16)
        card.grid(
            row=row,
            column=column,
            sticky="nsew",
            padx=(0, 7) if column == 0 else (7, 0),
            pady=(0, 6) if row == 0 else (6, 0),
        )
        card.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            card,
            text=icon,
            font=("Segoe UI Emoji", 18),
            width=30,
        ).grid(row=0, column=0, rowspan=2, padx=(16, 8), pady=10)
        ctk.CTkLabel(
            card,
            text=title,
            font=("Segoe UI", 9, "bold"),
            text_color=MUTED,
            anchor="w",
        ).grid(row=0, column=1, sticky="sw", pady=(10, 0))
        value = ctk.CTkLabel(
            card,
            text="--",
            font=("Segoe UI", 16, "bold"),
            text_color=TEXT,
            anchor="w",
        )
        value.grid(row=1, column=1, sticky="nw", pady=(0, 10))
        return value

    def _forecast_card(self, parent, column):
        card = ctk.CTkFrame(parent, fg_color=CARD, corner_radius=16)
        card.grid(
            row=0,
            column=column,
            sticky="nsew",
            padx=(0, 5) if column == 0 else (5, 0) if column == 4 else 5,
        )
        day = ctk.CTkLabel(
            card,
            text="---",
            font=("Segoe UI", 10, "bold"),
            text_color=MUTED,
        )
        day.pack(pady=(8, 0))
        icon = ctk.CTkLabel(card, text="☀️", font=("Segoe UI Emoji", 24))
        icon.pack(pady=(2, 0))
        description = ctk.CTkLabel(
            card,
            text="—",
            font=("Segoe UI", 9),
            text_color="#cbd5e1",
            wraplength=105,
        )
        description.pack(pady=(2, 0))
        temps = ctk.CTkLabel(
            card,
            text="--° / --°",
            font=("Segoe UI", 11, "bold"),
            text_color=TEXT,
        )
        temps.pack(pady=(4, 8))
        return {
            "day": day,
            "icon": icon,
            "description": description,
            "temps": temps,
        }

    def _tick_clock(self):
        if self.clock_offset is not None:
            moment = datetime.now(timezone.utc) + timedelta(
                seconds=self.clock_offset
            )
            self.time_label.configure(text=moment.strftime("%H:%M:%S"))
            self.date_label.configure(text=moment.strftime("%A, %d %B"))
        self.after(1000, self._tick_clock)

    def _load_initial_weather(self):
        recent = self.storage.recent_searches()
        city = recent[0] if recent else "Karachi"
        self._load_weather(city=city)

    def _search_city(self, city=None):
        query = (city if isinstance(city, str) else self.search_entry.get()).strip()
        if not query:
            self._show_error("Enter a city name before searching.")
            return
        self.search_entry.delete(0, "end")
        self.search_entry.insert(0, query)
        self._load_weather(city=query)

    def _detect_location(self):
        self.request_id += 1
        request_id = self.request_id
        self._begin_loading("Detecting your location...")

        def worker():
            try:
                location = self.service.detect_location()
            except Exception as error:
                message = self._friendly(
                    error, "Could not detect your location. Please search for a city."
                )
                self.after(0, lambda: self._end_with_error(message, request_id))
                return
            self.after(
                0,
                lambda: self._use_detected_location(location, request_id),
            )

        threading.Thread(target=worker, daemon=True).start()

    def _use_detected_location(self, location, request_id):
        if request_id != self.request_id:
            return
        self._load_weather(lat=location["lat"], lon=location["lon"])

    def _load_weather(self, city=None, lat=None, lon=None):
        self.request_id += 1
        request_id = self.request_id
        label = city if city else "your location"
        self._begin_loading(f"Fetching weather for {label}...")

        def worker():
            try:
                current = self.service.get_current(
                    city=city, lat=lat, lon=lon, units=self.unit
                )
                forecast = self.service.get_forecast(
                    city=city, lat=lat, lon=lon, units=self.unit
                )
            except Exception as error:
                message = self._friendly(
                    error, "Unable to load weather data. Please try again."
                )
                self.after(0, lambda: self._end_with_error(message, request_id))
                return
            self.after(
                0,
                lambda: self._apply_weather(
                    current, forecast, lat, lon, request_id
                ),
            )

        threading.Thread(target=worker, daemon=True).start()

    def _apply_weather(self, current, forecast, lat, lon, request_id):
        if request_id != self.request_id:
            return

        self.last_location = {
            "city": current["city"],
            "lat": lat,
            "lon": lon,
        }
        self.clock_offset = current.get("timezone_offset", 0)
        self.city_label.configure(text=current["city"])
        self.country_label.configure(
            text=current.get("country") or "Local weather"
        )
        self.date_label.configure(text=current.get("local_date", ""))
        self.time_label.configure(text=current.get("local_time", ""))
        self.temp_label.configure(text=f"{current['temperature']}°")
        self.icon_label.configure(
            text=ICONS.get(current.get("icon", ""), "🌤️")
        )
        self.condition_label.configure(text=current.get("description", "—"))

        unit_letter = "C" if self.unit == "metric" else "F"
        self.feels_label.configure(
            text=f"Feels like {current['feels_like']}°{unit_letter}"
        )

        self.metric_values["humidity"].configure(
            text=f"{current['humidity']}%"
        )
        wind_unit = "m/s" if self.unit == "metric" else "mph"
        self.metric_values["wind"].configure(
            text=f"{current['wind_speed']} {wind_unit}"
        )
        distance_unit = "km" if self.unit == "metric" else "mi"
        self.metric_values["pressure"].configure(
            text=f"{current['pressure']} hPa · {current['visibility']} {distance_unit}"
        )
        self.metric_values["sun"].configure(
            text=f"{current['sunrise']} / {current['sunset']}"
        )

        for index, card in enumerate(self.forecast_cards):
            if index < len(forecast):
                item = forecast[index]
                card["day"].configure(text=item["day"].upper())
                card["icon"].configure(
                    text=ICONS.get(item.get("icon", ""), "🌤️")
                )
                card["description"].configure(text=item["description"])
                card["temps"].configure(
                    text=f"{item['min']}° / {item['max']}°"
                )
            else:
                card["day"].configure(text="---")
                card["icon"].configure(text="☀️")
                card["description"].configure(text="—")
                card["temps"].configure(text="--° / --°")

        self._finish_loading()
        self._hide_error()
        self.storage.add_recent_search(current["city"])
        self._refresh_recent_searches()
        self.status_label.configure(
            text=f"Updated at {datetime.now().strftime('%H:%M')} · cached for faster reloads"
        )

    def _change_unit(self, value):
        self.unit = "imperial" if value == "°F" else "metric"
        self.storage.set_unit(self.unit)
        if not self.last_location:
            return
        if self.last_location.get("lat") is not None:
            self._load_weather(
                lat=self.last_location["lat"],
                lon=self.last_location["lon"],
            )
        else:
            self._load_weather(city=self.last_location.get("city"))

    def _begin_loading(self, message):
        self.loading_label.configure(text=message)
        self.loading_panel.place(relx=0.5, rely=0.5, anchor="center")
        self.loading_panel.lift()
        self.loading_bar.start()
        self.status_label.configure(text=message)
        self.search_button.configure(state="disabled")
        self.detect_button.configure(state="disabled")

    def _finish_loading(self):
        self.loading_bar.stop()
        self.loading_panel.place_forget()
        self.search_button.configure(state="normal")
        self.detect_button.configure(state="normal")

    def _end_with_error(self, message, request_id):
        if request_id != self.request_id:
            return
        self._finish_loading()
        self._show_error(message)
        self.status_label.configure(text="Could not update the weather")

    def _friendly(self, error, fallback):
        if isinstance(error, WeatherServiceError):
            return str(error)
        return fallback

    def _show_error(self, message):
        self.error_label.configure(text=f"  ⚠️  {message}")
        self.error_label.place(
            relx=0.5, rely=0, y=8, anchor="n", relwidth=0.97
        )
        self.error_label.lift()
        self.error_hide_id += 1
        token = self.error_hide_id
        self.after(8000, lambda: self._hide_error(token))

    def _hide_error(self, token=None):
        if token is not None and token != self.error_hide_id:
            return
        self.error_label.place_forget()

    def _refresh_recent_searches(self):
        for child in self.recent_frame.winfo_children():
            child.destroy()
        recent = self.storage.recent_searches()
        if not recent:
            ctk.CTkLabel(
                self.recent_frame,
                text="No recent searches yet.",
                font=("Segoe UI", 10),
                text_color="#64748b",
                anchor="w",
            ).pack(fill="x", padx=8, pady=8)
            return
        for city in recent:
            ctk.CTkButton(
                self.recent_frame,
                text=f"🕘  {city}",
                anchor="w",
                height=34,
                corner_radius=10,
                fg_color="transparent",
                hover_color=CARD_SOFT,
                text_color="#cbd5e1",
                font=("Segoe UI", 11),
                command=lambda name=city: self._search_city(name),
            ).pack(fill="x", padx=2, pady=2)

    def _clear_recent(self):
        self.storage.clear_recent_searches()
        self._refresh_recent_searches()


if __name__ == "__main__":
    app = WeatherApp()
    app.mainloop()
