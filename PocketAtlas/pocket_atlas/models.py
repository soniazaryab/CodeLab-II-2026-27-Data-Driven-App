"""
models.py
---------
Country turns one JSON record from REST Countries (v5) into a Python object.

Every field is read with a safe default, because the API leaves fields out
for some places (e.g. Antarctica has no capital, Bouvet Island has no
population to speak of, some territories have no currency). The GUI can
then use the object without checking for missing keys.
"""

from dataclasses import dataclass, field

from pocket_atlas import formatting


def _first(items, default=""):
    return items[0] if items else default


def _latlng(values):
    """[51, 9] -> (51.0, 9.0); anything else -> None."""
    try:
        lat, lon = float(values[0]), float(values[1])
    except (TypeError, ValueError, IndexError):
        return None
    return (lat, lon)


def _coordinates(value):
    """{"lat": 51, "lng": 9} -> (51.0, 9.0); anything else -> None."""
    if not isinstance(value, dict):
        return None
    return _latlng([value.get("lat"), value.get("lng")])


@dataclass
class Currency:
    code: str
    name: str
    symbol: str = ""

    @property
    def text(self):
        """'Euro (€)', or just the name when there is no symbol."""
        return f"{self.name} ({self.symbol})" if self.symbol else self.name


@dataclass
class Country:
    code: str                         # three-letter code, e.g. 'DEU'
    name: str                         # common name, e.g. 'Germany'
    official_name: str = ""
    numeric_code: str = ""
    capitals: list = field(default_factory=list)
    region: str = ""
    subregion: str = ""
    population: int = 0
    area: float = None
    currencies: list = field(default_factory=list)
    languages: list = field(default_factory=list)
    timezones: list = field(default_factory=list)
    drives_on: str = ""
    idd_root: str = ""
    idd_suffixes: list = field(default_factory=list)
    domains: list = field(default_factory=list)
    borders: list = field(default_factory=list)
    latlng: tuple = None              # middle of the country
    capital_latlng: tuple = None
    flag_url: str = ""
    flag_alt: str = ""
    maps_url: str = ""
    landlocked: bool = False
    independent: bool = None
    continents: list = field(default_factory=list)
    alt_names: list = field(default_factory=list)
    complete: bool = True             # False for the short records of the country index

    # ------------------------------------------------------------------
    @classmethod
    def from_api(cls, data, complete=True):
        """Build a Country from one REST Countries record (a dict).

        Version 5 records (with "names" and "codes") are used by the app. The older
        v3.1 layout ("name", "cca3") is still understood, e.g. for old cached data."""
        if not isinstance(data, dict):
            raise ValueError("A country record must be a JSON object")
        if "names" in data or "codes" in data:
            return cls._from_v5(data, complete)
        names = data.get("name") or {}
        if isinstance(names, str):            # very old API versions
            names = {"common": names, "official": names}
        common = (names.get("common") or "").strip()
        code = (data.get("cca3") or "").strip().upper()
        if not common or not code:
            raise ValueError("A country record needs a name and a code")

        currencies = []
        for cur_code, info in (data.get("currencies") or {}).items():
            info = info if isinstance(info, dict) else {}
            currencies.append(Currency(cur_code, info.get("name") or cur_code, info.get("symbol") or ""))

        idd = data.get("idd") or {}
        flags = data.get("flags") or {}
        if isinstance(flags, list):            # some old mirrors return a list
            flags = {"png": _first(flags)}
        population = data.get("population")
        area = data.get("area")
        return cls(
            code=code,
            name=common,
            official_name=(names.get("official") or common).strip(),
            numeric_code=str(data.get("ccn3") or ""),
            capitals=[c for c in (data.get("capital") or []) if c],
            region=data.get("region") or "",
            subregion=data.get("subregion") or "",
            population=int(population) if isinstance(population, (int, float)) else 0,
            area=float(area) if isinstance(area, (int, float)) and area > 0 else None,
            currencies=currencies,
            languages=sorted((data.get("languages") or {}).values()),
            timezones=list(data.get("timezones") or []),
            drives_on=((data.get("car") or {}).get("side") or ""),
            idd_root=idd.get("root") or "",
            idd_suffixes=list(idd.get("suffixes") or []),
            domains=list(data.get("tld") or []),
            borders=list(data.get("borders") or []),
            latlng=_latlng(data.get("latlng")),
            capital_latlng=_latlng((data.get("capitalInfo") or {}).get("latlng")),
            flag_url=flags.get("png") or "",
            flag_alt=flags.get("alt") or "",
            maps_url=((data.get("maps") or {}).get("googleMaps") or ""),
            landlocked=bool(data.get("landlocked", False)),
            independent=data.get("independent"),
            continents=list(data.get("continents") or []),
            alt_names=[n for n in (data.get("altSpellings") or []) if isinstance(n, str)],
            complete=complete,
        )

    @classmethod
    def _from_v5(cls, data, complete=True):
        names = data.get("names") or {}
        codes = data.get("codes") or {}
        common = (names.get("common") or "").strip()
        code = (codes.get("alpha_3") or "").strip().upper()
        if not common or not code:
            raise ValueError("A country record needs a name and a code")

        capitals = [c for c in (data.get("capitals") or []) if isinstance(c, dict) and c.get("name")]
        # The primary capital first (e.g. South Africa has three)
        capitals.sort(key=lambda c: not (c.get("attributes") or {}).get("primary", False))

        currencies = []
        raw_currencies = data.get("currencies") or []
        if isinstance(raw_currencies, dict):          # in case the shape is ever keyed by code
            raw_currencies = [dict(info or {}, code=key) for key, info in raw_currencies.items()]
        for info in raw_currencies:
            if isinstance(info, dict) and (info.get("code") or info.get("name")):
                currencies.append(Currency(info.get("code") or "", info.get("name") or info.get("code"),
                                           info.get("symbol") or ""))

        languages = []
        for language in data.get("languages") or []:
            if isinstance(language, dict) and language.get("name"):
                languages.append(language["name"])
            elif isinstance(language, str):
                languages.append(language)

        area = data.get("area")
        if isinstance(area, dict):
            area = area.get("kilometers")
        population = data.get("population")
        calling = [str(c).lstrip("+") for c in (data.get("calling_codes") or []) if c]
        flag = data.get("flag") or {}
        links = data.get("links") or {}
        classification = data.get("classification") or {}
        return cls(
            code=code,
            name=common,
            official_name=(names.get("official") or common).strip(),
            numeric_code=str(codes.get("ccn3") or ""),
            capitals=[c["name"] for c in capitals],
            region=data.get("region") or "",
            subregion=data.get("subregion") or "",
            population=int(population) if isinstance(population, (int, float)) else 0,
            area=float(area) if isinstance(area, (int, float)) and area > 0 else None,
            currencies=currencies,
            languages=languages,
            timezones=list(data.get("timezones") or []),
            drives_on=((data.get("cars") or {}).get("driving_side") or ""),
            idd_root=f"+{calling[0]}" if calling else "",
            idd_suffixes=[""] if len(calling) == 1 else [],
            domains=list(data.get("tlds") or []),
            borders=list(data.get("borders") or []),
            latlng=_coordinates(data.get("coordinates")),
            capital_latlng=_coordinates(capitals[0].get("coordinates")) if capitals else None,
            flag_url=flag.get("url_png") or "",
            flag_alt=flag.get("description") or "",
            maps_url=links.get("google_maps") or "",
            landlocked=bool(data.get("landlocked", False)),
            independent=classification.get("sovereign"),
            continents=list(data.get("continents") or []),
            alt_names=[n for n in (names.get("alternates") or []) if isinstance(n, str)],
            complete=complete,
        )

    # ------------------------------------------------------------------
    # Ready-made text for the GUI
    # ------------------------------------------------------------------
    @property
    def capital(self):
        return _first(self.capitals, "None")

    @property
    def density(self):
        """People per km², or None when the area is unknown."""
        if not self.area or not self.population:
            return None
        return self.population / self.area

    @property
    def calling_code(self):
        """'+49'. With the old v3.1 layout, countries with many suffixes (like +1) show only the root."""
        if not self.idd_root:
            return "None"
        if len(self.idd_suffixes) == 1:
            return self.idd_root + self.idd_suffixes[0]
        return self.idd_root

    @property
    def currency_text(self):
        return formatting.join_list([c.text for c in self.currencies], limit=2)

    @property
    def currency_code(self):
        return ", ".join(c.code for c in self.currencies) or "None"

    @property
    def language_text(self):
        return formatting.join_list(self.languages, limit=3)

    @property
    def timezone_text(self):
        return formatting.join_list(self.timezones, limit=1)

    @property
    def drives_text(self):
        return {"right": "The right", "left": "The left"}.get(self.drives_on, "Unknown")

    @property
    def domain_text(self):
        return formatting.join_list(self.domains, limit=2)

    @property
    def region_text(self):
        if self.subregion and self.subregion != self.region:
            return f"{self.region} · {self.subregion}"
        return self.region or "Unknown"

    @property
    def pin_latlng(self):
        """Where to put the pin on the globe: the capital if known, else the middle."""
        return self.capital_latlng or self.latlng

    def matches(self, query):
        """True if query (lower case) is part of the common or official name."""
        return query in self.name.lower() or query in self.official_name.lower()
