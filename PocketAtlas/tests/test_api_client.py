import json
import tempfile
import time
import unittest
from pathlib import Path

from pocket_atlas import config
from pocket_atlas.api_client import (AccountError, AuthenticationError, CountryClient, CountryNotFoundError,
                                     NetworkError, RateLimitError, ServiceError, friendly_message)
from tests import sample_data as data
from tests.sample_data import FakeSession, PNG_BYTES, ConnectionError, Timeout

BASE = "https://example.test/countries/v5"


def client(api_key="test_key", **kwargs):
    return CountryClient(api_key=api_key, base_url=BASE, session=FakeSession(**kwargs), timeout=5)


class SearchTests(unittest.TestCase):
    def test_search_puts_exact_match_first(self):
        results = client().search_by_name("guinea")
        self.assertEqual(results[0].name, "Guinea")
        self.assertEqual(len(results), 4)

    def test_key_timeout_and_query_are_sent(self):
        c = client()
        c.search_by_name("papua new guinea")
        call = c.session.calls[0]
        self.assertEqual(call["url"], BASE + "/name")
        self.assertEqual(call["params"]["q"], "papua new guinea")
        self.assertEqual(call["headers"]["Authorization"], "Bearer test_key")
        self.assertEqual(call["timeout"], 5)

    def test_other_spellings_found_by_the_api(self):
        self.assertEqual(client().search_by_name("Deutschland")[0].code, "DEU")

    def test_unknown_country_raises_not_found(self):
        with self.assertRaises(CountryNotFoundError):
            client().search_by_name("Atlantis")

    def test_get_country_by_two_or_three_letters_and_cache(self):
        c = client()
        self.assertEqual(c.get_country("deu").name, "Germany")
        self.assertIs(c.get_country("DEU"), c.get_country("deu"))
        self.assertEqual(len(c.session.calls), 1)
        self.assertEqual(c.get_country("JP").name, "Japan")
        self.assertTrue(c.session.calls[-1]["url"].endswith("/codes.alpha_2/JP"))
        with self.assertRaises(CountryNotFoundError):
            c.get_country("XYZ")

    def test_index_comes_in_pages_with_few_fields(self):
        c = client()
        original = config.PAGE_LIMIT
        config.PAGE_LIMIT = 5                       # 11 countries -> 3 pages
        try:
            index = c.get_index()
        finally:
            config.PAGE_LIMIT = original
        self.assertEqual(len(index), len(data.ALL))
        self.assertEqual([call["params"]["offset"] for call in c.session.calls], [0, 5, 10])
        self.assertIn("names.common", c.session.calls[0]["params"]["response_fields"])
        self.assertFalse(index[0].complete)

    def test_index_is_kept_on_disk_for_a_week(self):
        with tempfile.TemporaryDirectory() as folder:
            cache = Path(folder) / "index.json"
            first = CountryClient("k", base_url=BASE, session=FakeSession(), index_cache_file=cache)
            first.get_index()
            again = CountryClient("k", base_url=BASE, session=FakeSession(), index_cache_file=cache)
            self.assertEqual(len(again.get_index()), len(data.ALL))
            self.assertEqual(again.session.calls, [])          # came from the file
            saved = json.loads(cache.read_text(encoding="utf-8"))
            saved["saved_at"] = time.time() - 8 * 86400        # older than a week
            cache.write_text(json.dumps(saved), encoding="utf-8")
            old = CountryClient("k", base_url=BASE, session=FakeSession(), index_cache_file=cache)
            old.get_index()
            self.assertTrue(old.session.calls)                 # downloaded again


class KeyAndErrorTests(unittest.TestCase):
    def test_missing_and_demo_keys_are_not_sent(self):
        for key in ("", config.DEMO_KEY):
            c = client(api_key=key)
            with self.subTest(key=key), self.assertRaises(AuthenticationError):
                c.get_country("DEU")
            self.assertEqual(c.session.calls, [])

    def test_http_errors_become_friendly_exceptions(self):
        for status, error in ((401, AuthenticationError), (403, AccountError), (404, CountryNotFoundError),
                              (429, RateLimitError), (410, ServiceError), (500, ServiceError),
                              (503, ServiceError), (400, ServiceError)):
            with self.subTest(status=status), self.assertRaises(error):
                client(status_code=status).search_by_name("Germany")

    def test_retired_version_answer_is_a_service_error(self):
        body = {"success": False, "data": None, "errors": [{"message": "This API version has been deprecated.",
                                                             "code": "countries.version_deprecated"}]}
        with self.assertRaises(ServiceError) as caught:
            client(body=body).get_country("DEU")
        self.assertIn("deprecated", str(caught.exception))

    def test_demo_data_is_refused(self):
        with self.assertRaises(AuthenticationError):
            client(body={"data": {"_demo": {"message": "demo"}, "objects": []}}).get_country("DEU")

    def test_timeout_and_no_connection_are_network_errors(self):
        for problem in (Timeout(), ConnectionError()):
            with self.subTest(problem=problem), self.assertRaises(NetworkError):
                client(error=problem).get_country("DEU")

    def test_invalid_json_is_a_service_error(self):
        with self.assertRaises(ServiceError):
            client(bad_json=True).get_index()

    def test_friendly_messages_never_show_internal_details(self):
        self.assertIn("connection", friendly_message(NetworkError("x")))
        self.assertIn("API key", friendly_message(AuthenticationError("x")))
        self.assertIn("try again", friendly_message(ServiceError("Server error 500")).lower())
        self.assertIn("Please try again", friendly_message(KeyError("boom")))


class FlagTests(unittest.TestCase):
    def test_flag_is_downloaded_once_kept_on_disk_and_never_gets_the_key(self):
        with tempfile.TemporaryDirectory() as folder:
            c = CountryClient("secret_key", base_url=BASE, session=FakeSession(), flag_cache_dir=folder)
            url = "https://flags.restcountries.com/v5/w640/de.png"
            self.assertEqual(c.get_flag_bytes(url), PNG_BYTES)
            self.assertEqual(c.get_flag_bytes(url), PNG_BYTES)
            self.assertEqual(len(c.session.calls), 1)
            self.assertNotIn("Authorization", c.session.calls[0]["headers"])
            self.assertNotIn("Authorization", c.session.headers)
            again = CountryClient("k", base_url=BASE, session=FakeSession(), flag_cache_dir=folder)
            self.assertEqual(again.get_flag_bytes(url), PNG_BYTES)
            self.assertEqual(again.session.calls, [])

    def test_missing_flag_url(self):
        with self.assertRaises(CountryNotFoundError):
            client().get_flag_bytes("")


class ApiKeyFileTests(unittest.TestCase):
    def test_save_and_load_keep_other_lines(self):
        with tempfile.TemporaryDirectory() as folder:
            env = Path(folder) / ".env"
            env.write_text("OTHER=1\nRESTCOUNTRIES_API_KEY=old\n", encoding="utf-8")
            config.save_api_key("  new_key  ", env)
            self.assertEqual(config.load_api_key(env), "new_key")
            self.assertIn("OTHER=1", env.read_text(encoding="utf-8"))
            self.assertEqual(config.load_api_key(Path(folder) / "missing.env"), "")


if __name__ == "__main__":
    unittest.main()
