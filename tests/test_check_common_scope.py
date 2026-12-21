"""Contrôles du maximum commun lorsque certaines colonnes sont omises."""

import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "reports"))
import check_common_scope as scope


class Scope(unittest.TestCase):
    def test_equal_counts_and_continuity_adjustment(self):
        outcome = scope.adjusted(
            np.array([1, 0, 1, 3]), np.array([0.5, 1, 1 + 1e-14, 4])
        )
        np.testing.assert_array_equal(outcome, [0.8, 0.8, 0.8, 0.2])

    def test_direct_construction_of_circular_blocks(self):
        values = np.array([[2, 3, 7, -4, 4, 0], [1, 1, 3, 1, 0, 2]], float)
        scores, draws = scope.draws(values, 2, seed=23, n=20)
        pool = values + np.roll(values, -1, axis=1)
        sd = pool.std(axis=1) * np.sqrt(3)
        idx = np.random.default_rng(25).integers(0, 6, size=(20, 3))
        direct = (pool[:, idx].sum(axis=2).T - values.sum(axis=1)) / sd
        np.testing.assert_allclose(draws, direct, atol=1e-12)
        np.testing.assert_allclose(scores, values.sum(axis=1) / sd)

    def test_exclusion_matches_brute_force_for_each_study(self):
        keys = sorted(scope.NIGHT) + [f"test{i}" for i in range(60)]
        groups = (
            ["H21"] * 2 + ["H22"] * 4 + ["H23"] * 2 + [f"T{i % 30}" for i in range(60)]
        )
        generator = np.random.default_rng(2)
        stats = generator.normal(size=len(keys))
        sim = generator.normal(size=(49, len(keys)))
        raw = ((sim >= stats).sum(axis=0) + 1) / 50
        all_values = scope.adjusted(sim.max(axis=1), stats)
        results = list(scope.compare(keys, groups, stats, sim, raw, all_values))
        self.assertEqual(len(results), 36)
        for record, (name, remove) in zip(
            results, scope.families(keys, groups), strict=True
        ):
            use = [i for i, k in enumerate(keys) if k not in remove]
            value = (
                1 + sum(max(r[i] for i in use) >= max(stats[use]) for r in sim)
            ) / 50
            self.assertEqual(record["omis"], name)
            self.assertEqual(float(record["minimum_corrige"]), value)

    def test_ambiguity_fails_closed(self):
        with self.assertRaises(ValueError):
            list(scope.families(["A", "A"], ["X", "Y"]))
        with self.assertRaises(ValueError):
            list(scope.families(["A", "B"], ["X", "Y"]))
        with self.assertRaises(ValueError):
            scope.draws(np.ones((2, 6)), 2)


if __name__ == "__main__":
    unittest.main()
