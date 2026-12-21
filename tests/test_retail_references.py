"""Contrôles des lectures relatives, sur des trajectoires fictives."""

import itertools
import sys
import unittest
from decimal import Decimal as D
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "reports"))
import check_retail_references as ref


class Relative(unittest.TestCase):
    def test_return_is_distinct_from_level(self):
        a, b = [1, 4, 3, 3], [1, 1, 2, 2]
        self.assertEqual(ref.ahead(a, b), 1)
        self.assertEqual(ref.lag("abcd", a, b)["devant"], 3)

    def test_worst_amount_vs_fraction(self):
        row = ref.lag(
            "abcdef", [100, 90, 120, 240, 180, 185], [100, 100, 120, 250, 195, 198]
        )
        self.assertEqual(row["date_min_usd"], "e")
        self.assertEqual(row["date_min_pct"], "b")
        self.assertEqual(
            (row["suite"], row["debut_suite"], row["fin_suite"]), (3, "d", "f")
        )
        self.assertEqual((row["devant"], row["derriere"], row["egalite"]), (0, 4, 1))

    def test_first_streak_and_tie(self):
        row = ref.lag("abcde", [100, 90, 100, 101, 99], [100] * 5)
        self.assertEqual(
            (row["suite"], row["debut_suite"], row["fin_suite"]), (1, "b", "b")
        )
        self.assertEqual(ref.lag("ab", [1, 2], [1, 1])["suite"], 0)

    def test_different_start(self):
        with self.assertRaises(ValueError):
            ref.lag("ab", [1, 1], [2, 2])
        with self.assertRaises(ValueError):
            ref.ahead([1, 1], [1, 2, 3])

    def test_distribution_independent(self):
        a = [D(x) for x in [100, 113, 102, 98, 107]]
        b = [D(x) for x in [100, 107, 111, 118, 127]]
        vals = ref.differentials(a, b)
        for size in (1, 2):
            lo, hi, lost = ref.limits(vals, size)
            pieces = [sum((vals * 2)[i : i + size]) for i in range(4)]
            checks = [
                sum(seq) >= 2 * sum(vals)
                for seq in itertools.product(pieces, repeat=4 // size)
            ]
            exact = D(sum(checks)) / len(checks)
            self.assertLessEqual(lo, exact)
            self.assertGreaterEqual(hi, exact)
            ref.check_fft(a, b, size, lo, hi, lost)
            with self.assertRaisesRegex(ValueError, "Masse"):
                ref.check_fft(a, b, size, lo + D(".02"), hi, lost)

    def test_block_edges(self):
        with self.assertRaisesRegex(ValueError, "incomplet"):
            ref.check_fft([1] * 5, [1] * 5, 3, D(0), D(1), D(0))
        with self.assertRaisesRegex(ArithmeticError, "frontière"):
            ref.check_fft([1] * 5, [1] * 5, 1, D(0), D(1), D(0))

    def test_quantile_includes_extremes(self):
        for p, v in [(0, 2), (5, 3), (50, 12), (95, 21), (100, 22)]:
            self.assertEqual(ref.linear([D(2), D(22)], p), v)

    def test_tied_controls_are_not_wins(self):
        guide = [
            {
                "case": kind,
                "low": "1",
                "median": "1",
                "high": "1",
                "ahead_account": "0",
                "ahead_index": "0",
                "orders_median": "2",
                "n": "10000",
            }
            for kind in ("draw", "activity")
        ]
        samples = [
            {"case": kind, "path": i, "net": "1", "orders": "2"}
            for kind in ("draw", "activity")
            for i in range(1, 10001)
        ]
        result = ref.control_summary(samples, guide, 1, 1)
        self.assertEqual(result[0]["egalite_compte"], 10000)
        guide[0]["ahead_account"] = "1"
        with self.assertRaisesRegex(ValueError, "ahead_account"):
            ref.control_summary(samples, guide, 1, 1)
        samples[-1]["path"] = 123
        guide[0]["ahead_account"] = "0"
        with self.assertRaisesRegex(ValueError, "Numéros"):
            ref.control_summary(samples, guide, 1, 1)


if __name__ == "__main__":
    unittest.main()
