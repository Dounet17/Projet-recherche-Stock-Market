"""Chronologie, identité, coûts et familles de tests des études H27–H29."""

import sys
import unittest
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "reports")]
from prepare_literature_assets import asset_pair
from run_literature_portfolios import block_test

from literature_account import AccountPrices
from literature_portfolios import (
    ETF,
    asset_choices,
    bond_signals,
    calendar_flags,
    issuer_map,
    latest_assets,
    network_choices,
    periphery_order,
    prepare_annual,
    tree_edges,
)


class TestLiteratureSignals(unittest.TestCase):
    def test_calendar_and_one_delay(self):
        dates = pd.bdate_range("2023-01-02", "2023-03-31")
        close = pd.DataFrame({ETF["SPY"]: np.arange(len(dates)) + 100.0, ETF["IEF"]: 110.0}, index=dates)
        flags = calendar_flags(dates)
        signals = bond_signals(close, flags)
        feb = signals.loc["2023-02"]
        self.assertEqual(
            feb[feb.H27].index.tolist(), dates[(dates >= "2023-02-22") & (dates <= "2023-02-27")].tolist()
        )
        self.assertFalse(feb.iloc[-1].H27)
        future = close.copy()
        future.loc["2023-03":, ETF["IEF"]] *= 5
        pd.testing.assert_frame_equal(signals.loc[:"2023-02"], bond_signals(future, flags).loc[:"2023-02"])
        scaled = close.mul([17, 0.8])
        pd.testing.assert_frame_equal(signals, bond_signals(scaled, flags))

    def test_known_etf_calendar_and_controls(self):
        calendar = pd.read_parquet(ROOT / "data/calendar.parquet", columns=["date"])
        dates = pd.DatetimeIndex(pd.to_datetime(calendar.date))
        invested = calendar_flags(dates).pressure_days.shift(1, fill_value=False)
        self.assertEqual(int(invested.iloc[:-1].sum()), 335)
        self.assertEqual(int(invested.loc["2023-04-03":].iloc[:-1].sum()), 83)

    def test_graph_lexicographic_mst_and_complete_zero_set(self):
        correlation = np.eye(4) + (np.ones((4, 4)) - np.eye(4)) * 0.5
        graph = tree_edges(correlation)
        self.assertEqual(np.flatnonzero(graph[0]).tolist(), [1, 2, 3])
        chain = np.zeros((5, 5))
        for i, w in enumerate([0.2, 0.6, 0.8, 0.9]):
            chain[i, i + 1] = chain[i + 1, i] = w
        self.assertEqual(periphery_order(chain, np.array([1.0, 2.0, 3.0, 4.0, 5.0]))[:3].tolist(), [4, 2, 0])

    def test_network_filters_classes_before_issuer_selection(self):
        rng = np.random.default_rng(42)
        cols = [f"S{i:02}" for i in range(52)]
        history = pd.DataFrame(np.exp(rng.normal(0, 0.01, (126, 52)).cumsum(axis=0)), columns=cols)
        history.iloc[:, 0] = 1.0
        ciks = pd.Series([1, 1, *range(2, 52)], index=cols)
        pool, peers, top = network_choices(history, cols, ciks)
        self.assertEqual(len(pool), 50)
        self.assertNotIn(cols[0], pool)
        self.assertIn(cols[1], pool)
        self.assertNotIn(cols[-1], pool)
        self.assertEqual((len(peers), len(top)), (10, 10))

    def test_two_dated_sources_exclude_wrong_prefix_and_ambiguous_symbols(self):
        dates = pd.to_datetime(["2021-01-01", "2022-01-03", "2022-01-03", "2022-01-05"])
        prefix = pd.DataFrame(
            {"symbol_key": ["X", "PRE", "B", "B"], "cik": [1, 2, 3, 4], "allowed": True, "filed": dates}
        )
        explicit = pd.DataFrame({"symbol_key": ["X", "PRE", "B", "B"], "cik": [1, 17, 3, 4], "filed": dates})
        self.assertEqual(issuer_map(prefix, explicit, pd.Timestamp("2022-01-05")).to_dict(), {"X": 1, "B": 3})
        self.assertEqual(issuer_map(prefix, explicit, pd.Timestamp("2022-01-06")).to_dict(), {"X": 1})
        late = explicit.copy()
        late.loc[len(late)] = ["Q", 99, pd.Timestamp("2023-01-02")]
        pd.testing.assert_series_equal(
            issuer_map(prefix, explicit, dates[3]), issuer_map(prefix, late, dates[3])
        )

    def test_xbrl_exact_period_comparative_and_ambiguity(self):
        def fact(end, val):
            return {"end": end, "val": val, "filed": "2024-11-01", "form": "10-K"}

        facts = [fact("2024-09-28", 100), fact("2023-09-30", 80), fact("2022-09-30", 30)]
        result, state = asset_pair(facts, date(2024, 9, 30))
        self.assertEqual(state, "ok")
        self.assertEqual(result[:4], (date(2024, 9, 28), date(2023, 9, 30), 100, 80))
        self.assertEqual(
            asset_pair(facts + [fact("2024-09-28", 200)], date(2024, 9, 30))[1], "ambiguous_values"
        )

    def test_annual_republication_no_rejuvenation_or_lookahead(self):
        filings = pd.DataFrame(
            {
                "cik": [1] * 4,
                "accession": list("abcd"),
                "current_end": pd.to_datetime(["2020-12-31", "2020-12-31", "2020-12-31", "2021-12-31"]),
                "previous_end": pd.to_datetime(["2019-12-31"] * 3 + ["2020-12-31"]),
                "available": pd.to_datetime(["2021-02-12", "2021-02-15", "2022-02-25", "2022-03-01"]),
                "status": ["invalid_value", "ok", "ok", "ok"],
                "assets": [np.nan, 120, 120, 130],
                "previous_assets": [100, 100, 100, 120],
                "growth": [np.nan, 0.2, 0.2, 130 / 120 - 1],
            }
        )
        prep = prepare_annual(filings)
        self.assertEqual(latest_assets(prep, pd.Timestamp("2022-03-01")).loc[1, "accession"], "b")
        self.assertEqual(latest_assets(prep, pd.Timestamp("2022-03-02")).loc[1, "accession"], "d")
        clash = filings.iloc[[1, 2]].copy()
        clash["available"] = pd.Timestamp("2021-02-15")
        clash.loc[2, ["assets", "previous_assets"]] = [240, 200]
        self.assertTrue(prepare_annual(clash).empty)

    def test_decile_freshness_and_exposure(self):
        cal = pd.bdate_range("2021-01-01", periods=60)
        ids = [f"C{i}" for i in range(20)]
        firms = pd.DataFrame({"cik": range(20)}, index=ids)
        facts = pd.DataFrame(
            {"growth": range(20), "available": [cal[19], cal[18]] + [cal[38]] * 18, "accession": ids}
        )
        pool, select, fresh = asset_choices(firms, facts, cal, 40)
        self.assertEqual(len(pool), 20)
        self.assertEqual(select.index.tolist(), ["C0"])
        self.assertNotIn("C1", fresh.index)


class TestLiteratureAccount(unittest.TestCase):
    def data(self, px, exits=None):
        d = pd.bdate_range("2023-01-23", periods=len(px))
        frame = pd.DataFrame(px, index=d, columns=[ETF["SPY"], ETF["IEF"]])
        life = pd.DataFrame({"base": [np.nan, np.nan] if exits is None else exits}, index=frame.columns)
        return AccountPrices(frame, frame, frame * 1e8, life), d

    def test_fees_per_side_and_passive_drift(self):
        p, d = self.data([[10.0, 10.0]] * 6)
        decisions = {d[0]: {ETF["SPY"]: 1.0}, d[2]: {ETF["IEF"]: 1.0}}
        result, _ = p.simulate(decisions, d[1], d[-1])
        f = 0.0005
        self.assertAlmostEqual(result.equity.iloc[-1], 10000 * (1 - f) ** 2 / (1 + f) ** 2, 8)
        self.assertEqual(result.ief_weight.gt(0).tolist(), [False, False, True, True])

    def test_suspension_terminal_mark_and_decision_lag(self):
        p, d = self.data([[10, 10], [10, 10], [12, 10], [np.nan, 10], [np.nan, 10]])
        res, _ = p.simulate({d[0]: {ETF["SPY"]: 1.0}, d[2]: {ETF["IEF"]: 1.0}}, d[1], d[-1], cost_factor=0)
        self.assertAlmostEqual(res.equity.iloc[-1], 12000)
        self.assertAlmostEqual(res.terminal_mark.iloc[-1], 12000)
        self.assertEqual(int(res.blocked.sum()), 2)
        self.assertFalse(res.ief_weight.gt(0).any())

    def test_exit_retention_and_total_bankruptcy(self):
        p, d = self.data(
            [[10, 10], [10, 10], [10, 10], [np.nan, 10], [np.nan, 20], [np.nan, 20]], [-0.5, np.nan]
        )
        orders = {d[0]: {ETF["SPY"]: 1.0}, d[2]: {ETF["IEF"]: 1.0}}
        paid, _ = p.simulate(orders, d[1], d[-1], cost_factor=0)
        delayed, _ = p.simulate(orders, d[1], d[-1], cost_factor=0, defer=True)
        self.assertAlmostEqual(paid.equity.iloc[-1], 10000.0)
        self.assertAlmostEqual(delayed.equity.iloc[-1], 5000.0)
        self.assertAlmostEqual(delayed.receivable.iloc[-1], 5000.0)
        p.exits.iloc[0, 0] = -1.0
        bankrupt, _ = p.simulate(orders, d[1], d[-1], cost_factor=0)
        self.assertEqual(bankrupt.ret.tolist(), [0, -1.0, 0, 0])

    def test_inference_sign_and_zero(self):
        self.assertEqual(block_test(pd.Series([0.0] * 21))["p_one_sided"], 1.0)
        self.assertEqual(block_test(pd.Series([0.01] * 21))["p_one_sided"], 0.0001)
        self.assertEqual(block_test(pd.Series([-0.01] * 21))["p_one_sided"], 1.0)


if __name__ == "__main__":
    unittest.main()
