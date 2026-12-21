"""Soldes H14 à H29. Lecture exclusive des comptes publiés de 2018 à 2024."""

import json
import math
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "reports/lab_2026-11"
LIT = "literature_portfolios/"
NIGHT = "night/summary_dividendes.json"


def _read(file):
    return json.loads((LAB / file).read_text())


def _item(code, name, start, file, note):
    return {
        "id": code,
        "name": name,
        "start": start,
        "end": "2024-12",
        "source": (LAB / file).relative_to(ROOT).as_posix(),
        "note": note,
    }


def _path(code, name, file, note, equity, final=None):
    if not equity.index.is_monotonic_increasing or not equity.index.is_unique:
        raise ValueError(f"{file} – calendrier incorrect")
    grouped = equity.groupby(equity.index.str[:7]).tail(1)
    months = grouped.index.str[:7].tolist()
    if months[0] < "2018-01" or months != list(
        pd.period_range(months[0], "2024-12", freq="M").astype(str)
    ):
        raise ValueError(f"{file} – mois incomplets ou hors période")
    values = [10000.0, *grouped.astype(float).tolist()]
    if not all(math.isfinite(x) and x >= 0 for x in values):
        raise ValueError(f"{file} – solde invalide")
    if final is not None and not math.isclose(values[-1], final, abs_tol=0.00001):
        raise ValueError(f"{code} – écart au solde publié pour {name}")
    return dict(_item(code, name, months[0], file, note), values=values)


def _daily(file):
    return pd.read_csv(LAB / file, index_col="date", float_precision="round_trip")


def _models():
    # H15 est la courbe déjà publiée sur 2022–2024, sans accès aux barres.
    file = "index_shocks/validation/equity.csv"
    shocks = _daily(file)
    for col, title in (
        ("H15_total", "Continuation après un choc"),
        ("SPY", "SPY conservé"),
        ("QQQ", "QQQ conservé"),
        ("cash", "Liquidités"),
    ):
        yield _path(
            "H15", title, file, "Chocs à la minute sur SPY, QQQ et DIA.", shocks[col]
        )
    for code, label in (
        ("H17", "Classement hybride"),
        ("H18", "Transformeur de prix et volumes"),
    ):
        file = f"remaining/{code}/daily.csv"
        df = _daily(file)
        info = _read(f"remaining/{code}/summary.json")
        # Le journal porte la date de départ de l’intervalle entre deux ouvertures.
        calendar = shocks.loc[df.index[0] : info["liquidation"]].index
        if not df.index.equals(calendar[:-1]):
            raise ValueError("Écart au calendrier des séances")
        df.index = calendar[1:]
        names = {
            "model": label,
            "buy_hold": "Panier initial conservé",
            "monthly_all": "Tous les titres chaque mois",
            "SPY": "SPY conservé",
            "model_optimistic": label + " · sorties optimistes",
            "model_pessimistic": label + " · sorties pessimistes",
        }
        for col, title in names.items():
            if col.startswith("model_") and df[col].equals(df.model):
                continue
            yield _path(
                code,
                title,
                file,
                "Compte entre deux ouvertures. 50 titres pour le modèle.",
                (1 + df[col]).cumprod() * 10000,
                info["capital"][col],
            )
    file = "remaining/H19/equity.csv"
    yield _path(
        "H19",
        "Réseau sur 30 minutes",
        file,
        "Achats intrajournaliers sur trois ETF.",
        _daily(file).total,
        _read("remaining/H19/summary.json")["final_usd"],
    )


def _nights():
    source = "falling_markets/daily_night_2018_2024.csv.gz"
    df = _daily(source)
    books = _read(NIGHT)
    for key, title in (
        ("H21", "Tesla"),
        ("H22a", "Attention et actualités"),
        ("H22b", "Volatilité"),
        ("H23", "Persistance des nuits"),
    ):
        code = key[:3]
        book = (
            books["titres_seuls"]["TSLA"]["portefeuille"]
            if code == "H21"
            else books["hypotheses"][key]["portefeuille_top10"]
        )
        note = "Enchères et dividendes documentés. Frais de 1 pb par côté."
        for col, suffix, final in (
            (key, "nuit seule", book["nuit_seule"]["central"]["capital_final"]),
            (key + "_basket", "conservation", book["panier_conserve"]["capital_final"]),
        ):
            row = _path(
                code,
                f"{title} · {suffix}",
                source,
                note,
                (1 + df[col]).cumprod() * 10000,
                final,
            )
            if key != "H22a":
                row["inherited"] = True
                row["note"] += (
                    " La base de 10 000 $ inclut la nuit du 29 décembre 2017 au 2 janvier 2018."
                    if suffix == "nuit seule"
                    else " Des titres étaient déjà détenus le 29 décembre 2017."
                )
            yield row
        for label, amount in (
            ("frais planchers", book["nuit_seule"]["plancher"]["capital_final"]),
            ("2 pb par côté", book["nuit_seule"]["2pb"]["capital_final"]),
            ("5 pb par côté", book["nuit_seule"]["5pb"]["capital_final"]),
            ("jour seul", book["jour_seul_placebo"]["capital_final"]),
            ("mesure prudente", book["nuit_seule_prudente"]["capital_final"]),
            (
                "sorties pessimistes",
                book.get("sorties_pessimistes", {}).get("nuit_seule"),
            ),
            (
                "conservation, sorties pessimistes",
                book.get("sorties_pessimistes", {}).get("panier_conserve"),
            ),
        ):
            if amount is not None and amount not in (
                book["nuit_seule"]["central"]["capital_final"],
                book["panier_conserve"]["capital_final"],
            ):
                yield dict(
                    _item(
                        code,
                        f"{title} · {label}",
                        "2018-01",
                        NIGHT,
                        "Variante du portage de nuit. Solde final publié.",
                    ),
                    final=amount,
                )
    for code, other, label, ref in (
        ("H24", "H23", "Nuits classées par modèle", "Persistance H23"),
        ("H25", "H24", "Nuits et actualités", "Modèle H24"),
    ):
        file = f"remaining/{code}/daily.csv"
        df = _daily(file)
        expected = _read(f"remaining/{code}/summary.json")["capital"]
        for fee in (1, 2):
            for method, name in ((code, label), (other, ref)):
                col = f"{method}_{fee}"
                yield _path(
                    code,
                    f"{name} · {fee} pb",
                    file,
                    "Frais par côté. Départ en 2022.",
                    (1 + df[col]).cumprod() * 10000,
                    expected[col],
                )


PORTFOLIOS = {
    "H27": ("H27", "Passage en obligations"),
    "H28": ("H28", "Périphérie du réseau"),
    "H29": ("H29", "Faible croissance des actifs"),
    "calendar_only": ("H27", "Calendrier seul"),
    "initial_60_40": ("H27", "60 % SPY et 40 % obligations"),
    "sharpe_ten": ("H28", "Dix meilleurs Sharpe passés"),
    "monthly_50": ("H28", "50 titres renouvelés"),
    "initial_50": ("H28", "50 titres conservés"),
    "fresh_filings": ("H29", "Dépôts récents"),
    "initial_500": ("H29", "500 titres conservés"),
    "SPY": ("H27", "SPY conservé"),
    "QQQ": ("H27", "QQQ conservé"),
}


def _literature():
    file = LIT + "daily.csv.gz"
    cols = ["period", "portfolio", "spec"]
    data = pd.read_csv(LAB / file, usecols=cols + ["equity", "realization"])
    totals = pd.read_csv(LAB / LIT / "accounts.csv").set_index(cols).final_usd
    cases = {
        "central": "",
        "double_cost": " · frais doubles",
        "optimistic_exit": " · sorties optimistes",
        "pessimistic_exit": " · sorties pessimistes",
        "deferred_exit": " · règlements différés",
    }
    for (period, portfolio), group in data.groupby(cols[:2], sort=False):
        code, name = PORTFOLIOS[portfolio]
        note = (
            "Fenêtre principale." if period == "primary" else "Historique de sept ans."
        )
        if code == "H29" and period == "historical":
            note = "Courbe initiale avant correction des droits sur titres. Solde corrigé séparé."
        if portfolio in ("SPY", "QQQ"):
            note += " Référence commune à H27, H28 et H29."
        paths = group.pivot(index="realization", columns="spec", values="equity")
        for spec, suffix in cases.items():
            if spec != "central" and paths[spec].equals(paths.central):
                continue
            yield _path(
                code,
                name + suffix,
                file,
                note,
                paths[spec],
                totals[period, portfolio, spec],
            )
    file = LIT + "corporate_actions_accounts.csv"
    for row in pd.read_csv(LAB / file).itertuples():
        code, name = PORTFOLIOS[row.portfolio]
        suffix = {
            "fractional_parent": "droits corrigés",
            "fractional_warrants_sold_at_merger": "bons vendus",
            "fractional_no_warrant_value": "bons sans valeur",
            "wll_rights_rounded_per_holder": "droits arrondis",
        }[row.scenario]
        yield dict(
            _item(
                code,
                f"{name} · {suffix}",
                "2018-01",
                file,
                "Correction des restructurations. Seul le solde final est publié.",
            ),
            final=row.supplemental_final_usd,
        )
    file = LIT + "whole_shares_accounts.csv"
    for row in pd.read_csv(LAB / file).itertuples():
        yield dict(
            _item(
                "H28",
                PORTFOLIOS[row.portfolio][1] + " · parts entières",
                "2023-04",
                file,
                "Sensibilité de H28 aux quantités entières.",
            ),
            final=row.whole_final_usd,
        )


def collect() -> list[dict]:
    """H14, H16, H20 et H26 ne publient aucun compte de capital comparable."""
    return [*_models(), *_nights(), *_literature()]
