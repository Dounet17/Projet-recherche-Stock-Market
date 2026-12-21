"""Tests synthétiques H36–H37, sans accès aux observations du laboratoire."""

import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import index_rotation as ir


def panel():
    dates = pd.bdate_range("2001-01-01", "2003-12-31")
    rng = np.random.default_rng(42)
    closes = pd.DataFrame(
        np.exp(rng.normal(0, 0.01, (len(dates), 6)).cumsum(axis=0)),
        index=dates,
        columns=["QQQ", "DIA", "SPY", *ir.DEFENSIVE],
    )
    opens = closes[["QQQ", "DIA", "SPY"]].shift().fillna(1)
    return ir.Market(closes, opens, closes * 0, pd.Series(0.0, index=dates))


class Timing(unittest.TestCase):
    def test_invariance(self):
        m = panel()
        for cutoff in ("2002-02-01", "2002-04-15", "2002-12-31"):
            levels = m.closes.copy()
            orders = ir.instructions(levels).loc[:cutoff]
            pd.testing.assert_frame_equal(ir.instructions(levels.loc[:cutoff]), orders)
            levels.loc[cutoff:, "QQQ"] *= 1e4
            levels.loc[cutoff:, "XLP"] *= 0.0001
            pd.testing.assert_frame_equal(ir.instructions(levels).loc[:cutoff], orders)

    def test_two_sectors_and_six_months(self):
        x = panel().closes.loc[:"2001-11"].copy()
        x.loc[:, :] = 100
        x.loc["2001-10", "QQQ"] = 80
        x.loc["2001-10", ["XLP", "XLU"]] = 60
        self.assertEqual(ir.instructions(x).iloc[-1].H36, "QQQ")
        x.loc["2001-10", "XLU"] = 90
        decision = ir.instructions(x).iloc[-1]
        self.assertEqual(decision.H36, ir.CASH)
        self.assertEqual(decision.H37, "DIA")
        x.loc["2001-10", "DIA"] = 90
        decision = ir.instructions(x).iloc[-1]
        self.assertEqual(decision.H37, ir.CASH)
        self.assertEqual(decision.winner, "DIA")
        x.loc["2001-04", "QQQ"] = 40
        self.assertEqual(ir.instructions(x).iloc[-1].winner, "QQQ")

    def test_first_signal(self):
        x = panel().closes.copy()
        x.loc[:, :] = 100
        orders = ir.instructions(x)
        self.assertTrue(orders.loc[:"2001-10", "H37"].isna().all())
        self.assertEqual(orders.loc["2001-11-01", "H37"], "DIA")
        self.assertEqual(orders.loc["2001-11-01", "H36"], "QQQ")

    def test_only_ratios(self):
        x = panel().closes.copy()
        pd.testing.assert_frame_equal(
            ir.instructions(x), ir.instructions(x * [2, 1, 3, 0.1, 15, 4])
        )

    def test_execution_lag_and_liquidation(self):
        m = panel()
        orders = ir.instructions(m.closes)
        orders.loc["2002-01-01":, "H36"] = ir.CASH
        orders.loc["2002-01-03":, "H36"] = "QQQ"
        base = ir.simulate(m, orders, "2002-01-01", "2002-01-07")["H36"]
        lag = ir.simulate(m, orders, "2002-01-01", "2002-01-07", lag=1)["H36"]
        self.assertEqual(base.held.tolist(), ["cash", "cash", "QQQ", "QQQ", "cash"])
        self.assertEqual(lag.held.tolist(), ["cash", "cash", "QQQ", "cash"])
        self.assertAlmostEqual(
            lag.equity.iloc[-1],
            1e4
            * m.opens.QQQ["2002-01-07"]
            / m.opens.QQQ["2002-01-04"]
            * 0.9995
            / 1.0005,
        )


class Accounting(unittest.TestCase):
    def test_switch_pays_both_sides(self):
        x = pd.DataFrame({"QQQ": [1, 2, 100], "DIA": [1, 100, 3], "cash": 1})
        r = ir.account(pd.Series(["QQQ", "DIA", "QQQ"]), x, 100)
        self.assertAlmostEqual(r.equity.iloc[-1], 1e4 * 6 * (0.99 / 1.01) ** 2)
        self.assertAlmostEqual(
            r.fees.iloc[1], (1e4 / 1.01 * 2) * 0.01 + r.equity.iloc[1] * 0.01
        )
        self.assertAlmostEqual(r.fees.iloc[2], r.equity.iloc[1] * 3 * 0.01)
        self.assertAlmostEqual((r.returns + 1).prod() * 1e4, r.equity.iloc[-1])

    def test_cash_full_and_no_turnover(self):
        x = pd.DataFrame({"cash": [1, 1.01, 1.02], "QQQ": [1, 1, 1]})
        r = ir.account(pd.Series(["cash"] * 3), x, 100)
        self.assertEqual(r.fees.sum(), 0)
        self.assertAlmostEqual(r.equity.iloc[-1], 1e4 * 1.01 * 1.02)
        fixed = ir.account(pd.Series(["QQQ"] * 3), x, 100)
        self.assertEqual(fixed.fees.iloc[1], 0)
        self.assertAlmostEqual(fixed.equity.iloc[-1] + fixed.fees.sum(), 1e4)

    def test_ex_date(self):
        m = panel()
        orders = ir.instructions(m.closes)
        orders.loc["2002-01-01", "H36"] = ir.CASH
        orders.loc["2002-01-02", "H36"] = "QQQ"
        m.dividends.loc["2002-01-02", "QQQ"] = 10
        m.opens.loc["2002-01-01":"2002-01-03", "QQQ"] = [100, 90, 90]
        m.closes.loc["2002-01-01":"2002-01-03", "QQQ"] = [100, 90, 90]
        r = ir.simulate(m, orders, "2002-01-01", "2002-01-03", bps=0)
        self.assertAlmostEqual(r["QQQ"].equity.iloc[-1], 1e4)
        self.assertAlmostEqual(r["H36"].equity.iloc[-1], 1e4)
        t = ir.total_return_levels(m.closes, m.dividends)
        self.assertAlmostEqual(t.loc["2002-01-02", "QQQ"], t.loc["2002-01-01", "QQQ"])

    def test_passive_drift(self):
        m = panel()
        r = ir.simulate(m, ir.instructions(m.closes), "2002", "2003")
        p = m.opens.loc["2002":, ["QQQ", "DIA"]]
        expected = (p.iloc[-1] / p.iloc[0]).mean() * 1e4 * 0.9995 / 1.0005
        self.assertAlmostEqual(r["half"].equity.iloc[-1], expected)
        self.assertEqual((r["half"].fees > 0).sum(), 2)

    def test_no_history_for_spy(self):
        m = panel()
        m.opens.loc[:"2002", "SPY"] = np.nan
        m.closes.loc[:"2002", "SPY"] = np.nan
        orders = ir.instructions(m.closes)
        self.assertNotIn("SPY", ir.simulate(m, orders, "2002", "2003"))
        a = ir.simulate(m, orders, "2003", "2003")
        self.assertIn("SPY", a)
        self.assertNotIn("H36_SPY", a)

    def test_bad_values(self):
        with self.assertRaises(ValueError):
            ir.account(
                pd.Series(["QQQ", "QQQ"]),
                pd.DataFrame({"cash": [1.0, 1.0], "QQQ": [1.0, np.nan]}),
            )
        with self.assertRaises(ValueError):
            ir.account(
                pd.Series([None, "QQQ"]),
                pd.DataFrame({"cash": [1.0, 1.0], "QQQ": [1.0, 1.0]}),
            )


class Statistics(unittest.TestCase):
    def test_bootstrap(self):
        for x, expected in [(0, 1), (-1, 1), (1, 0.01)]:
            stat = ir.bootstrap(np.full(30, x), length=12, draws=99)
            self.assertEqual(stat["p"], expected)
            self.assertEqual(stat["low"], 12 * x)

    def test_holm(self):
        result = ir.holm({"a": 0.04, "b": 0.003, "c": 0.021})
        np.testing.assert_allclose(result.loc[["a", "b", "c"]], [0.042, 0.009, 0.042])


if __name__ == "__main__":
    unittest.main()
