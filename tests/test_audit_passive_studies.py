"""Témoins uniquement artificiels du contrôle H32 à H45.

Commande depuis la racine
    venv/bin/python -IB tests/test_audit_passive_studies.py
"""

import importlib.util
import itertools
import unittest
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd

PATH = Path(__file__).resolve().parents[1] / "reports" / "audit_passive_studies.py"
SPEC = importlib.util.spec_from_file_location("audit_passive_studies", PATH)
audit = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(audit)


class Evidence(unittest.TestCase):
    def test_calendar_rejects_outside_scope(self):
        self.assertEqual(len(audit.months("2018-01", "2024-12")), 84)
        with self.assertRaises(ValueError):
            audit.months("2024-12", "2025-01")
        with self.assertRaises(ValueError):
            audit.months("2023-02", "2023-01")

    def test_missing_cannot_pass(self):
        for problem in (np.nan, np.inf, 0.5):
            with self.subTest(problem=problem), self.assertRaises(ValueError):
                audit.close([1.0, problem], [1.0, 0.0])

    def test_holm_keeps_input_order(self):
        # Tri .003, .004, .2, .8 avec monotonie .012, .012, .4, .8.
        np.testing.assert_allclose(
            audit.holm([0.004, 0.8, 0.2, 0.003]), [0.012, 0.8, 0.4, 0.012]
        )

    def test_circular_with_and_without_partial_blocks(self):
        values = np.array(
            [
                [0.2, -0.12],
                [0.03, 0.22],
                [-0.32, 0.1],
                [0.08, 0.015],
                [0.09, 0.12],
                [0.05, -0.03],
            ]
        )
        for block in (2, 4):
            observed = audit.resample(values, block, 377, 3, 1)
            rng = np.random.default_rng(3)
            starts = rng.integers(
                len(values), size=(377, (len(values) + block - 1) // block)
            )
            samples = []
            for draw in starts:
                indices = [(i + j) % len(values) for i in draw for j in range(block)]
                samples.append(values[indices[: len(values)]].mean(axis=0))
            samples = np.asarray(samples)
            center = values.mean(axis=0)
            p = (1 + (samples - center >= center).sum(axis=0)) / 378
            expected = np.column_stack(
                (center, np.quantile(samples, [0.025, 0.975], axis=0).T, p)
            )
            np.testing.assert_allclose(observed, expected, rtol=0, atol=1e-14)

    def test_sign_flip_including_ties(self):
        data = np.array([4.0, 1.0, -5.0, 6.0, -3.0, 0.0, 2.0])
        paths = np.array(list(itertools.product([-1, 1], repeat=len(data))))
        chance = ((paths @ data) >= data.sum()).mean()
        self.assertEqual(audit.signs_exact(data), chance)

    def test_newey_west_by_pairs(self):
        rng = np.random.default_rng(12)
        market = rng.normal(0, 0.01, 84)
        ret = 0.001 + 1.3 * market + rng.normal(0, 0.007, 84)
        x = np.column_stack([np.ones(84), market])
        fit = np.linalg.solve(x.T @ x, x.T @ ret)
        residual = ret - x @ fit
        scores = residual[:, None] * x
        cov = sum(
            (1 - abs(i - j) / 22) * np.outer(left, right)
            for i, left in enumerate(scores)
            for j, right in enumerate(scores)
            if abs(i - j) <= 21
        )
        variance = (np.linalg.inv(x.T @ x) @ cov @ np.linalg.inv(x.T @ x))[0, 0]
        measured = audit.stock_risk(
            pd.DataFrame({"ret": ret}), market, np.zeros(len(market))
        )
        np.testing.assert_allclose(measured[2:4], [fit[1], fit[0] * 252])
        self.assertAlmostEqual(
            measured[-1] - measured[-2], 2 * 1.96 * np.sqrt(variance) * 252, places=11
        )


class Rebalancing(unittest.TestCase):
    def test_entry_liquidation_and_first_month(self):
        gross = np.array([[1.09, 0.96], [0.95, 1.08], [1.11, 0.98], [0.89, 1.05]])
        targets = np.array([[0.5, 0.5], [0.7, 0.3], [0.3, 0.7], [0.5, 0.5]])
        fee = 0.001
        full, _ = audit.financing(gross, targets, 1.0, fee, False)
        restart, _ = audit.financing(gross[1:], targets[1:], 1.0, fee, False)
        self.assertAlmostEqual(restart[0], 10000 / 1.001 * (0.95 * 0.7 + 1.08 * 0.3))
        np.testing.assert_allclose(
            full[1:] * (restart[-1] / full[-1]), restart, rtol=1e-13
        )
        last, _ = audit.financing(gross[-1:], targets[-1:], 1.0, fee, False)
        self.assertAlmostEqual(
            last[0], 10000 / 1.001 * (0.89 * 0.5 + 1.05 * 0.5) * 0.999
        )

    def test_passive_restart_is_not_a_scaled_path(self):
        gross = np.array([[2.0, 0.5], [1.0, 1.0], [2.0, 0.5], [0.75, 1.5]])
        weights = np.full((4, 2), 0.5)
        full, _ = audit.financing(gross, weights, 1.0, 0.001, True)
        fresh, _ = audit.financing(gross[1:], weights[1:], 1.0, 0.001, True)
        self.assertGreater(abs(fresh[0] - full[1] * (fresh[-1] / full[-1])), 1.0)

    def test_blocked_equal_weight_slot_stays_in_cash(self):
        held = np.array([[100.0, 0.0, 0.0]])
        cash, turn = audit.rebalance_members(
            held,
            np.zeros(1),
            np.array([[False, True, True]]),
            np.array([True, True, False]),
            np.array([0.01]),
        )
        self.assertAlmostEqual(held.sum(), cash[0])
        self.assertAlmostEqual(turn[0], 100 + held.sum())
        self.assertAlmostEqual(held.sum() + cash[0] + turn[0] * 0.01, 100.0)

    def test_cannot_spend_a_frozen_holding(self):
        held = np.array([[0.0, 90.0]])
        cash, _ = audit.rebalance_members(
            held,
            np.array([10.0]),
            np.array([[True, False]]),
            np.array([True, False]),
            np.array([0.01]),
        )
        self.assertAlmostEqual(held[0, 1], 90.0)
        self.assertAlmostEqual(held[0, 0], 10 / 1.01)
        self.assertAlmostEqual(cash[0], 0.0)

    def test_switch_pays_both_legs(self):
        held = np.array([100.0, 0.0])
        after = audit.self_finance(held[None, :], np.array([0.0, 1.0]), 0.01)
        self.assertAlmostEqual(after[0], 100 * 0.99 / 1.01)

    def test_integer_budget_and_inaccessible_target(self):
        new, cash, costs, _, _, missed = audit.stock_fill(
            100.0,
            np.zeros(2),
            np.array([0.6, 0.4]),
            np.array([20.0, np.nan]),
            np.array([0.01, 0.01]),
            np.array([True, False]),
            True,
        )
        self.assertEqual(missed, 1)
        self.assertAlmostEqual(new.sum(), 40.0)
        self.assertAlmostEqual(costs.sum(), 0.40)
        self.assertAlmostEqual(cash, 59.60)


class Chronology(unittest.TestCase):
    def test_terminal_cost_once(self):
        periods = np.full((9, 10), 1.0)
        periods[5, 2] = 1.15
        periods[7, 5] = 0.87
        periods[-1, 8] = 1.08
        levels = audit.jkp_paths(periods, 1.0)
        charges = audit.terminal_style(periods, levels)
        np.testing.assert_allclose(charges * 999, levels[-1])
        self.assertAlmostEqual(levels[-1, 1], 10000 * 0.999 / 1.001)
        altered = levels.copy()
        altered[-1] *= 0.999
        with self.assertRaises(ValueError):
            audit.terminal_style(periods, altered)

    def test_attribution_recovers_cash_and_log_gap(self):
        gross = np.full((12, 10), 1.01)
        gross[2, 2] = 1.3
        gross[7, 9] = 0.8
        gross[-1, 5] = 1.15
        outcome = audit.jkp_paths(gross, 1.0)[-1]
        pieces = audit.attribution_terms(gross)
        np.testing.assert_allclose(
            pieces[:, :5].sum(axis=1),
            [np.log(outcome[0] / outcome[1]), outcome[0] - outcome[1]],
        )
        np.testing.assert_allclose(
            pieces[:, 5:8] + pieces[:, 8:11], pieces[:, :3], atol=1e-10
        )

    def test_complete_events_and_overlapping_dates(self):
        changes = np.arange(125, dtype=float)
        d = 200
        events = [
            (76, "too_early"),
            (77, "first"),
            (78, "second"),
            (199, "last"),
            (200, "too_late"),
        ]
        total, n, ids = audit.response(changes, events, d)
        self.assertEqual(ids, "first|second|last")
        self.assertEqual(n, 7)
        self.assertEqual(total, 0 + 1 + 2 + 3 + 122 + 123 + 124)

    def test_classes_at_decision_before_liquidity(self):
        evidence = pd.DataFrame({"cik": [1, 1, 2]}, index=["X", "Y", "Z"])
        tape = SimpleNamespace(
            names=evidence.index,
            evidence={19: evidence},
            raw=np.full((20, 3), 10.0),
            volume=np.column_stack(
                [np.full(20, 1e9), np.full(20, 1e6), np.full(20, 2e8)]
            ),
        )
        _, several = audit.liquid_names(tape, 19, False)
        _, single = audit.liquid_names(tape, 19, True)
        self.assertEqual(several.index.tolist(), ["X", "Z"])
        self.assertEqual(single.index.tolist(), ["Z"])

    def test_unavailable_split_and_cash_distribution(self):
        dates = pd.date_range("2020-03-01", periods=3)
        table = pd.DataFrame(
            {"shares_date": [dates[0]], "symbol": ["X"]}, index=["X#0"]
        )
        splits = pd.DataFrame(
            {
                "symbol": ["X"],
                "ex_date": [dates[1]],
                "process_date": [dates[2]],
                "old_rate": [1.0],
                "new_rate": [2.0],
            }
        )
        tape = SimpleNamespace(
            names=table.index,
            days=dates,
            scale=np.array([[1.0], [2.0], [2.2]]),
            dividend=np.array([[False], [False], [True]]),
            splits=splits,
        )
        self.assertTrue(np.isnan(audit.split_check(tape, 1, table)[0]))
        self.assertEqual(audit.split_check(tape, 2, table), [2.0])
        tape.dividend[-1] = False
        self.assertTrue(np.isnan(audit.split_check(tape, 2, table)[0]))

    def test_jkp_each_sleeve_drifting_and_rebalanced(self):
        gross = np.ones((2, 10))
        gross[0, 2] = 2
        gross[1, 2] = 0.5
        observed = audit.jkp_paths(gross, 0)
        np.testing.assert_allclose(
            observed[0], [15000, 10000, 10000 * (1 + 1 / 6), 15000]
        )
        np.testing.assert_allclose(observed[-1], [11250, 10000, 10000, 10000])

    def test_order_does_not_capture_return_ending_same_day(self):
        dates = pd.date_range("2004-01-02", periods=4)
        prices = pd.DataFrame({"A": [1.0, 3.0, 1.2, 2.0]}, index=dates)
        forecast = pd.DataFrame({"H36": ["cash", "A", "cash", "A"]}, index=dates)
        path, cost, _, _, _ = audit.rotation_balance(
            forecast,
            prices,
            pd.Series(0.0, index=dates),
            "H36",
            dates[0],
            dates[-1],
            "base",
            0.001,
        )
        self.assertAlmostEqual(path.iloc[-1], 10000 / 1.001 * 1.2 * 0.999)
        self.assertEqual((cost > 0).sum(), 2)


if __name__ == "__main__":
    unittest.main()
