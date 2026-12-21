"""Contrôles mathématiques du diagnostic sur comptes archivés, avec données artificielles."""

import sys
import unittest
from itertools import product
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "reports"))
from audit_common_window import blocks, diagnostic, inputs


class CommonWindow(unittest.TestCase):
    def test_calendar_and_existing_pair(self):
        rows, values = inputs()
        self.assertEqual(values.shape, (84, 529))
        self.assertEqual(len({x[1] for x in rows}), 529)
        for row, v in zip(rows, values.T, strict=True):
            self.assertAlmostEqual(np.exp(v.sum()) * row[4], row[3], delta=1e-6)
        self.assertAlmostEqual(rows[-1][3], 46408.91)
        self.assertAlmostEqual(rows[-1][4], 41172.18)

    def test_circular_and_exact_scale(self):
        values = np.array([[0.2], [0.4], [-0.3], [0.08]])
        mo = blocks(values, 2)
        np.testing.assert_allclose(mo.ravel(), [0.3, 0.05, -0.11, 0.14])
        possible = np.array(
            [np.mean([mo[i], mo[j]]) for i, j in product(range(4), repeat=2)]
        )
        found = diagnostic(values, 2, family=1, draws=123)
        self.assertAlmostEqual(found["erreur_type_pct"][0], 1200 * possible.std())
        self.assertEqual(found["p_seule"][0], found["p_maximum"][0])

    def test_constant_identical_and_external_contrast(self):
        col = np.array([-0.002, 0.001, 0.005, 0.01, 0.003, 0.006])
        panel = np.column_stack([col, col, 2 * col, np.full_like(col, 0.05), 100 + col])
        results = diagnostic(panel, 2, family=4, draws=2000, batch=113)
        solo = diagnostic(panel[:, :1], 2, family=1, draws=2000, batch=1002)
        for name in results:
            np.testing.assert_allclose(results[name][:2], solo[name][0])
        self.assertTrue(np.isnan(results["p_seule"][3]))
        self.assertTrue(np.isnan(results["p_maximum"][-1]))
        self.assertFalse(np.isnan(results["p_seule"][-1]))

    def test_compare_to_direct_sampling(self):
        x = np.array(
            [
                [0.2, -0.01],
                [-0.12, 0.1],
                [-0.07, 0.2],
                [0.14, 0.13],
                [0.05, -0.37],
                [0.03, -0.01],
            ]
        )
        bs = diagnostic(x, 2, family=2, draws=177, seed=2020, batch=97)
        starts = np.random.default_rng(2022).integers(6, size=(177, 3))
        sim = x[np.stack((starts, (starts + 1) % 6), axis=2)].mean(axis=(1, 2))
        np.testing.assert_allclose(
            bs["borne_basse_pct"], 1200 * np.quantile(sim, 0.025, axis=0)
        )
        sd = bs["erreur_type_pct"] / 1200
        scores = (sim - x.mean(axis=0)) / sd
        self.assertTrue((bs["p_maximum"] >= bs["p_seule"]).all())
        # Compter les ex æquo à douze décimales par une seconde voie.
        count = (
            np.round(scores.max(axis=1)[:, None], 12)
            >= np.round(x.mean(axis=0) / sd, 12)
        ).sum(axis=0)
        np.testing.assert_allclose(bs["p_maximum"], (count + 1) / 178)

    def test_bad_windows(self):
        with self.assertRaises(ValueError):
            diagnostic(np.ones((15, 1)), 2, family=1)
        with self.assertRaises(ValueError):
            diagnostic(np.ones((12, 2)), 3, family=2)


if __name__ == "__main__":
    unittest.main()
