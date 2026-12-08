import unittest

from pokerodds.analysis import analyze_outs, next_card_equities, stage_equities
from pokerodds.cards import parse_card, parse_cards
from pokerodds.potodds import evaluate_call, required_equity
from pokerodds.ranges import HAND_CLASSES, range_labels, top_range
from pokerodds.simulate import exact_equity_river, simulate

C = parse_cards


class RangesTest(unittest.TestCase):
    def test_sizes(self):
        self.assertEqual(sum(c.combos for c in HAND_CLASSES), 1326)
        self.assertEqual(len(top_range(100)), 1326)
        self.assertLess(len(top_range(10)), len(top_range(30)))

    def test_top_range_contents(self):
        labels = range_labels(5)
        for expected in ("AA", "KK", "QQ", "AKs"):
            self.assertIn(expected, labels)
        self.assertNotIn("72o", range_labels(50))
        a, b = parse_card("7s"), parse_card("2d")
        self.assertNotIn((min(a, b), max(a, b)), top_range(20))

    def test_invalid(self):
        for bad in (0, -1, 101):
            with self.assertRaises(ValueError):
                top_range(bad)


class SimulateTest(unittest.TestCase):
    def test_aces_vs_random(self):
        eq = simulate(C("AsAh"), [], 1, 20000, seed=1)
        self.assertAlmostEqual(eq.equity, 0.852, delta=0.015)
        self.assertAlmostEqual(eq.win + eq.tie + eq.lose, 1.0)

    def test_more_opponents_lower_equity(self):
        one = simulate(C("AsAh"), [], 1, 15000, seed=2).equity
        five = simulate(C("AsAh"), [], 5, 15000, seed=2).equity
        self.assertLess(five, one)

    def test_tighter_range_lowers_equity(self):
        loose = simulate(C("KsQd"), [], 1, 15000, seed=3).equity
        tight = simulate(C("KsQd"), [], 1, 15000, range_percent=10, seed=3).equity
        self.assertLess(tight, loose)

    def test_seed_is_deterministic(self):
        a = simulate(C("AsKd"), C("Qh7d2c"), 2, 3000, seed=5)
        b = simulate(C("AsKd"), C("Qh7d2c"), 2, 3000, seed=5)
        self.assertEqual(a, b)

    def test_parallel_matches_single(self):
        a = simulate(C("AsKd"), C("Qh7d2c"), 1, 40000, seed=7, workers=1).equity
        b = simulate(C("AsKd"), C("Qh7d2c"), 1, 40000, seed=7, workers=2).equity
        self.assertAlmostEqual(a, b, delta=0.02)

    def test_river_exact_and_monte_carlo_agree(self):
        hero, board = C("AsKd"), C("Qh7d2c9sJd")  # у героя стрит
        exact = exact_equity_river(hero, board)
        mc = simulate(hero, board, 1, 20000, seed=9)
        self.assertAlmostEqual(exact.equity, mc.equity, delta=0.015)

    def test_nuts_and_dead_hand(self):
        self.assertEqual(exact_equity_river(C("AhKh"), C("QhJhTh2c3d")).equity, 1.0)
        self.assertLess(exact_equity_river(C("2c3d"), C("AhKhQhJh9s")).equity, 0.1)

    def test_validation(self):
        with self.assertRaises(ValueError):
            simulate(C("AsAs"), [], 1, 10)
        with self.assertRaises(ValueError):
            simulate(C("AsKd"), C("Qh7d"), 1, 10)
        with self.assertRaises(ValueError):
            simulate(C("AsKd"), [], 10, 10)

    def test_stages(self):
        st = stage_equities(C("AsKd"), C("Qh7d2c9s"), 1, 3000, seed=1)
        self.assertEqual(list(st), ["preflop", "flop", "turn"])


class OutsTest(unittest.TestCase):
    def test_full_house_only_quads_improve(self):
        r = analyze_outs(C("AsAd"), C("AhKcKd2s"))
        self.assertEqual((r.outs, r.remaining), (1, 46))
        self.assertAlmostEqual(r.p_next, 1 / 46)

    def test_flush_draw_on_turn(self):
        r = analyze_outs(C("AhKh"), C("2h7hQc9d"))
        self.assertGreaterEqual(r.outs, 9)  # 9 червей плюс карты для пары
        self.assertEqual(r.current, 0)
        self.assertIn(5, r.distribution)

    def test_flop_distribution_is_consistent(self):
        r = analyze_outs(C("9s8s"), C("7s6s2d"))
        self.assertLessEqual(sum(r.distribution.values()), 1.0)
        self.assertGreater(r.p_river, r.p_next)

    def test_only_flop_and_turn(self):
        with self.assertRaises(ValueError):
            analyze_outs(C("AsKd"), C("Qh7d2c9sJd"))


class NextCardTest(unittest.TestCase):
    def test_sorted_and_complete(self):
        items = next_card_equities(C("AhKh"), C("2h7hQc"), 1, 1500, seed=1)
        self.assertEqual(len(items), 47)
        eqs = [i.equity.equity for i in items]
        self.assertEqual(eqs, sorted(eqs, reverse=True))

    def test_flush_card_beats_blank(self):
        items = next_card_equities(C("AhKh"), C("2h7hQc"), 1, 3000, seed=1)
        by_card = {i.card: i.equity.equity for i in items}
        self.assertGreater(by_card[parse_card("9h")], by_card[parse_card("3d")])


class PotOddsTest(unittest.TestCase):
    def test_required_equity(self):
        self.assertAlmostEqual(required_equity(100, 20), 1 / 6)

    def test_ev(self):
        r = evaluate_call(100, 20, 0.5)
        self.assertTrue(r.profitable)
        self.assertAlmostEqual(r.expected_value, 40.0)
        self.assertFalse(evaluate_call(100, 50, 0.2).profitable)
        self.assertIsNone(evaluate_call(100, 20).expected_value)

    def test_invalid(self):
        with self.assertRaises(ValueError):
            required_equity(100, 0)


if __name__ == "__main__":
    unittest.main()
