"""Relecture H47–H50. Petits comptes sans aucune observation boursière."""

import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "reports"))
from check_public_accounts import (
    ListAt,
    Panel,
    blocks,
    evaluate,
    ordered,
    per_position,
    residual_order,
    sector_order,
)


class Review(unittest.TestCase):
    def test_budget_piecewise(self):
        for frozen in (True, False):
            initial = np.array([100.0, 200.0, 300.0, 400.0])
            blocked = np.array([False, False, False, frozen])
            for slots in [3, 4, 8]:
                goals = np.flatnonzero([True, False, True, False])
                equal = per_position(initial, goals, slots, blocked, 23.0, 0.01)
                updated = initial * blocked
                updated[goals] = equal
                net = 1023.0 - 0.01 * np.sum(abs(updated - initial))
                self.assertAlmostEqual(
                    equal, min(net / slots, (net - initial[blocked].sum()) / 2)
                )
                self.assertLessEqual(updated.sum(), net + 1.0e-10)

    def test_tied_residuals_and_omitted_days(self):
        rng = np.random.default_rng(59)
        index = np.exp(np.cumsum(rng.normal(0, 0.01, 505)))
        prices = np.exp(np.cumsum(rng.normal(0, 0.01, (505, 6)), axis=0))
        members = np.ones_like(prices, bool)
        prices[:, 2] = prices[:, 0]
        members[490, 4] = False
        prices[200, 1] = np.nan
        keys, scores = residual_order(prices, members, index)
        self.assertEqual(set(keys), {3, 5})
        prices[-21:] *= 1.1
        check, other = residual_order(prices, members, index)
        np.testing.assert_array_equal(keys, check)
        np.testing.assert_array_equal(scores, other)
        prices[504, 3] = prices[503, 3] * 2
        keys, _ = residual_order(prices, members, index)
        self.assertEqual(list(keys), [5])

    def test_preserve_twenty_only_if_in_first_forty(self):
        order = np.arange(48)
        entry = ListAt(order, order, None, None)
        selected = ordered("H50", entry, [23, 39, 40, 47], [])
        self.assertEqual(selected, [23, 39, *range(18)])
        self.assertEqual(ordered("H50", entry, [], []), list(range(20)))

    def test_sectors_no_substitute_after_filter(self):
        ranking, scores, valid = sector_order(np.ones((253, 9)))
        np.testing.assert_array_equal(ranking, np.arange(9))
        np.testing.assert_array_equal(scores, np.zeros(9))
        valid[2:] = True
        self.assertEqual(
            ordered("H49", ListAt(ranking, ranking, scores, valid), [], []), [2]
        )

    def test_exit_with_no_price_and_sale_ordering(self):
        stamps = pd.date_range("2023-12-29", "2024-12-31", freq="B")
        n = len(stamps)
        growth = np.ones((n, 2))
        growth[2, 0] = 2.0
        growth[3, 0] = np.nan
        membership = np.ones_like(growth, bool)
        membership[3:, 0] = False
        frame = Panel(
            stamps, np.ones(n) * 100, pd.Index(["alpha", "beta"]), growth, membership
        )
        result = evaluate(frame, {1: ([0], 1)}, 2024, 2024, "base", retain=True)
        self.assertEqual(result.stats["exits"], 1)
        self.assertEqual([x[2] for x in result.records], ["buy", "exit"])
        self.assertAlmostEqual(
            result.net[-1], 10000 * 0.9 * (1 - 0.0005) / (1 + 0.0005)
        )
        self.assertAlmostEqual(result.stats["loss"], 1000 / (1 + 0.0005))

    def test_blocks_include_the_final_partial_block(self):
        data = np.array([0.03, -0.12, 0.09, 0.07, -0.04])
        n = len(data)
        starts = np.random.default_rng(4750).integers(n, size=(49999, 2))
        indexes = (starts[:, :, None] + np.arange(3)).reshape(len(starts), -1)[
            :, :5
        ] % n
        sums = data[indexes].sum(axis=1)
        low, high = np.quantile(sums / n, [0.025, 0.975])
        # Choisir le signe à la précision décimale du jeu artificiel.
        observed = np.count_nonzero(sums.round(5) >= round(float(data.sum() * 2), 5))
        result = blocks(data, 3)
        np.testing.assert_allclose(result[:3], 12 * np.array([data.mean(), low, high]))
        self.assertAlmostEqual(result[3], (observed + 1) / 50000)


if __name__ == "__main__":
    unittest.main()
