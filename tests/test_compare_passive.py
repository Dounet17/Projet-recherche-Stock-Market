"""Contrôle des sorties publiées et de la synthèse, sans recalcul des stratégies."""

import json
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "reports"))
import build_passive_dashboard as dashboard
import compare_passive as comparison


class PassiveComparison(unittest.TestCase):
    def test_holm_unsorted_ties_and_clipping(self):
        raw = pd.Series([0.9, 0.05, 0.01, 0.05, 0.99], index=list("acebd"))
        adjusted = comparison.holm(raw)
        self.assertListEqual(list(adjusted.index), list(raw.index))
        np.testing.assert_allclose(adjusted, [1, 0.2, 0.05, 0.2, 1])
        np.testing.assert_allclose(
            comparison.holm(pd.Series([0.03, 0.04, 0.05])), [0.09] * 3
        )

    def test_invalid_probability(self):
        for series in (
            pd.Series(dtype=float),
            pd.Series([0.1, np.nan]),
            pd.Series([-1]),
            pd.Series([0.2, 0.3], index=[0, 0]),
            pd.Series([1.1]),
        ):
            with self.assertRaises(ValueError):
                comparison.holm(series)

    def test_published_primary(self):
        result = comparison.collect()
        self.assertEqual(len(result), 6)
        frozen = pd.read_csv(comparison.LAB / "comparaison_passive.csv", index_col="id")
        pd.testing.assert_frame_equal(result, frozen)
        registry = pd.read_csv(
            comparison.LAB / "registre_hypotheses.csv", index_col="id"
        )
        self.assertEqual(
            result.status.to_dict(), registry.loc[result.index].statut.to_dict()
        )
        self.assertEqual(result.economic.sum(), 5)
        self.assertEqual(result.status.eq("passage").sum(), 0)

    def test_nested_sensitivities(self):
        p = comparison.contrasts()
        self.assertEqual(len(p), 105)
        self.assertEqual(p.main_block.sum(), 39)
        self.assertTrue(p.holm39.isna().equals(~p.main_block))
        self.assertTrue((p.holm105 >= p.p).all())
        self.assertTrue((p.holm105[p.main_block] >= p.holm39[p.main_block]).all())
        frozen = pd.read_csv(comparison.LAB / "sensibilite_comparaisons.csv")
        pd.testing.assert_frame_equal(frozen, p)

    def test_page(self):
        payload = (
            dashboard.PAGE.read_text()
            .split('id="panelData">', 1)[1]
            .split("</script>", 1)[0]
        )
        self.assertNotIn("<", payload)
        panels = dashboard.panels()
        self.assertEqual(json.loads(payload), panels)
        self.assertEqual(len(panels), 17)
        self.assertEqual(len({p["title"] for p in panels}), len(panels))
        nested = [p for p in panels if "countries" in p]
        self.assertEqual([len(p["countries"]) for p in nested], [18, 16])
        countries = [code for p in nested for code in p["countries"]]
        self.assertCountEqual(countries, dashboard.COUNTRIES.keys())
        national = [item for p in nested for item in p["countries"].values()]
        with_horizons = [p for p in [*panels, *national] if "horizons" in p]
        self.assertEqual(len(with_horizons), 37)
        for p in with_horizons:
            self.assertEqual(set(p["project"]), set(p["series"]))
            self.assertGreater(min(p["project"].values()), 0)
            self.assertEqual(set(p["horizons"]), {"1", "5", "10"})
            for horizon, balances in p["horizons"].items():
                self.assertEqual(set(balances), set(p["series"]))
                for values in balances.values():
                    self.assertEqual(
                        len(values), len(p["dates"]) - 12 * int(horizon) + 1
                    )
                    self.assertGreater(min(values), 0)
        for p in [*panels, *national]:
            self.assertListEqual(sorted(p["dates"]), p["dates"])
            self.assertEqual(
                len(p["dates"]), p["years"] * (12 if p["frequency"] == "mois" else 1)
            )
            self.assertEqual(len(p["dates"]), len(set(p["dates"])))
            self.assertEqual(set(p["series"]), set(p["choices"]) | set(p["refs"]))
            self.assertTrue(all(set(p["refs"]) - {option} for option in p["choices"]))
            for values in p["series"].values():
                self.assertEqual(values[0], 10000)
                self.assertEqual(len(values), 1 + len(p["dates"]))
                self.assertGreater(min(values), 0)
        for p in [*nested, *national]:
            periods = p["periods"]
            self.assertEqual(len(periods), 3)
            self.assertEqual(periods[-1]["label"], "2017–2024")
            self.assertEqual(set(periods[-1]["values"]), set(p["series"]))
            for sub in periods[:2]:
                self.assertEqual(
                    set(sub["values"]), set(p["series"]) - set(p.get("extra", []))
                )
            for key, child in p.get("countries", {}).items():
                self.assertListEqual(p["dates"], child["dates"])
                self.assertEqual(child["title"], dashboard.COUNTRIES[key])


if __name__ == "__main__":
    unittest.main()
