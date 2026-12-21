"""Contrôles des deux décompositions, sur exemples artificiels et soldes gelés."""

import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "reports"))
import attribute_passive_styles as attribution


class Attribution(unittest.TestCase):
    def test_equal_baskets_only_internal_costs_in_first_month(self):
        logs, usd, rule, index = attribution.decompose(np.zeros((1, 1, 10)))
        self.assertAlmostEqual(logs[0, 0], 0)
        self.assertAlmostEqual(usd[0, 4], 0)
        self.assertAlmostEqual(usd[0, 3], rule.item() - index.item())
        np.testing.assert_array_equal(usd[0, 5:], 0)
        self.assertLess(logs[0, 3], 0)

    def test_one_month_gross_gap_and_equal_terciles(self):
        r = np.zeros((1, 1, 10))
        r[:, :, 2] = 0.1
        _, amount, _, _ = attribution.decompose(r)
        expected = 10_000 * 0.999 / 1.001 * 0.5 * 0.1
        self.assertAlmostEqual(amount[0, 0], expected)
        self.assertAlmostEqual(amount[0, 5], 2 * expected / 3)
        self.assertAlmostEqual(amount[0, 8], expected / 3)
        self.assertAlmostEqual(amount[0, 4], 0)

    def test_chain_flows_independently_discounted(self):
        r = np.random.default_rng(42).uniform(-0.3, 0.3, (120, 4, 10))
        logs, usd, account, index = attribution.decompose(r)
        before = np.concatenate([np.full((1, 4), 10000.0), account[:-1]])
        for i, k in enumerate([2, 5, 8]):
            # Le dollar gagné sur le critère continue à rapporter comme le marché.
            extra = before * attribution.WEIGHTS[i] * (r[:, :, k] - r[:, :, 9])
            extra[0] /= 1.001
            extra[-1] *= 0.999
            expected = (extra * index[-1] / index).sum(axis=0)
            np.testing.assert_allclose(usd[:, i], expected, atol=1e-8)
        np.testing.assert_allclose(
            logs[:, :5].sum(axis=1), np.log(account[-1] / index[-1]) / 10
        )
        np.testing.assert_allclose(
            usd[:, :5].sum(axis=1), account[-1] - index[-1], atol=1e-8
        )
        self.assertTrue((usd[:, 3:5] < 0).all())

    def test_published_amounts(self):
        table = pd.read_csv(attribution.DEST / "detail.csv")
        self.assertEqual(len(table), 222)
        pd.testing.assert_frame_equal(
            pd.read_csv(attribution.DEST / "summary.csv"),
            table[table.country.isin(["group", "usa"])].reset_index(drop=True),
        )
        np.testing.assert_allclose(
            table[attribution.BASKETS + attribution.COSTS].sum(axis=1),
            table.gap,
            atol=1e-7,
        )
        np.testing.assert_allclose(
            table[attribution.BASKETS].sum(axis=1),
            table.rank_sum + table.base_sum,
            atol=1e-7,
        )
        self.assertTrue((table[attribution.COSTS] <= 0).all().all())
        for s, (db, n, _) in attribution.PROTOCOLS.items():
            current = table[table.study == s]
            for (_, unit), data in current.groupby(["window", "unit"]):
                national = data[~data.country.isin(["usa", "group"])]
                self.assertEqual(len(national), n)
                group = data[data.country == "group"].iloc[0]
                np.testing.assert_allclose(
                    national[attribution.COLUMNS].mean(),
                    group[attribution.COLUMNS].to_numpy(dtype=float),
                    atol=1e-7,
                )
            tests = pd.read_csv(attribution.LAB / db / "results/tests.csv")
            expected = tests.query("ref=='market' and block==12").log_gap_annual.item()
            main = current.query("country=='group' and window=='full'").set_index(
                "unit"
            )
            self.assertAlmostEqual(expected, main.loc["annual_log", "gap"])
            summary = pd.read_csv(attribution.LAB / "passive_indices/summary.csv")
            values = (
                summary[(summary.study == s) & (summary.window == "full")]
                .set_index("rule")
                .final
            )
            self.assertAlmostEqual(
                values.selection - values.market, main.loc["usd", "gap"]
            )
        national = table.query(
            "window=='full' and unit=='annual_log' and country not in ('usa','group')"
        )
        self.assertEqual((national.momentum > 0).sum(), 34)
        self.assertEqual(
            (national[attribution.BASKETS].idxmax(axis=1) == "momentum").sum(), 31
        )


if __name__ == "__main__":
    unittest.main()
