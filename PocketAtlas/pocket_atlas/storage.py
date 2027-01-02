"""
AtlasStore keeps the user's own data in one local JSON file (data/atlas.json)
so it is still there next time the app opens:

  * saved countries (code, name, region and when it was saved)
  * recently viewed countries 
  * the Day / Night / Auto setting

The writes go to a temporary file first and then replace the real one, so a
crash can never leave a half-written file. A damaged file is kept as a
backup instead of being silently thrown away.
"""

import json
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path

from pocket_atlas import config
from pocket_atlas.daynight import MODES


@dataclass
class SavedCountry:
    code: str
    name: str
    region: str = ""
    saved_at: str = ""          # ISO date-time

    @property
    def saved_text(self):
        try:
            return datetime.fromisoformat(self.saved_at).strftime("%d %b %Y")
        except (TypeError, ValueError):
            return "Earlier"


class AtlasStore:
    def __init__(self, file_path=config.STORE_FILE, recent_limit=config.RECENT_LIMIT):
        self.file_path = Path(file_path)
        self.recent_limit = recent_limit
        self.load_warning = ""
        self._saved = {}             # code -> SavedCountry (keeps the order they were saved)
        self._recent = []            # codes, newest first
        self._theme = "auto"
        self.load()

    # ------------------------------------------------------------------
    def load(self):
        self._saved, self._recent, self._theme = {}, [], "auto"
        if not self.file_path.exists():
            return
        try:
            raw = json.loads(self.file_path.read_text(encoding="utf-8"))
            if not isinstance(raw, dict):
                raise TypeError("expected an object")
            for item in raw.get("saved", []):
                if isinstance(item, dict) and item.get("code") and item.get("name"):
                    entry = SavedCountry(str(item["code"]).upper(), str(item["name"]),
                                         str(item.get("region") or ""), str(item.get("saved_at") or ""))
                    self._saved[entry.code] = entry
            self._recent = [str(c).upper() for c in raw.get("recent", []) if isinstance(c, str)][: self.recent_limit]
            theme = raw.get("theme", "auto")
            self._theme = theme if theme in MODES else "auto"
        except (json.JSONDecodeError, TypeError, AttributeError, OSError, UnicodeDecodeError):
            backup = self.file_path.with_suffix(".corrupt.json")
            try:
                self.file_path.replace(backup)
            except OSError:
                pass
            self.load_warning = ("Your saved atlas file was damaged and could not be loaded. "
                                 f"A backup was kept at:\n{backup}")
            self._saved, self._recent, self._theme = {}, [], "auto"

    def save(self):
        self.file_path.parent.mkdir(parents=True, exist_ok=True)
        data = {"saved": [asdict(s) for s in self._saved.values()],
                "recent": self._recent, "theme": self._theme}
        temp = self.file_path.with_suffix(".tmp")
        temp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        temp.replace(self.file_path)

    # ------------------------------------------------------------------
    # Saved countries
    # ------------------------------------------------------------------
    def add(self, country):
        """Save a country. Returns False if it was already saved."""
        if country.code in self._saved:
            return False
        self._saved[country.code] = SavedCountry(country.code, country.name, country.region,
                                                 datetime.now().isoformat(timespec="minutes"))
        self.save()
        return True

    def remove(self, code):
        if code not in self._saved:
            return False
        del self._saved[code]
        self.save()
        return True

    def is_saved(self, code):
        return code in self._saved

    def saved(self, region=None):
        """Saved countries, newest first, optionally only one region."""
        items = list(self._saved.values())[::-1]
        return [s for s in items if region in (None, s.region)]

    def regions_explored(self):
        return sorted({s.region for s in self._saved.values() if s.region})

    def __len__(self):
        return len(self._saved)

    # ------------------------------------------------------------------
    # Recently viewed and theme
    # ------------------------------------------------------------------
    def add_recent(self, code):
        """Move code to the front; keeps at most recent_limit codes."""
        code = code.upper()
        self._recent = [code] + [c for c in self._recent if c != code]
        self._recent = self._recent[: self.recent_limit]
        self.save()

    @property
    def recent(self):
        return list(self._recent)

    @property
    def theme(self):
        return self._theme

    @theme.setter
    def theme(self, value):
        if value not in MODES:
            raise ValueError(f"theme must be one of {MODES}")
        self._theme = value
        self.save()
