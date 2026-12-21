"""Contrôles des fenêtres de durée fixe et de leur frais de départ."""

import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "reports"))
import check_style_windows as diagnostic


class FixedHorizons(unittest.TestCase):
    def test_one_month_pays_entry_and_sale(self):
        account = diagnostic.Balances(np.zeros((1, 1, 10))).range([0], [1])[0, 0]
        cash = 10_000 * 0.999 / 1.001
        self.assertAlmostEqual(account[1], cash)
        for k in (0, 2, 3):
            self.assertAlmostEqual(
                account[k], cash * (0.99 ** (1 / 12) + 0.995 ** (1 / 12)) / 2
            )

    def test_does_not_inherit_previous_weights_or_future_prices(self):
        r = np.random.default_rng(42).uniform(-0.3, 0.3, (75, 3, 10))
        center = diagnostic.Balances(r).range([7, 20], [17, 61])
        for i, (start, end) in enumerate([(7, 17), (20, 61)]):
            reset = diagnostic.Balances(r[start:end]).range([0], [end - start])[0]
            np.testing.assert_allclose(center[i], reset, rtol=1e-12)

    def test_budget_by_explicit_transactions(self):
        # Vérification directe, poids avant négociation en dollars et frais sur le montant échangé.
        r = np.random.default_rng(891).uniform(-0.5, 0.4, (63, 2, 10))
        for first, end in [(0, 1), (3, 39), (3, 63), (62, 63)]:
            approx = diagnostic.Balances(r).range([first], [end])[0]
            for i in range(2):
                start = 10_000 / 1.001
                chosen = np.array([0.5, 0.25, 0.25])
                active = start * chosen
                held = start * chosen
                index = start
                neutral = start * np.repeat(chosen, 3) / 3
                for m, ret in enumerate(r[first:end, i]):
                    if m:
                        budget = active.sum()
                        for _ in range(10):
                            budget = (
                                active.sum()
                                - 0.001 * abs(chosen * budget - active).sum()
                            )
                        active = chosen * budget
                    growth = (1 + ret[:9]) * np.repeat([0.99, 0.995, 0.995], 3) ** (
                        1 / 12
                    )
                    active *= growth[2::3]
                    held *= growth[2::3]
                    index *= 1 + ret[9]
                    neutral *= growth
                expected = (
                    np.array([active.sum(), index, neutral.sum(), held.sum()]) * 0.999
                )
                np.testing.assert_allclose(approx[i], expected, rtol=1e-12)

    def test_invalid_input(self):
        for x in [
            np.ones((8, 2, 9)),
            np.full((2, 1, 10), np.nan),
            -np.ones((2, 1, 10)),
        ]:
            with self.assertRaises(ValueError):
                diagnostic.Balances(x)
        balances = diagnostic.Balances(np.zeros((5, 1, 10)))
        for start, end in [
            ([1], [1]),
            ([-1], [4]),
            ([3], [6]),
            ([3.5], [4]),
            ([2, 4], [4]),
        ]:
            with self.assertRaises(ValueError):
                balances.range(start, end)

    def test_archive_matches_every_window(self):
        results = pd.read_csv(diagnostic.DEST / "windows.csv.gz")
        self.assertFalse(
            results.duplicated(["study", "country", "years", "start"]).any()
        )
        for s, monthly, groups in [("H42", 408, 20), ("H43", 240, 17)]:
            for n in [1, 5, 10]:
                r = results[(results.study == s) & (results.years == n)]
                count = monthly + 1 - n * 12
                self.assertEqual(len(r), count * groups)
                first = pd.PeriodIndex(r.start, freq="M")
                last = pd.PeriodIndex(r.end, freq="M")
                self.assertTrue(((first + n * 12 - 1) == last).all())
                group = r[r.country == "group"].set_index("start")[diagnostic.FIELDS]
                countries = (
                    r[~r.country.isin(["group", "usa"])]
                    .groupby("start")[diagnostic.FIELDS]
                    .mean()
                )
                pd.testing.assert_frame_equal(group, countries, rtol=1e-11)
        summary = pd.read_csv(diagnostic.DEST / "summary.csv")
        pd.testing.assert_frame_equal(
            diagnostic.summarize(results), summary, rtol=1e-9, atol=1e-10
        )
        project = pd.read_csv(diagnostic.DEST / "project.csv")
        self.assertEqual(len(project), 37)
        self.assertTrue((project.start == "2018-01").all())
        self.assertTrue((project.end == "2024-12").all())


if __name__ == "__main__":
    unittest.main()
