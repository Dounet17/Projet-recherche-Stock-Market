"""Diagnostic du risque de date d'entrée. Comptes H42/H43 et pondérations inchangés.

Le calcul par produits cumulés est indépendant des lanceurs. Il doit reproduire
les soldes archivés des fenêtres déjà publiées avant d'écrire le diagnostic.
"""

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "reports/lab_2026-11"
DEST = LAB / "style_windows"
PROTOCOLS = {
    "H42": ("country_styles", 18, "1991-01"),
    "H43": ("market_transfer", 16, "2005-01"),
}
TERCILES = [(f, j) for f in ("ret_12_1", "ope_be", "be_me") for j in (1, 2, 3)] + [
    ("mkt", 0)
]
WEIGHTS = np.array([0.5, 0.25, 0.25])
CASH = 10_000.0
FEE = 0.001
FIELDS = ["selection", "market", "neutral", "hold"]
INDEX_LEVELS_SHA256 = "10ec3bc8d1b8af8ccc8b447df34e403c7ec6bc8a3af93682018633fa878db8a0"


def prefix(x):
    return np.concatenate([np.ones((1, *x.shape[1:])), np.cumprod(x, axis=0)], axis=0)


def rebalance_factor(weights):
    """Budget restant après retour du poids de fin de mois à la cible, hors entrée et sortie."""
    lo = np.full(weights.shape[:2], 1 - 2 * FEE)
    hi = np.ones_like(lo)
    for _ in range(44):
        guess = (lo + hi) / 2
        turnover = np.abs(guess[..., None] * WEIGHTS - weights).sum(axis=2)
        affordable = guess + FEE * turnover <= 1
        lo = np.where(affordable, guess, lo)
        hi = np.where(affordable, hi, guess)
    return (lo + hi) / 2


class Balances:
    def __init__(self, total):
        """Rendements USD, axes mois, pays et neuf terciles suivis du marché."""
        if (
            total.ndim != 3
            or total.shape[2] != 10
            or min(total.shape) == 0
            or not np.isfinite(total).all()
            or total.min() <= -1
        ):
            raise ValueError("Panel incomplet ou invalide")
        self.total = total.copy()
        drag = (1 - np.array([0.01] * 3 + [0.005] * 6 + [0])) ** (1 / 12)
        net = (1 + total) * drag
        self.baskets = prefix(net)
        top = net[:, :, [2, 5, 8]] * WEIGHTS
        change = top.sum(axis=-1)
        self.active = prefix(change)
        # Le dernier retour aux poids cibles est exclu. À cette date on liquide.
        self.costs = prefix(rebalance_factor((top / change[..., None])[:-1]))
        self.months = len(total)

    def range(self, start, stop):
        """Début inclus, fin exclue. Renvoie les quatre soldes par date et par pays."""
        start, stop = np.asarray(start), np.asarray(stop)
        if (
            start.shape != stop.shape
            or start.ndim != 1
            or not len(start)
            or start.dtype.kind not in "iu"
            or stop.dtype.kind not in "iu"
            or (start < 0).any()
            or (stop > self.months).any()
            or (start >= stop).any()
        ):
            raise ValueError("Bornes de période invalides")
        levels = self.baskets[stop] / self.baskets[start]
        rule = (self.active[stop] / self.active[start]) * (
            self.costs[stop - 1] / self.costs[start]
        )
        hold = levels[:, :, [2, 5, 8]] @ WEIGHTS
        neutral = levels[:, :, :9] @ np.repeat(WEIGHTS / 3, 3)
        return (
            CASH
            * (1 - FEE)
            / (1 + FEE)
            * np.stack([rule, levels[:, :, 9], neutral, hold], axis=-1)
        )


def load(study):
    db, n, start = PROTOCOLS[study]
    directory = LAB / db / "results"
    hashes = json.loads((directory / "sha256.json").read_text())
    for name in [
        ROOT / "data" / db / "terciles.csv",
        ROOT / "data/global_factors/us_factors.csv",
        directory / "capital.csv",
        directory / "monthly.csv",
    ]:
        if (
            hashlib.sha256(name.read_bytes()).hexdigest()
            != hashes[str(name.relative_to(ROOT))]
        ):
            raise ValueError(f"Historique modifié {name}")
    expected = pd.read_csv(directory / "capital.csv").query("scale==1")
    names = sorted(expected.query("window=='recent' and country!='group'").country)
    if len(set(names)) != n or len(names) != n:
        raise ValueError(study)
    if study == "H42":
        names.append("usa")
    months = pd.period_range(start, "2024-12", freq="M")
    obs = pd.read_csv(ROOT / "data" / db / "terciles.csv", float_precision="round_trip")
    rf = pd.read_csv(ROOT / "data/global_factors/us_factors.csv")
    rf = (
        rf.set_index(pd.PeriodIndex(rf.month.astype(str), freq="M")).RF.loc[months]
        / 100
    )
    wide = obs.pivot(index=["month", "location"], columns=["name", "pf"], values="ret")
    x = wide.reindex(
        index=pd.MultiIndex.from_product([months.astype(str), names]), columns=TERCILES
    )
    total = (
        x.to_numpy().reshape(len(months), len(names), 10) + rf.to_numpy()[:, None, None]
    )
    model = Balances(total)
    published = expected[expected.country.isin(names + ["group"])].copy()
    published.rename(columns={study: "selection"}, inplace=True)
    records = 0
    for (first, last), part in published.groupby(["start", "end"]):
        i = months.get_loc(first)
        j = months.get_loc(last) + 1
        values = model.range([i], [j])[0]
        calc = pd.DataFrame(values, index=names, columns=FIELDS)
        calc.loc["group"] = calc.iloc[:n].mean()
        np.testing.assert_allclose(
            calc.loc[part.country].to_numpy(),
            part[FIELDS].to_numpy(),
            rtol=1e-10,
            atol=1e-8,
        )
        records += len(part)
    if records != (n + 1) * 4 + (study == "H42"):
        raise ValueError("Soldes de référence absents")
    print(f"{study} · {records * 4} soldes de référence reproduits")
    levels = LAB / "passive_indices/monthly.csv"
    if hashlib.sha256(levels.read_bytes()).hexdigest() != INDEX_LEVELS_SHA256:
        raise ValueError("Niveaux mensuels des indices externes modifiés")
    refs = pd.read_csv(levels).query("study==@study").set_index("month")
    refs = refs.drop(columns="study").dropna(axis=1, how="all")
    if (
        not refs.index.equals(months.astype(str))
        or not np.isfinite(refs).all().all()
        or (refs <= 0).any().any()
    ):
        raise ValueError("Indices externes")
    ref_checks = pd.read_csv(LAB / "passive_indices/summary.csv").query("study==@study")
    for col in refs:
        known = ref_checks.loc[ref_checks.rule == col].set_index("window").final
        np.testing.assert_allclose(
            [refs[col].iloc[-1], CASH * refs[col].iloc[-1] / refs.loc["2016-12", col]],
            known.loc[["full", "recent"]],
            rtol=1e-10,
        )
    return model, names, n, months, refs


def windows(study):
    model, names, n, months, refs = load(study)
    index = pd.DataFrame([dict.fromkeys(refs.columns, CASH)])
    paths = pd.concat([index, refs], ignore_index=True).to_numpy()
    results = []
    for years in (1, 5, 10, 7):
        start = np.arange(len(months) - 12 * years + 1)
        if years == 7:
            start = start[-1:]
        stop = start + 12 * years
        values = model.range(start, stop)
        external = CASH * paths[stop] / paths[start]
        for j, country in enumerate(names + ["group"]):
            table = pd.DataFrame(
                values[:, :n].mean(axis=1) if country == "group" else values[:, j],
                columns=FIELDS,
            )
            if country == "group":
                table[refs.columns] = external
            elif country == "usa":
                table["SP500TR"] = external[:, refs.columns.get_loc("SP500TR")]
            table.insert(0, "end", months[stop - 1].astype(str))
            table.insert(0, "start", months[start].astype(str))
            table.insert(0, "years", years)
            table.insert(0, "country", country)
            table.insert(0, "study", study)
            results.append(table)
    return pd.concat(results, ignore_index=True)


def summarize(table):
    rows = []
    for (study, code, years), data in table.groupby(
        ["study", "country", "years"], sort=False
    ):
        if years == 7:
            continue
        data = data.set_index("start").dropna(axis=1, how="all")
        refs = data.drop(
            columns=["country", "study", "years", "end", "selection"]
        ).copy()
        refs["both"] = refs[["market", "neutral"]].max(axis=1)
        refs["initial"] = CASH
        for ref in refs:
            relative = data.selection / refs[ref] - 1
            rows.append(
                {
                    "study": study,
                    "country": code,
                    "years": years,
                    "ref": ref,
                    "windows": len(data),
                    "wins": int((relative > 0).sum()),
                    "ties": int((relative == 0).sum()),
                    "median": relative.median(),
                    "worst": relative.min(),
                    "worst_start": relative.idxmin(),
                    "best": relative.max(),
                    "best_start": relative.idxmax(),
                }
            )
    return pd.DataFrame(rows)


def main():
    all_data = pd.concat([windows(k) for k in PROTOCOLS], ignore_index=True)
    output = all_data[all_data.years != 7]
    summary = summarize(output)
    print(
        summary.query(
            "country in ('group','usa') and ref in ('market','both','hold','SP500TR','initial')"
        ).to_string(index=False, float_format=lambda x: f"{x:.3%}")
    )
    project = all_data[all_data.years == 7]
    print(project.query("country in ('group','usa')").to_string(index=False))
    DEST.mkdir(exist_ok=True)
    summary.to_csv(DEST / "summary.csv", index=False, float_format="%.14g")
    project.to_csv(DEST / "project.csv", index=False, float_format="%.14g")
    output.to_csv(
        DEST / "windows.csv.gz",
        index=False,
        float_format="%.14g",
        compression={"method": "gzip", "mtime": 0},
    )


if __name__ == "__main__":
    main()
