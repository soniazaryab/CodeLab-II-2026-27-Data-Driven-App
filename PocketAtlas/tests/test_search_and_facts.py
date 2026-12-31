import random
import unittest

from pocket_atlas import facts
from pocket_atlas.models import Country
from pocket_atlas.search import CountryIndex, simplify
from tests import sample_data as data


def make_index():
    return CountryIndex(Country.from_api(r, complete=False) for r in data.ALL)


class IndexTests(unittest.TestCase):
    def setUp(self):
        self.index = make_index()

    def test_find_orders_exact_then_starts_then_contains(self):
        names = [c.name for c in self.index.find("guinea")]
        self.assertEqual(names, ["Guinea", "Guinea-Bissau", "Equatorial Guinea", "Papua New Guinea"])

    def test_accents_and_case_do_not_matter(self):
        self.assertEqual(simplify("Côte D’Ivoire"), "cote d'ivoire")
        self.assertEqual(self.index.find("cote d'ivoire")[0].code, "CIV")

    def test_exact_match_and_code_search(self):
        self.assertEqual(self.index.exact_match("germany").code, "DEU")
        self.assertEqual(self.index.exact_match("JPN").name, "Japan")
        self.assertIsNone(self.index.exact_match("guin"))

    def test_suggestions_for_typos_and_nonsense(self):
        self.assertEqual(self.index.suggestions("Germny")[0].name, "Germany")
        suggestions = self.index.suggestions("Atlantis")
        # Nothing is spelt like Atlantis, so countries starting with the same letter are offered
        self.assertEqual([s.name for s in suggestions], ["Antarctica", "Australia"])

    def test_region_random_and_names(self):
        self.assertEqual({c.code for c in self.index.in_region("Africa")}, {"CIV", "GIN", "GNB", "GNQ", "ZAF"})
        self.assertIn(self.index.random_country(random.Random(1)), self.index.countries)
        self.assertEqual(self.index.name_for("DEU"), "Germany")
        self.assertEqual(self.index.name_for("XYZ"), "XYZ")

    def test_rank(self):
        self.assertEqual(self.index.rank(self.index.get("USA"), "population")[0], 1)


class FactTests(unittest.TestCase):
    def setUp(self):
        self.index = make_index()
        self.germany = Country.from_api(data.GERMANY)
        self.japan = Country.from_api(data.JAPAN)

    def test_density_fact_uses_real_numbers(self):
        first = facts.country_facts(self.germany, self.index)[0]
        self.assertIn("233 people per km²", first)
        self.assertIn("world average", first)

    def test_borders_and_driving(self):
        germany_facts = " ".join(facts.country_facts(self.germany, self.index))
        self.assertIn("border with 9 countries", germany_facts)
        japan_facts = " ".join(facts.country_facts(self.japan, self.index))
        self.assertIn("no land borders", japan_facts)
        self.assertIn("drive on the left", japan_facts)

    def test_compare_similar_size(self):
        text = facts.compare_facts(self.germany, self.japan)
        self.assertIn("Almost the same size", text)
        self.assertIn("Japan fits in about 42.6 million more people", text)

    def test_compare_different_size(self):
        text = facts.compare_facts(self.germany, Country.from_api(data.AUSTRALIA))
        self.assertIn("Australia is about 22× bigger", text)

    def test_bar_widths(self):
        self.assertEqual(facts.bar_widths(50, 100), (0.5, 1.0))
        self.assertEqual(facts.bar_widths(None, 0), (0.0, 0.0))

    def test_ordinals(self):
        self.assertEqual([facts._ordinal(n) for n in (1, 2, 3, 4, 11, 12, 13, 21, 22, 101)],
                         ["1st", "2nd", "3rd", "4th", "11th", "12th", "13th", "21st", "22nd", "101st"])


if __name__ == "__main__":
    unittest.main()
