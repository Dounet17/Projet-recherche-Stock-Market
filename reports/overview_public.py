"""Lecture des comptes H47 à H54, des décisions publiques et des ordres en titres entiers."""

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "reports/lab_2026-11"
OUT = LAB / "rotation_publique/results"
RETAIL = LAB / "retail/results"
EARLY = LAB / "early_rotation/results"
MODELS = {
    "H47": "Une action sur sept · palmarès publié de SPY",
    "H48": "Trois lignes sur dix · palmarès publié de SPY",
    "H49": "Trois des neuf fonds sectoriels de 1998",
    "H50": "Tendance propre · vingt membres du S&P 500",
    "H51": "Actions entières · ordres préparés la veille",
    "H52": "Une action sur sept · capitalisations de l’époque",
    "H53": "Vingt actions · signal de marché hors dividendes",
    "H54": "Partage initial 50/50",
}
CASES = {
    "base": "",
    "initial": "Panier de départ conservé",
    "renewed": "Panier renouvelé à parts égales",
    "fees_x2": "Coûts doubles",
    "free": "Sans frais",
    "half": "Frais divisés par deux",
    "delay": "Retard d’une séance",
    "separate": "Vente et achat sur deux jours",
    "no_haircut": "Sorties sans décote",
    "total_loss": "Sorties sans cours à perte totale",
    "late_filing": "Dépôts lus un mois plus tard",
    "adjusted": "Clôtures ajustées du fournisseur",
    "data": "Autre source pour le signal",
    "no_income": "Sans dividendes",
    "spy": "Conservation de SPY en parts entières",
    "h47": "Choix de H47 en actions entières",
    "expensive": "0,10 % et 5 $ par ordre",
    "without": "Sans Tesla ni Nvidia",
}


def labels(code, case, period):
    title = MODELS[code]
    if code == "H54":
        title += " · H52 et H53" if period == "historical" else " · H47 et H50"
    note = "Signaux à la première clôture du mois, ordres à la suivante."
    if code == "H52":
        note = "Capitalisations reconstituées six mois plus tôt. Date de diffusion des quantités incertaine."
    if code in ("H50", "H53"):
        note = "Première clôture du trimestre, exécution à la suivante."
    if code == "H54":
        note = "Deux comptes de 5 000 $ au départ, sans transfert entre eux. " + (
            "Test antérieur à 1997."
            if period == "historical"
            else "Combinaison choisie après observation de ces années."
        )
    if code == "H51":
        note = "Ordres entiers à l’enchère, dividendes conservés à part. Exercice rétrospectif."
    if case == "delay":
        note = "Premier ordre du changement décalé d’une séance supplémentaire."
    elif case == "separate":
        note = "Vente puis achat à deux clôtures successives."
    if code == "H51" and case == "no_income":
        note = "Mêmes opérations que le compte central. Les dividendes sont exclus."
    if code == "H51" and case == "delay":
        return (
            "Retard d’une séance · actions entières",
            "Seul le premier ordre de chaque changement est repoussé. Contrôle prévu avant le calcul, retenu pour sa performance après comparaison.",
        )
    if case == "base":
        return title, note
    if case == "renewed" and code in ("H50", "H53"):
        return "Tous les membres admissibles rééquipondérés chaque trimestre", note
    if case in ("spy", "h47"):
        return CASES[case], note
    extra = CASES[case]
    if case == "data":
        extra = {
            "H52": "Capitalisations vieilles d’un an",
            "H53": "Marché de French",
            "H54": "Délai d’un an et marché de French",
        }[code]
    return title + " · " + extra, note


def accounts(path, summary, full, tag, single=None, *, describe=labels, root=ROOT):
    series = pd.read_csv(path, dtype={"period": str, "case": str})
    totals = pd.read_csv(summary, dtype={"period": str, "case": str})
    if single:
        for table in (series, totals):
            if "code" in table and not table.code.eq(single).all():
                raise ValueError(f"Résultats d’une autre étude dans {path}")
            table["code"] = single
    if ("period" in series) != ("period" in totals):
        raise ValueError(f"Périodes absentes dans une seule table {path}")
    if "period" not in series:
        series["period"] = totals["period"] = full
    index = ["code", "case", "period"]
    for table in (series, totals):
        if (
            table.empty
            or table[index].isna().any().any()
            or not np.isfinite(table.net).all()
            or table.net.min() < 0
        ):
            raise ValueError(f"Compte incomplet ou valeur invalide {path}")
    totals = totals.set_index(index)
    if not totals.index.is_unique:
        raise ValueError(f"Plusieurs soldes pour la même fenêtre {path}")
    if set(totals.index) != set(series.groupby(index).groups):
        raise ValueError(f"Scénarios et récapitulatif divergent {path}")
    rows = []
    for (code, case), g in series.groupby(["code", "case"], sort=False):
        main = g[g.period == full]
        if len(main) < 2:
            raise ValueError(
                f"Fenêtre de référence {full} manquante pour {code} {case}"
            )
        title, note = describe(code, case, full)
        row = {
            "id": code,
            "name": title,
            "key": code.lower() + "-" + tag + case,
            "start": main.month.iloc[1],
            "end": main.month.iloc[-1],
            "note": note,
            "extra": case != "base",
            "source": path.relative_to(root).as_posix(),
            "spans": {},
            "origins": {},
        }
        for period, block in g.groupby("period"):
            if len(block) < 2:
                raise ValueError(f"Fenêtre sans observation {period}")
            first, last = block.month.iloc[1], block.month.iloc[-1]
            if not row["start"] <= first <= last <= row["end"]:
                raise ValueError(f"Fenêtre hors série {code} {period}")
            if first + "/" + last in row.get("details", {}):
                raise ValueError(f"Fenêtre en double {code} {case}")
            levels = block.net.round(4).tolist()
            target = totals.loc[(code, case, period)]
            measures = {}
            for metric, column in (
                ("drawdown", "drawdown"),
                ("fees", "fees"),
                ("income", "income"),
                ("orders", "orders"),
                (
                    "reference",
                    next(
                        (
                            name
                            for name in ("sp500", "index", "benchmark")
                            if name in target.index
                        ),
                        None,
                    ),
                ),
            ):
                if column in target.index and pd.notna(target[column]):
                    value = float(target[column])
                    if (
                        not np.isfinite(value)
                        or (metric == "drawdown" and not -1 <= value <= 0)
                        or (metric == "orders" and not value.is_integer())
                        or (metric in {"orders", "fees"} and value < 0)
                        or (metric == "reference" and value <= 0)
                    ):
                        raise ValueError(f"Mesure incohérente {code} {period} {metric}")
                    measures[metric] = value
            row.setdefault("details", {})[first + "/" + last] = measures
            if not (
                block.month.tolist()
                == pd.period_range(block.month.iloc[0], last, freq="M")
                .astype(str)
                .tolist()
            ):
                raise ValueError(f"Mois manquant pour {code} {period}")
            if not (
                np.isclose(block.net.iloc[-1], target.net, rtol=0, atol=0.00006)
                and block.net.iloc[0] == 10000
            ):
                raise ValueError(f"Solde incompatible pour {code} {period}")
            if period == full:
                row["values"] = levels
            elif last == row["end"]:
                row["origins"][first] = levels
            else:
                row["spans"][first + "/" + last] = levels
            if case == "base" and period == full and "drawdown" in measures:
                row["drawdown"] = round(float(target.drawdown) * 100, 2)
        rows.append(row)
    return rows


def journal():
    decisions = pd.read_csv(OUT / "decisions.csv.gz", keep_default_na=False)
    data = {}
    for code in ("H47", "H48"):
        d = decisions[(decisions.code == code) & (decisions.period == "full")]
        assert len(d) == 336
        data[code] = d[
            [
                "decision",
                "execution",
                "as_of",
                "filed",
                "accession",
                "candidates",
                "ranked",
                "scores",
                "filter",
                "selected",
            ]
        ].values.tolist()
    docs = decisions.loc[
        decisions.source.ne(""), ["accession", "source"]
    ].drop_duplicates()
    data["links"] = dict(zip(docs.accession, docs.source, strict=True))
    assert len(data["links"]) == len(docs) == 45 and all(
        link.startswith("https://www.sec.gov/Archives/")
        for link in data["links"].values()
    )
    operations = pd.read_csv(RETAIL / "orders.csv", keep_default_na=False)
    check = pd.read_csv(
        LAB / "controle_2026-12-21/reglements/ordres.csv", keep_default_na=False
    )
    receipts = {(r.cas, r.execution): r for r in check.itertuples()}
    if len(receipts) != len(operations) or len(check) != len(operations):
        raise ValueError("Nombre de rapprochements H51 incompatible")
    data["orderBooks"] = {}
    for r in operations.itertuples():
        matched = receipts.pop((r.case, r.date))
        if (r.symbol, r.prepared, r.side, r.quantity, r.size, r.flow) != (
            matched.symbole,
            matched.preparation,
            matched.sens,
            matched.quantite,
            matched.volume,
            matched.mouvement_centimes,
        ):
            raise ValueError("Règlement sans ordre correspondant")
        book = data["orderBooks"].setdefault(r.case, {})
        book.setdefault(r.signal, []).append(
            {
                "placed": r.prepared,
                "date": r.date,
                "side": r.side,
                "symbol": r.symbol,
                "cash": r.budget / 100,
                "last": r.last / 10_000,
                "limit": r.limit / 100,
                "qty": r.quantity,
                "price": r.price / 10_000,
                "fee": r.fee / 100,
                "result": r.outcome,
                "after": (r.budget + r.flow) / 100,
                "settlement": ""
                if matched.reglement_estime == "après période"
                else matched.reglement_estime,
                "saleCleared": matched.vente_reglee_depuis,
                "volume": matched.volume,
                "reserve": int(matched.marge_limite_centimes) / 100
                if r.side == "buy"
                else None,
            }
        )
    data["H51"] = []
    data["omitted"] = {}
    retail = pd.read_csv(RETAIL / "decisions.csv", keep_default_na=False)
    for r, previous in zip(retail.itertuples(), data["H47"][-84:], strict=True):
        assert [r.decision, r.as_of, r.filed, r.accession, r.candidates, r.h47] == [
            previous[j] for j in (0, 2, 3, 4, 5, 9)
        ]
        assert r.candidates == r.eligible
        data["omitted"][r.decision] = r.without
        score = r.scores.split("|")
        above = r.above.split("|")
        names = r.eligible.split("|")
        order = sorted(range(len(score)), key=lambda i: -float(score[i]))

        def ordered(values, order=order):
            return "|".join(values[j] for j in order)

        data["H51"].append(
            [*previous[:6], ordered(names), ordered(score), ordered(above), r.choice]
        )
    # Le compte au soir du signal précède toute opération liée à ce signal.
    # Conserver les unités entières du journal, y compris les quatre décimales du cours.
    archive = RETAIL / "daily.csv.gz"
    hashes = json.loads((RETAIL / "manifest.json").read_text())["outputs"]
    if hashlib.sha256(archive.read_bytes()).hexdigest() != hashes[archive.name]:
        raise ValueError("Empreinte du journal quotidien H51 incorrecte")
    daily = pd.read_csv(archive, keep_default_na=False)
    data["atDecision"] = {}
    data["heldSplits"] = {}
    for case in ("base", "delay"):
        snapshots = daily[daily.case.eq(case) & daily.date.isin(retail.decision)]
        if snapshots.date.tolist() != retail.decision.tolist():
            raise ValueError("Situations H51 manquantes ou en double")
        data["atDecision"][case] = snapshots.set_index("date")[
            ["symbol", "shares", "mark", "cash", "income", "fees", "net"]
        ].to_dict("index")
        data["heldSplits"][case] = daily.loc[
            daily.case.eq(case) & daily.factor.ne(1), ["date", "symbol", "factor"]
        ].to_dict("records")
    return data


def collect():
    rows = [
        *accounts(OUT / "monthly.csv.gz", OUT / "accounts.csv", "full", ""),
        *accounts(RETAIL / "monthly.csv", RETAIL / "accounts.csv", "full", "", "H51"),
        *accounts(
            EARLY / "monthly.csv.gz", EARLY / "accounts.csv", "historical", "early-"
        ),
        *accounts(
            EARLY / "post_monthly.csv.gz",
            EARLY / "post_accounts.csv",
            "full",
            "post-",
            "H54",
        ),
    ]
    return rows, journal()
