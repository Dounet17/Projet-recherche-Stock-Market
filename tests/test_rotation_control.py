"""Contrôles artificiels de H46 par deux calculs indépendants."""

import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import lab
import rotation_control as rc


class Rotation(unittest.TestCase):
    def setUp(self):
        dates = pd.bdate_range("2017-12-29", "2018-05-31")
        self.decisions = pd.DatetimeIndex(
            [
                "2017-12-29",
                "2018-01-01",
                "2018-02-01",
                "2018-03-01",
                "2018-04-02",
                "2018-05-01",
            ]
        )
        names = list("ABCDEFGHI")
        rng = np.random.default_rng(42)
        shape = (len(dates), len(names))
        p = pd.DataFrame(
            100 * np.exp(rng.normal(0, 0.01, shape).cumsum(axis=0)),
            index=dates,
            columns=names,
        )
        p.loc["2018-02-10":, "A"] = np.nan
        p.loc["2018-04-12":, "G"] = np.nan
        p.loc["2018-04-14":, "H"] = np.nan
        p.loc["2018-02-02", "B"] = np.nan
        p.loc["2018-03-02", "C"] = np.nan
        p.loc["2018-03-02", "D"] = np.nan
        p.loc["2018-01-01", "F"] = np.nan
        self.open = p
        self.close = p * 1.005
        self.fees = pd.DataFrame(
            rng.choice([5, 15, 40], shape), columns=names, index=dates
        )
        self.exits = pd.DataFrame(
            np.nan, columns=["base", "optimistic", "pessimistic"], index=names
        )
        self.exits.loc["A"] = [-0.55, -0.3, -1]
        self.exits.loc["G"] = [0.2, 0.25, 0.10]
        self.exits.loc["H"] = [-1, -1, -1]
        self.book = rc.Book(
            p, self.close, self.fees, self.exits, self.decisions, dates[-1]
        )
        self.panel = lab.Panel(p, p, p, self.close, p)

    def verify(self, weights, amounts, case):
        scenario, scale, _ = rc.CASES[case]
        daily = lab.backtest(
            weights,
            self.panel,
            start=self.open.index[1],
            end=self.open.index[-1],
            cost_bps=self.fees * scale,
            exits=self.exits[scenario],
        )
        path = 10000 * (1 + daily.returns).cumprod()
        path.index = self.open.index[2:]
        by_month = path.groupby(path.index.to_period("M")).last()
        np.testing.assert_allclose(amounts, by_month, rtol=1e-11, atol=1e-7)

    def test_exact_against_daily_including_blocked_and_delisted(self):
        # Premier titre disparu, vente bloquée, achat bloqué, perte totale, espèces.
        targets = np.array(
            [
                [0, 0, 0, 1, 1, 1],
                [1, 1, 2, 2, 3, 3],
                [2, 2, 2, 3, 6, 6],
                [7, 7, 7, 7, 7, 8],
                [9, 9, 1, 2, 6, 5],
            ]
        ).T
        for case in rc.CASES:
            final, paths, _, _ = self.book.rotate(targets, case, paths=True)
            np.testing.assert_equal(final, paths[-1])
            for j, target in enumerate(targets.T):
                w = pd.DataFrame(
                    np.nan, columns=self.open.columns, index=self.open.index
                )
                for k, idx in enumerate(target):
                    w.loc[self.decisions[k]] = 0
                    if idx != 9 and not (k == 0 and case == "cash_first"):
                        w.loc[self.decisions[k], self.open.columns[idx]] = 1
                self.verify(w, paths[:, j], case)

    def test_passive_reference(self):
        groups = rc.sample(np.arange(9), 21, 3)
        for case in rc.CASES:
            final, paths = self.book.hold(groups, case, paths=True)
            np.testing.assert_equal(final, paths[-1])
            for j, group in enumerate(groups):
                w = pd.DataFrame(
                    np.nan, columns=self.open.columns, index=self.open.index
                )
                w.iloc[0] = 0
                w.iloc[0, group] = 1 / 7
                self.verify(w, paths[:, j], case)

    def test_no_substitution_or_use_of_future(self):
        group = np.arange(7)[None, :]
        s = np.tile(np.arange(7, dtype=float), (6, 1))
        eligible = np.ones_like(s, dtype=bool)
        eligible[0, 6] = False
        s[2] = -1
        got = rc.choices(s, eligible, group)
        self.assertListEqual(got[:, 0].tolist(), [7, 6, 7, 6, 6, 6])
        s[3:] = 0
        np.testing.assert_equal(got[:3], rc.choices(s, eligible, group)[:3])
        self.assertRaises(ValueError, rc.sample, np.arange(6), 42)

    def test_draws_and_joint_success(self):
        x = rc.sample(np.arange(50), rc.SEEDS["liquid50"], 2000)
        np.testing.assert_array_equal(
            x, rc.sample(np.arange(50), rc.SEEDS["liquid50"], 2000)
        )
        self.assertTrue(np.all(np.diff(np.sort(x, axis=1), axis=1) > 0))
        s = rc.summarize([100, 300, 201, 101], [90, 300, 200, 101], 100, 110, 400)
        self.assertEqual((s["wins_both"], s["wins_sp"], s["wins_hold"]), (1, 3, 2))


if __name__ == "__main__":
    unittest.main()
