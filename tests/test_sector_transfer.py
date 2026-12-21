"""Contrôles du changement de support et de la date de première exposition."""

import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "reports"))
from run_sector_transfer import study, targets


class Transfer(unittest.TestCase):
    def setUp(self):
        dates = pd.bdate_range("1926-07-01", "1998-12-31")
        self.r = pd.DataFrame(
            0.0, index=dates, columns=["BusEq", "Market", "NoDur", "Utils", "Hlth"]
        )

    def test_defence(self):
        self.r.loc["1927-12-30", "BusEq"] = -0.15
        self.r.loc["1927-12-30", "Utils"] = -0.3
        decision = targets(self.r).loc["1928-01-02"]
        self.assertEqual(decision.H39, "cash")
        self.assertEqual(decision.filtered_market, "Market")
        self.r.loc["1927-12-30", "Hlth"] = -0.4
        self.assertEqual(targets(self.r).loc["1928-01-02"].H39, "BusEq")

    def test_future_and_budget(self):
        r = self.r
        r["BusEq"] = np.random.default_rng(39).normal(0, 0.01, len(r))
        r["Market"] = r.BusEq / 2
        cut = targets(r).loc[:"1960-06-02"]
        r.loc["1960-06-02":, "BusEq"] *= 2
        pd.testing.assert_frame_equal(cut, targets(r).loc[:"1960-06-02"])
        summary, monthly, _ = study(r, pd.Series(0.0, index=r.index))
        self.assertEqual(len(monthly), 852)
        buy = summary.query("period=='full' and case=='base' and rule=='BusEq'").iloc[0]
        self.assertAlmostEqual(
            buy.final,
            10000 * 0.9995 / 1.0005 * (1 + r.BusEq.loc["1928":].iloc[1:]).prod(),
        )
        self.assertAlmostEqual(buy.final, 10000 * np.exp(monthly.BusEq.sum()))


if __name__ == "__main__":
    unittest.main()
