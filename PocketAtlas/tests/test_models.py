import unittest

from pocket_atlas.models import Country
from tests import sample_data as data


class CountryParsingTests(unittest.TestCase):
    def test_full_record(self):
        germany = Country.from_api(data.GERMANY)
        self.assertEqual(germany.code, "DEU")
        self.assertEqual(germany.official_name, "Federal Republic of Germany")
        self.assertEqual(germany.capital, "Berlin")
        self.assertEqual(germany.calling_code, "+49")
        self.assertEqual(germany.currency_text, "Euro (€)")
        self.assertEqual(germany.currency_code, "EUR")
        self.assertEqual(germany.drives_text, "The right")
        self.assertEqual(germany.region_text, "Europe · Western Europe")
        self.assertEqual(len(germany.borders), 9)
        self.assertEqual(germany.pin_latlng, (52.52, 13.4))
        self.assertAlmostEqual(germany.density, 233.09, places=1)

    def test_old_v3_layout_still_understood(self):
        old = Country.from_api(data.GERMANY_V3)
        self.assertEqual((old.code, old.capital, old.calling_code, old.currency_text),
                         ("DEU", "Berlin", "+49", "Euro (€)"))

    def test_primary_capital_comes_first(self):
        south_africa = Country.from_api(data.SOUTH_AFRICA)
        self.assertEqual(south_africa.capital, "Pretoria")
        self.assertEqual(len(south_africa.capitals), 3)
        self.assertEqual(south_africa.language_text, "Afrikaans, English, Southern Ndebele +8 more")

    def test_missing_fields_get_safe_defaults(self):
        place = Country.from_api(data.ANTARCTICA)
        self.assertEqual(place.capital, "None")
        self.assertEqual(place.calling_code, "None")
        self.assertEqual(place.currency_text, "None")
        self.assertEqual(place.drives_text, "Unknown")
        self.assertEqual(place.flag_url, "")
        self.assertEqual(place.pin_latlng, (-90.0, 0.0))

    def test_calling_code_gets_a_plus(self):
        self.assertEqual(Country.from_api(data.USA).calling_code, "+1")

    def test_long_lists_are_shortened(self):
        australia = Country.from_api(data.AUSTRALIA)
        self.assertEqual(australia.timezone_text, "UTC+05:00 +7 more")

    def test_record_without_name_or_code_is_rejected(self):
        with self.assertRaises(ValueError):
            Country.from_api({"names": {"common": ""}, "codes": {"alpha_3": "XXX"}})
        with self.assertRaises(ValueError):
            Country.from_api({"names": {"common": "Nowhere"}})
        with self.assertRaises(ValueError):
            Country.from_api(["not", "a", "dict"])

    def test_zero_area_means_no_density(self):
        record = dict(data.GERMANY, area={"kilometers": 0})
        self.assertIsNone(Country.from_api(record).density)


if __name__ == "__main__":
    unittest.main()
