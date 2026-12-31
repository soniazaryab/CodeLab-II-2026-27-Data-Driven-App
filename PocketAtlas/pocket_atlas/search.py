"""
search.py
---------
CountryIndex keeps the short list of every country (downloaded once) and
answers questions about it without going back to the API:

  * which countries match what the user typed
  * which countries are in a region, a random country
  * close spellings to suggest when nothing matches ("Germny" -> Germany)
  * the name of a neighbour from its code (DEU -> Germany)
"""

import difflib
import random
import unicodedata


def simplify(text):
    """Lower case, with accents removed, so 'cote' finds 'Côte d'Ivoire'."""
    text = unicodedata.normalize("NFKD", text or "")
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    return " ".join(text.lower().replace("’", "'").split())


class CountryIndex:
    """A searchable list of Country objects (usually the short index records)."""

    def __init__(self, countries=()):
        self._countries = sorted(countries, key=lambda c: c.name)
        self._by_code = {c.code: c for c in self._countries}
        self._names = {c.code: (simplify(c.name), simplify(c.official_name)) for c in self._countries}

    def __len__(self):
        return len(self._countries)

    def __bool__(self):
        return bool(self._countries)

    @property
    def countries(self):
        return list(self._countries)

    def get(self, code):
        return self._by_code.get((code or "").upper())

    def name_for(self, code):
        """'DEU' -> 'Germany'; unknown codes come back unchanged."""
        country = self.get(code)
        return country.name if country else code

    def find(self, query):
        """Countries whose name contains the query. Exact matches first, then
        names starting with it, then the rest A-Z. A 3-letter code also works."""
        wanted = simplify(query)
        if not wanted:
            return []
        exact, starts, contains = [], [], []
        for country in self._countries:
            common, official = self._names[country.code]
            if wanted in (common, official) or wanted.upper() == country.code:
                exact.append(country)
            elif common.startswith(wanted) or official.startswith(wanted):
                starts.append(country)
            elif wanted in common or wanted in official:
                contains.append(country)
        return exact + starts + contains

    def exact_match(self, query):
        """The one country whose name (or code) is exactly the query, or None."""
        matches = self.find(query)
        if not matches:
            return None
        common, official = self._names[matches[0].code]
        wanted = simplify(query)
        if wanted in (common, official) or wanted.upper() == matches[0].code:
            return matches[0]
        return None

    def suggestions(self, query, limit=3):
        """Close spellings for a search that found nothing. Always returns up to
        `limit` countries: if no name is close, names with the same first letter."""
        wanted = simplify(query)
        names = {self._names[c.code][0]: c for c in self._countries}
        close = difflib.get_close_matches(wanted, list(names), n=limit, cutoff=0.6)
        picked = [names[n] for n in close]
        if len(picked) < limit and wanted:
            for country in self._countries:
                if country not in picked and self._names[country.code][0].startswith(wanted[0]):
                    picked.append(country)
                if len(picked) == limit:
                    break
        return picked[:limit]

    def in_region(self, region):
        return [c for c in self._countries if c.region == region]

    def random_country(self, rng=random):
        return rng.choice(self._countries) if self._countries else None

    def rank(self, country, attribute):
        """Position (1 = largest) of country by 'population' or 'area', and the total counted."""
        values = [c for c in self._countries if getattr(c, attribute)]
        values.sort(key=lambda c: getattr(c, attribute), reverse=True)
        for position, other in enumerate(values, start=1):
            if other.code == country.code:
                return position, len(values)
        return None, len(values)

    def world_density(self):
        population = sum(c.population for c in self._countries if c.area)
        area = sum(c.area for c in self._countries if c.area)
        return population / area if area else None
