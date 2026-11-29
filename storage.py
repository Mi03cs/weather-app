import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_FILE = BASE_DIR / "weather_data.json"


class Storage:
    def __init__(self, path=None):
        self.path = Path(path) if path else DATA_FILE
        self.data = self._load()

    def _defaults(self):
        return {"recent_searches": [], "unit": "metric"}

    def _load(self):
        if not self.path.exists():
            return self._defaults()
        try:
            with self.path.open("r", encoding="utf-8") as handle:
                payload = json.load(handle)
        except (OSError, ValueError):
            return self._defaults()
        if not isinstance(payload, dict):
            return self._defaults()

        recent = payload.get("recent_searches", [])
        if not isinstance(recent, list):
            recent = []
        cleaned = []
        for item in recent:
            name = str(item).strip()
            if name and name.lower() not in [entry.lower() for entry in cleaned]:
                cleaned.append(name)

        unit = payload.get("unit", "metric")
        if unit not in ("metric", "imperial"):
            unit = "metric"
        return {"recent_searches": cleaned[:8], "unit": unit}

    def save(self):
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            temporary = self.path.with_suffix(".tmp")
            with temporary.open("w", encoding="utf-8") as handle:
                json.dump(self.data, handle, indent=2, ensure_ascii=False)
            temporary.replace(self.path)
        except OSError:
            pass

    def recent_searches(self):
        return list(self.data.get("recent_searches", []))

    def add_recent_search(self, city):
        name = (city or "").strip()
        if not name:
            return
        recent = [
            item
            for item in self.data.get("recent_searches", [])
            if item.lower() != name.lower()
        ]
        recent.insert(0, name)
        self.data["recent_searches"] = recent[:8]
        self.save()

    def clear_recent_searches(self):
        self.data["recent_searches"] = []
        self.save()

    def get_unit(self):
        return self.data.get("unit", "metric")

    def set_unit(self, unit):
        if unit in ("metric", "imperial"):
            self.data["unit"] = unit
            self.save()
