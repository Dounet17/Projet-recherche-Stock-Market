"""Contrôles des bornes d'ouverture et des régimes. venv/bin/python tests/test_falling_markets.py"""

import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from falling_markets import describe_period, peak_to_trough, performance, prior_below_average


class FallingMarkets(unittest.TestCase):
    def test_equal_highs_and_truncated_final_episode(self):
        dates = pd.bdate_range("2020-01-01", periods=8)
        prices = pd.Series([100, 99, 100, 90, 94, 100, 82, 85], index=dates)
        episodes = peak_to_trough(prices)
        self.assertEqual(len(episodes), 2)
        self.assertEqual(episodes[0][:3], (dates[2], dates[3], dates[5]))
        self.assertEqual(episodes[1][:2], (dates[5], dates[6]))
        self.assertTrue(pd.isna(episodes[1][2]))

    def test_peak_included_trough_excluded_and_factors_reconcile(self):
        dates = pd.bdate_range("2020-01-01", periods=6)
        price = np.array([100, 110, 99, 88, 108, 120])
        ret = price[1:] / price[:-1] - 1
        table = pd.DataFrame(dict(end_date=dates[1:], spy_open=price[:-1], spy_next_open=price[1:],
                                  SPY=ret, QQQ=ret, rule=[0, -.05, -.10, .20, 0],
                                  below_ma200=[False, False, False, True, True]), index=dates[:-1])
        q = describe_period(table, {"rule": "SPY"}, "test").set_index("window")
        episode = q.loc["episode_1"]
        self.assertEqual(episode.intervals, 2)
        self.assertAlmostEqual(episode.net_return, .95 * .90 - 1)
        self.assertAlmostEqual(episode.max_drawdown, episode.net_return)
        self.assertAlmostEqual(episode.reference_return, -.20)
        self.assertAlmostEqual((1 + episode.net_return) * (1 + q.loc["outside_declines"].net_return),
                               1 + q.loc["whole_sample"].net_return)

    def test_prior_close_ignores_today_and_future(self):
        data = pd.Series([2, 3, 1, 4, 5])
        original = prior_below_average(data, 3)
        self.assertTrue(original.iloc[:3].isna().all())
        self.assertTrue(original.iloc[3])
        data.iloc[3:] = 0
        self.assertTrue(prior_below_average(data, 3).iloc[3])

    def test_full_loss_and_missing_data(self):
        self.assertEqual(performance(pd.Series([-1., 0.])), (-1., -1.))
        with self.assertRaises(ValueError):
            performance(pd.Series([np.nan]))


if __name__ == "__main__":
    unittest.main()
