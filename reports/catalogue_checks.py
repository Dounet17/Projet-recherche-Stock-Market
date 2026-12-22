"""Importer l'audit daté dans la base de lecture, sans recalculer une stratégie."""

import csv
import hashlib
import json
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AUDIT = ROOT / "reports/lab_2026-11/controle_2026-12-21"
REVIEW = "2026-12-21"
SECTIONS = {
    "anciennes": range(1, 30),
    "placements": range(32, 46),
    "rotations": range(46, 56),
}
RECENT = ("2018-01", "2024-12")


def rows(path):
    with path.open(newline="") as stream:
        yield from csv.DictReader(stream)


def finite(value):
    x = float(value)
    if not math.isfinite(x):
        raise ValueError(f"Mesure non finie {value}")
    return x


def close(x, y, field, tol=1e-6):
    if not math.isclose(x, y, abs_tol=tol, rel_tol=0):
        raise ValueError(f"Contrôle divergent pour {field} ({x} et {y})")


def add_cards(db, path=AUDIT):
    for folder, studies in SECTIONS.items():
        seen = set()
        for row in rows(path / folder / "fiches.csv"):
            code = row["id"]
            source = Path(row["source"])
            if (
                not row["controle"].strip()
                or not row["limite"].strip()
                or not source.parts
                or source.parts[0] not in {"reports", "data", "web", "src"}
                or ".." in source.parts
                or code in seen
            ):
                raise ValueError(f"Fiche absente ou incohérente {code}")
            seen.add(code)
            report = (AUDIT / folder / "RELECTURE.md").relative_to(ROOT)
            db.execute(
                "INSERT INTO verification VALUES(?,?,?,?,?,?,?)",
                (
                    code,
                    REVIEW,
                    row["niveau"],
                    row["controle"],
                    row["limite"],
                    str(source),
                    str(report),
                ),
            )
        if seen != {f"H{n:02}" for n in studies}:
            raise ValueError(f"Relecture incomplète {folder}")


def account(db, key, dates=RECENT):
    match = db.execute(
        """
        SELECT compte_id,hypothese_id,final,sp500 FROM comparaison
        WHERE serie=? AND debut=? AND fin=? AND type='courbe'
        """,
        (key, *dates),
    ).fetchone()
    if match is None:
        raise ValueError(f"Compte archivé absent {key} {dates}")
    return match


def check_returns(db, targets, path):
    """Empreinte des montants et des mois. Aucune dépendance aux arrondis de log() du processeur."""
    market = [
        tuple(r)
        for r in db.execute("""
        SELECT mois,niveau FROM indice WHERE nom='monthly'
        AND mois BETWEEN '2017-12' AND '2024-12' ORDER BY mois""")
    ]
    curves = {}
    for key, cid in targets.items():
        levels = [
            tuple(r)
            for r in db.execute(
                "SELECT mois,capital FROM solde WHERE compte_id=? ORDER BY mois", (cid,)
            )
        ]
        if len(levels) != 85 or min(v for _, v in levels) <= 0 or levels[0][1] != 10000:
            raise ValueError(f"Origine ou trajectoire modifiée {key}")
        curves[key] = levels
    amount_bytes = json.dumps(
        [market, curves], sort_keys=True, allow_nan=False, separators=(",", ":")
    ).encode()
    if (
        hashlib.sha256(amount_bytes).hexdigest()
        != (path / "selection/niveaux.sha256").read_text().strip()
    ):
        raise ValueError("Écarts mensuels différents de ceux du diagnostic")


def add_diagnostics(db, path=AUDIT):
    meta = json.loads((path / "selection/controle.json").read_text())
    if (meta["comptes"], meta["etudes"], meta["tirages"], meta["points"]) != (
        528,
        33,
        49999,
        84,
    ):
        raise ValueError("Périmètre du diagnostic modifié")
    target = {}
    base = account(db, "h51-base")[2]
    for r in rows(path / "selection/blocs.csv"):
        pair = r["serie"] == "h51-delay-sur-base"
        key = "h51-delay" if pair else r["serie"]
        cid, study, total, sp = account(db, key)
        if study != r["id"]:
            raise ValueError(f"Étude incohérente {key}")
        ref = base if pair else sp
        close(finite(r["capital"]), total, key)
        close(finite(r["reference"]), ref, key)
        mean = finite(r["moyenne_log_annuelle_pct"])
        close(mean, 100 * math.log(total / ref) / 7, key)
        close(mean, finite(r["erreur_type_pct"]) * finite(r["score"]), key)
        if not pair:
            target[key] = cid
        db.execute(
            "INSERT INTO diagnostic VALUES(?,?,?,?,?,?,?,?,?,?)",
            (
                cid,
                "base" if pair else "sp500",
                int(r["bloc_mois"]),
                mean,
                finite(r["borne_basse_pct"]),
                finite(r["borne_haute_pct"]),
                finite(r["erreur_type_pct"]),
                finite(r["score"]),
                finite(r["p_seule"]),
                finite(r["p_maximum"]) if r["p_maximum"] else None,
            ),
        )
    if (
        len(target) != 528
        or db.execute("SELECT COUNT(*) FROM diagnostic").fetchone()[0] != 1587
    ):
        raise ValueError("Diagnostic incomplet")
    check_returns(db, target, path)


def add_probabilities(db, path=AUDIT):
    windows = {
        "historical": ("1972-01", "1996-12"),
        "post": ("1997-01", "2024-12"),
        "full": ("1972-01", "2024-12"),
    }
    for r in rows(path / "rotations/bornes.csv"):
        h, period, ref = r["id"], r["periode"], r["reference"]
        monthly = h == "H51"
        dates = RECENT if monthly else windows[period]
        if monthly:
            key = "h51-" + period
        else:
            key = "h55-base" if h == "H55" else h.lower() + "-early-base"
        cid, study, _, _ = account(db, key, dates)
        block = int(r["bloc"])
        prob = finite(r["p_49999"])
        if study != h or int(r["observations"]) != (
            84 if monthly else int(dates[1][:4]) - int(dates[0][:4]) + 1
        ):
            raise ValueError(f"Période incohérente {key}")
        if monthly:
            point = db.execute(
                "SELECT p_seule FROM diagnostic WHERE compte_id=? AND reference=? AND bloc_mois=?",
                (cid, ref, block),
            ).fetchone()
            if not point:
                raise ValueError(f"Diagnostic absent {key}")
            close(prob, point[0], key)
        bounds = [finite(r[k]) if r[k] else None for k in ("holm3_min", "holm3_max")]
        if (bounds[0] is not None) != (period == "historical"):
            raise ValueError("Correction sur une autre famille")
        db.execute(
            "INSERT INTO probabilite VALUES(?,?,?,?,?,?,?,?,?)",
            (
                cid,
                ref,
                "mois" if monthly else "ans",
                block,
                prob,
                finite(r["p_min"]),
                finite(r["p_max"]),
                *bounds,
            ),
        )
    if db.execute("SELECT COUNT(*) FROM probabilite").fetchone()[0] != 42:
        raise ValueError("Comparaisons manquantes")


def add_contributions(db, path=AUDIT):
    amounts = {}
    for r in rows(path / "rotations/attribution_h51.csv"):
        cid, _, total, ref = account(db, "h51-" + r["cas"])
        amounts[cid] = total - ref
        db.execute(
            "INSERT INTO attribution VALUES(?,?,?,?)",
            (
                cid,
                r["poste"],
                int(r["intervalles"]) if r["intervalles"] else None,
                finite(r["contribution_usd"]),
            ),
        )
    if len(amounts) != 7:
        raise ValueError("Attribution incomplète")
    for r in rows(path / "rotations/annees_h51.csv"):
        key = "h51-" + r["cas"]
        cid, _, _, sp = account(db, key)
        year = int(r["annee"])
        row = db.execute(
            "SELECT rendement_pct,sp500_pct,capital_fin,capital_debut FROM annee WHERE compte_id=? AND an=?",
            (cid, year),
        ).fetchone()
        if row is None or cid not in amounts:
            raise ValueError(f"Année inconnue {key} {year}")
        close(finite(r["taux_compte"]) * 100, row[0], key)
        close(finite(r["taux_indice"]) * 100, row[1], key)
        close(finite(r["capital"]), row[2], key)
        value = finite(r["contribution_usd"])
        close(
            value,
            sp * (row[2] - row[3] * (1 + row[1] / 100)) / finite(r["indice"]),
            key,
            tol=0.00001,
        )
        db.execute(
            "INSERT INTO contribution_annuelle VALUES(?,?,?)", (cid, year, value)
        )
    for cid, gap in amounts.items():
        for table in ("attribution", "contribution_annuelle"):
            n, total = db.execute(
                f"SELECT COUNT(*),sum(contribution_usd) FROM {table} WHERE compte_id=?",
                (cid,),
            ).fetchone()
            if not n or (table == "contribution_annuelle" and n != 7):
                raise ValueError(f"Contributions manquantes {cid}")
            close(gap, total, table)


def add_history(db, path=AUDIT):
    fields = (
        "inscription",
        "premier_protocole",
        "gel_registre",
        "protocole_avant",
        "premier_resultat",
        "premiere_archive",
    )
    for r in rows(path / "chronologie/registre.csv"):
        refs = [r[k] or None for k in fields]
        if any(v and not re.fullmatch("[a-f0-9]{12}", v) for v in refs):
            raise ValueError("Révision de protocole invalide")
        if r["inspiration_declaree"] not in ("oui", "non"):
            raise ValueError("Origine des idées absente")
        db.execute(
            "INSERT INTO chronologie VALUES(?,?,?,?,?,?,?,?,?,?,?)",
            (
                r["id"],
                r["niveau"],
                *refs,
                r["version_au_resultat"],
                int(r["document_modifie_ensuite"]),
                int(r["inspiration_declaree"] == "oui"),
            ),
        )


def add_cash(db, path=AUDIT):
    folder = path / "reglements"
    for r in rows(folder / "ordres.csv"):
        key = "h51-" + r["cas"]
        day = r["execution"]
        matches = db.execute(
            """SELECT id,sens,symbole,quantite,prix,frais,avant,apres,preparation,limite
             FROM ordre WHERE serie=? AND execution=?""",
            (key, day),
        ).fetchall()
        if len(matches) != 1:
            raise ValueError(f"Ordre absent ou ambigu {key} {day}")
        oid, side, symbol, qty, price, fee, before, after, prep, limit = matches[0]
        if (side, symbol, qty, prep) != (
            {"buy": "achat", "sale": "vente"}[r["sens"]],
            r["symbole"],
            int(r["quantite"]),
            r["preparation"],
        ):
            raise ValueError(f"Ordre modifié {key} {day}")
        for field, v in [
            ("prix_usd", price),
            ("frais_centimes", fee * 100),
            ("solde_centimes", before * 100),
            ("mouvement_centimes", (after - before) * 100),
            ("part_pct", 100 * qty / int(r["volume"])),
        ]:
            close(finite(r[field]), v, field)
        settlement = (
            None if r["reglement_estime"] == "après période" else r["reglement_estime"]
        )
        first = r["vente_reglee_depuis"] or None
        if (
            (first and first > prep)
            or (settlement and settlement <= day)
            or (settlement is None) != (day == "2024-12-31")
        ):
            raise ValueError("Délai de règlement incohérent")
        margin = int(r["marge_limite_centimes"]) if r["marge_limite_centimes"] else None
        gap = finite(r["ecart_limite_pct"]) if r["ecart_limite_pct"] else None
        if (margin is None) != (side == "vente") or (gap is None) != (limit is None):
            raise ValueError("Marge au prix plafond absente ou superflue")
        if gap is not None:
            close(gap, 100 * (1 - price / limit), "écart à la limite")
        db.execute(
            "INSERT INTO reglement VALUES(?,?,?,?,?,?,?,?,?)",
            (
                oid,
                settlement,
                first,
                r["horodatage_ny"],
                r["place"],
                int(r["volume"]),
                finite(r["part_pct"]),
                margin,
                gap,
            ),
        )
    announcements = {
        (r["symbol"], r["ex_date"]): r
        for f in (
            folder / "annonces.csv",
            AUDIT.parent / "retail/spy_distributions.csv",
        )
        for r in rows(f)
    }
    for r in rows(folder / "droits.csv"):
        symbol, day = r["symbole"], r["detachement"]
        receipt = announcements[symbol, day]
        if receipt["payable_date"] != r["paiement_prevu"] or not receipt[
            "source"
        ].startswith("https://"):
            raise ValueError("Détachement incompatible avec la pièce")
        close(finite(r["taux_usd"]), finite(receipt["rate"]), "distribution", 1e-10)
        cid = account(db, "h51-" + r["cas"])[0]
        db.execute(
            "INSERT INTO droit VALUES(?,?,?,?,?,?,?,?)",
            (
                cid,
                symbol,
                day,
                int(r["quantite_veille"]),
                finite(r["taux_usd"]),
                int(r["droit_centimes"]),
                r["paiement_prevu"],
                receipt["source"],
            ),
        )
    for r in rows(folder / "soldes.csv"):
        key = "h51-" + r["cas"]
        cid, _, total, _ = account(db, key)
        ledger = "h51-base" if key == "h51-no_income" else key
        parts = [
            int(r[f])
            for f in (
                "solde_hors_dividendes",
                "vente_a_recevoir",
                "dividendes_echus",
                "dividendes_a_recevoir",
            )
        ]
        entries, rebuy, margin, peak, small, latest = db.execute(
            """
            SELECT count(*), count(vente_reglee_depuis),min(marge_limite_centimes),max(part_pct),
                   sum(quantite<100),sum(CASE WHEN reglement_estime IS NULL THEN (apres-avant)*100 ELSE 0 END)
            FROM ordre o JOIN reglement ON o.id=ordre_id WHERE o.serie=?""",
            (ledger,),
        ).fetchone()
        rights, matured, owed = db.execute(
            """
            SELECT count(*), coalesce(sum(droit_centimes*(paiement_prevu<='2024-12-31')),0),
                   coalesce(sum(droit_centimes*(paiement_prevu>'2024-12-31')),0) FROM droit WHERE compte_id=?""",
            (cid,),
        ).fetchone()
        if (entries, rights, rebuy) != (
            int(r["ordres"]),
            int(r["droits"]),
            int(r["achats_apres_vente"]),
        ) or (parts[2:] != [matured, owed] or sum(parts) != int(r["valeur_centimes"])):
            raise ValueError(f"Inventaire incohérent {key}")
        close(latest, parts[1], key)
        close(total * 100, sum(parts), key)
        db.execute(
            "INSERT INTO tresorerie VALUES(?,?,?,?,?,?,?,?,?)",
            (cid, *parts, rebuy, margin, peak, small),
        )


def add_indices(db, path=AUDIT):
    for r in rows(path / "indice/publications.csv"):
        year = int(r["year"])
        if 2018 <= year <= 2024:
            if (
                r["spy_chart_pct"] != r["spy_prospectus_pct"]
                or not r["spy_prospectus_source"]
            ):
                raise ValueError("Deux lectures du rendement de SPY divergent")
            db.execute(
                "INSERT INTO rendement_spy VALUES(?,?,?)",
                (year, finite(r["spy_chart_pct"]), r["spy_prospectus_source"]),
            )
    for r in rows(path / "indice/cumuls.csv"):
        if int(r["years_total"]) - int(r["years_tail"]) != 25 or r[
            "tail_compatible"
        ] not in ("True", "False"):
            raise ValueError("Période ou contrôle des cumuls")
        db.execute(
            "INSERT INTO indice_cumule VALUES(?,?,?,?,?,?)",
            (
                int(r["year"]),
                r["source"],
                int(r["tail_compatible"] == "True"),
                finite(r["implied_usd"]),
                finite(r["low_usd"]),
                finite(r["high_usd"]),
            ),
        )
    for r in rows(path / "indice/comparaisons.csv"):
        key = {"H53": "h53-early-", "H55": "h55-"}[r["code"]] + r["case"]
        cid, _, final, ref = account(db, key, (r["first"] + "-01", r["last"] + "-12"))
        v, low, high = [finite(r[f]) for f in ("benchmark_usd", "low_usd", "high_usd")]
        close(final, finite(r["net_usd"]), key, 0.00006)
        close(final - v, finite(r["margin_usd"]), key, 0.00006)
        source = r["source_before_1997"]
        if source == "archive":
            # 1992–1996 est déjà couvert par le graphe mensuel. Le test H53
            # conserve la référence annuelle ancienne sur ses cinq tranches.
            published = db.execute(
                "SELECT reference_etude FROM compte WHERE id=?", (cid,)
            ).fetchone()[0]
            close(v, published if published is not None else ref, key, 0.00006)
        db.execute(
            "INSERT INTO indice_historique VALUES(?,?,?,?,?,?,?,?)",
            (
                cid,
                source,
                v,
                low,
                high,
                int(r["wins"]),
                int(r["wins_min"]),
                int(r["wins_max"]),
            ),
        )
    for r in rows(path / "rotations/sensibilite_indice.csv"):
        code = r["id"]
        period = r["periode"]
        key = "h55-base" if code == "H55" else code.lower() + "-early-base"
        cid, _, _, _ = account(
            db,
            key,
            {
                "full": ("1972-01", "2024-12"),
                "post": ("1997-01", "2024-12"),
                "historical": ("1972-01", "1996-12"),
            }[period],
        )
        vals = [
            finite(r[k]) if r[k] else None
            for k in (
                "p_imprime_min",
                "p_imprime_max",
                "p_arrondi_min",
                "p_arrondi_max",
                "holm3_imprime_min",
                "holm3_imprime_max",
                "holm3_arrondi_min",
                "holm3_arrondi_max",
            )
        ]
        if any((v is None) != (period != "historical") for v in vals[4:]):
            raise ValueError("Famille de l’étude différente")
        if code == "H53":
            value = db.execute(
                "SELECT valeur FROM indice_historique WHERE compte_id=? AND reference=?",
                (cid, r["indice"]),
            ).fetchone()
            if value is None:
                raise ValueError("Contre-épreuve absente")
            close(finite(r["solde_indice"]), value[0], key)
        db.execute(
            "INSERT INTO sensibilite_indice VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
            (cid, r["indice"], int(r["bloc"]), finite(r["solde_indice"]), *vals),
        )


def add_financing(db, path=AUDIT):
    folder = path / "financement"
    examples = {
        (r["id"], r["periode"]): r
        for r in rows(folder / "exemples.csv")
        if r["cas"] == "premier_besoin"
    }
    book = {}
    for r in rows(folder / "comptes.csv"):
        key = (
            r["id"].lower() + ("-early" if r["id"] in {"H52", "H53"} else "") + "-base"
        )
        ident = (r["id"], r["periode"])
        cid, _, _, _ = account(db, key, (r["debut"][:7], r["fin"][:7]))
        n = db.execute("SELECT ordres FROM compte WHERE id=?", (cid,)).fetchone()[0]
        if n != int(r["ecritures"]) - int(r["blocages"]):
            raise ValueError(f"Décompte des opérations {key}")
        book[ident] = (cid, r["debut"][:7])
        event = examples.pop(ident)
        if not r["debut"] <= event["date"] <= r["fin"]:
            raise ValueError(f"Exemple non apparié {key}")
        close(
            finite(r["part_meme_jour_pct"]),
            100 * finite(r["montant_meme_jour"]) / finite(r["cout_achats"]),
            key,
            0.0002,
        )
        db.execute(
            "INSERT INTO financement VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                cid,
                *(
                    int(r[k])
                    for k in (
                        "decisions",
                        "blocages",
                        "entrees",
                        "part_cloture",
                        "renforts",
                        "reductions",
                        "jours_achat",
                        "jours_vente_necessaire",
                    )
                ),
                finite(r["part_meme_jour_pct"]),
                event["date"],
                finite(event["besoin"]),
            ),
        )
    if examples:
        raise ValueError("Exemple isolé")
    for r in rows(folder / "quantites.csv"):
        cid, first = book["H55", r["periode"]]
        db.execute(
            "INSERT INTO quantite_implicite VALUES(?,?,?,?,?,?,?,?,?)",
            (
                cid,
                r["ordre"],
                max("2016-01", first),
                *(
                    int(r[k])
                    for k in (
                        "lignes",
                        "encheres",
                        "barres",
                        "moins_une_action",
                        "incompatibles_entiers",
                        "moins_demi_action",
                    )
                ),
            ),
        )
    for cid, n, subsets in db.execute("""
        SELECT compte_id,max(CASE WHEN nature='ensemble' THEN lignes END),
               sum(CASE WHEN nature IN ('entree','renfort','reduction','cession','final') THEN lignes END)
        FROM quantite_implicite GROUP BY compte_id"""):
        if not n or n != subsets:
            raise ValueError(f"Décompte des ordres en fractions {cid}")


def add_old_accounts(db, path=AUDIT):
    for r in rows(path / "anciennes/comptes.csv"):
        key = (r["id"], r["nom"], r["debut"], r["fin"])
        accounts = db.execute(
            """SELECT compte_id, final, sp500, source FROM comparaison WHERE
               hypothese_id=? AND nom=? AND debut=? AND fin=?""",
            key,
        ).fetchall()
        if len(accounts) != 1 or accounts[0][3] != r["source_site"]:
            raise ValueError(f"Provenance du compte {key}")
        cid, final, market, _ = accounts[0]
        close(finite(r["solde_site"]), final, key, 0.0001)
        close(finite(r["sp500"]), market, key, 0.001)
        error = finite(r["ecart_max_usd"])
        balance = finite(r["solde_calcule"])
        close(balance, finite(r["solde_site"]), key, error + 0.00000001)
        db.execute(
            "INSERT INTO relecture_compte VALUES(?,?,?,?,?,?)",
            (cid, r["niveau"], int(r["chiffres"]), balance, error, r["piece"]),
        )


def add_long_contributions(db, path=AUDIT):
    """Les tranches d'un portefeuille ne sont pas des redémarrages en espèces."""
    folder = path / "contributions"
    windows = {
        "H53": (1972, 1996),
        "H55": (1972, 2024),
        "H55_97": (1997, 2024),
        "H55_97_17": (1997, 2017),
        "H55_18": (2018, 2024),
    }
    ids = {
        key: account(
            db, "h53-early-base" if key == "H53" else "h55-base", (f"{a}-01", f"{b}-12")
        )
        for key, (a, b) in windows.items()
    }
    terms = ("brut_titres", "decotes", "frais", "indice", "avance")
    # Les archives web arrondissent les soldes de ces deux études à 4 décimales.
    for r in rows(folder / "annees.csv"):
        key, year = r["compte"], int(r["an"])
        cid, _, _, _ = ids[key]
        match = db.execute(
            "SELECT capital_fin,rendement_pct,sp500_pct FROM annee WHERE compte_id=? AND an=? AND complete",
            (cid, year),
        ).fetchone()
        if match is None:
            raise ValueError(f"Année absente {key} {year}")
        for field, v in zip(
            ("capital", "rendement_pct", "marche_pct"), match, strict=True
        ):
            close(
                finite(r[field]), v, field, 0.000051 if field == "capital" else 0.000001
            )
        values = [finite(r[k]) for k in terms]
        close(math.fsum(values[:-1]), values[-1], key, 1e-5)
        db.execute(
            "INSERT INTO contribution_rotation VALUES(?,?,?,?,?,?,?,?)",
            (cid, year, finite(r["reference"]), *values),
        )
    for key, (cid, _, total, ref) in ids.items():
        first, last = windows[key]
        year = first
        market = 10000.0
        balance = 10000.0
        gap = 0.0
        for yr, capital, index, perf, delta in db.execute(
            """SELECT an,capital_fin,reference,sp500_pct,avance FROM contribution_rotation
               JOIN annee USING(compte_id,an) WHERE compte_id=? ORDER BY an""",
            (cid,),
        ):
            if year != yr:
                raise ValueError(f"Trou dans les années de {key}")
            close(index, market * (1 + perf / 100), key, 0.000002)
            # L'arrondi initial est amplifié par l'évolution cumulée de l'indice.
            close(
                delta,
                ref * (capital / index - balance / market),
                key,
                0.000051 * ref * (1 / market + 1 / index) + 0.000001,
            )
            year += 1
            gap += delta
            balance, market = capital, index
        if year != last + 1:
            raise ValueError(f"Période incomplète {key}")
        close(market, ref, key)
        close(gap, total - ref, key, 0.000051)
    next_year = {key: a for key, (a, _) in windows.items()}
    for r in rows(folder / "segments.csv"):
        key = r["compte"]
        cid = ids[key][0]
        a, b = int(r["debut"]), int(r["fin"])
        if a != next_year[key] or b < a:
            raise ValueError(f"Tranches de {key} disjointes ou superposées")
        next_year[key] = b + 1
        series = db.execute(
            """SELECT capital_debut,capital_fin,sp500_pct,brut_titres,decotes,frais,indice,avance
               FROM annee JOIN contribution_rotation USING(compte_id,an)
               WHERE compte_id=? AND an BETWEEN ? AND ? ORDER BY an""",
            (cid, a, b),
        ).fetchall()
        if len(series) != b - a + 1:
            raise ValueError(f"Tranche incomplète {key}")
        opening, end, rate, market = [
            finite(r[k]) for k in ("initial", "final", "variation_pct", "marche_pct")
        ]
        close(opening, series[0][0], key, 0.000051)
        close(end, series[-1][1], key, 0.000051)
        close(rate, 100 * (end / opening - 1), key)
        close(market, 100 * (math.prod(1 + t[2] / 100 for t in series) - 1), key)
        amounts = [finite(r[k]) for k in terms]
        for j, value in enumerate(amounts, 3):
            close(value, math.fsum(t[j] for t in series), key)
        db.execute(
            "INSERT INTO segment_rotation VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
            (cid, a, b, opening, end, rate, market, *amounts),
        )
    if any(next_year[k] != b + 1 for k, (_, b) in windows.items()):
        raise ValueError("Dernière tranche absente")
    for r in rows(folder / "ecarts.csv"):
        key = r["compte"]
        year = int(r["date"][:4])
        first, last = windows[key]
        if not first <= year <= last:
            raise ValueError("Écart de cotation hors période")
        position, total, delta, bp = [
            finite(r[k])
            for k in (
                "position_veille",
                "compte_veille",
                "difference_jour_usd",
                "difference_jour_pb",
            )
        ]
        close(bp, delta / total * 10000, key)
        db.execute(
            "INSERT INTO ecart_cotation VALUES(?,?,?,?,?,?,?,?)",
            (
                ids[key][0],
                r["date"],
                r["symbole"],
                r["source"],
                position,
                total,
                delta,
                bp,
            ),
        )


def add_retail_references(db, path=AUDIT):
    folder = path / "temoins"
    books = {k: account(db, "h51-" + k) for k in ("base", "delay")}
    spy, _, etf, _ = account(db, "h51-spy")
    for r in rows(folder / "comptes.csv"):
        key, ref = r["cas"], r["reference"]
        cid, _, capital, idx = books[key]
        target = idx if ref == "sp500" else etf
        close(finite(r["solde"]), capital, key)
        close(finite(r["temoin"]), target, key)
        close(finite(r["avance"]), capital - target, key)
        close(finite(r["log_annuel_pct"]), 100 * math.log(capital / target) / 7, key)
        for label, v in [
            ("croissance_pct", capital),
            ("croissance_temoin_pct", target),
        ]:
            close(finite(r[label]), 100 * ((v / 10000) ** (1 / 7) - 1), label)
        days = [
            r[f] for f in ("debut_suite", "fin_suite", "date_min_usd", "date_min_pct")
        ]
        if not all("2018-01-02" <= day <= "2024-12-31" for day in days):
            raise ValueError(f"Date de comparaison hors période {key}")
        db.execute(
            "INSERT INTO comparaison_passive VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                cid,
                ref,
                target,
                capital - target,
                *(
                    finite(r[k])
                    for k in (
                        "croissance_pct",
                        "croissance_temoin_pct",
                        "log_annuel_pct",
                    )
                ),
                *(
                    int(r[k])
                    for k in (
                        "annees",
                        "mois",
                        "seances",
                        "devant",
                        "egalite",
                        "derriere",
                        "suite",
                    )
                ),
                days[0],
                days[1],
                finite(r["ecart_min_usd"]),
                days[2],
                finite(r["ecart_min_pct"]),
                days[3],
            ),
        )
    for r in rows(folder / "annees.csv"):
        year, ref = int(r["an"]), r["reference"]
        cid = books[r["cas"]][0]
        u, v, w = db.execute(
            """SELECT a.rendement_pct,a.sp500_pct,b.rendement_pct FROM annee a
                             JOIN annee b USING(an) WHERE a.compte_id=? AND b.compte_id=? AND an=?""",
            (cid, spy, year),
        ).fetchone()
        target = v if ref == "sp500" else w
        close(finite(r["compte_pct"]), u, "rendement annuel")
        close(finite(r["temoin_pct"]), target, "rendement du témoin")
        close(finite(r["avance_points"]), u - target, "comparaison annuelle")
        if int(r["gagne"]) != int(u > target):
            raise ValueError(f"Année mal classée {year}")
        db.execute(
            "INSERT INTO comparaison_passive_an VALUES(?,?,?,?,?,?,?)",
            (cid, ref, year, u, target, u - target, int(u > target)),
        )
    if db.execute("""SELECT 1 FROM comparaison_passive JOIN comparaison_passive_an
                  USING(compte_id,reference) GROUP BY compte_id,reference HAVING sum(gagne)<>annees OR count(*)<>7""").fetchone():
        raise ValueError("Nombre d’années gagnées incompatible")
    for r in rows(folder / "blocs.csv"):
        cid = books[r["cas"]][0]
        n, ref = int(r["bloc_mois"]), r["reference"]
        low, high = finite(r["p_min"]), finite(r["p_max"])
        if ref == "sp500":
            prev = db.execute(
                """SELECT p_min,p_max FROM probabilite WHERE compte_id=? AND reference=?
                                    AND unite='mois' AND bloc=?""",
                (cid, ref, n),
            ).fetchone()
            if prev is None or tuple(prev) != (low, high):
                raise ValueError("Bornes antérieures différentes")
        db.execute(
            "INSERT INTO comparaison_passive_bloc VALUES(?,?,?,?,?)",
            (cid, ref, n, low, high),
        )
    for r in rows(folder / "aleatoires.csv"):
        db.execute(
            "INSERT INTO groupe_aleatoire VALUES(?,?,?,?,?,?,?,?,?,?)",
            (
                books["base"][0],
                r["cas"],
                int(r["n"]),
                *(finite(r[f]) for f in ("low", "median", "high")),
                *(
                    int(r[f])
                    for f in ("ahead_index", "ahead_account", "egalite_compte")
                ),
                finite(r["orders_median"]),
            ),
        )


def add_learned_rotation(db):
    """Ajouter la relecture datée de H56 sans modifier les archives d'audit du 21."""
    folder = "reports/lab_2026-11/rotation_apprise"
    db.execute(
        "INSERT INTO verification VALUES(?,?,?,?,?,?,?)",
        ("H56", "2026-12-22", "journal",
         "Contrôle de 719 exemples, de 97 choix libres et des journaux des douze comptes. "
         "Mêmes coefficients sur les deux fenêtres récentes.",
         "Périodes déjà étudiées. Clôtures approximant les enchères avant 2018. "
         "La règle termine sous H51 dans les deux fenêtres récentes.",
         folder + "/results/manifest.json", folder + "/RELECTURE.md"),
    )
    db.execute(
        "INSERT INTO chronologie VALUES(?,?,?,?,?,?,?,?,?,?,?)",
        ("H56", "registre_et_protocole", "6d9d0a13111b", "6d9d0a13111b",
         "b926e1a8d14d", "b926e1a8d14d", "c48b00a5b592", "c48b00a5b592", "identique", 0, 1),
    )


def add_checks(db):
    add_cards(db)
    add_diagnostics(db)
    add_probabilities(db)
    add_contributions(db)
    add_history(db)
    add_cash(db)
    add_indices(db)
    add_financing(db)
    add_old_accounts(db)
    add_long_contributions(db)
    add_retail_references(db)
    add_learned_rotation(db)
    for table, n in [
        ("comparaison_passive", 4),
        ("comparaison_passive_bloc", 12),
        ("comparaison_passive_an", 28),
        ("groupe_aleatoire", 2),
        ("relecture_compte", 419),
        ("contribution_rotation", 134),
        ("segment_rotation", 8),
        ("ecart_cotation", 205),
        ("chronologie", 54),
        ("reglement", 274),
        ("droit", 77),
        ("tresorerie", 7),
        ("indice_historique", 99),
        ("sensibilite_indice", 99),
        ("rendement_spy", 7),
        ("indice_cumule", 4),
        ("financement", 40),
        ("quantite_implicite", 32),
    ]:
        if db.execute(f"SELECT count(*) FROM {table}").fetchone()[0] != n:
            raise ValueError(f"Audit incomplet {table}")
