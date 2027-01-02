import json
import tempfile
import unittest
from pathlib import Path

from pocket_atlas.models import Country
from pocket_atlas.storage import AtlasStore
from tests import sample_data as data


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.file = Path(self.folder.name) / "data" / "atlas.json"
        self.germany = Country.from_api(data.GERMANY)
        self.japan = Country.from_api(data.JAPAN)

    def tearDown(self):
        self.folder.cleanup()

    def test_saved_countries_survive_a_restart(self):
        store = AtlasStore(self.file)
        self.assertTrue(store.add(self.germany))
        self.assertFalse(store.add(self.germany))          # no duplicates
        store.add(self.japan)
        again = AtlasStore(self.file)
        self.assertEqual([s.code for s in again.saved()], ["JPN", "DEU"])    # newest first
        self.assertEqual(again.regions_explored(), ["Asia", "Europe"])
        self.assertTrue(again.remove("DEU"))
        self.assertFalse(again.remove("DEU"))
        self.assertEqual(len(AtlasStore(self.file)), 1)

    def test_recent_keeps_newest_first_without_repeats(self):
        store = AtlasStore(self.file, recent_limit=3)
        for code in ("DEU", "JPN", "AUS", "DEU", "USA"):
            store.add_recent(code)
        self.assertEqual(store.recent, ["USA", "DEU", "AUS"])
        self.assertEqual(AtlasStore(self.file, recent_limit=3).recent, ["USA", "DEU", "AUS"])

    def test_theme_setting(self):
        store = AtlasStore(self.file)
        self.assertEqual(store.theme, "auto")
        store.theme = "night"
        self.assertEqual(AtlasStore(self.file).theme, "night")
        with self.assertRaises(ValueError):
            store.theme = "purple"

    def test_damaged_file_is_backed_up(self):
        self.file.parent.mkdir(parents=True)
        self.file.write_text("{ not json", encoding="utf-8")
        store = AtlasStore(self.file)
        self.assertEqual(len(store), 0)
        self.assertIn("damaged", store.load_warning)
        self.assertTrue(self.file.with_suffix(".corrupt.json").exists())

    def test_bad_entries_are_skipped(self):
        self.file.parent.mkdir(parents=True)
        self.file.write_text(json.dumps({"saved": [{"code": "DEU", "name": "Germany"}, {"oops": 1}, "x"],
                                         "recent": ["deu", 5], "theme": "purple"}), encoding="utf-8")
        store = AtlasStore(self.file)
        self.assertEqual([s.code for s in store.saved()], ["DEU"])
        self.assertEqual(store.recent, ["DEU"])
        self.assertEqual(store.theme, "auto")


if __name__ == "__main__":
    unittest.main()
