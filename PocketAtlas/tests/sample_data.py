"""
sample_data.py
--------------
Country records in the shape REST Countries v5 returns (inside
{"data": {"objects": [...], "meta": {...}}}), plus a pretend requests.Session,
so tests run without internet or an API key and always give the same answers.
"""

from urllib.parse import unquote

import requests


def country(common, official, alpha_3, region, subregion, population, area, lat, lng, capitals=(),
            currencies=(), languages=(), timezones=(), side="", calling=(), tlds=(), borders=(),
            flag="", maps="", landlocked=False, alpha_2="", ccn3="", alternates=()):
    """Build one record in the v5 layout."""
    return {
        "names": {"common": common, "official": official, "alternates": list(alternates)},
        "codes": {"alpha_2": alpha_2, "alpha_3": alpha_3, "ccn3": ccn3},
        "capitals": [{"name": n, "coordinates": {"lat": la, "lng": lo}, "attributes": {"primary": i == 0}}
                     for i, (n, la, lo) in enumerate(capitals)],
        "region": region, "subregion": subregion, "population": population,
        "area": {"kilometers": area, "miles": round(area * 0.386, 1)} if area else None,
        "coordinates": {"lat": lat, "lng": lng},
        "currencies": [{"code": c, "name": n, "symbol": s} for c, n, s in currencies],
        "languages": [{"name": n, "iso639_3": n[:3].lower()} for n in languages],
        "timezones": list(timezones), "cars": {"driving_side": side} if side else {},
        "calling_codes": list(calling), "tlds": list(tlds), "borders": list(borders),
        "flag": {"url_png": flag, "description": ""} if flag else {},
        "links": {"google_maps": maps} if maps else {}, "landlocked": landlocked,
    }


GERMANY = country("Germany", "Federal Republic of Germany", "DEU", "Europe", "Western Europe", 83240525,
                  357114.0, 51.0, 9.0, capitals=[("Berlin", 52.52, 13.4)], currencies=[("EUR", "Euro", "€")],
                  languages=["German"], timezones=["UTC+01:00"], side="right", calling=["49"], tlds=[".de"],
                  borders=["AUT", "BEL", "CZE", "DNK", "FRA", "LUX", "NLD", "POL", "CHE"],
                  flag="https://flags.restcountries.com/v5/w640/de.png", maps="https://goo.gl/maps/de",
                  alpha_2="DE", ccn3="276", alternates=["Deutschland"])
JAPAN = country("Japan", "Japan", "JPN", "Asia", "Eastern Asia", 125836021, 377930.0, 36.0, 138.0,
                capitals=[("Tokyo", 35.68, 139.75)], currencies=[("JPY", "Japanese yen", "¥")],
                languages=["Japanese"], timezones=["UTC+09:00"], side="left", calling=["81"], tlds=[".jp"],
                flag="https://flags.restcountries.com/v5/w640/jp.png", alpha_2="JP", ccn3="392")
AUSTRALIA = country("Australia", "Commonwealth of Australia", "AUS", "Oceania", "Australia and New Zealand",
                    25687041, 7692024.0, -27.0, 133.0, capitals=[("Canberra", -35.3, 149.1)],
                    currencies=[("AUD", "Australian dollar", "$")], languages=["English"],
                    timezones=["UTC+05:00", "UTC+06:30", "UTC+07:00", "UTC+08:00", "UTC+09:30", "UTC+10:00",
                               "UTC+10:30", "UTC+11:30"], side="left", calling=["61"],
                    flag="https://flags.restcountries.com/v5/w640/au.png")
USA = country("United States", "United States of America", "USA", "Americas", "North America", 329484123,
              9372610.0, 38.0, -97.0, capitals=[("Washington, D.C.", 38.9, -77.0)], languages=["English"],
              side="right", calling=["1"], borders=["CAN", "MEX"])
COTE_DIVOIRE = country("Ivory Coast", "Republic of Côte d'Ivoire", "CIV", "Africa", "Western Africa", 26378275,
                       322463.0, 8.0, -5.0, capitals=[("Yamoussoukro", 6.8, -5.3)])
SOUTH_AFRICA = country("South Africa", "Republic of South Africa", "ZAF", "Africa", "Southern Africa", 59308690,
                       1221037.0, -29.0, 24.0,
                       capitals=[("Pretoria", -25.7, 28.2), ("Bloemfontein", -29.1, 26.2), ("Cape Town", -33.9, 18.4)],
                       languages=["Afrikaans", "English", "Southern Ndebele", "Northern Sotho", "Southern Sotho",
                                  "Swazi", "Tswana", "Tsonga", "Venda", "Xhosa", "Zulu"])
GUINEAS = [country(n, n, c, r, "", p, a, ll[0], ll[1], capitals=[(cap, ll[0], ll[1])])
           for n, c, r, p, a, cap, ll in (
               ("Guinea", "GIN", "Africa", 13132792, 245857.0, "Conakry", (11.0, -10.0)),
               ("Guinea-Bissau", "GNB", "Africa", 1967998, 36125.0, "Bissau", (12.0, -15.0)),
               ("Equatorial Guinea", "GNQ", "Africa", 1402985, 28051.0, "Malabo", (2.0, 10.0)),
               ("Papua New Guinea", "PNG", "Oceania", 8947027, 462840.0, "Port Moresby", (-6.0, 147.0)))]
ANTARCTICA = {"names": {"common": "Antarctica", "official": "Antarctica"}, "codes": {"alpha_3": "ATA"},
              "region": "Antarctic", "population": 1000, "area": {"kilometers": 14000000.0},
              "coordinates": {"lat": -90.0, "lng": 0.0}}

ALL = sorted([GERMANY, JAPAN, AUSTRALIA, USA, COTE_DIVOIRE, SOUTH_AFRICA, ANTARCTICA] + GUINEAS,
             key=lambda c: c["names"]["common"])

# The same country in the old v3.1 layout, to check old data is still understood
GERMANY_V3 = {
    "name": {"common": "Germany", "official": "Federal Republic of Germany"}, "cca3": "DEU", "ccn3": "276",
    "capital": ["Berlin"], "capitalInfo": {"latlng": [52.52, 13.4]}, "region": "Europe",
    "population": 83240525, "area": 357114.0, "currencies": {"EUR": {"name": "Euro", "symbol": "€"}},
    "languages": {"deu": "German"}, "idd": {"root": "+4", "suffixes": ["9"]}, "latlng": [51.0, 9.0],
}

PNG_BYTES = (b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00"
             b"\x1f\x15\xc4\x89\x00\x00\x00\rIDATx\x9cc\xf8\xcf\xc0\xf0\x1f\x00\x05\x00\x01\xff\x89\x99=\x1d"
             b"\x00\x00\x00\x00IEND\xaeB`\x82")


def envelope(objects, more=False):
    return {"data": {"objects": objects, "meta": {"total": len(objects), "count": len(objects), "more": more}}}


class FakeResponse:
    def __init__(self, status_code=200, json_data=None, content=b""):
        self.status_code = status_code
        self._json = json_data
        self.content = content

    def json(self):
        if self._json is None:
            raise ValueError("No JSON")
        return self._json


class FakeSession:
    """Answers like REST Countries v5, based on the URL. Records every call.

    status_code / error / body force a particular answer for every API call."""

    def __init__(self, status_code=200, error=None, body=None, bad_json=False):
        self.headers = {}
        self.calls = []
        self.status_code, self.error, self.body, self.bad_json = status_code, error, body, bad_json

    def get(self, url, params=None, headers=None, timeout=None):
        self.calls.append({"url": url, "params": params or {}, "headers": headers or {}, "timeout": timeout})
        if self.error is not None:
            raise self.error
        if url.endswith(".png"):
            return FakeResponse(200, content=PNG_BYTES)
        if self.bad_json:
            return FakeResponse(200, None)
        if self.body is not None or self.status_code != 200:
            return FakeResponse(self.status_code, self.body or {"errors": [{"message": "Error"}]})
        params = params or {}
        path = url.split("/countries/v5", 1)[-1]
        if path in ("", "/"):                                   # the list, in pages
            limit, offset = int(params.get("limit", 25)), int(params.get("offset", 0))
            page = ALL[offset:offset + limit]
            return FakeResponse(200, envelope(page, more=offset + limit < len(ALL)))
        if path == "/name":
            wanted = params.get("q", "").lower()
            found = [c for c in ALL if wanted in c["names"]["common"].lower()
                     or wanted in c["names"]["official"].lower()
                     or any(wanted in n.lower() for n in c["names"].get("alternates", []))]
            return FakeResponse(200, envelope(found))
        if path.startswith("/codes."):
            field, value = path[len("/codes."):].split("/", 1)
            found = [c for c in ALL if c["codes"].get(field, "").upper() == unquote(value).upper()]
            return FakeResponse(200 if found else 404, envelope(found) if found else
                                {"errors": [{"message": "Not found"}]})
        return FakeResponse(404, {"errors": [{"message": "Unknown path"}]})


Timeout = requests.exceptions.Timeout
ConnectionError = requests.exceptions.ConnectionError
