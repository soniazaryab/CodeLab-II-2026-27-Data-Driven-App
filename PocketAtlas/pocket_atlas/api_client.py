"""
api_client.py
-------------
CountryClient wraps every call the app makes to the REST Countries API
(version 5, https://restcountries.com/docs/countries). All network code lives here so that:

  * the GUI never talks to the API directly (separation of concerns)
  * every request gets the same timeout and error handling
  * the class can be tested without a network by swapping its session
"""

import hashlib
import json
import threading
import time
from pathlib import Path
from urllib.parse import quote

import requests

from pocket_atlas import config
from pocket_atlas.models import Country


# ---------------------------------------------------------------------------
# Custom exceptions - the GUI catches these and shows a friendly message
# ---------------------------------------------------------------------------
class CountryAPIError(Exception):
    """Base class for every error raised by CountryClient."""


class CountryNotFoundError(CountryAPIError):
    """No country matches the name or code."""


class AuthenticationError(CountryAPIError):
    """The API key is missing, wrong, or only the demo key (HTTP 401)."""


class AccountError(CountryAPIError):
    """The key's account is frozen (monthly limit used up) or the data is premium-only (HTTP 403)."""


class NetworkError(CountryAPIError):
    """No internet connection, DNS failure or the request timed out."""


class RateLimitError(CountryAPIError):
    """Too many requests in a short time (HTTP 429)."""


class ServiceError(CountryAPIError):
    """The service answered with a server error or something that is not valid data."""


FRIENDLY_MESSAGES = {
    AuthenticationError: "REST Countries didn't accept the API key. Check it, or get a free key at "
                         "restcountries.com/sign-up, then choose File → Change API Key.",
    AccountError: "This API key has used up its free requests for the month, or asked for premium data. "
                  "Check your REST Countries dashboard.",
    NetworkError: "Can't reach REST Countries. Check your connection and try again.",
    RateLimitError: "Too many searches in a short time. Wait a few seconds and try again.",
    ServiceError: "The country service isn't answering properly right now. Please try again in a minute.",
}


def friendly_message(error):
    """Text for the user. Unknown errors get a general message, never a traceback."""
    for error_type, message in FRIENDLY_MESSAGES.items():
        if isinstance(error, error_type):
            return message
    if isinstance(error, CountryNotFoundError):
        return str(error) or "No country matches that name."
    return "Something went wrong while loading country data. Please try again."


def _error_text(body):
    """The first error message in a REST Countries error answer, if there is one."""
    try:
        return str(body["errors"][0].get("message") or "")
    except (TypeError, KeyError, IndexError, AttributeError):
        return ""


class CountryClient:
    """Small, reusable client for REST Countries v5 (api.restcountries.com/countries/v5)."""

    def __init__(self, api_key="", base_url=config.API_BASE_URL, session=None, timeout=config.REQUEST_TIMEOUT,
                 flag_cache_dir=None, index_cache_file=None):
        self.api_key = (api_key or "").strip()
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.session = session or requests.Session()
        # The key is NOT added to the session headers: it is only sent to the API itself,
        # never to the flag picture server.
        self.session.headers.update({"User-Agent": config.USER_AGENT})
        self._country_cache = {}          # code -> full Country (details rarely change)
        self._image_cache = {}            # url -> bytes
        self._lock = threading.Lock()     # several worker threads share the caches
        self.flag_cache_dir = Path(flag_cache_dir) if flag_cache_dir else None
        self.index_cache_file = Path(index_cache_file) if index_cache_file else None

    def set_api_key(self, api_key):
        self.api_key = (api_key or "").strip()
        with self._lock:
            self._country_cache.clear()

    # ------------------------------------------------------------------
    # Low-level request helper
    # ------------------------------------------------------------------
    def _get_json(self, path, params=None):
        """GET base_url + path and return the 'data' part of the answer, or raise a CountryAPIError."""
        if not self.api_key:
            raise AuthenticationError("No API key yet.")
        if self.api_key == config.DEMO_KEY:
            raise AuthenticationError("The demo key only returns sample data.")
        url = f"{self.base_url}{path}"
        headers = {"Accept": "application/json", "Authorization": f"Bearer {self.api_key}"}
        try:
            response = self.session.get(url, params=params, headers=headers, timeout=self.timeout)
        except requests.exceptions.Timeout as error:
            raise NetworkError("The request timed out.") from error
        except requests.exceptions.RequestException as error:
            raise NetworkError("Could not connect to REST Countries.") from error

        try:
            body = response.json()
        except ValueError:
            body = None
        status = response.status_code
        if status == 401:
            raise AuthenticationError(_error_text(body) or "API key not accepted.")
        if status == 403:
            raise AccountError(_error_text(body) or "Access refused.")
        if status == 404:
            raise CountryNotFoundError("No country matches that name.")
        if status == 429:
            raise RateLimitError("Too many requests.")
        if status == 410:
            raise ServiceError("This API version has been retired.")
        if status >= 500:
            raise ServiceError(f"Server error {status}.")
        if status != 200:
            raise ServiceError(_error_text(body) or f"Unexpected answer {status}.")
        if not isinstance(body, dict) or not isinstance(body.get("data"), dict):
            # e.g. {"success": false, "data": null, "errors": [...]} for a retired version
            raise ServiceError(_error_text(body) or "The answer was not valid country data.")
        if "_demo" in body["data"]:
            raise AuthenticationError("The demo key only returns sample data.")
        return body["data"]

    @staticmethod
    def _parse_list(data, complete=True):
        """Turn data.objects into Country objects, skipping any broken record."""
        objects = data.get("objects") if isinstance(data, dict) else data
        if not isinstance(objects, list):
            raise ServiceError("The answer was not a list of countries.")
        countries = []
        for record in objects:
            try:
                countries.append(Country.from_api(record, complete=complete))
            except (ValueError, TypeError, AttributeError):
                continue
        return countries

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    def search_by_name(self, name):
        """Countries whose common, official, other or native name contains `name`. Best matches first."""
        data = self._get_json("/name", params={"q": name.strip(), "limit": config.PAGE_LIMIT})
        countries = self._parse_list(data)
        if not countries:
            raise CountryNotFoundError("No country matches that name.")
        with self._lock:
            for country in countries:
                self._country_cache[country.code] = country
        wanted = name.strip().lower()
        # Exact name first, then names that start with the text, then the rest (A-Z)
        countries.sort(key=lambda c: (c.name.lower() != wanted and c.official_name.lower() != wanted,
                                      not c.name.lower().startswith(wanted), c.name))
        return countries

    def get_country(self, code):
        """The full record for one country by its 2- or 3-letter code. Cached."""
        code = code.strip().upper()
        with self._lock:
            if code in self._country_cache:
                return self._country_cache[code]
        field = "codes.alpha_2" if len(code) == 2 else "codes.alpha_3"
        countries = self._parse_list(self._get_json(f"/{field}/{quote(code, safe='')}"))
        if not countries:
            raise CountryNotFoundError(f"No country has the code {code}.")
        country = countries[0]
        with self._lock:
            self._country_cache[code] = country
            self._country_cache[country.code] = country
        return country

    def get_index(self):
        """Every country, with only the fields in config.INDEX_FIELDS.

        Used for suggestions, browsing by region, random countries and neighbour
        names, so those need no extra requests. The free plan gives at most 100
        countries per request, so the list comes in pages. It is kept on disk for
        a week, which saves requests from the monthly allowance."""
        cached = self._read_index_cache()
        if cached is not None:
            return cached
        records, offset, use_fields = [], 0, True
        while True:
            params = {"limit": config.PAGE_LIMIT, "offset": offset}
            if use_fields:
                params["response_fields"] = ",".join(config.INDEX_FIELDS)
            try:
                data = self._get_json("", params=params)
            except ServiceError:
                if not (use_fields and offset == 0):
                    raise
                use_fields = False          # if the field list is refused, ask for whole records instead
                continue
            page = data.get("objects") or []
            records.extend(page)
            meta = data.get("meta") or {}
            offset += len(page)
            if not page or not meta.get("more") or offset >= 1000:
                break
        countries = self._parse_list({"objects": records}, complete=False)
        if not countries:
            raise ServiceError("The country list came back empty.")
        self._write_index_cache(records)
        return sorted(countries, key=lambda c: c.name)

    def _read_index_cache(self):
        if not self.index_cache_file or not self.index_cache_file.exists():
            return None
        try:
            saved = json.loads(self.index_cache_file.read_text(encoding="utf-8"))
            if time.time() - float(saved["saved_at"]) > config.INDEX_CACHE_DAYS * 86400:
                return None
            countries = self._parse_list({"objects": saved["objects"]}, complete=False)
            return sorted(countries, key=lambda c: c.name) or None
        except (OSError, ValueError, KeyError, TypeError, CountryAPIError):
            return None             # a damaged cache is simply downloaded again

    def _write_index_cache(self, records):
        if not self.index_cache_file:
            return
        try:
            self.index_cache_file.parent.mkdir(parents=True, exist_ok=True)
            self.index_cache_file.write_text(json.dumps({"saved_at": time.time(), "objects": records}),
                                             encoding="utf-8")
        except OSError:
            pass                    # the cache is only a speed-up

    def get_flag_bytes(self, url):
        """Download a flag picture (PNG). Kept in memory and, if set, on disk."""
        if not url:
            raise CountryNotFoundError("This country has no flag picture.")
        with self._lock:
            if url in self._image_cache:
                return self._image_cache[url]
        disk_file = None
        if self.flag_cache_dir:
            disk_file = self.flag_cache_dir / (hashlib.sha1(url.encode()).hexdigest()[:16] + ".png")
            if disk_file.exists():
                try:
                    content = disk_file.read_bytes()
                except OSError:
                    content = None
                if content:
                    with self._lock:
                        self._image_cache[url] = content
                    return content
        try:
            response = self.session.get(url, timeout=self.timeout)
        except requests.exceptions.RequestException as error:
            raise NetworkError("Could not download the flag.") from error
        if response.status_code != 200 or not response.content:
            raise ServiceError(f"Flag download failed ({response.status_code}).")
        with self._lock:
            self._image_cache[url] = response.content
        if disk_file is not None:
            try:
                disk_file.parent.mkdir(parents=True, exist_ok=True)
                disk_file.write_bytes(response.content)
            except OSError:
                pass            # the cache is only a speed-up
        return response.content
