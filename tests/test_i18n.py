import os
import string
import unittest
from unittest import mock

from pokerodds import i18n
from pokerodds.cards import parse_cards
from pokerodds.evaluator import HAND_NAMES, HAND_NAMES_EN


def fields(text):
    return {name for _, name, _, _ in string.Formatter().parse(text) if name}


class I18nTest(unittest.TestCase):
    def setUp(self):
        self._saved = i18n.get_language()

    def tearDown(self):
        i18n.set_language(self._saved)

    def test_every_key_has_both_languages_with_same_placeholders(self):
        for key, (ru, en) in i18n._MESSAGES.items():
            self.assertTrue(ru.strip() and en.strip(), key)
            self.assertEqual(fields(ru), fields(en), key)

    def test_hand_names_match(self):
        self.assertEqual(len(HAND_NAMES), len(HAND_NAMES_EN))

    def test_detect_language(self):
        for env, expected in (({"LANG": "ru_RU.UTF-8"}, "ru"), ({"LC_ALL": "en_US.UTF-8"}, "en"),
                              ({"LANG": "C"}, "en"), ({"POKERODDS_LANG": "ru", "LANG": "en_US"}, "ru"),
                              ({"LANGUAGE": "ru:en"}, "ru")):
            with mock.patch.dict(os.environ, env, clear=True):
                self.assertEqual(i18n.detect_language(), expected, env)

    def test_number_formatting(self):
        i18n.set_language("ru")
        self.assertEqual((i18n.pct(0.1234), i18n.integer(30000)), ("12,3%", "30\u00a0000"))
        i18n.set_language("en")
        self.assertEqual((i18n.pct(0.1234), i18n.integer(30000)), ("12.3%", "30,000"))

    def test_library_errors_follow_language(self):
        i18n.set_language("en")
        with self.assertRaisesRegex(ValueError, "Could not parse card"):
            parse_cards("Zs")
        i18n.set_language("ru")
        with self.assertRaisesRegex(ValueError, "Не удалось разобрать карту"):
            parse_cards("Zs")

    def test_set_language_validates(self):
        with self.assertRaises(ValueError):
            i18n.set_language("de")


if __name__ == "__main__":
    unittest.main()
