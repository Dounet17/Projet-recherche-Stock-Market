"""H38. Vérifications sur données synthétiques uniquement, sans accès réseau."""

import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "reports")]
import prepare_factor_etfs as prep
import run_factor_etfs as runner

import factor_etfs as fe

FREE = fe.Friction(fee=0)
BOTH = {"A": 0.5, "B": 0.5}


def make_market(dates=None, names=("A", "B")):
    if dates is None:
        dates = pd.to_datetime(["2020-01-02", "2020-01-31", "2020-02-03", "2020-02-28",
                                "2020-03-02", "2020-03-31"])
    closes = pd.DataFrame(100.0, index=dates, columns=names)
    index = pd.MultiIndex.from_product([fe.schedule(dates), ("all", "sell", "buy"), names],
                                       names=["date", "phase", "symbol"])
    windows = pd.DataFrame({"price": 100.0, "volume": 100_000}, index=index).sort_index()
    payments = pd.DataFrame({
        "symbol": pd.Series(dtype=str), "ex_date": pd.Series(dtype="datetime64[ns]"),
        "payable_date": pd.Series(dtype="datetime64[ns]"), "rate": pd.Series(dtype=float),
    })
    rf = pd.Series(0.0, index=dates.to_period("M").unique())
    return fe.Market(closes, windows, payments, rf)


def add_distribution(market, ex, paid, rate=1.0, name="A"):
    market.payments.loc[len(market.payments)] = [name, pd.Timestamp(ex), pd.Timestamp(paid), rate]


def set_window(market, day, phase, name, price=100.0, volume=100_000):
    market.windows.loc[(pd.Timestamp(day), phase, name), ["price", "volume"]] = [price, volume]


class DataChecks(unittest.TestCase):
    def test_calendar_and_exits_required(self):
        market = make_market()
        market.validate()
        market.windows = market.windows.iloc[:-1]
        with self.assertRaises(ValueError):
            market.validate()

    def test_inconsistent_volume_or_pay_date(self):
        market = make_market()
        set_window(market, "2020-02-03", "buy", "A", volume=0)
        with self.assertRaises(ValueError):
            market.validate()
        set_window(market, "2020-02-03", "buy", "A", price=np.nan, volume=0)
        market.validate()
        add_distribution(market, "2020-01-31", "2020-01-30")
        with self.assertRaises(ValueError):
            market.validate()

    def test_separate_intervals_and_weighting(self):
        date = pd.Timestamp("2020-01-02")
        bars = pd.DataFrame([
            {"date": date, "step": step, "symbol": name, "volume": vol, "vwap": price}
            for name in prep.FUNDS for step, vol, price in [(0, 200, 15), (74, 100, 18), (75, 300, 10)]
        ])
        result = prep.aggregate_minutes(bars, pd.DatetimeIndex([date])).set_index(["symbol", "phase"])
        self.assertAlmostEqual(result.loc[("VLUE", "all"), "price"], 13.0)
        self.assertAlmostEqual(result.loc[("ITOT", "sell"), "price"], 16.0)
        self.assertAlmostEqual(result.loc[("IVLU", "buy"), "price"], 10.0)

    def test_registry_precedes_real_data(self):
        with (
            patch.object(runner.registry, "require", side_effect=RuntimeError("bloqué")),
            patch.object(fe, "load_market", side_effect=AssertionError("lecture")),
            self.assertRaisesRegex(RuntimeError, "bloqué"),
        ):
            runner.main()


class Orders(unittest.TestCase):
    def test_passive_pays_only_entry_and_exit_without_income(self):
        market = make_market()
        f = fe.Friction()
        history, orders = fe.run_account(market, BOTH, False, f)
        expected = 10_000 * (1 - f.fee) / (1 + f.fee)
        self.assertAlmostEqual(history.nav.iat[-1], expected)
        self.assertAlmostEqual(orders.fee.sum(), 10_000 - expected)
        self.assertEqual(len(orders), 4)
        self.assertEqual(history.holdings.iat[-1], 0)

    def test_previous_close_and_actual_proceeds_determine_orders(self):
        market = make_market()
        market.closes.loc["2020-01-31", "A"] = 200
        set_window(market, "2020-02-03", "sell", "A", 180)
        set_window(market, "2020-02-03", "buy", "B", 150)
        _, trades = fe.run_account(market, BOTH, True, FREE)
        sale, buy = trades.iloc[2], trades.iloc[3]
        self.assertEqual(sale.side, "sell")
        self.assertEqual(buy.side, "buy")
        self.assertAlmostEqual(sale.requested_shares, 12.5)
        self.assertAlmostEqual(buy.requested_usd, 2250)
        self.assertAlmostEqual(buy.filled_shares, 15)

    def test_no_sale_no_unfunded_purchase(self):
        market = make_market()
        market.closes.loc["2020-01-31", "A"] = 200
        set_window(market, "2020-02-03", "sell", "A", np.nan, 0)
        history, trades = fe.run_account(market, BOTH, True, FREE)
        feb = trades.loc[trades.date.dt.month == 2]
        self.assertEqual(feb.status.tolist(), ["unavailable"])
        self.assertEqual(history.nav.iat[-1], 10_000)

    def test_only_filled_sales_fund_buys_and_volume_cap(self):
        market = make_market()
        market.closes.loc["2020-01-31", "A"] = 200
        set_window(market, "2020-02-03", "sell", "A", 180, 10)
        _, trades = fe.run_account(market, BOTH, True, FREE)
        sale, buy = trades.iloc[2], trades.iloc[3]
        self.assertEqual(sale.status, "limited")
        self.assertEqual(sale.filled_shares, 1)
        self.assertAlmostEqual(buy.requested_usd, 180)
        self.assertEqual(sale.participation, 0.1)

    def test_unavailable_buys_keep_cash(self):
        market = make_market()
        market.closes.loc["2020-01-31", "A"] = 200
        set_window(market, "2020-02-03", "buy", "B", np.nan, 0)
        history, trades = fe.run_account(market, BOTH, True, FREE)
        self.assertAlmostEqual(history.cash.loc["2020-02-03"], 1250)
        self.assertEqual(trades.iloc[3].status, "unavailable")
        self.assertAlmostEqual(history.cash.loc["2020-03-02"], 0)
        self.assertAlmostEqual(history.nav.iat[-1], 10_000)

    def test_volume_cap_also_applies_to_terminal_sale(self):
        market = make_market()
        set_window(market, "2020-03-31", "all", "A", 100, 200)
        history, ledger = fe.run_account(market, BOTH, True, FREE)
        summary = fe.summarize(history, ledger, market.rf)
        self.assertEqual(summary["unliquidated"], 3000)
        self.assertEqual(summary["cash"], 7000)
        self.assertEqual(summary["final"], 10_000)
        self.assertAlmostEqual(summary["liquidation_participation"], 0.1)

    def test_whole_shares_and_unused_cash(self):
        market = make_market()
        history, ledger = fe.run_account(market, BOTH, True, fe.Friction(whole=True))
        self.assertEqual(ledger.filled_shares.iat[0], 49)
        self.assertAlmostEqual(history.cash.iat[0], 190.2)
        self.assertTrue((ledger.filled_shares % 1 == 0).all())
        self.assertTrue((history.cash >= 0).all())
        self.assertAlmostEqual(history.nav.iat[-1], 10_000 - ledger.fee.sum())

    def test_negative_or_overallocated_target_rejected(self):
        for target in ({"A": 0.9}, {"A": -1, "B": 2}, {"A": np.nan}, {"C": 1}):
            with self.assertRaises(ValueError):
                fe.run_account(make_market(), target, True, FREE)


class Dates(unittest.TestCase):
    def test_post_trade_closes_and_future_data_do_not_change_orders(self):
        market = make_market()
        market.closes.loc["2020-01-31", "A"] = 200
        _, original = fe.run_account(market, BOTH, True, FREE)
        market.closes.loc["2020-02-03":, "A"] = 1000
        set_window(market, "2020-03-02", "sell", "B", 2)
        add_distribution(market, "2020-02-28", "2020-03-01", 100.0)
        _, changed = fe.run_account(market, BOTH, True, FREE)
        cutoff = pd.Timestamp("2020-02-03")
        pd.testing.assert_frame_equal(original[original.date <= cutoff], changed[changed.date <= cutoff])
        self.assertFalse(original.equals(changed))

    def test_entitlement_and_payment_are_different(self):
        market = make_market()
        add_distribution(market, "2020-01-02", "2020-01-03", rate=40.0)
        add_distribution(market, "2020-01-31", "2020-02-03")
        add_distribution(market, "2020-03-31", "2020-04-04")
        history, ledger = fe.run_account(market, BOTH, False, FREE)
        self.assertEqual(history.earned.iat[0], 0)
        self.assertEqual(history.receivable.loc["2020-02-03"], 50)
        self.assertEqual(history.paid.loc["2020-02-28"], 50)
        self.assertEqual(ledger.loc[ledger.date.dt.month == 2].shape[0], 0)
        self.assertEqual(ledger.iloc[2].symbol, "A")
        self.assertEqual(ledger.iloc[2].requested_usd, 50)
        self.assertAlmostEqual(history.receivable.iat[-1], 50.5)
        self.assertAlmostEqual(history.cash.iat[-1], 10_050)
        self.assertAlmostEqual(history.nav.iat[-1], 10_100.5)

    def test_reinvestment_vs_pooling(self):
        market = make_market()
        add_distribution(market, "2020-01-31", "2020-02-01")
        _, passive = fe.run_account(market, BOTH, False, FREE)
        _, active = fe.run_account(market, BOTH, True, FREE)
        self.assertEqual(passive.requested_usd.iat[2], 50)
        self.assertEqual(active.requested_usd.iat[2], 25)
        self.assertEqual(active.requested_usd.iat[3], 25)


class Pipeline(unittest.TestCase):
    def test_full_design_artificial_and_significance_gate(self):
        dates = pd.date_range("2020-01-01", periods=24, freq="MS").union(pd.to_datetime(["2021-12-31"]))
        market = make_market(dates, sorted(fe.FUNDS))
        tables = runner.study(market, draws=199)
        self.assertEqual(len(tables["tests"]), 18)
        self.assertEqual(len(tables["performance"]), 40)
        self.assertEqual(tables["results"].outcome.iat[0], "echec")
        tests = tables["tests"].copy()
        tests["p"] = 0.015
        perf = tables["performance"].copy()
        perf.loc[perf.account == "H38", "final"] += 500
        verdict = runner.decision(perf, tests)
        self.assertEqual(verdict["outcome"], "transfert_encourageant")
        self.assertAlmostEqual(verdict["p_bonferroni_two"], 0.03)
        tests.loc[tests.block == 6, "p"] = 0.025
        self.assertEqual(runner.decision(perf, tests)["outcome"], "nulle")
        tests["p"] = 0.001
        perf.loc[0, "unliquidated"] = 10
        self.assertEqual(runner.decision(perf, tests)["outcome"], "nulle")
        with self.assertRaises(ValueError):
            runner.decision(perf, tests.iloc[:1])


if __name__ == "__main__":
    unittest.main()
