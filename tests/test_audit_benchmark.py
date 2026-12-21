"""Cas artificiels du rapprochement des indices. Aucun accès aux cours ni au réseau."""

import importlib.util
import unittest
from decimal import Decimal as D
from pathlib import Path
from unittest.mock import patch

import numpy as np

FILE = Path(__file__).resolve().parents[1] / "reports" / "audit_benchmark.py"
SPEC = importlib.util.spec_from_file_location("audit_benchmark", FILE)
a = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(a)


class Benchmarks(unittest.TestCase):
    def test_published_percentages_and_adverse_rounding(self):
        x = a.product([a.band("10.00"), a.band("-10.0", D(".05"))])
        self.assertEqual(x.value, D(9900))
        self.assertEqual(x.low, D("109.995") * D("89.95"))
        self.assertEqual(x.high, D("110.005") * D("90.05"))

    def test_ratio_reverses_starting_bound(self):
        result = a.scaled_ratio(a.band(100), a.band(105))
        self.assertEqual(result.value, 10500)
        self.assertEqual(result.low, 10000 * D("104.995") / D("100.005"))
        self.assertEqual(result.high, 10000 * D("105.005") / D("99.995"))
        self.assertFalse(a.overlaps(a.band(90), a.band(100)))
        self.assertTrue(a.overlaps(a.band("90.010"), a.band(90)))

    def test_strict_wins_are_not_rounded(self):
        balances = [D(10000), D(11000), D("11000.01")]
        self.assertEqual(a.wins(balances, [a.band(10), a.band(0)]), (0, 1, 2))
        self.assertEqual(
            a.wins(balances, [a.band(10, D(0)), a.band(0, D(0))]), (1, 1, 1)
        )

    def test_ratio_cancels_the_shared_period(self):
        x = a.product([a.band(1)] * 35)
        y = a.product([a.band(1)] * 10)
        result = a.scaled_ratio(y, x)
        expected = 10000 * D("1.01") ** 25
        self.assertLess(abs(result.value - expected), D("1e-20"))
        self.assertLess(result.low, a.product([a.band(1)] * 25).low)
        self.assertGreater(result.high, a.product([a.band(1)] * 25).high)

    def test_missing_first_year_requires_inverse_bounds(self):
        x = a.break_even_at_start(D(12000), a.Bounds(D(7500), D(10000), D(15000)))
        self.assertEqual(x, a.Bounds(D(-20), D(20), D(60)))

    def test_no_fill_for_gap_or_out_of_period(self):
        for years in (["2000", "2000"], ["2000", "2002"], ["1999", "2000", "2001"]):
            with (
                self.subTest(years=years),
                patch.object(
                    a, "read_csv", return_value=[{"year": year} for year in years]
                ),
                self.assertRaises(ValueError),
            ):
                a.yearly("historique", range(2000, 2002))

    def test_no_missing_or_overflow(self):
        for rates in ([], [a.band("-100.00")], [a.Bounds(D(4), D(3), D(2))]):
            with self.subTest(rates=rates), self.assertRaises(ValueError):
                a.product(rates)
        for broken in ([10, np.nan], [10], [10, 11.01]):
            with self.subTest(broken=broken), self.assertRaises(ValueError):
                a.check_array(broken, [10, 11])
        with self.assertRaises(ValueError):
            a.scaled_ratio(a.band(0), a.band(2))
        with self.assertRaises(ValueError):
            a.wins([D(10000), D(0)], [a.band(1)])

    def test_documented_splices_do_not_change_later_years(self):
        sources = {
            key: {1972: n, 1973: n + 1, 1996: n + 2, 1997: -99}
            for n, key in enumerate(("BRK", "FTM", "FTS", "WIL"))
        }
        sources["SD"] = {1973: 7, 1996: 8, 1997: -99}
        baseline = {1972: -1, 1973: -2, 1996: -3, 1997: 9}
        contrasts = dict(a.alternatives(sources, baseline))
        self.assertEqual(len(contrasts), 9)
        self.assertTrue(all(v[1997] == 9 for v in contrasts.values()))
        self.assertEqual(contrasts["FTM1972_SD"], {1972: 1, 1973: 7, 1996: 8, 1997: 9})
        self.assertEqual(contrasts["FTM"], {1972: 1, 1973: 2, 1996: 3, 1997: 9})
        self.assertEqual(contrasts["archive"], baseline)


if __name__ == "__main__":
    unittest.main()
