"""
config.py
---------
Settings used across the app, kept in one place so they are easy to change,
and loading / saving of the REST Countries API key.

REST Countries v5 needs a free API key (sign up at restcountries.com/sign-up).
The key is read from, in this order:
  1. the environment variable RESTCOUNTRIES_API_KEY
  2. a file called .env next to main.py, with the line RESTCOUNTRIES_API_KEY=your_key

.env is listed in .gitignore, so the key is never uploaded or submitted.
"""

import os
from pathlib import Path

APP_TITLE = "Pocket Atlas"
APP_DIR = Path(__file__).resolve().parent.parent

API_BASE_URL = os.environ.get("POCKET_ATLAS_API_URL",
                              "https://api.restcountries.com/countries/v5").rstrip("/")
API_KEY_NAME = "RESTCOUNTRIES_API_KEY"
ENV_FILE = APP_DIR / ".env"
SIGN_UP_URL = "https://restcountries.com/sign-up"
DEMO_KEY = "rc_live_demo"       # REST Countries' demo key: sample data only, not real countries
REQUEST_TIMEOUT = 10            # seconds before a request gives up
USER_AGENT = "PocketAtlas/1.1 (CodeLab II student project)"

# The full country list is downloaded with only these fields (a much smaller download)
INDEX_FIELDS = ("names.common", "names.official", "codes.alpha_3", "region", "subregion",
                "coordinates", "population", "area", "capitals", "flag.url_png")
PAGE_LIMIT = 100                # most countries per request on the free plan
INDEX_CACHE_DAYS = 7            # reuse the downloaded country list for a week (saves requests)

DATA_DIR = APP_DIR / "data"
STORE_FILE = DATA_DIR / "atlas.json"         # saved countries, recently viewed, theme
FLAG_CACHE_DIR = DATA_DIR / "flag_cache"     # downloaded flag pictures
INDEX_CACHE_FILE = DATA_DIR / "country_index.json"

FONTS_DIR = APP_DIR / "assets" / "fonts"

WINDOW_SIZE = (1280, 800)
MIN_WINDOW_SIZE = (1100, 700)

RECENT_LIMIT = 5                # how many "recently viewed" chips to keep
MAX_QUERY_LENGTH = 60

REGIONS = ("Africa", "Americas", "Asia", "Europe", "Oceania")


def load_api_key(env_file=ENV_FILE):
    """The API key from the environment or the .env file, or '' if there is none."""
    key = os.environ.get(API_KEY_NAME, "").strip()
    if key:
        return key
    try:
        for line in Path(env_file).read_text(encoding="utf-8").splitlines():
            name, _, value = line.partition("=")
            if name.strip() == API_KEY_NAME:
                return value.strip().strip('"').strip("'")
    except OSError:
        pass
    return ""


def save_api_key(key, env_file=ENV_FILE):
    """Write the key to .env, keeping any other lines already in the file."""
    env_file = Path(env_file)
    lines = []
    if env_file.exists():
        lines = [line for line in env_file.read_text(encoding="utf-8").splitlines()
                 if line.partition("=")[0].strip() != API_KEY_NAME]
    lines.append(f"{API_KEY_NAME}={key.strip()}")
    env_file.write_text("\n".join(lines) + "\n", encoding="utf-8")
