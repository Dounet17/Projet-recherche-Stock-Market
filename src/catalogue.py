"""Catalogue des résultats déjà mesurés. Lecture SQLite indépendante des moteurs."""

import math
import sqlite3
from pathlib import Path

DEFAULT = Path(__file__).resolve().parents[1] / "web/hypotheses.sqlite"


class Catalogue:
    """La consultation ouvre exclusivement une base existante en lecture seule."""

    def __init__(self, path=DEFAULT):
        self.db = sqlite3.connect(Path(path).resolve().as_uri() + "?mode=ro", uri=True)
        self.db.row_factory = sqlite3.Row
        if self.db.execute("PRAGMA user_version").fetchone()[0] != 1:
            self.db.close()
            raise ValueError("Format de catalogue incompatible")

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.db.close()

    def fiches(self):
        return [
            dict(row) for row in self.db.execute("SELECT * FROM hypothese ORDER BY id")
        ]

    def fiche(self, code):
        row = self.db.execute("SELECT * FROM hypothese WHERE id=?", (code,)).fetchone()
        if row is None:
            raise KeyError(code)
        return {
            **dict(row),
            "verification": self.verification(code),
            "comptes": self.comptes(code),
            "mesures": [
                dict(r)
                for r in self.db.execute(
                    "SELECT * FROM mesure WHERE hypothese_id=? ORDER BY rang", (code,)
                )
            ],
        }

    def verification(self, code):
        """Portée et limite du dernier rapprochement publié, distinct du verdict."""
        row = self.db.execute(
            """SELECT * FROM verification LEFT JOIN chronologie USING(hypothese_id)
               WHERE hypothese_id=?""",
            (code,),
        ).fetchone()
        return dict(row) if row is not None else None

    def comparaison_spy(self):
        """Capital théorique issu des rendements officiels réinvestis, avant impôts."""
        yearly = [
            dict(r) for r in self.db.execute("SELECT * FROM rendement_spy ORDER BY an")
        ]
        if [r["an"] for r in yearly] != list(range(2018, 2025)):
            raise ValueError("Série annuelle SPY incomplète")

        def growth(delta):
            return 10000 * math.prod(
                1 + (r["hausse_pct"] + delta) / 100 for r in yearly
            )

        return {
            "debut": "2018-01",
            "fin": "2024-12",
            "annuel": yearly,
            "capital": growth(0),
            "bas": growth(-0.005),
            "haut": growth(0.005),
        }

    def diagnostics(self, compte):
        """Contrôles rattachés au compte exact, sans les étendre aux autres périodes."""

        def table(query):
            return [dict(row) for row in self.db.execute(query, (compte,))]

        return {
            "relecture_compte": next(
                iter(table("SELECT * FROM relecture_compte WHERE compte_id=?")), None
            ),
            "contribution_rotation": table(
                "SELECT * FROM contribution_rotation WHERE compte_id=? ORDER BY an"
            ),
            "segment_rotation": table(
                "SELECT * FROM segment_rotation WHERE compte_id=? ORDER BY debut"
            ),
            "ecarts_cotation": table(
                "SELECT * FROM ecart_cotation WHERE compte_id=? ORDER BY date,symbole"
            ),
            "temoins": table(
                "SELECT * FROM comparaison_passive WHERE compte_id=? ORDER BY reference"
            ),
            "temoins_annuels": table(
                "SELECT * FROM comparaison_passive_an WHERE compte_id=? ORDER BY an,reference"
            ),
            "temoins_blocs": table(
                "SELECT * FROM comparaison_passive_bloc WHERE compte_id=? ORDER BY bloc_mois,reference"
            ),
            "groupes_aleatoires": table(
                "SELECT * FROM groupe_aleatoire WHERE compte_id=? ORDER BY cas DESC"
            ),
            "financement": next(
                iter(table("SELECT * FROM financement WHERE compte_id=?")), None
            ),
            "quantites": table(
                "SELECT * FROM quantite_implicite WHERE compte_id=? ORDER BY nature"
            ),
            "tresorerie": next(
                iter(table("SELECT * FROM tresorerie WHERE compte_id=?")), None
            ),
            "droits": table(
                "SELECT * FROM droit WHERE compte_id=? ORDER BY detachement,symbole"
            ),
            "indices_historiques": table("""SELECT * FROM indice_historique WHERE compte_id=?
                                           ORDER BY reference='archive' DESC, length(reference),reference"""),
            "sensibilite_indice": table("""SELECT * FROM sensibilite_indice WHERE compte_id=?
                                            ORDER BY bloc,length(reference),reference"""),
            "diagnostic": table(
                "SELECT * FROM diagnostic WHERE compte_id=? ORDER BY reference DESC,bloc_mois"
            ),
            "probabilite": table(
                "SELECT * FROM probabilite WHERE compte_id=? ORDER BY reference DESC,bloc"
            ),
            "attribution": table(
                "SELECT * FROM attribution WHERE compte_id=? ORDER BY contribution_usd DESC,poste"
            ),
            "contribution_annuelle": table(
                "SELECT * FROM contribution_annuelle WHERE compte_id=? ORDER BY an"
            ),
        }

    def comptes(self, code, *, principaux=False):
        rows = self.db.execute(
            """
            SELECT * FROM comparaison WHERE hypothese_id=? AND (principal=1 OR ?=0)
            ORDER BY principal DESC, serie, debut, fin DESC
            """,
            (code, int(principaux)),
        )
        return [dict(r) for r in rows]

    def annuel(self, compte):
        rows = self.db.execute(
            "SELECT * FROM annee WHERE compte_id=? ORDER BY an", (compte,)
        )
        return [dict(r) for r in rows]

    def soldes(self, compte):
        rows = self.db.execute(
            "SELECT mois, capital FROM solde WHERE compte_id=? ORDER BY mois", (compte,)
        )
        return [dict(r) for r in rows]

    def journal(self, code, mois=None):
        """Une ligne par titre classé, avec sa source publique et son rang initial."""
        return [
            dict(r)
            for r in self.db.execute(
                """SELECT * FROM journal WHERE hypothese_id=?
               AND (? IS NULL OR substr(signal,1,7)=?) ORDER BY signal,classement""",
                (code, mois, mois),
            )
        ]

    def situations(self, code, mois=None, *, scenario="base"):
        """Positions et droits acquis à la décision, avant tout ordre du mois."""
        return [
            dict(r)
            for r in self.db.execute(
                """SELECT * FROM situation_choix WHERE hypothese_id=? AND serie=?
                   AND (? IS NULL OR substr(signal,1,7)=?) ORDER BY signal""",
                (code, code.lower() + "-" + scenario, mois, mois),
            )
        ]

    def ordres(self, code, mois=None, *, scenario="base"):
        """Les liquidations finales sans signal sont incluses au mois de leur exécution."""
        if code == "H51" and scenario == "no_income":
            scenario = "base"
        return [
            dict(r)
            for r in self.db.execute(
                """SELECT o.*,r.reglement_estime,r.vente_reglee_depuis,r.horodatage_ny,r.place,r.volume,r.part_pct,
                         r.marge_limite_centimes,r.ecart_limite_pct
                     FROM ordre o LEFT JOIN reglement r ON r.ordre_id=o.id
                     WHERE o.hypothese_id=? AND o.serie=?
               AND (? IS NULL OR substr(coalesce(signal,execution),1,7)=?) ORDER BY execution,id""",
                (code, code.lower() + "-" + scenario, mois, mois),
            )
        ]
