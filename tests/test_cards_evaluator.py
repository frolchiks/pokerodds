import unittest

from pokerodds.cards import card_str, ensure_unique, parse_card, parse_cards
from pokerodds.evaluator import HAND_NAMES, category, evaluate, hand_name


def cat(text):
    return category(evaluate(parse_cards(text)))


class CardsTest(unittest.TestCase):
    def test_parse_variants(self):
        self.assertEqual(parse_cards("AsKd"), parse_cards("As Kd"))
        self.assertEqual(parse_card("10h"), parse_card("Th"))
        self.assertEqual(parse_card("K♠"), parse_card("Ks"))
        self.assertEqual(parse_cards(""), [])

    def test_roundtrip(self):
        self.assertEqual(card_str(parse_card("Td")), "10♦")
        self.assertEqual(card_str(parse_card("Ac"), unicode_suits=False), "Ac")

    def test_errors(self):
        for bad in ("Zs", "A", "AsK", "1x"):
            with self.assertRaises(ValueError):
                parse_cards(bad)
        with self.assertRaises(ValueError):
            ensure_unique(parse_cards("AsAs"))


class EvaluatorTest(unittest.TestCase):
    def test_all_categories(self):
        cases = {
            "As Kd 9h 7c 4s 3d 2h": 0,
            "As Ad 9h 7c 4s 3d 2h": 1,
            "As Ad 9h 9c 4s 3d 2h": 2,
            "As Ad Ah 9c 4s 3d 2h": 3,
            "5s 6d 7h 8c 9s Kd 2h": 4,
            "As 9s 7s 4s 2s Kd Kh": 5,
            "As Ad Ah 9c 9s 3d 2h": 6,
            "As Ad Ah Ac 9s 3d 2h": 7,
            "5s 6s 7s 8s 9s Kd Kh": 8,
        }
        for text, expected in cases.items():
            self.assertEqual(cat(text), expected, f"{text} -> {HAND_NAMES[expected]}")

    def test_wheel_is_lowest_straight(self):
        wheel, six_high = evaluate(parse_cards("As 2d 3h 4c 5s")), evaluate(parse_cards("2d 3h 4c 5s 6s"))
        self.assertEqual(category(wheel), 4)
        self.assertLess(wheel, six_high)

    def test_wheel_straight_flush(self):
        self.assertEqual(cat("As 2s 3s 4s 5s Kd Kh"), 8)

    def test_kickers(self):
        self.assertGreater(evaluate(parse_cards("As Ad Kh 7c 4s")), evaluate(parse_cards("Ah Ac Qh 7d 4d")))

    def test_two_pair_uses_best_two_of_three(self):
        a = evaluate(parse_cards("As Ad Kh Kc 9s 9d 2h"))
        b = evaluate(parse_cards("As Ad Kh Kc 2s 3d 4h"))
        self.assertEqual(category(a), 2)
        self.assertGreater(a, b)  # кикер 9 лучше кикера 4

    def test_two_trips_make_full_house(self):
        self.assertEqual(cat("As Ad Ah Kc Ks Kd 2h"), 6)

    def test_flush_beats_lower_flush_and_ignores_off_suit(self):
        self.assertGreater(evaluate(parse_cards("As 9s 7s 4s 2s")), evaluate(parse_cards("Ks 9s 7s 4s 2s")))

    def test_hand_name(self):
        cards = parse_cards("As Ad Ah 9c 9s")
        self.assertEqual(hand_name(cards, "ru"), "Фулл-хаус")
        self.assertEqual(hand_name(cards, "en"), "Full house")


if __name__ == "__main__":
    unittest.main()
