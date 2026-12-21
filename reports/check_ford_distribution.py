"""Relecture décimale du seul classement où le traitement de Ford change le maintien.

Le programme ne calcule aucun portefeuille de substitution. Les montants sont
ceux de la position déjà détenue. Les deux valeurs de la filiale sont distinguées
pour comprendre le rapport de cours publié et la quote-part du porteur.
"""

import argparse
import hashlib
import json
from decimal import Decimal as D
from decimal import localcontext
from itertools import pairwise
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "reports/lab_2026-11"
HERE = LAB / "controle_2026-12-21/classements"
OUT = LAB / "long_rotation/results"
DATA = ROOT / "data"
DAY = "1999-04-01"
PREVIOUS = D("65.50")
PARENT = D("44.50")
CHILD = D("83.75")
INFERRED = D("0.277731")
FORD = D("0.262085")
SUBSIDIARY = "AFS-A-200011"


def require(truth, where):
    if not truth:
        raise ValueError(where)


def factor(quantity, price=CHILD, previous=PREVIOUS, parent=PARENT):
    return (parent + quantity * price) / previous


def residuals(prices, index):
    y = [(b / a).ln() for a, b in pairwise(prices[:484])]
    sx, sy = sum(index[:252]), sum(y[:252])
    covariance = (
        252 * sum(a * b for a, b in zip(index[:252], y[:252], strict=True)) - sx * sy
    )
    variance = 252 * sum(a * a for a in index[:252]) - sx * sx
    require(variance > 0, "Marché constant")
    beta = covariance / variance
    return [b - beta * a for a, b in zip(index[252:483], y[252:], strict=True)]


def mean_score(e):
    m = sum(e) / len(e)
    return m / (sum((v - m) ** 2 for v in e) / (len(e) - 1)).sqrt()


def comparison(prices, index, active_index, cut, low, high):
    """Borner le facteur de prix à égalité pour une note concurrente fixée."""
    e = residuals(prices, index)
    item = active_index - 253
    require(
        0 <= item < len(e), "La variation est extérieure à la période de classement"
    )
    offset = e.pop(item) - (prices[active_index] / prices[active_index - 1]).ln()
    a, b = sum(e), sum(v * v for v in e)

    # La dérivée du rapport moyenne/écart-type a le signe de B - A*x.
    def value(growth):
        x = growth.ln() + offset
        require(b - a * x > 0, "Note non croissante sur cette plage")
        return mean_score(e + [x])

    require(value(low) < cut < value(high), "La note n'encadre pas la frontière")
    while high - low > D("1e-14"):
        middle = (low + high) / 2
        if value(middle) < cut:
            low = middle
        else:
            high = middle
    return low, high


def read_prices():
    manifest = json.loads((OUT / "manifest.json").read_text())
    for name in ("decisions.csv.gz", "trades.csv.gz", "daily.csv.gz"):
        with (OUT / name).open("rb") as file:
            require(
                hashlib.file_digest(file, "sha256").hexdigest()
                == manifest["outputs"][name],
                name,
            )
    for name in (
        "dated_members/prices",
        "dated_members/membership",
        "dated_caps/gspc_long",
    ):
        file = DATA / (name + ".parquet")
        with file.open("rb") as stream:
            require(
                hashlib.file_digest(stream, "sha256").hexdigest()
                == manifest["inputs"][str(file.relative_to(ROOT))],
                name,
            )

    def get(name):
        return pd.read_csv(OUT / (name + ".csv.gz"), dtype=str, keep_default_na=False)

    span = [
        ("date", ">=", pd.Timestamp("1997-01-01")),
        ("date", "<=", pd.Timestamp(DAY)),
    ]
    market = (
        pd.read_parquet(DATA / "dated_caps/gspc_long.parquet", filters=span)
        .set_index("date")
        .sort_index()
        .iloc[-505:]
    )
    require(len(market) == 505 and str(market.index[-1].date()) == DAY, "Calendrier")
    start = market.index[0]
    history = pd.read_parquet(DATA / "dated_members/membership.parquet")
    retained = history.loc[
        history.start.le(start)
        & (history.end.isna() | history.end.gt(pd.Timestamp(DAY))),
        "ticker",
    ]
    daily = pd.read_parquet(
        DATA / "dated_members/prices.parquet", filters=[("date", ">=", start), span[1]]
    )
    raw = daily.loc[daily.ticker.eq(SUBSIDIARY)].set_index("date")
    require(
        raw.at["1998-04-08", "close"] == float(CHILD)
        and raw.at["1998-04-07", "close"] == 84.375,
        "Cours de la filiale",
    )
    ok = daily.loc[daily.source.ne("carried-patch") & daily.ticker.isin(retained)]
    stocks = (
        ok.pivot(index="date", columns="ticker", values="adj_close")
        .reindex(market.index)
        .dropna(axis=1)
    )
    runs = get("decisions")
    records = runs[runs.decision.eq(DAY)]
    require(set(records.period) == {"full", "post", "historical"}, "Nombre de journaux")
    return market, stocks, records, runs, get("trades"), get("daily")


def compute():
    with localcontext() as ctx:
        ctx.prec = 32
        market, stocks, records, runs, orders, ledger = read_prices()
        x = [D(str(v)) for v in market.close]
        m = [(b / a).ln() for a, b in pairwise(x)]
        event = market.index.get_loc(pd.Timestamp("1998-04-08"))
        require(
            event == 257 and str(market.index[event - 1].date()) == "1998-04-07",
            "Intervalle de Ford",
        )

        def column(name):
            return [D(str(v)) for v in stocks[name]]

        grades = {}
        for name in stocks:
            path = column(name)
            if not all(a > 0 and a / 2 < b < 2 * a for a, b in pairwise(path)):
                continue
            grades[name] = mean_score(residuals(path, m))
        ranked = sorted(grades, key=grades.get, reverse=True)
        for row in records.itertuples():
            require(
                int(row.admissible) == len(grades)
                and row.ranked.split("|") == ranked[:40],
                "Classement",
            )
            require(
                max(
                    abs(grades[s] - D(note))
                    for s, note in zip(ranked[:40], row.scores.split("|"), strict=True)
                )
                < D("1.01e-10"),
                "Précision des notes",
            )
            require("F" in row.selected.split("|"), "Ford n'est pas ciblée")
            prior = runs[runs.period.eq(row.period) & runs.decision.lt(DAY)].iloc[-1]
            require("F" in prior.selected.split("|"), "Absence de maintien")
        require(ranked[39] == "F", "Ford au rang 40")
        path = column("F")
        original = path[event] / path[event - 1]
        require(abs(original - factor(INFERRED)) < D("1e-12"), "Rendement implicite")
        e = residuals(path, m)

        def shifted(g):
            edited = e.copy()
            edited[event - 253] += g.ln() - original.ln()
            return mean_score(edited)

        other = grades[ranked[40]]
        # Les égalités dues à l'arrondi sur dix décimales sont encadrées.
        lower, _ = comparison(
            path, m, event, other - D("1.01e-10"), factor(FORD), original
        )
        _, upper = comparison(
            path, m, event, other + D("1.01e-10"), factor(FORD), original
        )

        def share(growth):
            return (PREVIOUS * growth - PARENT) / FORD

        q = D("0.0625")
        upper_round = factor(FORD + D("0.0000005"), CHILD + q, PREVIOUS - q, PARENT + q)
        lower_round = factor(FORD - D("0.0000005"), CHILD - q, PREVIOUS + q, PARENT - q)
        require(
            shifted(lower_round) < shifted(upper_round) < other,
            "Influence d'un seizième",
        )
        revised = shifted(factor(FORD))
        new_rank = 1 + sum(grades[s] > revised for s in grades if s != "F")
        exposure = {}
        for period in ("full", "post", "historical"):
            choices = runs[
                runs.period.eq(period)
                & runs.decision.between("1998-01-01", "1998-04-02")
            ]
            require(
                len(choices) == 2
                and "F" not in choices.iloc[0].selected.split("|")
                and "F" in choices.iloc[1].selected.split("|"),
                "Ouverture de position",
            )
            entries = orders[
                orders.period.eq(period)
                & orders.id.eq("F")
                & orders.date.between("1998-01-01", "1998-04-08")
            ]
            require(
                len(entries) == 1
                and entries.iloc[0].date == "1998-04-02"
                and entries.iloc[0].side == "buy",
                "Achat de Ford",
            )
            buy = D(entries.iloc[0].amount)
            at_entry = D(
                ledger[ledger.period.eq(period) & ledger.date.eq("1998-04-02")]
                .iloc[0]
                .net
            )
            require(
                abs(buy - at_entry / 20) < D("0.00001"),
                "Montant initial de la position sur Ford",
            )
            before = (
                buy
                * path[event - 1]
                / path[market.index.get_loc(pd.Timestamp("1998-04-02"))]
            )
            size = D(
                ledger[ledger.period.eq(period) & ledger.date.eq("1998-04-07")]
                .iloc[0]
                .net
            )
            delta = before * (original - factor(FORD))
            exposure[period] = {
                "achat": f"{buy:.6f}",
                "veille": f"{before:.6f}",
                "compte_veille": f"{size:.6f}",
                "difference_jour_usd": f"{delta:.6f}",
                "difference_jour_pb": f"{10000 * delta / size:.6f}",
            }
        return {
            "signal": DAY,
            "debut": str(market.index[0].date()),
            "admissibles": len(grades),
            "variation": event,
            "ancienne_note": f"{grades['F']:.10f}",
            "note_documentee": f"{revised:.10f}",
            "ancien_rang": 40,
            "rang_conditionnel": new_rank,
            "note_41": f"{other:.10f}",
            "variation_archive_pct": f"{100 * (original - 1):.8f}",
            "variation_porteur_pct": f"{100 * (factor(FORD) - 1):.8f}",
            "ecart_action_ford": f"{(original - factor(FORD)) * PREVIOUS:.8f}",
            "cours_filiale_implicite": f"{share(original):.8f}",
            "egalite_cours_filiale_bas": f"{share(lower):.8f}",
            "egalite_cours_filiale_haut": f"{share(upper):.8f}",
            "borne_basse_note_un_seizieme": f"{shifted(lower_round):.10f}",
            "borne_haute_note_un_seizieme": f"{shifted(upper_round):.10f}",
            "expositions": exposure,
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    result = compute()
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        require(
            json.loads((HERE / "ford.json").read_text()) == result,
            "Contrôle Ford différent",
        )
        print(
            result["signal"],
            result["admissibles"],
            result["ancien_rang"],
            result["rang_conditionnel"],
        )


if __name__ == "__main__":
    main()
