"""Attribution comptable de l'écart H42/H43. Aucune hypothèse de placement supplémentaire."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "reports"))
from check_style_windows import (
    CASH,
    FEE,
    LAB,
    PROTOCOLS,
    WEIGHTS,
    load,
    rebalance_factor,
)

DEST = LAB / "style_attribution"
BASKETS = ["momentum", "profitability", "value"]
COSTS = ["internal", "rebalancing"]
SPLIT = ["rank_" + k for k in BASKETS] + ["base_" + k for k in BASKETS]
COLUMNS = [*BASKETS, *COSTS, *SPLIT]


def decompose(total):
    """Renvoie contributions au taux logarithmique annuel et au solde final, par pays."""
    if (
        total.ndim != 3
        or total.shape[-1] != 10
        or min(total.shape) == 0
        or not np.isfinite(total).all()
        or total.min() <= -1
    ):
        raise ValueError("Panel mal formé")
    gross = 1 + total
    high = gross[:, :, [2, 5, 8]]
    center = gross[:, :, :9].reshape(*gross.shape[:2], 3, 3).mean(axis=-1)
    market = gross[:, :, 9]
    target = high * WEIGHTS
    before = target.sum(axis=-1)
    net = target * np.array([0.99, 0.995, 0.995]) ** (1 / 12)
    after = net.sum(axis=-1)
    ratio = np.ones_like(market)
    ratio[1:] = rebalance_factor((net / after[..., None])[:-1])
    common = np.ones_like(market)
    common[0] /= 1 + FEE
    common[-1] *= 1 - FEE
    a = after * common * ratio
    b = market * common
    columns = (
        np.concatenate(
            [
                (high - market[..., None]) * WEIGHTS,
                (after - before)[..., None],
                (after * (ratio - 1))[..., None],
                (high - center) * WEIGHTS,
                (center - market[..., None]) * WEIGHTS,
            ],
            axis=2,
        )
        * common[..., None]
    )
    np.testing.assert_allclose(columns[:, :, :5].sum(axis=-1), a - b, atol=2e-14)
    np.testing.assert_allclose(
        columns[:, :, :3], columns[:, :, 5:8] + columns[:, :, 8:], atol=2e-14
    )
    # La limite quand a = b vaut 1/b. log1p préserve les petits écarts.
    factor = np.divide(np.log1p((a - b) / b), a - b, out=1 / b, where=a != b)
    logs = (columns * factor[..., None]).sum(axis=0) * 12 / len(total)
    account = CASH * np.cumprod(a, axis=0)
    passive = CASH * np.cumprod(b, axis=0)
    money = np.zeros_like(logs)
    for t, block in enumerate(columns):
        money *= b[t, :, None]
        money += block * (CASH if t == 0 else account[t - 1, :, None])
        np.testing.assert_allclose(
            money[:, :5].sum(axis=1), account[t] - passive[t], rtol=1e-10, atol=2e-7
        )
    np.testing.assert_allclose(
        logs[:, :5].sum(axis=1),
        np.log(account[-1] / passive[-1]) * 12 / len(total),
        atol=1e-12,
    )
    return logs, money, account, passive


def study_tables(study):
    model, names, n, months, _ = load(study)
    db = PROTOCOLS[study][0]
    archive = LAB / db / "results"
    full = pd.read_csv(archive / "monthly.csv")
    published = pd.read_csv(archive / "capital.csv").query("scale==1")
    project = (
        pd.read_csv(LAB / "style_windows/project.csv")
        .query("study==@study")
        .rename(columns={"selection": study})
    )
    reference = (
        pd.read_csv(archive / "tests.csv")
        .query("ref=='market' and block==12")
        .log_gap_annual.item()
    )
    results = []
    for window, first in [
        ("full", 0),
        ("recent", months.get_loc("2017-01")),
        ("project", months.get_loc("2018-01")),
    ]:
        logs, money, account, passive = decompose(model.total[first:])
        if window == "full":
            np.testing.assert_allclose(
                logs[:n, :5].sum(axis=1).mean(), reference, atol=1e-12
            )
            for column, values in ((study, account), ("market", passive)):
                expected = full.pivot(index="month", columns="country", values=column)
                np.testing.assert_allclose(
                    values, expected.loc[months.astype(str), names], rtol=1e-11
                )
        gold = project if window == "project" else published[published.window == window]
        gross = pd.DataFrame({study: account[-1], "market": passive[-1]}, index=names)
        gross.loc["group"] = gross.iloc[:n].mean()
        gold = gold[gold.country.isin(names + ["group"])].set_index("country")
        np.testing.assert_allclose(
            gross.loc[gold.index].to_numpy(),
            gold[[study, "market"]].to_numpy(),
            rtol=1e-10,
        )
        for unit, values in (("annual_log", logs), ("usd", money)):
            table = pd.DataFrame(values, index=names, columns=COLUMNS)
            table.loc["group"] = table.iloc[:n].mean()
            table["gap"] = table[BASKETS + COSTS].sum(axis=1)
            table["rank_sum"] = table[SPLIT[:3]].sum(axis=1)
            table["base_sum"] = table[SPLIT[3:]].sum(axis=1)
            if unit == "usd":
                np.testing.assert_allclose(
                    table.gap, gross[study] - gross.market, atol=2e-7
                )
            table.index.name = "country"
            table = table.reset_index()
            table.insert(0, "unit", unit)
            table.insert(0, "window", window)
            table.insert(0, "study", study)
            results.append(table)
    return pd.concat(results, ignore_index=True)


def main():
    data = pd.concat([study_tables(k) for k in PROTOCOLS], ignore_index=True)
    summary = data[data.country.isin(["group", "usa"])].copy()
    print(
        summary[
            [
                "study",
                "country",
                "window",
                "unit",
                *BASKETS,
                *COSTS,
                "gap",
                "rank_sum",
                "base_sum",
            ]
        ]
        .round(6)
        .to_string(index=False)
    )
    DEST.mkdir(exist_ok=True)
    data.to_csv(DEST / "detail.csv", index=False, float_format="%.14g")
    summary.to_csv(DEST / "summary.csv", index=False, float_format="%.14g")


if __name__ == "__main__":
    main()
