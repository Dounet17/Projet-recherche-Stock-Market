"""Contrôles du vérificateur de H46 sur un jeu de livres artificiel."""

import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "reports"))
from check_rotation_draws import Daily, Panel, signal


def example():
    dates = pd.date_range("2020-01-02", periods=5)
    opened = np.full((5, 7), 100.0)
    opened[:, 0] = [100, 110, np.nan, 132, 165]
    opened[:, 1] = [100, 100, 80, np.nan, np.nan]
    close = opened.copy()
    close[2, 1] = 90
    close[2, 0] = 115
    exit_values = np.full((7, 3), np.nan)
    exit_values[1, :] = [-0.2, 0, -1]
    end = np.full(7, 4, dtype=int)
    end[1] = 2
    table = pd.DataFrame({"execute": [0, 2], "month_end": [-1, 4]})
    ranks = np.array(
        [[0.4, 0.4, 0.3, 0.2, 0.1, 0.0, -1], [0.1, 0.2, 0.7, 0.5, 0.5, 0.4, 0.4]]
    )
    allowed = ranks > 0
    allowed[1, 2] = False
    return Panel(
        pd.Index(list("ABCDEFG")),
        dates,
        close,
        opened,
        np.zeros((5, 7)),
        end,
        exit_values,
        table,
        ranks,
        allowed,
    )


class AuditDraws(unittest.TestCase):
    def test_tie_is_stable_and_loser_cannot_replace_the_leader(self):
        p = example()
        options = np.array([[[1, 0, 2, 3, 4, 5, 6]], [[0, 1, 2, 3, 4, 5, 6]]])
        np.testing.assert_array_equal(signal(p, options), [[1], [p.cash]])

    def test_blocked_sale_keeps_position_until_the_next_order(self):
        p = example()
        values, gone, blocked = Daily(p, "base").active(np.array([[0], [4]]))
        self.assertAlmostEqual(values[0, 0], 16500)
        self.assertEqual(gone[0], 0)
        self.assertEqual(blocked[0], 1)

    def test_exit_settles_at_the_last_close_only_once(self):
        p = example()
        for case, final in [("base", 7200), ("optimistic", 9000), ("pessimistic", 0)]:
            engine = Daily(p, case)
            values, gone, blocked = engine.active(np.array([[1], [1]]))
            self.assertAlmostEqual(values[0, 0], final)
            self.assertEqual(gone[0], 1)
            self.assertEqual(blocked[0], 0)
            self.assertAlmostEqual(
                engine.initial(np.arange(7)[None, :])[0, 0], (16500 + final + 50000) / 7
            )

    def test_blocked_buy_is_not_postponed(self):
        p = example()
        values, _, blocked = Daily(p, "cash_first").active(np.array([[3], [0]]))
        self.assertEqual(values[0, 0], 10000)
        self.assertEqual(blocked[0], 1)

    def test_expenses_are_charged_at_change_and_liquidation(self):
        p = example()
        p.costs[:] = 0.01
        for case, rate in [("base", 0.01), ("fees_x2", 0.02)]:
            values, _, _ = Daily(p, case).active(np.array([[3], [4]]))
            self.assertAlmostEqual(
                values[0, 0], 10000 * (1 - rate) ** 2 * (1 - 2 * rate)
            )

    def test_equal_accounts_and_unsupported_case(self):
        p = example()
        p.opened[:] = 100.0
        p.exits[:] = np.nan
        p.costs[:] = 0.01
        self.assertAlmostEqual(
            Daily(p, "base").equal(np.tile(np.arange(7), (2, 1)))[0], 9801
        )
        with self.assertRaises(ValueError):
            Daily(p, "absent")


if __name__ == "__main__":
    unittest.main()
