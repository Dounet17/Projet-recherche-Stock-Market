"""Contrôles des lectures, calculs de signe et références externes publiées."""

import itertools
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "reports"))
import check_style_evidence as evidence
import compare_passive as comparison
import compare_passive_indices as external
import verify_passive_indices as index_check


class StyleChecks(unittest.TestCase):
    def test_official_calendar_returns(self):
        table = external.WORK / "annual_check.csv"
        self.assertEqual(index_check.comparison(), table.read_text())
        years = pd.read_csv(table).set_index("year")
        returns = years.return_total.to_dict()
        index_check.check_annual(returns)
        with self.assertRaises(ValueError):
            index_check.check_annual({**returns, 2025: 0.0})
        with self.assertRaises(ValueError):
            index_check.check_annual({**returns, 1991: returns[1991] - 0.0001})

    def test_exact_signs(self):
        for m in (1, 2, 3, 4, 6):
            x = np.array([5, -2, 3, 5, -4, 2, -1, 2, -4, -1, 1, 1], dtype=float)
            values = x.reshape(-1, m).sum(axis=1)
            population = np.array(list(itertools.product([-1, 1], repeat=len(values))))
            p = np.mean(population @ values >= np.sum(values))
            self.assertEqual(evidence.sign_test(x, m), p)
        self.assertEqual(evidence.sign_test(np.zeros(6), 2), 1)
        self.assertEqual(evidence.sign_test(np.ones(12), 2), 1 / 64)
        with self.assertRaises(ValueError):
            evidence.sign_test(np.zeros(13), 2)

    def test_countries(self):
        countries = pd.read_csv(evidence.DEST / "country.csv")
        keys = set()
        for signal, db in evidence.STUDIES.items():
            tables, ids, _ = evidence.analyze(signal, db)
            self.assertFalse(keys.intersection(ids))
            keys.update(ids)
            for name, tab in tables.items():
                expected = (
                    pd.read_csv(evidence.DEST / f"{name}.csv")
                    .query("study==@db")
                    .reset_index(drop=True)
                )
                pd.testing.assert_frame_equal(
                    tab,
                    expected,
                    check_exact=False,
                    check_dtype=False,
                    atol=1e-8,
                    rtol=1e-9,
                )
        self.assertEqual(len(keys), 34)
        self.assertEqual(countries.query("window=='recent'").both.sum(), 25)
        self.assertEqual(countries.query("window=='full'").both.sum(), 34)
        matched = pd.read_csv(evidence.DEST / "matched.csv")
        self.assertEqual(matched["count"].sum(), 33552)
        self.assertEqual(matched["max"].max(), 0)

    def test_external_reference_periods(self):
        monthly = pd.read_csv(external.WORK / "monthly.csv")
        published = pd.read_csv(external.WORK / "summary.csv")
        for study, sub in monthly.groupby("study"):
            self.assertEqual(len(sub), 408 if study == "H42" else 240)
            self.assertEqual(sub.month.iloc[-1], "2024-12")
            for ref in sub.columns.drop(["month", "study"]):
                if sub[ref].isna().all():
                    self.assertTrue(
                        ref in {"QQQ", "DIA"}
                        and study == "H42"
                        or ref == "ex_us"
                        and study == "H43"
                        or ref == "em"
                        and study == "H42"
                    )
                    continue
                values = published.loc[
                    (published.study == study) & (published.rule == ref)
                ].set_index("window")
                self.assertAlmostEqual(values.loc["full", "final"], sub[ref].iloc[-1])
                self.assertAlmostEqual(
                    values.loc["recent", "final"],
                    sub[ref].iloc[-1]
                    / sub.loc[sub.month == "2016-12", ref].item()
                    * 10000,
                )
                self.assertGreater(sub[ref].min(), 0)
                if ref == "SP500TR":
                    self.assertAlmostEqual(
                        sub[ref].iloc[-1] / sub[ref].iloc[-13] - 1, 0.2502, places=4
                    )

    def test_expanded_sensitivities(self):
        contrasts = comparison.contrasts(13)
        self.assertEqual(len(contrasts), 135)
        self.assertEqual(contrasts.main_block.sum(), 49)
        self.assertTrue((contrasts.holm135 >= contrasts.p).all())
        joint = pd.read_csv(comparison.LAB / "sensibilite_treize.csv", index_col="id")
        pd.testing.assert_series_equal(
            comparison.holm(joint.p_joint), joint.holm13, check_names=False
        )
        self.assertListEqual(list(joint.index[joint.holm13 < 0.05]), ["H42", "H43"])

    def test_fourteen_frozen_hypotheses(self):
        joint = pd.read_csv(comparison.LAB / "sensibilite_quatorze.csv", index_col="id")
        self.assertListEqual(list(joint.index), [f"H{i}" for i in range(32, 46)])
        pd.testing.assert_series_equal(
            comparison.holm(joint.p_joint), joint.holm14, check_names=False
        )
        pd.testing.assert_series_equal(
            (14 * joint.p_joint).clip(upper=1), joint.bonferroni14, check_names=False
        )
        published = pd.read_csv(
            comparison.LAB / "registre_hypotheses.csv", index_col="id"
        ).loc[joint.index]
        for column in ("holm14", "bonferroni14"):
            self.assertListEqual(
                list(joint.index[joint[column] < 0.05]), ["H42", "H43"]
            )
        self.assertListEqual(
            list(published.index[published.statut == "reussie"]), ["H42", "H43"]
        )
        contrasts = comparison.contrasts(14)
        pd.testing.assert_frame_equal(
            contrasts,
            pd.read_csv(comparison.LAB / "sensibilite_comparaisons_quatorze.csv"),
        )
        self.assertEqual(len(contrasts), 144)
        self.assertEqual(contrasts.main_block.sum(), 52)
        self.assertTrue(contrasts.holm52.isna().equals(~contrasts.main_block))
        main = contrasts[contrasts.main_block]
        self.assertTrue((main.holm144 >= main.holm52).all())
        self.assertEqual(set(main.query("rule=='H45'").block_months), {24})
        self.assertAlmostEqual(
            joint.loc["H45", "p_joint"], main.query("rule=='H45'").p.max()
        )
        for rule in ("H42", "H43"):
            block = main[main.rule == rule]
            self.assertEqual(set(block.ref), {"market", "neutral"})
            self.assertAlmostEqual(joint.loc[rule, "p_joint"], block.p.max())
            self.assertTrue((block.holm52 < 0.05).all())
        wider = main.query("rule=='H42' and ref=='market'").holm144.item()
        self.assertAlmostEqual(wider, 0.0708)


if __name__ == "__main__":
    unittest.main()
