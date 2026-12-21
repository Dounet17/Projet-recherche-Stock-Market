"""Contrôles des fenêtres de classement et de la distribution documentée."""

import csv
import json
import sys
import tempfile
import unittest
from decimal import Decimal as D
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "reports"))
import check_ford_distribution as ford
import check_rank_evidence as check


class Positions(unittest.TestCase):
    def setUp(self):
        self.x = np.arange(504)
        self.market = 0.007 * np.sin(0.07 * self.x) + 0.0001
        self.factors = np.exp(1.7 * self.market + 0.002 * np.cos(self.x / 3) + 0.0005)

    def test_exact_boundaries(self):
        self.assertEqual(
            [check.part(i) for i in [0, 251, 252, 482, 483, 503]],
            ["beta", "beta", "tendance", "tendance", "controle", "controle"],
        )
        for bad in [-1, 504]:
            with self.assertRaises(ValueError):
                check.part(bad)

    def test_regression_and_intercept(self):
        first = self.market[:252]
        beta, _ = np.polyfit(first, np.log(self.factors[:252]), 1)
        z = np.log(self.factors[252:483]) - beta * self.market[252:483]
        original = check.score(self.factors, self.market)[0]
        self.assertAlmostEqual(original, z.mean() / z.std(ddof=1), places=9)
        # Ajouter une constante au seul échantillon de régression ne change pas la pente.
        sparse = self.factors.copy()
        sparse[:252] *= 1.03
        self.assertEqual(check.score(sparse, self.market)[0], original)
        with self.assertRaisesRegex(ValueError, "constant"):
            check.score(sparse, np.zeros(504))

    def test_last_21_days_are_in_eligibility_check(self):
        original = check.score(self.factors, self.market)[0]
        v = self.factors.copy()
        v[483:] = 1.01
        self.assertEqual(check.score(v, self.market)[0], original)
        for bad in [2, 0.5, np.nan]:
            v[-1] = bad
            self.assertTrue(np.isnan(check.score(v, self.market)[0]))
        with self.assertRaises(ValueError):
            check.score(v[:-1], self.market)

    def test_hold_a_prior_at_40_but_not_41(self):
        held = ("40", "41")
        original = [str(n + 1) for n in range(44)]
        old = check.slots(original, held)
        self.assertEqual(old, ("40", *original[:19]))
        other = original.copy()
        other[39], other[40] = other[40], other[39]
        revised = check.slots(other, held)
        self.assertEqual(check.changed(old, revised), 1)
        self.assertEqual(revised[0], "41")
        self.assertEqual(check.slots(original, held), old)

    def test_altered_source_does_not_change_archive(self):
        group = np.stack([self.factors])
        original = group.copy()
        initial = {"A": check.score(group, self.market)[0]}
        event = check.Quote("A", 257, "date", 1.08, "filiale", -1.0)
        impact = check.revised(
            initial,
            group,
            self.market,
            {"A": 0},
            {"A": [(256, event)], "B": [(60, event)]},
        )
        self.assertNotEqual(impact["A"], initial["A"])
        self.assertNotIn("B", impact)
        np.testing.assert_array_equal(group, original)
        with self.assertRaises(ValueError):
            check.ranking({"A": 1, "B": 1})
        self.assertEqual(check.ranking({"A": 1, "B": np.nan, "C": 2}), ["C", "A"])

    def test_prices_have_two_dates(self):
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / "data.csv"
            head = "ticker,date,previous,archived,reference,gap_bp,basis\n"
            valid = "A,2020-06-08,2020-06-05,1.02,1.03,-100,barre\n"
            days = pd.to_datetime(["2020-06-04", "2020-06-05", "2020-06-08"])
            table = {"A": [100, 100, 102]}
            file.write_text(head + valid)
            self.assertEqual(check.observations(file, days, table)[0].i, 2)
            for error in (
                valid.replace("06-05", "06-04"),
                valid.replace("1.02", "1.05"),
                valid + valid,
                valid.replace("-100", "100"),
            ):
                file.write_text(head + error)
                with self.assertRaises(ValueError):
                    check.observations(file, days, table)


class Ford(unittest.TestCase):
    def test_ford_right(self):
        self.assertEqual(ford.FORD, D(".262085"))
        self.assertEqual(
            ford.factor(ford.FORD),
            (D("44.50") + D("0.262085") * D("83.75")) / D("65.50"),
        )
        self.assertGreater(ford.factor(ford.INFERRED), ford.factor(ford.FORD))

    def test_frontier(self):
        market = [D((i % 5) - 2) / 100 for i in range(504)]
        p = [D(1)]
        for i in range(504):
            p.append(p[-1] * (1 + market[i] + D((i % 13) - 5) / 1000))
        mid = p[257] / p[256]
        grade = ford.mean_score(ford.residuals(p, market))
        lo, hi = ford.comparison(
            p, market, 257, grade, mid - D(".001"), mid + D(".001")
        )
        self.assertLessEqual(lo, mid)
        self.assertGreaterEqual(hi, mid)
        with self.assertRaisesRegex(ValueError, "extérieure"):
            ford.comparison(p, market, 484, grade, mid - D(".001"), mid + D(".001"))

    def test_archived_counterchecks(self):
        folder = check.HERE
        with (folder / "choix.csv").open() as f:
            choices = list(csv.DictReader(f))
        self.assertEqual(len(choices), 536)
        changes = [r for r in choices if int(r["sorties_20_conjoint"])]
        self.assertEqual({r["signal"] for r in changes}, {"1999-04-01"})
        self.assertEqual({r["compte"] for r in changes}, {"H55", "H55_97", "H55_97_17"})
        self.assertEqual({r["titres_sortants"] for r in changes}, {"F"})
        self.assertEqual([r for r in choices if int(r["changements_isoles"])], changes)
        with (folder / "variations.csv").open() as f:
            divergences = list(csv.DictReader(f))
        self.assertEqual(len(divergences), 544)
        data = json.loads((folder / "ford.json").read_text())
        ford_row = next(
            r
            for r in divergences
            if r["signal"] == data["signal"] and r["symbole"] == "F"
        )
        self.assertEqual(int(ford_row["rang"]), data["ancien_rang"])
        self.assertEqual(int(ford_row["rang_conjoint"]), data["rang_conditionnel"])
        self.assertAlmostEqual(
            float(ford_row["note_conjointe"]),
            float(data["note_documentee"]),
            delta=5e-9,
        )
        self.assertLess(
            float(data["borne_haute_note_un_seizieme"]), float(data["note_41"])
        )
        self.assertGreater(float(data["egalite_cours_filiale_bas"]), 83.75)
        self.assertEqual(data["expositions"]["post"], data["expositions"]["historical"])


if __name__ == "__main__":
    unittest.main()
