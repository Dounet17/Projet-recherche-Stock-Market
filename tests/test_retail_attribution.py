"""Exemples comptables sans marché ni règle de sélection."""

import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "reports"))
from attribute_retail import parts
from check_retail_quotes import nominal_prices


class Attribution(unittest.TestCase):
    def setUp(self):
        # 100 USD au départ, achat de 4 titres puis vente, dividende isolé.
        self.day = pd.DataFrame(
            {
                "cash": [10000, 1900, 1900, 11400, 11400],
                "income": [0, 0, 200, 200, 200],
                "fees": [0, 100, 100, 200, 200],
                "mark": [0, 200000, 220000, 0, 0],
                "shares": [0, 4, 4, 0, 0],
                "symbol": ["", "T", "T", "", ""],
                "net": [10000, 9900, 10900, 11600, 11600],
                "benchmark": [100.0, 110.0, 110.0, 110.0, 121.0],
            }
        )

    def test_components_and_order_of_intervals(self):
        table, labels = parts(self.day)
        self.assertEqual(list(labels), ["", "", "T", "T", ""])
        self.assertAlmostEqual(table.to_numpy().sum(), -5)
        np.testing.assert_allclose(table.titres, [0, 0, 11, 8.8, 0], atol=1.0e-12)
        self.assertAlmostEqual(table.en_attente.sum(), -22.4)
        self.assertAlmostEqual(table.distributions.sum(), -0.2)
        self.assertAlmostEqual(table.reliquat.sum(), 0)
        self.assertAlmostEqual(table.frais.sum(), -2.2)

    def test_market_decline_and_cash_invested_at_the_close(self):
        self.day.benchmark = [100, 100, 90, 90, 90]
        data, _ = parts(self.day)
        self.assertAlmostEqual(data.loc[2, "reliquat"], 1.90)
        self.assertAlmostEqual(data.loc[2, "titres"], 18)
        self.assertAlmostEqual(data.to_numpy().sum(), 26)

    def test_broken_valuation_and_order_are_rejected(self):
        broken = self.day.copy()
        broken.loc[2, "mark"] += 1000
        with self.assertRaises(AssertionError):
            parts(broken)
        with self.assertRaises(ValueError):
            parts(self.day.iloc[::-1])

    def test_cash_account_cannot_gain_without_a_flow(self):
        self.day.loc[4, ["cash", "net"]] += 1
        with self.assertRaisesRegex(ValueError, "espèces"):
            parts(self.day)

    def test_divisions_only_change_earlier_nominal_prices(self):
        values = pd.DataFrame({"T": [5.0, 6.0, 7.0, 8.0]})
        factors = pd.DataFrame({"T": [0.0, 2.0, 0.0, 3.0]})
        np.testing.assert_allclose(
            nominal_prices(values, factors)["T"], [30.0, 18.0, 21.0, 8.0]
        )


if __name__ == "__main__":
    unittest.main()
