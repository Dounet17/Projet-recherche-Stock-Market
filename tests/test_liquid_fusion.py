"""Contrôles H32-H33 sur exemples artificiels. Aucun prix ni dépôt réel n'est lu."""

import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "reports")]
from liquid_fusion_book import RECORDS, book, replay, trade
from liquid_fusion_data import dated_symbols, distributions, opening_keys, reinvest
from run_liquid_fusion import main

from liquid_fusion import (
    block_test,
    event_score,
    rank_events,
    risk_metrics,
    snapshot,
    targets,
    verdicts,
)
from literature_portfolios import ETF


def artificial_pool():
    rng = np.random.default_rng(746)
    dates = pd.bdate_range("2018-01-02", periods=275)
    day = dates[251]
    stocks = [f"X{i:02}" for i in range(54)]
    ids = [f"{s}#0" for s in stocks] + [ETF["SPY"]]
    history = pd.DataFrame(
        100 * np.exp(rng.normal(0.001, 0.008, (len(dates), len(ids))).cumsum(axis=0)),
        index=dates,
        columns=ids,
    )
    raw = history.copy()
    liquidity = pd.DataFrame(
        np.tile(np.arange(600, 545, -1) * 1e6, (len(dates), 1)),
        index=dates,
        columns=ids,
    )
    symbols = pd.DataFrame({"date": day, "security_id": ids[:-1], "symbol": stocks, "symbol_key": stocks})
    explicit = pd.DataFrame({"filed": dates[240], "symbol_key": stocks, "cik": np.arange(54)})
    events = pd.DataFrame(
        {
            "cik": [1, 2, 1, 5],
            "filed": dates[[150, 151, 188, 251]],
            "accession": list("abcd"),
        }
    )
    return (
        day,
        history,
        raw,
        liquidity,
        symbols,
        explicit.assign(allowed=True),
        explicit,
        events,
    )


def artificial_book():
    dates = pd.bdate_range("2019-04-04", periods=7)
    marks = pd.DataFrame(
        {
            "AA": [90.0, 100.0, 110.0, 120.0, 160.0, 170.0, 200.0],
            "DEAD": [40.0, 40.0, 35.0, 32.0, np.nan, np.nan, np.nan],
            "B": [120.0, 120.0, 100.0, np.nan, 140.0, 180.0, 250.0],
        },
        index=dates,
    )
    flags = pd.DataFrame(False, index=dates, columns=marks.columns)
    liquidity = pd.DataFrame(200e6, index=dates, columns=marks.columns)
    exits = pd.DataFrame({"base": [np.nan, -0.50, np.nan]}, index=marks.columns)
    tape = SimpleNamespace(
        opens=marks,
        closes=marks,
        raw_open=marks,
        liquidity=liquidity,
        from_auction=marks.notna(),
        gap_bps=marks * 0,
        symbol_changed=flags,
        exits=exits,
        alerts=flags,
        dividend=flags,
        unsettled_jump=flags,
    )
    choices = {
        dates[0]: {"DEAD": 0.5, "B": 0.5},
        dates[2]: {"DEAD": 0.25, "AA": 0.75},
        dates[4]: {"AA": 1.0},
    }
    return dates, tape, choices


class Signals(unittest.TestCase):
    def test_blocks_same_day_or_future_proof(self):
        day, history, raw, liquid, symbols, p, e, filings = artificial_pool()
        p.loc[0, "filed"] = day
        e.loc[1, "filed"] = day + pd.Timedelta(days=1)
        p, e = p.sort_values("filed"), e.sort_values("filed")
        result = snapshot(day, history, raw, liquid, symbols, p, e, filings)
        self.assertEqual(len(result), 50)
        self.assertFalse(result.cik.isin([0, 1]).any())
        self.assertEqual(result.loc[result.cik.eq(5), "event_days"].item(), 0)
        self.assertEqual(result.loc[result.cik.eq(2), "accessions"].item(), "b")

    def test_date_invariance_and_split_scale(self):
        day, history, raw, liquid, symbols, p, e, events = artificial_pool()
        original = snapshot(day, history, raw, liquid, symbols, p, e, events)
        future = day + pd.Timedelta(days=10)
        history.loc[history.index > day] = np.nan
        history[["X00#0", "X01#0", "SPY#0"]] *= [0.125, 16, 8]
        raw.loc[raw.index > day] = 0
        liquid.loc[liquid.index > day] = 0
        p.loc[len(p)] = [future, "X01", 100, False]
        e.loc[len(e)] = [future, "X01", 100]
        symbols.loc[len(symbols)] = [future, "X00#0", "Y", "Y"]
        events.loc[len(events)] = [1, future, "secret"]
        changed = snapshot(day, history, raw, liquid, symbols, p, e, events)
        pd.testing.assert_frame_equal(original, changed)

    def test_filter_before_one_class_per_company(self):
        day, history, raw, liquid, symbols, p, e, filings = artificial_pool()
        p.loc[1, "cik"] = e.loc[1, "cik"] = 0
        history.loc[day, "X00#0"] *= 5
        raw.loc[day, "X02#0"] = 4.99
        liquid.loc[day, "X03#0"] = 99_999_999
        history.loc[day, "X04#0"] = np.nan
        result = snapshot(day, history, raw, liquid, symbols, p, e, filings)
        self.assertEqual(result.cik.nunique(), 50)
        self.assertEqual(result.loc[result.cik.eq(0), "symbol"].item(), "X01")
        self.assertFalse(result.cik.isin([2, 3, 4]).any())
        raw.loc[day, "X05#0"] = 0
        with self.assertRaisesRegex(ValueError, "49 émetteurs"):
            snapshot(day, history, raw, liquid, symbols, p, e, filings)

    def test_ranking_formulas_and_passives(self):
        args = artificial_pool()
        result = snapshot(*args)
        self.assertEqual(result.pick_H32.sum(), 10)
        self.assertEqual(result.pick_H33.sum(), 10)
        expected = (2 * result.trend.rank() + result.regularity.rank() + result.near_high.rank()) / 4
        np.testing.assert_array_equal(result.H32, expected)
        self.assertEqual(result.loc[result.cik.eq(1), "event_days"].item(), 6)
        self.assertEqual(result.loc[result.cik.eq(0), "event_days"].item(), 0)
        day = args[0]
        later = result.assign(decision=day + pd.Timedelta(days=30))
        later.loc[later.index[0], "security_id"] = "NEW#0"
        choices = targets(pd.concat([result, later]), day)
        self.assertEqual(len(choices["initial_50"]), 1)
        self.assertEqual(len(choices["monthly_50"]), 2)
        self.assertNotIn("NEW#0", choices["initial_50"][day])
        self.assertAlmostEqual(sum(choices["H33"][day].values()), 1)
        self.assertEqual(choices["QQQ"][day], {"QQQ#0": 1})

    def test_event_window_boundaries_union_and_weekend(self):
        dates = pd.bdate_range("2020-03-05", periods=9)
        logs = pd.Series(np.arange(1.0, 10.0), index=dates)
        filings = pd.DataFrame(
            {
                "filed": [
                    dates[0],
                    pd.Timestamp("2020-03-07"),
                    dates[3],
                    dates[3],
                    dates[-1],
                ],
                "accession": list("abcde"),
            }
        )
        self.assertEqual(event_score(logs, filings), (2 + 3 + 4 + 5, 4, "b|c|d"))
        neutral = rank_events(pd.Series([np.nan, 3.0, 5.0, 1.0, np.nan]))
        np.testing.assert_array_equal(neutral, [3, 3, 5, 1, 3])
        self.assertTrue(rank_events(pd.Series([3.0, np.nan])).eq(1.5).all())

    def test_symbol_on_the_day_not_final_or_ambiguous_symbol(self):
        dates = pd.date_range("2021-01-04", periods=2)
        auctions = pd.DataFrame(
            {
                "date": [dates[0], dates[1], dates[0], dates[1], dates[0]],
                "security_id": ["NEW#0", "NEW#0", "SPY#0", "T#0", "B#0"],
                "symbol": ["OLD", "NEW", "SPY", "T", "B"],
                "matched": [True, True, True, False, True],
                "n_matched": [1, 1, 1, 0, 2],
                "close_price": 15.0,
            }
        )
        result = dated_symbols(auctions, dates)
        self.assertEqual(result.symbol.tolist(), ["OLD", "NEW"])
        self.assertTrue(result.security_id.eq("NEW#0").all())

    def test_open_identity_requires_strict_prior_symbol_and_ignores_close_today(self):
        dates = pd.bdate_range("2018-03-01", periods=5)
        names = ["NEW#0", "SPY#0", "QQQ#0"]
        auctions = pd.DataFrame(
            {
                "security_id": ["NEW#0"] * 4 + ["SPY#0"],
                "symbol": ["OLD", "OLD", "NEW", "NEW", "SPY"],
                "date": dates,
                "matched": [True, False, True, True, False],
                "n_matched": [1, 0, 2, 1, 0],
                "close_price": 50.0,
            }
        )
        result = opening_keys(auctions, dates, names)
        names_at_open = result.loc[result.security_id.eq("NEW#0")].set_index("date").symbol.to_dict()
        self.assertEqual(names_at_open, {dates[1]: "OLD", dates[4]: "NEW"})
        self.assertEqual(len(result[result.security_id.eq("SPY#0")]), len(dates))

    def test_future_candidate_cannot_create_a_conflict_today(self):
        dates = pd.bdate_range("2018-03-01", periods=2)
        auctions = pd.DataFrame(
            {
                "security_id": ["A#0", "B#0"],
                "symbol": "OLD",
                "date": dates[0],
                "matched": True,
                "n_matched": 1,
                "close_price": 50.0,
            }
        )
        smaller = opening_keys(auctions, dates, ["A#0"])
        larger = opening_keys(auctions, dates, ["A#0", "B#0"])
        self.assertNotIn("A#0", smaller.security_id.tolist())
        pd.testing.assert_frame_equal(smaller, larger)


class Accounts(unittest.TestCase):
    def test_returns_to_shareholders_not_provider_on_dividend_day(self):
        raw = pd.DataFrame({"A": [100.0, 64.0, 70.0, 36.0]})
        opening = pd.DataFrame({"A": [100.0, 65.0, 68.0, 34.0]})
        cash = pd.DataFrame({"A": [np.nan, 40.0, np.nan, 1.0]})
        qty = pd.DataFrame({"A": [False, False, False, True]})
        adjusted = raw.mul(pd.Series([0.30, 0.50, 0.50, 1]), axis=0)
        factor, known, unverified = reinvest(raw, adjusted, opening, cash, qty)
        values = (opening * factor).A
        self.assertAlmostEqual(values[1] / values[0], (65 + 40) / 100)
        self.assertAlmostEqual(values[2] / values[1], 68 / 65)
        self.assertAlmostEqual(values[3] / values[2], 1)
        self.assertEqual(known.A.tolist(), [False, True, False, False])
        self.assertFalse(unverified.A.any())
        cash.iloc[-1] = 12.0
        pd.testing.assert_frame_equal(
            factor.iloc[:-1], reinvest(raw, adjusted, opening, cash, qty)[0].iloc[:-1]
        )

    def test_dividends_alias_only_on_ex_date(self):
        dates = pd.date_range("2020-01-01", periods=2)
        cash = pd.DataFrame(
            {
                "symbol": ["OLD", "NEW", "OLD", "NEW"],
                "ex_date": [*dates, dates[1], dates[0]],
                "rate": [1.0, 2.0, 3.0, 4.0],
            }
        )
        actions = pd.DataFrame({"kind": ["forward_splits"], "symbol": ["NEW"], "ex_date": ["2020-01-02"]})
        ids = pd.DataFrame({"symbol": ["OLD", "NEW"], "date": dates, "security_id": "NEW#0"})
        with patch("liquid_fusion_data.pd.read_parquet", side_effect=[cash, actions]):
            result = distributions(ids)
        self.assertEqual(result.rate.tolist(), [1.0, 2.0])
        self.assertTrue(result.quantity.iloc[1])

    def test_repeated_and_conflicting_cash_dividends(self):
        dates = pd.date_range("2020-01-01", periods=2)
        cash = pd.DataFrame(
            {
                "symbol": "QQQ",
                "ex_date": [*dates, *dates],
                "rate": [0.51856, 3.0, 0.51856, 2.0],
            }
        )
        actions = pd.DataFrame({"kind": ["forward_splits"], "symbol": ["NEW"], "ex_date": ["2020-01-02"]})
        ids = pd.DataFrame({"symbol": "QQQ", "date": dates, "security_id": "QQQ#0"})
        with patch("liquid_fusion_data.pd.read_parquet", side_effect=[cash, actions]):
            result = distributions(ids)
        self.assertEqual(result.rate.tolist(), [0.51856])

    def test_delisting_missing_auction_and_exact_attribution(self):
        dates, tape, orders = artificial_book()
        market = book(tape, tape.opens.columns, "central")
        spy = [0.01, -0.02, 0.04, 0.05, -0.03]
        replayed, lines, attr = replay(market, tape, orders, dates[1], dates[-1], spy)
        official, _ = market.simulate(orders, dates[1], dates[-1])
        pd.testing.assert_frame_equal(replayed, official[RECORDS])
        self.assertEqual(replayed.delisted.sum(), 1)
        self.assertEqual(replayed.blocked.sum(), 1)
        self.assertEqual(lines.execution.min(), dates[1])
        self.assertAlmostEqual(
            attr.excess_vs_spy_usd.sum(),
            replayed.equity.iloc[-1] - 10_000 * np.prod(1 + np.array(spy)),
        )
        rounded, lines, _ = replay(market, tape, orders, dates[1], dates[-1], spy, rounding=True)
        desired = (lines.filled_usd / lines.raw_open).dropna()
        np.testing.assert_allclose(desired, desired.round())
        self.assertTrue(rounded.exposure.le(1.0).all())

    def test_rounding_does_not_spend_beyond_budget(self):
        target = np.array([0.5, 0.5])
        result = trade(
            np.zeros(2),
            10_000.0,
            target,
            np.array([True, True]),
            np.array([0.0005, 0.0005]),
            np.array([5000.0, 10.0]),
            True,
        )
        np.testing.assert_array_equal(result[0], [0.0, 4990.0])
        self.assertAlmostEqual(result[0].sum() + result[1] + result[2], 10_000.0)

    def test_no_alert_is_a_separate_valuation(self):
        dates, tape, _ = artificial_book()
        tape.alerts.loc[dates[1], "B"] = True
        self.assertTrue(book(tape, ["B"], "central").executable[1, 0])
        self.assertFalse(book(tape, ["B"], "no_alert").executable[1, 0])


class Statistics(unittest.TestCase):
    def test_no_alpha_for_pure_risk_exposure(self):
        rf = np.repeat(0.0001, 200)
        market = np.linspace(-0.02, 0.02, 200)
        metrics = risk_metrics(1.7 * (market - rf) + rf, market, rf)
        self.assertAlmostEqual(metrics["beta_spy"], 1.7)
        self.assertAlmostEqual(metrics["alpha_annual"], 0)

    def test_blocks_and_direction(self):
        self.assertEqual(block_test(np.zeros(12), 3, 99)["p_one_sided"], 1.0)
        self.assertEqual(block_test(np.full(12, 0.01), 3, 99)["p_one_sided"], 0.01)
        self.assertEqual(block_test(np.full(12, -0.01), 3, 99)["p_one_sided"], 1.0)
        self.assertEqual(block_test(np.arange(12), 3, 99), block_test(np.arange(12), 3, 99))

    def test_joint_p_uses_weaker_comparison_and_holm(self):
        data = pd.DataFrame(
            [
                (period, spec, name, value)
                for period in ("primary", "recent")
                for spec in (
                    "central",
                    "double_cost",
                    "pessimistic_exit",
                    "deferred_exit",
                    "no_alert",
                )
                for name, value in (
                    ("H32", 10020),
                    ("H33", 10000),
                    ("SPY", 9900),
                    ("initial_50", 10000),
                )
            ],
            columns=["period", "spec", "portfolio", "final_usd"],
        )
        tests = pd.DataFrame(
            {
                "hypothesis": ["H32", "H32", "H33", "H33"],
                "control": ["SPY", "initial_50"] * 2,
                "block_months": 3,
                "p_one_sided": [0.01, 0.04, 0.08, 0.54],
            }
        )
        result = verdicts(data, tests)
        self.assertEqual(result.p_joint.tolist(), [0.04, 0.54])
        self.assertEqual(result.p_holm_2.tolist(), [0.08, 0.54])
        self.assertEqual(result.status_before_global_holm.tolist(), ["nulle", "echec"])

    def test_registry_gate_before_market_access(self):
        with (
            patch("run_liquid_fusion.OUTPUT") as folder,
            patch("run_liquid_fusion.require", side_effect=RuntimeError("fermé")),
            patch("run_liquid_fusion.calendar") as calendar,
        ):
            folder.exists.return_value = False
            with self.assertRaisesRegex(RuntimeError, "fermé"):
                main()
            calendar.assert_not_called()


if __name__ == "__main__":
    unittest.main()
