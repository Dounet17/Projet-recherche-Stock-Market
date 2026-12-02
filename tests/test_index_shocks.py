"""Cas inventés et compte indépendant des ordres et des frais. Aucun cours réel."""

import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "reports")]
import index_shocks as ix
import run_index_shocks as run
from minute_study import session_table


def example(days=8, length=60):
    dates = pd.bdate_range("2020-01-02", periods=days)
    # Rendements de signes alternés, dispersion strictement positive.
    base = np.tile([-.001, .001, -.002, .002], length // 4 + 1)[:length]
    close = np.broadcast_to(100 * np.exp(np.cumsum(base)), (days, 3, length)).copy()
    return ix.Panel(dates, close.copy(), close + .1, close - .1, close)


class IndexShocks(unittest.TestCase):
    def test_scores_use_five_completed_sessions_and_contiguous_bars(self):
        panel = example()
        panel.close[5, 0, 20:] *= 1.04
        panel.close[5, 1, 30] = np.nan
        scores = ix.shock_scores(panel)
        self.assertTrue(np.isnan(scores[:5]).all())
        self.assertTrue(np.isnan(scores[:, :, :15]).all())
        self.assertTrue(np.isnan(scores[5, 1, 30:32]).all())
        mads = []
        for close in panel.close[:5, 0]:
            r = np.log(close[15:] / close[14:-1])
            mads.append(1.4826 * np.median(np.abs(r)))
        self.assertAlmostEqual(scores[5, 0, 20], np.log(panel.close[5, 0, 20] / panel.close[5, 0, 19]) / np.median(mads))
        self.assertGreater(scores[5, 0, 20], 8)
        panel.close[5, 0, 21:] *= np.linspace(.2, 2, 39)
        panel.close[6:] *= 10
        np.testing.assert_allclose(ix.shock_scores(panel)[5, 0, :21], scores[5, 0, :21], equal_nan=True)

    def test_execution_latency_overlap_costs_and_exact_exit(self):
        p = example()
        scores = np.zeros_like(p.close)
        scores[0, 0, [18, 19, 20, 24, 25]] = 10
        p.open[0, 0, 20] = 100
        p.close[0, 0, 24] = 105
        p.high[0, 0, 20], p.low[0, 0, 24] = 102, 103
        trades = ix.execute(p, scores, "H15", 8, 5, p.dates[0])
        self.assertEqual(trades.shock_min.to_list(), [18, 25])
        self.assertEqual(trades.exit_min.to_list(), [24, 31])
        self.assertEqual(trades.entry_min.to_list(), [20, 27])
        first = trades.iloc[0]
        self.assertAlmostEqual(first.net, 105 * .9999 / (100 * 1.0001) - 1)
        self.assertAlmostEqual(first.net_adverse, 103 * .9999 / (102 * 1.0001) - 1)
        self.assertLess(first.net_5bp, first.net_3bp)

    def test_rebound_short_and_fee_for_dia(self):
        panel = example()
        scores = np.zeros_like(panel.close)
        scores[0, 2, 24] = -12
        long = ix.execute(panel, scores, "H16", 12, 5, panel.dates[0]).iloc[0]
        short = ix.execute(panel, scores, "H15", 12, 5, panel.dates[0], symmetric=True).iloc[0]
        p0, p1 = panel.open[0, 2, 26], panel.close[0, 2, 30]
        qty = 1 / (p0 * 1.0002)
        for row, sign in ((long, 1), (short, -1)):
            self.assertEqual(row.direction, sign)
            self.assertAlmostEqual(row.net, qty * (sign * (p1 - p0) - .0002 * (p0 + p1)))
            self.assertLessEqual(row.net_adverse, row.net)
        self.assertTrue(ix.execute(panel, scores, "H15", 12, 5, panel.dates[0]).empty)

    def test_missing_endpoints_early_close_and_test_boundary(self):
        panel = example()
        scores = np.zeros_like(panel.close)
        scores[:2, 0, [16, 23, 30, 45, 54]] = 8
        panel.open[1, 0, 18] = np.nan
        panel.close[1, 0, 29] = np.nan
        panel.close[1, 0, 50:] = np.nan
        accepted = ix.execute(panel, scores, "H15", 8, 5, panel.dates[1])
        self.assertEqual(accepted.shock_min.to_list(), [30])
        self.assertEqual(accepted.date.iloc[0], panel.dates[1])

    def test_loader_respects_clock_mode_and_short_session(self):
        date = pd.Timestamp("2020-11-27")
        calendar = session_table(pd.DataFrame({"date": [date], "open": [date + pd.Timedelta("9h30m")],
                                              "close": [date + pd.Timedelta("13h")]}))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bars_2020-11-27.csv.gz"
            rows = pd.DataFrame({"requested": ["QQQ"] * 4, "returned": ["QQQ"] * 4,
                                 "mode": ["self", "self", "self", "other"],
                                 "t": ["2020-11-27T14:30Z", "2020-11-27T17:59Z", "2020-11-27T18:00Z", "2020-11-27T14:31Z"],
                                 "o": 100, "c": 101, "l": 99, "h": 102})
            rows.to_csv(path, index=False)
            panel = ix.read_sessions(calendar, Path(tmp))
            self.assertEqual(panel.open.shape, (1, 3, 210))
            self.assertEqual(np.isfinite(panel.open).sum(), 2)
            self.assertTrue(np.isnan(panel.open[0, 1, 1]))
            with self.assertRaises(ValueError):
                ix.read_sessions(calendar.assign(date=pd.Timestamp("2025-01-02")), Path(tmp))

    def test_session_t_selection_and_cash_sleeves(self):
        panel = example()
        scores = np.zeros_like(panel.close)
        scores[0, :2, 20] = 10
        scores[1, 0, 28] = 12
        trades = ix.execute(panel, scores, "H15", 8, 5, panel.dates[0])
        trades["net"] = [.02, .04, -.01]
        s = ix.summarize(trades)
        self.assertAlmostEqual(s["mean_session_bp"], 100)
        self.assertAlmostEqual(s["t"], stats.ttest_1samp([.03, -.01], 0).statistic)
        design = pd.DataFrame({"version": ["long", "long", "symmetric"], "t": [1., 2., 4.],
                               "mean_net_bp": [3., -1., 4.], "k": [8, 12, 8], "h": [5, 15, 30]})
        selected = ix.select_variant(design)
        self.assertEqual((selected["k"], selected["h"], selected["passes"]), (12, 15, False))
        capital = ix.portfolio(trades, panel.dates).total
        self.assertAlmostEqual(capital.iloc[-1], (1.02 * .99 + 1.04 + 1) * 10_000 / 3)
        np.testing.assert_allclose(capital.iloc[1:], capital.iloc[-1])

    def test_placebo_matches_minute_asset_year_excludes_shocks_and_overlaps(self):
        p = example(days=4)
        scores = np.full_like(p.close, np.nan)
        scores[:3, 0, 20] = [10, 0, 0]
        scores[:3, 0, 21] = [0, 10, 0]
        # Le tirage peut choisir le jour 2 pour l'une des deux opérations, mais pas pour les deux.
        # Chaque opération du jour 2 restitue +50 %, tous les autres cas autorisés font 0 % avant frais.
        p.open[:] = p.close[:] = 100
        p.close[2, 0, [26, 27]] = 150
        p.close[0, 0, 26] = 1000  # choc réel, interdit au placebo de minute 20
        trades = ix.execute(p, scores, "H15", 8, 5, p.dates[0])
        draw = ix.placebo(p, scores, trades, 8, 5, draws=40)
        upper = 10_000 * (1.25 * .9999 / 1.0001 - 1)
        self.assertLessEqual(draw.mean_net_bp.max(), upper + 1e-8)
        self.assertAlmostEqual(draw.mean_net_bp.max(), upper)
        self.assertAlmostEqual(draw.mean_net_bp.min(), ix.net_return(100, 100, 1, 1) * 1e4)

    def test_news_window_uses_end_of_minute_and_strict_bounds(self):
        scores = np.full((1, 3, 60), np.nan)
        scores[0, :2, [20, 40]] = 12
        calendar = pd.DataFrame({"date": [pd.Timestamp("2022-01-03")], "open_ns": [0]})
        news = np.array([16, 45]) * run.ms.MINUTE
        result = run.news_near_shocks(scores, calendar, 12, calendar.date[0], news)
        self.assertEqual(result["etf_shocks"], {"total": 4, "near": 2})
        self.assertEqual(result["unique_minutes"], {"total": 2, "near": 1})


if __name__ == "__main__":
    unittest.main()
