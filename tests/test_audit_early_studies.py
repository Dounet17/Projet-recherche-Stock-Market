"""Cas fictifs pour la relecture. Aucun fichier de marché n'est ouvert."""

import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "reports"))
import audit_early_studies as audit


class CalendrierAvis(unittest.TestCase):
    def setUp(self):
        self.full = pd.to_datetime(
            [
                "2017-10-17",
                "2017-12-27",
                "2017-12-28",
                "2017-12-29",
                "2018-01-02",
                "2018-01-03",
                "2018-01-04",
                "2018-01-05",
            ]
        )
        self.short = self.full[-4:]

    def flags(self, schedule, publication, offsets=(-2, -1)):
        return audit.announced_in_window(
            schedule, [17], pd.to_datetime([publication]), [17] * 4, self.short, offsets
        )

    def test_effet_de_bord_h11_a3(self):
        # Le moteur archivé réduit le calendrier avant de chercher les dates.
        # Un dépôt d'octobre se retrouve le 2 janvier, jour 0 du calendrier.
        np.testing.assert_array_equal(self.flags(self.short, "2017-10-17"), [False, True, True, False])
        np.testing.assert_array_equal(self.flags(self.full, "2017-10-17"), [False] * 4)

    def test_effet_de_bord_h11_a1_a2(self):
        offsets = (-2, -1, 0, 1)
        np.testing.assert_array_equal(self.flags(self.short, "2017-10-17", offsets), [True, True, True, False])
        np.testing.assert_array_equal(self.flags(self.full, "2017-10-17", offsets), [False] * 4)

    def test_seances_precedentes_legitimes(self):
        np.testing.assert_array_equal(self.flags(self.full, "2017-12-29"), [True, True, False, False])
        np.testing.assert_array_equal(self.flags(self.full, "2017-12-28"), [True, False, False, False])
        np.testing.assert_array_equal(self.flags(self.full, "2018-01-02"), [False, True, True, False])
        np.testing.assert_array_equal(self.flags(self.full, "2018-01-01"), [False, True, True, False])

    def test_societes_distinctes(self):
        mask = audit.announced_in_window(
            self.full,
            [17, 17],
            pd.to_datetime(["2018-01-02"] * 2),
            [17, 21],
            pd.to_datetime(["2018-01-03"] * 2),
            (-2, -1),
        )
        np.testing.assert_array_equal(mask, [True, False])

    def test_dates_absentes_refusees(self):
        with self.assertRaises(ValueError):
            self.flags(self.short[:3], "2018-01-02")
        with self.assertRaises(ValueError):
            self.flags(self.short[::-1], "2018-01-02")


class LectureComptable(unittest.TestCase):
    def setUp(self):
        self.days = pd.bdate_range("2018-01-02", periods=502)
        self.open = np.full((502, 2), 100.0)
        self.close = self.open.copy()
        self.fees = np.full_like(self.open, 0.01)
        self.withdrawal = np.full(2, np.nan)

    def book(self, selected):
        return audit.read_monthly_account(
            self.days, self.open, self.close, self.fees, self.withdrawal, {self.days[0]: selected}
        )

    def test_achat_le_lendemain_et_vente_finale(self):
        self.open[0] = 1
        self.open[2:, 0] *= 2
        series, (charges, forced, _, _, _, _) = self.book([0])
        self.assertEqual(series[0], 10000)
        self.assertEqual(series[1], 19800)
        self.assertEqual(series[-1], 19602)
        self.assertEqual(charges, 298)
        self.assertEqual(forced, 0)

    def test_ordre_bloque_non_reporte(self):
        self.open[1, 0] = np.nan
        self.open[2:, 0] *= 100
        series, (charges, _, _, blocked, _, _) = self.book([0])
        self.assertEqual(charges, 0)
        self.assertEqual(blocked, 1)
        np.testing.assert_array_equal(series, 10000)

    def test_sortie_a_decote_sans_vente_supplementaire(self):
        self.close[2, 0] = 80
        self.close[3:, 0] = np.nan
        self.open[3:, 0] = np.nan
        self.withdrawal[0] = -0.25
        series, (charges, forced, _, _, stale, _) = self.book([0])
        self.assertEqual(forced, 1)
        self.assertEqual(charges, 100)
        self.assertEqual(series[1], 9900)
        np.testing.assert_array_equal(series[2:], 5940)
        self.assertFalse(stale.any())

    def test_trace_distincte_pour_retrait_et_ordre_sans_cours(self):
        events = []
        self.open[1, 1] = np.nan
        self.close[2:, 0] = np.nan
        self.withdrawal[0] = -1.0
        series, _ = audit.read_monthly_account(
            self.days, self.open, self.close, self.fees, self.withdrawal, {self.days[0]: [0, 1]}, events=events
        )
        self.assertEqual(len(events), 2)
        blocked, paid = events
        self.assertEqual(blocked[1:3], (1, "achat empêché"))
        self.assertTrue(np.isnan(blocked[5]))
        self.assertEqual(blocked[6], 0)
        self.assertEqual(paid[1:3], (0, "retrait à la dernière clôture"))
        self.assertEqual(paid[-1], 0.0)
        self.assertEqual(series[-1], 4975.0)

    def test_part_de_frais_imputee_sur_une_ligne_sans_cours(self):
        events = []
        self.open[1, 0] = np.nan
        # La première ligne investit la moitié et la seconde reste en espèces.
        # La vente impossible conserve le poids de la première. La moitié des
        # frais de l'achat suivant est donc imputée à cette position figée.
        self.open[0, 1] = np.nan
        audit.read_monthly_account(
            self.days,
            self.open,
            self.close,
            self.fees,
            self.withdrawal,
            {self.days[0]: [1]},
            initial=[0, 1],
            events=events,
        )
        self.assertEqual(events[1][1:3], (0, "vente empêchée"))
        self.assertAlmostEqual(events[1][3], 4975.0)
        self.assertAlmostEqual(events[1][6], 4975 * 0.01 / 2)

    def test_liquidation_imputee_sur_derniere_marque(self):
        self.open[-2, 1] = 50
        self.open[-1, 1] = np.nan
        series, (charges, _, _, _, stale, value) = self.book([1])
        self.assertEqual(charges, 149.5)
        self.assertEqual(series[-1], 4900.5)
        np.testing.assert_array_equal(stale, [False, True])
        np.testing.assert_array_equal(value, [4900.5])

    def test_doublon_refuse(self):
        with self.assertRaises(ValueError):
            self.book([1, 1])


class AppariementCatalogue(unittest.TestCase):
    """Dates et montants fictifs. L'identifiant numérique d'un compte peut changer."""

    def setUp(self):
        stub = audit.Audit.__new__(audit.Audit)
        path = audit.LAB / "trials/exemple.csv"
        common = {
            "hypothese_id": "H04",
            "debut": "2024-11",
            "fin": "2024-12",
            "source": audit.relative(path),
            "initial": 10_000.0,
            "sp500": 10_200.0,
            "type": "courbe",
        }
        stub.accounts = [
            dict(common, compte_id="r901", nom="Autre", final=9_500.0),
            dict(common, compte_id="r17", nom="Exemple", final=10_400.0),
        ]
        stub.months = {
            "r17": [
                {"mois": "2024-10", "capital": 10000.0},
                {"mois": "2024-11", "capital": 10500.0},
                {"mois": "2024-12", "capital": 10400.0},
            ]
        }
        stub.years = {
            "r17": [
                {
                    "an": 2024,
                    "complete": 0,
                    "capital_debut": 10000.0,
                    "capital_fin": 10400.0,
                    "rendement_pct": 4.0,
                    "sp500_pct": 2.0,
                }
            ]
        }
        stub.pending = {"r901", "r17"}
        stub.totals = []
        stub.sp = pd.Series({"2024-10": 100.0, "2024-12": 102.0})
        self.stub, self.path = stub, path

    def relire(self):
        with patch.object(audit, "source", return_value=self.path):
            self.stub.account(
                "H04",
                self.path,
                name="Exemple",
                calendar=["2024-11-01", "2024-11-29", "2024-12-31"],
                values=[10300.0, 10500.0, 10400.0],
            )

    def test_identite_independante_du_numero_et_de_lordre(self):
        self.relire()
        self.assertEqual(self.stub.pending, {"r901"})
        self.assertEqual(self.stub.totals[0]["chiffres"], 3)
        self.assertEqual(self.stub.totals[0]["ecart_max_usd"], 0)

    def test_ambiguite_de_nom_refusee(self):
        self.stub.accounts[0]["nom"] = "Exemple"
        with self.assertRaisesRegex(ValueError, "Appariement ambigu"):
            self.relire()

    def test_mois_intermediaire_different_malgre_meme_solde_final(self):
        self.stub.months["r17"][1]["capital"] += 0.01
        with self.assertRaisesRegex(AssertionError, "Trajectoire"):
            self.relire()

    def test_annee_partielle_indiquee_complete(self):
        self.stub.years["r17"][0]["complete"] = 1
        with self.assertRaisesRegex(ValueError, "Année"):
            self.relire()


class GardeFous(unittest.TestCase):
    def test_refus_chemins_hors_perimetre(self):
        for fake in (audit.ROOT / "autre", audit.LAB / "trials/../exemple", audit.LAB / "trials/2025.csv"):
            with self.subTest(path=fake), self.assertRaises(ValueError):
                audit.safe_path(fake)

    def test_refus_dates_manquantes_ou_tardives(self):
        for values in (["2025-01-01"], ["2018-01-02", None], ["2024-12-31", "2024-12-31"]):
            with self.subTest(values=values), self.assertRaises(ValueError):
                audit.dates(values, ordered=True)

    def test_caches_mixtes_proteges_avant_ouverture(self):
        forbidden = AssertionError("Une lecture non filtrée aurait eu lieu")
        with (
            patch.object(audit, "_inputs", set()),
            patch.object(audit, "filtered_hash", {}),
            patch.object(pd, "read_parquet", side_effect=forbidden),
            patch.object(Path, "open", side_effect=forbidden),
        ):
            for value in audit.LIMITED:
                for path in (value, str(value)):
                    for reader in (audit.digest, audit.table, audit.document):
                        with self.subTest(path=path, lecteur=reader.__name__), self.assertRaises(ValueError):
                            reader(path)

    def test_h25_projection_de_la_seule_heure_et_bornes(self):
        sessions = pd.to_datetime(["2021-12-29", "2021-12-30", "2024-12-27"])
        times = sessions.tz_localize("UTC") + pd.Timedelta(hours=21)
        calendar = pd.DataFrame({"close": times}, index=sessions)
        sec = pd.Timedelta(seconds=1)
        stamps = [times[0], times[0] + sec, times[1], times[1] + sec, times[2], times[2] + sec]
        fixture = audit.ds.dataset(audit.pa.table({"ts_utc": stamps, "champ_exclu": [0] * len(stamps)}))
        with (
            patch.object(audit, "source", return_value="exemple"),
            patch.object(audit.ds, "dataset", return_value=fixture),
            patch.object(audit, "filtered_hash", {}),
        ):
            result = audit.posts_for_night(calendar, sessions[1:])
            np.testing.assert_array_equal(result, [2, 2])
            self.assertEqual(list(audit.filtered_hash), [audit.MUSK_TIMES])

    def test_correction_holm(self):
        np.testing.assert_allclose(audit.holm([0.019, 0.01, 0.65, 0.92]), [0.057, 0.04, 1, 1])
        np.testing.assert_allclose(audit.holm([0.01, 0.01, 0.012]), [0.03, 0.03, 0.03])

    def test_perte_du_premier_jour(self):
        values = audit.equity([-0.5, 0.2])
        np.testing.assert_allclose(values, [5000, 6000])
        self.assertAlmostEqual(audit.drawdown(values), -0.5)
        with self.assertRaises(ValueError):
            audit.equity([0.1, np.nan])

    def test_verrou_h03_impose_les_predicats_avant_la_lecture(self):
        requests = []

        def fake(path, **params):
            requests.append((path, params))
            return pd.DataFrame([["2024-12-31", "TEST", 10, 10, 1, 10, 10]], columns=params["columns"]).assign(
                date=pd.Timestamp("2024-12-31")
            )

        projected = audit.bounded_h03_reader(fake, Path("exemple"))
        with self.assertRaises(ValueError):
            projected(Path("ailleurs"))
        self.assertEqual(len(requests), 0)
        frame = projected(Path("exemple"))
        self.assertEqual(len(frame), 1)
        self.assertEqual(requests[0][1]["engine"], "pyarrow")
        self.assertEqual(
            requests[0][1]["filters"],
            [("date", ">=", pd.Timestamp("2016-01-04")), ("date", "<=", pd.Timestamp("2024-12-31"))],
        )

        def late(path, **params):
            return fake(path, **params).assign(date=pd.Timestamp("2025-01-01"))

        with self.assertRaises(ValueError):
            audit.bounded_h03_reader(late, Path("exemple"))(Path("exemple"))

    def test_compte_h03_derive_des_quantites(self):
        prices = np.array([[10.0, 10.0], [20.0, 10.0], [30.0, 10.0], [30.0, 10.0]])
        schedule = np.array([[0.5, 0.5], [np.nan, np.nan], [0.0, 1.0]])
        net, turn, _, paid = audit.h03_account(prices, schedule, 0.01, np.ones(4))
        # 100 USD au départ, 1,5 % de 19 800 USD pour la rotation,
        # puis 1 % des 19 503 USD restants.
        self.assertAlmostEqual(paid, 100 + 297 + 195.03)
        self.assertAlmostEqual(turn, (1 + 1.5 + 1) * 252 / 3)
        np.testing.assert_allclose(audit.equity(net), [14850.0, 19800.0, 19307.97])

    def test_arbre_egalite_valeur_manquante_et_residu(self):
        nodes = np.zeros(
            3,
            dtype=[
                ("feature", int),
                ("left_nan", int),
                ("split", float),
                ("leaf", int),
                ("left", int),
                ("right", int),
                ("value", float),
            ],
        )
        nodes[0] = (0, 0, 0, 0, 1, 2, 0)
        nodes["leaf"][1:] = 1
        nodes["value"][1:] = [-0.1, 0.1]
        data = np.asarray([[-1.0, 0.0, np.finfo(float).eps, 1.0, np.nan]], dtype="float32")
        scores = audit.collect_model_scores(0.5, [nodes], data)
        np.testing.assert_allclose(scores, [0.4, 0.4, 0.6, 0.6, 0.6])

    def test_inversion_etat_du_compte(self):
        changes = np.array([0.02, -0.04, 0.02, 0.08])
        positions = np.array([True, False, True, True])
        net, _, _ = audit.social_account(changes, 0.0, positions, 0.0005)
        np.testing.assert_array_equal(audit.infer_binary_path(net, changes, 0.0005), positions)
        with self.assertRaises(ValueError):
            audit.infer_binary_path([0.03], [0.01], 0.0005)

    def test_annees_et_dates_limites(self):
        with self.assertRaises(ValueError):
            audit.dates(["2015-12-31"])
        self.assertEqual(audit.dates(["2024-12-31"])[0], pd.Timestamp("2024-12-31"))

    def test_moments_ponderes_reconstituent_la_regression(self):
        benchmark = np.array([0.03, -0.01, -0.02, 0.04])[:, None]
        strategy = 1.5 * benchmark + 0.001
        weights = np.array([[0.25, 0.25, 0.25, 0.25], [0.0, 0.5, 0.25, 0.25]])
        stats = audit.paired_h03_statistics(strategy, benchmark, weights)
        np.testing.assert_allclose(stats["beta"], [1.5])
        np.testing.assert_allclose(stats["annual_alpha"], np.full((3, 1), 0.252))
        p = audit.rw_log(np.zeros((4, 1)), np.zeros((2, 1)))
        np.testing.assert_allclose(p, 1)

    def test_scores_probabilistes_ex_aequo(self):
        s = audit.binary_scores(np.array([1, 0, 1, 0]), np.array([0.2, 0.2, 0.3, 0.3]))
        self.assertAlmostEqual(s["auc"], 0.5)
        self.assertAlmostEqual(s["brier"], (0.8**2 + 0.2**2 + 0.7**2 + 0.3**2) / 4)
        self.assertEqual(s["accuracy"], 0.5)


if __name__ == "__main__":
    unittest.main()
