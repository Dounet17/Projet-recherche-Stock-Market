"""Contrôle H56 sans entraînement ni émission d'ordre.

Reconstruction scalaire à partir des prix. Le gain de référence est calculé
avec les facteurs de l'archive pour vérifier les distributions du calcul principal.
"""

import math
import sys
from pathlib import Path
from statistics import pstdev

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "reports")]
import itertools

import h51_extension_inputs
from analyse_h56 import check, load

import retail_inputs

DATA = ROOT / "data/dated_members"
LAB = ROOT / "reports/lab_2026-11"
FEATURES = ("constant", "momentum126", "volatility63", "momentum21")
RAW = {"RDS-A", "T-200511", "LU-200611"}


def name(k):
    return "META" if k == "FB" else k


def contrast(raw, leader, other, passed):
    ranks = []
    for feature in range(3):
        values = [raw[k][feature] for k in passed]

        def rank(k, col=feature, v=values):
            x = raw[k][col]
            return sum(y < x for y in v) + (v.count(x) - 1) / 2

        ranks.append((rank(leader) - rank(other)) / (len(values) - 1))
    return [1, *ranks]


def features(history):
    check(len(history) == 200 and min(history) > 0, "Historique")
    short = history[-64:]
    vol = pstdev(math.log(b / a) for a, b in itertools.pairwise(short))
    return (
        round(history[-1] / history[-127] - 1, 10),
        vol,
        history[-1] / history[-22] - 1,
        round(history[-1] / (math.fsum(history) / 200) - 1, 10) > 0,
    )


def verify_roster(r, raw):
    best = max(raw, key=lambda t: raw[t][0])
    passing = [k for k in raw if raw[k][0] > 0 and raw[k][3]]
    check(
        r.passes == "|".join(passing) and r.leader == (best if best in passing else ""),
        "Filtres " + r.date,
    )
    return passing


def nominal_history(prices, factors):
    # Revenir jour par jour à l'unité de la dernière clôture de la fenêtre.
    factor = 1.0
    hist = []
    for price, ratio in zip(prices[::-1], factors[::-1], strict=True):
        hist.append(float(price) / factor)
        factor *= float(ratio)
    return hist[::-1]


def verify_old(universe, training):
    links = pd.read_csv(LAB / "rotation_publique/results/links.csv", parse_dates=["filed", "as_of"])
    links = links[links["rank"] <= 7].sort_values("rank")
    calendar = pd.DatetimeIndex(pd.read_csv(DATA / "calendar.csv", parse_dates=["date"]).date)
    calendar = calendar[(calendar.year >= 1996) & (calendar.year <= 2017)]
    decisions = calendar[(calendar.year >= 1997) & ~calendar.to_period("M").duplicated()]
    check(universe.date.to_list() == decisions.strftime("%Y-%m-%d").to_list(), "Premières séances")
    ids = sorted({n for group in universe.candidates for n in group.split("|")})
    p = pd.read_parquet(
        DATA / "prices.parquet",
        filters=[("ticker", "in", ids), ("date", ">=", calendar[0]), ("date", "<=", calendar[-1])],
        columns=["date", "ticker", "close", "stock_splits", "adj_close"],
    )
    price = {k: part.set_index("date").reindex(calendar) for k, part in p.groupby("ticker")}

    def series(k):
        a = price[k]
        factor = np.ones(len(a))
        if k in RAW:
            factor = a.stock_splits.replace(0, 1).to_numpy()
        # 2014, une action A conservée et nouvelle classe C payée à part.
        change = factor.copy()
        if k == "GOOGL":
            change[calendar.get_loc("2014-04-03")] = 1 / 1.998
        return a.close.to_numpy(), a.adj_close.to_numpy(), factor, change

    stocks = {k: series(k) for k in ids}

    def portfolio(k, start, finish):
        # Déduire le revenu de chaque séance du rendement total et du prix.
        # Les ratios ajustés ne servent qu'à cette vérification après mesure.
        c, total, _, change = stocks[k]
        qty = 1.0
        cash = 0.0
        for i in range(start + 1, finish + 1):
            old_value = qty * c[i - 1]
            qty *= change[i]
            cash += old_value * total[i] / total[i - 1] - qty * c[i]
        return (cash + qty * c[finish]) / c[start]

    errors = []
    signals = {}
    for ix, r in enumerate(universe.itertuples()):
        day = decisions[ix]
        i = calendar.get_loc(day)
        first = day.replace(day=1)
        available = links[(links.filed < first) & (links.filed >= first - pd.DateOffset(months=18))]
        doc = available[available.as_of == available.as_of.max()]
        keys = doc.loc[doc.filed == doc.filed.min(), "id"].to_list()
        check(keys == r.candidates.split("|"), "Publication " + r.date)
        raw = {}
        for k in keys:
            c, _, f, _ = stocks[k]
            raw[k] = features(nominal_history(c[i - 199 : i + 1], f[i - 199 : i + 1]))
        passed = verify_roster(r, raw)
        signals[r.date] = (r.leader, passed, raw)
        current = training[training.decision == r.date]
        if ix == len(decisions) - 1 or not r.leader or len(passed) < 2:
            check(current.empty, "Mois exclu")
            continue
        j = calendar.get_loc(decisions[ix + 1]) + 1
        check(set(current.other) == set(passed) - {r.leader}, "Population apprise")
        for example in current.itertuples():
            check(
                (example.sale, example.buy, example.end)
                == tuple(calendar[q].strftime("%Y-%m-%d") for q in (i + 1, i + 4, j))
                and example.leader == r.leader,
                "Dates d'étiquette",
            )
            np.testing.assert_allclose(
                [getattr(example, f) for f in FEATURES],
                contrast(raw, r.leader, example.other, passed),
                atol=1e-14,
                rtol=0,
            )
            errors.extend(
                [
                    abs(portfolio(r.leader, i + 4, j) - example.change_factor),
                    abs(portfolio(example.other, i + 1, j) - example.keep_factor),
                ]
            )
    check(len(errors) == 2 * len(training) and max(errors) < 1e-6, "Distributions ou divisions")
    return signals, max(errors)


def verify_modern(universe, source):
    tape, docs, *_ = source()
    signals = {}
    for r in universe.itertuples():
        i = tape.days.get_loc(r.date)
        check(docs[i][0].accession == r.accession, "Dépôt H51")
        raw = {}
        for k in docs[i][1]:
            j = tape.names.index(k)
            check(tape.members[i, j], "Membre")
            raw[k] = features(
                nominal_history(tape.marks[i - 199 : i + 1, j], tape.splits[i - 199 : i + 1, j])
            )
        passed = verify_roster(r, raw)
        signals[r.date] = (r.leader, passed, raw)
    return signals


def main():
    df = load()
    universe = df["universes.csv"]
    historical, max_error = verify_old(universe[universe.date < "2018"], df["training.csv.gz"])
    historical.update(
        verify_modern(universe[universe.date.between("2018", "2025")], retail_inputs.market)
    )
    historical.update(verify_modern(universe[universe.date > "2025"], h51_extension_inputs.market))
    choices = df["decisions.csv"].query("case=='ridge' and can_keep")
    for r in choices.itertuples():
        leader, passed, raw = historical[r.date]
        v = contrast(raw, leader, name(r.held), passed)
        np.testing.assert_allclose([float(getattr(r, f)) for f in FEATURES], v, atol=1e-14, rtol=0)
    print(
        "Listes et filtres",
        len(historical),
        "duels d'apprentissage",
        len(df["training.csv.gz"]),
        "décisions libres",
        len(choices),
        "écart maximal des facteurs",
        max_error,
    )


if __name__ == "__main__":
    main()
