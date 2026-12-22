"""Lecture et reconstruction locale des fiches, sans données boursières brutes."""

import csv
import json
import math
import sqlite3
import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "reports")]

from build_catalogue import (
    PAGE,
    add_account,
    add_journal,
    add_snapshots,
    indices,
    populate,
    projection,
    published,
)

import registry
from catalogue import DEFAULT, Catalogue


class Published(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = published()
        cls.db = Catalogue()
        cls.addClassCleanup(cls.db.db.close)

    def test_registry_and_read_only(self):
        rows = self.db.fiches()
        self.assertEqual(len(rows), 54)
        with registry.PATH.open() as stream:
            for src, row in zip(csv.DictReader(stream), rows, strict=True):
                for key in registry.COLUMNS:
                    self.assertEqual(str(row[key]), src[key])
                if row["rapport"]:
                    self.assertTrue((ROOT / row["rapport"]).is_file())
                if row["protocole"]:
                    self.assertTrue((ROOT / row["protocole"]).is_file())
        with self.assertRaises(sqlite3.OperationalError):
            self.db.db.execute("DELETE FROM compte")
        with self.assertRaises(KeyError):
            self.db.fiche("H55' OR 1")
        self.assertEqual(self.db.comptes("H55' OR 1"), [])

    def test_schema(self):
        for name, value in {
            "hypothese": 54,
            "serie": 685,
            "compte": 2122,
            "annee": 27320,
            "solde": 329726,
            "mesure": 19,
            "depot": 45,
            "decision": 756,
            "candidat": 6300,
            "ordre": 274,
            "situation_choix": 168,
            "verification": 54,
            "diagnostic": 1587,
            "probabilite": 42,
            "attribution": 87,
            "contribution_annuelle": 49,
            "chronologie": 54,
            "tresorerie": 7,
            "reglement": 274,
            "droit": 77,
            "indice_historique": 99,
            "sensibilite_indice": 99,
            "indice_cumule": 4,
            "financement": 40,
            "quantite_implicite": 32,
            "relecture_compte": 419,
            "contribution_rotation": 134,
            "segment_rotation": 8,
            "ecart_cotation": 205,
            "comparaison_passive": 4,
            "comparaison_passive_an": 28,
            "comparaison_passive_bloc": 12,
            "groupe_aleatoire": 2,
            "rendement_spy": 7,
        }.items():
            self.assertEqual(
                self.db.db.execute("select count(*) from " + name).fetchone()[0], value
            )
        self.assertEqual(self.db.db.execute("PRAGMA foreign_key_check").fetchall(), [])
        self.assertEqual(
            self.db.db.execute("PRAGMA integrity_check").fetchone()[0], "ok"
        )
        counts = dict(
            self.db.db.execute(
                "select type_resultat,count(*) from hypothese group by type_resultat"
            )
        )
        self.assertEqual(
            counts,
            {
                "portefeuille": 48,
                "solde": 1,
                "evenement": 3,
                "prevision": 1,
                "operation": 1,
            },
        )
        self.assertEqual(
            self.db.db.execute(
                "select count(*) from hypothese where verdict='confirmee'"
            ).fetchone()[0],
            0,
        )
        judged = self.db.db.execute(
            "select serie,debut,fin from comparaison where test_reussi order by debut"
        )
        self.assertEqual(
            [tuple(r) for r in judged],
            [
                ("h53-early-base", "1972-01", "1996-12"),
                ("international", "1991-01", "2024-12"),
                ("international-16", "2005-01", "2024-12"),
            ],
        )

    def test_last_snapshot_offline(self):
        page = PAGE.read_text()
        payload = page.split('id="data">', 1)[1].split("</script>", 1)[0]
        self.assertNotIn("<", payload)
        self.assertNotIn("fetch(", page)
        self.assertNotRegex(page, r"<script[^>]+\bsrc\s*=")
        template = (ROOT / "reports/catalogue_template.html").read_text()
        template = template.replace(
            "/* VERIFICATION_JS */",
            (ROOT / "reports/catalogue_verifications.js").read_text(),
        )
        self.assertEqual(page, template.replace("CATALOGUE_DATA", payload))
        expected = json.dumps(
            projection(DEFAULT),
            ensure_ascii=False,
            allow_nan=False,
            separators=(",", ":"),
        ).replace("<", r"\u003c")
        self.assertEqual(len(payload), len(expected))
        self.assertTrue(payload == expected)

    def test_different_measures(self):
        publication = self.db.fiche("H09")
        self.assertEqual(len({m["periode"] for m in publication["mesures"]}), 2)
        self.assertEqual(publication["mesures"][-1]["valeur"], 57620)
        forecast = self.db.fiche("H26")
        self.assertEqual(forecast["comptes"], [])
        self.assertEqual(forecast["type_resultat"], "prevision")
        self.assertEqual(
            [m["valeur"] for m in forecast["mesures"]],
            [13304, 0.249717, 0.249908, 0.250164, 0.250606, 0.4239],
        )
        for r in self.db.comptes("H10"):
            self.assertEqual(r["type"], "solde")
            self.assertEqual(self.db.soldes(r["compte_id"]), [])
            self.assertEqual(self.db.annuel(r["compte_id"]), [])

    def test_verifications_are_not_verdicts(self):
        for h in self.db.fiches():
            record = self.db.verification(h["id"])
            self.assertEqual(record["hypothese_id"], h["id"])
            self.assertTrue(record["controle"] and record["limite"])
            expected = "2026-12-22" if h["id"] == "H56" else "2026-12-21"
            self.assertEqual(record["date_revue"], expected)
            self.assertTrue(record["rapport"].endswith("RELECTURE.md"))
        self.assertIsNone(self.db.verification("inconnue"))
        self.assertEqual(self.db.fiche("H51")["verification"]["niveau"], "journal")
        self.assertEqual(self.db.fiche("H51")["verdict"], "nulle")

    def test_h56_keeps_failed_verdict_despite_beating_index(self):
        self.assertEqual(self.db.fiche("H56")["verdict"], "echec")
        accounts = {c["serie"]: c for c in self.db.comptes("H56")}
        self.assertEqual(len(accounts), 4)
        self.assertAlmostEqual(accounts["h56-early-ridge"]["final"], 15082.34, places=2)
        self.assertAlmostEqual(accounts["h56-inertia"]["final"], 47023.73, places=2)
        model = accounts["h56-ridge"]
        self.assertEqual((model["debut"], model["fin"]), ("2018-01", "2024-12"))
        self.assertAlmostEqual(model["final"], 30397.45, places=2)
        self.assertAlmostEqual(model["sp500"], 24769.64, places=2)
        self.assertFalse(any(c["test_reussi"] for c in accounts.values()))

    def test_account_specific_diagnostics(self):
        count = self.db.db.execute("""
            SELECT d.bloc_mois,count(*),count(distinct c.hypothese_id),sum(c.final>c.sp500),
                sum(p_seule<0.05),sum(p_maximum<0.05)
            FROM diagnostic d JOIN comparaison c USING(compte_id)
            WHERE reference='sp500' AND c.debut='2018-01' AND c.fin='2024-12'
            GROUP BY d.bloc_mois ORDER BY 1
        """).fetchall()
        self.assertEqual(
            [tuple(r) for r in count],
            [
                (3, 528, 33, 270, 46, 0),
                (6, 528, 33, 270, 44, 0),
                (12, 528, 33, 270, 49, 0),
            ],
        )
        cases = self.db.comptes("H51")
        for c in cases:
            data = self.db.diagnostics(c["compte_id"])
            for name in ("attribution", "contribution_annuelle"):
                self.assertAlmostEqual(
                    sum(r["contribution_usd"] for r in data[name]),
                    c["avance"],
                    delta=0.000001,
                )
            self.assertEqual(len(data["contribution_annuelle"]), 7)
            if c["serie"] == "h51-delay":
                six = {
                    r["reference"]: r for r in data["diagnostic"] if r["bloc_mois"] == 6
                }
                self.assertEqual(six["sp500"]["p_seule"], 0.18672)
                self.assertIsNone(six["base"]["p_maximum"])
                self.assertEqual(six["base"]["p_seule"], 0.19582)
                self.assertEqual(data["attribution"][0]["poste"], "NVDA")
            else:
                self.assertEqual(
                    {r["reference"] for r in data["diagnostic"]}, {"sp500"}
                )
        for c in self.db.comptes("H53"):
            tests = self.db.diagnostics(c["compte_id"])
            self.assertEqual(bool(tests["probabilite"]), bool(c["test_reussi"]))
        for c in self.db.comptes("H55"):
            tests = self.db.diagnostics(c["compte_id"])
            self.assertEqual(bool(tests["diagnostic"]), c["debut"] == "2018-01")
            self.assertEqual(
                bool(tests["probabilite"]),
                c["principal"] == 1
                and c["debut"] in ("1972-01", "1997-01")
                and c["fin"] == "2024-12",
            )

    def test_reject_tampered_interior_observation(self):
        # Changer un seul mois au milieu d'une série en conservant son solde final.
        with closing(sqlite3.connect(":memory:")) as conn:
            from catalogue_checks import AUDIT, add_diagnostics

            self.db.db.backup(conn)
            account_id = conn.execute(
                "SELECT id FROM compte WHERE serie='h51-delay'"
            ).fetchone()[0]
            conn.execute("DELETE FROM diagnostic")
            conn.execute(
                "UPDATE solde SET capital=capital+0.01 WHERE compte_id=? AND mois='2021-08'",
                (account_id,),
            )
            with self.assertRaisesRegex(ValueError, "Écarts mensuels différents"):
                add_diagnostics(conn, AUDIT)

    def test_history(self):
        dates = dict(
            self.db.db.execute(
                "SELECT antecedence,count(*) FROM chronologie GROUP BY antecedence"
            )
        )
        self.assertEqual(
            dates,
            {"meme_revision": 9, "protocole_seul": 4, "registre_et_protocole": 41},
        )
        report = self.db.verification("H51")
        self.assertEqual(report["gel_registre"][:7], "209b4d3")
        self.assertEqual(report["premier_resultat"][:7], "db40e58")
        self.assertEqual(report["inspiration_declaree"], 1)
        self.assertIsNone(self.db.verification("H03")["protocole_avant"])

    def test_cash_book(self):
        cases = {
            c["serie"]: self.db.diagnostics(c["compte_id"])
            for c in self.db.comptes("H51")
        }
        self.assertEqual(cases["h51-no_income"]["droits"], [])
        self.assertEqual(len(cases["h51-delay"]["droits"]), 10)
        cash = cases["h51-delay"]["tresorerie"]
        self.assertEqual(cash["vente_a_recevoir"], 4272085)
        self.assertEqual(cash["solde_hors_dividendes"], 349219)
        self.assertEqual(cash["dividendes_echus"], 19587)
        self.assertEqual(cash["achats_apres_vente"], 26)
        self.assertEqual(cash["ordres_sous_cent"], 45)
        self.assertEqual(cash["marge_min_centimes"], 338)
        self.assertEqual(cases["h51-spy"]["tresorerie"]["dividendes_a_recevoir"], 6879)
        self.assertEqual(cases["h51-spy"]["droits"][-1]["paiement_prevu"], "2025-01-31")
        self.assertAlmostEqual(self.db.comparaison_spy()["capital"], 24562.58, places=2)
        orders = self.db.ordres("H51", scenario="delay")
        self.assertIsNone(orders[-1]["reglement_estime"])
        self.assertTrue(all(o["quantite"] < o["volume"] for o in orders))
        self.assertTrue(
            all(
                not o["vente_reglee_depuis"]
                or o["vente_reglee_depuis"] <= o["preparation"]
                for o in orders
            )
        )
        self.assertEqual(
            self.db.ordres("H51", scenario="no_income"), self.db.ordres("H51")
        )

    def test_alternate_indices(self):
        cases = {
            (c["serie"], c["debut"], c["fin"]): self.db.diagnostics(c["compte_id"])
            for c in self.db.comptes("H53")
        }
        base = cases["h53-early-base", "1972-01", "1996-12"]
        self.assertEqual(len(base["sensibilite_indice"]), 24)
        self.assertTrue(
            all(
                r["holm3_arrondi_max"] < 0.05
                for r in base["sensibilite_indice"]
                if r["bloc"] == 3
            )
        )
        self.assertTrue(
            all(
                r["holm3_arrondi_min"] > 0.05
                for r in base["sensibilite_indice"]
                if r["bloc"] == 1
            )
        )
        total = cases["h53-early-total_loss", "1972-01", "1996-12"]
        self.assertEqual(total["sensibilite_indice"], [])
        refs = total["indices_historiques"]
        self.assertEqual(len(refs), 9)
        self.assertEqual(sum(r["bas"] > 190414.03 for r in refs), 2)
        short = cases["h53-early-base", "1992-01", "1996-12"]["indices_historiques"]
        self.assertAlmostEqual(short[0]["valeur"], 20160.82, places=2)
        self.assertEqual(
            self.db.db.execute(
                "SELECT count(*) FROM indice_cumule WHERE compatible AND bas>190414.03"
            ).fetchone()[0],
            3,
        )

    def test_corrupted_order_cannot_reuse_cash_report(self):
        from catalogue_checks import add_cash

        with closing(sqlite3.connect(":memory:")) as conn:
            self.db.db.backup(conn)
            conn.execute("DELETE FROM reglement")
            conn.execute("UPDATE ordre SET apres=apres+0.01 WHERE id=1")
            with self.assertRaisesRegex(ValueError, "mouvement_centimes"):
                add_cash(conn)

    def test_financement_only_for_published_central_periods(self):
        portfolios = self.db.comptes("H55")
        for r in portfolios:
            d = self.db.diagnostics(r["compte_id"])
            self.assertEqual(d["financement"] is not None, r["serie"] == "h55-base")
            if r["serie"] == "h55-base" and r["debut"] == "2018-01":
                self.assertEqual(d["financement"]["jours_vente_necessaire"], 27)
                self.assertEqual(
                    {q["nature"]: q for q in d["quantites"]}["entree"][
                        "moins_une_action"
                    ],
                    12,
                )
                self.assertEqual(
                    {q["nature"]: q for q in d["quantites"]}["ensemble"]["lignes"], 846
                )

    def test_book_rechecks(self):
        counts = dict(
            self.db.db.execute(
                "SELECT niveau,count(*) FROM relecture_compte GROUP BY niveau"
            )
        )
        self.assertEqual(counts, {"journal": 399, "serie": 20})
        for case in self.db.comptes("H03"):
            b = self.db.diagnostics(case["compte_id"])["relecture_compte"]
            self.assertEqual(b["chiffres"], 85)
            self.assertLessEqual(abs(case["final"] - b["solde_calcule"]), 0.005001)
            self.assertEqual(b["niveau"] == "serie", "__ml_" in b["piece"])

    def test_yearly_components(self):
        self.assertEqual(
            self.db.db.execute(
                "SELECT count(distinct date||'/'||symbole) FROM ecart_cotation"
            ).fetchone()[0],
            69,
        )
        for record in self.db.comptes("H53") + self.db.comptes("H55"):
            data = self.db.diagnostics(record["compte_id"])
            periods = data["segment_rotation"]
            years = data["contribution_rotation"]
            prices = data["ecarts_cotation"]
            if not periods:
                self.assertEqual([years, prices], [[], []])
                continue
            self.assertIn(record["serie"], ["h53-early-base", "h55-base"])
            y0, y1 = int(record["debut"][:4]), int(record["fin"][:4])
            self.assertEqual(list(range(y0, y1 + 1)), [r["an"] for r in years])
            for seq in (years, periods):
                self.assertAlmostEqual(
                    sum(r["avance"] for r in seq), record["avance"], delta=0.000051
                )
            self.assertEqual(
                any(r["symbole"] == "F" and r["date"] == "1998-04-08" for r in prices),
                y0 <= 1998 <= y1,
            )

    def test_no_contributions_if_market_has_changed(self):
        from catalogue_checks import add_long_contributions

        with closing(sqlite3.connect(":memory:")) as conn:
            self.db.db.backup(conn)
            for name in ("segment_rotation", "contribution_rotation", "ecart_cotation"):
                conn.execute("DELETE FROM " + name)
            conn.execute("UPDATE annee SET sp500_pct=sp500_pct+.0001 WHERE an=1985")
            with self.assertRaisesRegex(ValueError, "marche_pct"):
                add_long_contributions(conn)

    def test_passive_comparisons_follow_the_account(self):
        for case in self.db.comptes("H51"):
            d = self.db.diagnostics(case["compte_id"])
            k = case["serie"]
            self.assertEqual(len(d["groupes_aleatoires"]), 2 if k == "h51-base" else 0)
            self.assertEqual(
                len(d["temoins"]), 2 if k in ("h51-base", "h51-delay") else 0
            )
            if k == "h51-delay":
                table = {r["reference"]: r for r in d["temoins"]}
                self.assertEqual(
                    (table["spy"]["annees"], table["sp500"]["annees"]), (5, 4)
                )
                self.assertEqual(
                    (table["spy"]["suite"], table["sp500"]["suite"]), (270, 324)
                )
                self.assertEqual(len(d["temoins_annuels"]), 14)
                self.assertEqual(len(d["temoins_blocs"]), 6)
                self.assertAlmostEqual(table["spy"]["avance"], 23902.41)

    def test_retard_h51(self):
        case = next(r for r in self.db.comptes("H51") if r["serie"] == "h51-delay")
        self.assertFalse(case["principal"])
        self.assertFalse(case["test_reussi"])
        self.assertAlmostEqual(case["benefice"], 36408.91, places=2)
        self.assertAlmostEqual(case["avance"], 21639.27, places=2)
        self.assertAlmostEqual(case["baisse_max_pct"], -41.73, places=2)
        annual = self.db.annuel(case["compte_id"])
        self.assertEqual(len(annual), 7)
        self.assertEqual(sum(r["rendement_pct"] > r["sp500_pct"] for r in annual), 4)
        picks = self.db.journal("H51", "2018-01")
        self.assertEqual(len(picks), 7)
        self.assertEqual([r["symbole"] for r in picks if r["retenu"]], ["MSFT"])
        self.assertEqual(picks[0]["publication"], "2017-11-29")
        self.assertEqual(picks[0]["rang_publie"], 2)
        self.assertEqual(self.db.ordres("H51", "2018-01")[0]["execution"], "2018-01-03")
        orders = self.db.ordres("H51", scenario="delay")
        self.assertEqual(len(orders), 54)
        self.assertEqual(orders[0]["execution"], "2018-01-04")
        self.assertAlmostEqual(orders[0]["prix"], 87.11)
        self.assertAlmostEqual(sum(o["frais"] for o in orders), 526.92)
        self.assertEqual(orders[-1]["execution"], "2024-12-31")
        self.assertIsNone(orders[-1]["signal"])
        self.assertEqual(len(self.db.ordres("H51", "2024-12", scenario="delay")), 3)

    def test_situations_on_decision_day(self):
        for case in ("base", "delay"):
            states = self.db.situations("H51", scenario=case)
            self.assertEqual(len(states), 84)
            self.assertIsNone(states[0]["symbole"])
            self.assertEqual(states[0]["net_centimes"], 1000000)
            self.assertEqual(states[0]["frais_centimes"], 0)
            self.assertEqual(states[1]["symbole"], "MSFT")
            self.assertEqual(states[1]["quantite"], 110)
            self.assertEqual(states[1]["cours_usd"], 94.26)
            self.assertEqual(states[78]["quantite"], 10 * states[77]["quantite"])
            self.assertEqual(states[78]["symbole"], "NVDA")
        feb = self.db.situations("H51", "2018-02", scenario="delay")
        self.assertEqual(len(feb), 1)
        self.assertEqual(feb[0]["net_centimes"], 1078170)
        self.assertEqual(feb[0]["especes_centimes"], 41310)
        self.assertEqual(self.db.situations("H51", scenario="spy"), [])
        self.assertEqual(self.db.situations("H48"), [])

    def test_reject_future_cash_in_snapshot(self):
        # Conserver l'égalité comptable en ajoutant un centime au net et aux espèces.
        with closing(sqlite3.connect(":memory:")) as conn:
            self.db.db.backup(conn)
            conn.execute("DELETE FROM situation_choix")
            books = json.loads(json.dumps(self.data["public"]))
            snapshot = books["atDecision"]["delay"]["2018-02-01"]
            snapshot["cash"] += 1
            snapshot["net"] += 1
            with self.assertRaisesRegex(ValueError, "situation incohérente"):
                add_snapshots(conn, books)

    def test_yearly_totals_and_partial_years(self):
        partial = False
        for row in self.db.db.execute("select * from comparaison where type='courbe'"):
            data = self.db.annuel(row["compte_id"])
            self.assertEqual(data[0]["debut"], row["debut"])
            self.assertEqual(data[-1]["fin"], row["fin"])
            self.assertAlmostEqual(
                10000 * math.prod(1 + r["rendement_pct"] / 100 for r in data),
                row["final"],
                delta=0.00001,
            )
            self.assertAlmostEqual(
                10000 * math.prod(1 + r["sp500_pct"] / 100 for r in data),
                row["sp500"],
                delta=0.00001,
            )
            for r in data:
                self.assertEqual(
                    r["complete"],
                    r["debut"].endswith("-01") and r["fin"].endswith("-12"),
                )
                partial |= not r["complete"]
        self.assertTrue(partial)

    def test_restarts(self):
        h = self.db.comptes("H55", principaux=True)
        self.assertEqual(len(h), 4)
        self.assertEqual(
            [round(x["final"]) for x in h], [8699084, 150759, 73393, 20321]
        )
        self.assertEqual(
            [round(x["sp500"]) for x in h], [2509145, 132578, 53525, 24770]
        )
        for r in h:
            self.assertAlmostEqual(r["sp500"], r["reference_etude"], delta=0.0001)
        self.assertEqual(len(self.db.soldes(h[0]["compte_id"])), 637)
        self.assertEqual(len(self.db.annuel(h[0]["compte_id"])), 53)
        self.assertEqual(len(self.db.annuel(h[-1]["compte_id"])), 7)

    def test_rebuild_sqlite(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "résultat #1.sqlite"
            with closing(sqlite3.connect(target)) as conn, conn:
                populate(conn, self.data)
            self.assertEqual(projection(DEFAULT), projection(target))

    def test_verdict_cannot_move_to_another_variant_or_period(self):
        for field, value in (
            ("verdict", "confirmee"),
            ("testedKey", "h53-early-total_loss"),
        ):
            reg = [dict(h) for h in self.data["registry"]]
            next(h for h in reg if h["id"] == "H53")[field] = value
            with (
                closing(sqlite3.connect(":memory:")) as conn,
                self.assertRaisesRegex(ValueError, "Portée de validation"),
            ):
                populate(conn, {**self.data, "registry": reg})
        for field, value in (("start", "1975-01"), ("end", "1995-12"), ("extra", True)):
            book = [dict(r) for r in self.data["series"]]
            next(r for r in book if r["key"] == "h53-early-base")[field] = value
            with (
                closing(sqlite3.connect(":memory:")) as conn,
                self.assertRaisesRegex(ValueError, "période du test"),
            ):
                populate(conn, {**self.data, "series": book})

    def test_no_invented_or_stale_records(self):
        bad = [dict(s) for s in self.data["registry"]]
        bad[0]["status"] = "reussie"
        with (
            closing(sqlite3.connect(":memory:")) as conn,
            self.assertRaisesRegex(ValueError, "divergent"),
        ):
            populate(conn, {**self.data, "registry": bad})
        row = next(r for r in self.data["series"] if r["key"] == "h51-base")
        with (
            closing(sqlite3.connect(":memory:")) as conn,
            self.assertRaisesRegex(ValueError, "calendrier"),
        ):
            add_account(conn, indices(self.data["sp"]), row, "2018-13", "2024-12", [])
        journal = dict(self.data["public"])
        journal["H47"] = [list(journal["H47"][0])]
        journal["H47"][0][3] = journal["H47"][0][0]
        with self.assertRaisesRegex(ValueError, "tardif"):
            add_journal(None, journal)


if __name__ == "__main__":
    unittest.main()
