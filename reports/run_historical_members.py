"""Lancement unique H40 et H41 sur les membres historiques américains."""

import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import historical_members as hm
from index_rotation import holm
from registry import require

DATA = ROOT / "data/historical_members"
BASE = ROOT / "reports/lab_2026-11/historical_members"
OUT = BASE / "results"
FF = ROOT / "data/french/factors_data.parquet"


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def aggregate(path):
    """Les coûts d'achat de la dernière clôture de décembre appartiennent à l'année qui débute."""
    years = path.index.year.to_numpy().copy()
    years[0] = years[1]
    return (1 + path.net).groupby(years).prod() - 1


def study(t, factors, sp):
    growth = hm.marked_growth(t)
    rows = []
    removals = []
    counts = []
    annual = {}
    monthly = {}
    ends = hm.month_ends(t.dates)
    for window, begin, end in [
        ("full", 1971, 2015),
        ("early", 1971, 1992),
        ("late", 1993, 2015),
    ]:
        first = ends[t.dates[ends].year == begin - 1][-1]
        last = ends[t.dates[ends].year == end][-1]
        events = hm.schedule(t, first, last)
        if len(events) != 12 * (end - begin + 1):
            raise ValueError("Nombre de signaux incorrect")
        if window == "full":
            for i, targets in events.items():
                counts.append(
                    {
                        "signal": t.dates[i - 1],
                        "execution": t.dates[i],
                        "eligible": len(targets["monthly"]),
                        "selected": len(targets["H40"]),
                        "overlap": len(set(targets["H40"]) & set(targets["H41"])),
                    }
                )
        daily = factors.iloc[first : last + 1].copy()
        daily.iloc[0] = 0.0
        market = daily["Mkt-RF"] + daily.RF
        passive = pd.DataFrame(
            {
                "net": market,
                "nav": hm.CAPITAL * (1 + market).cumprod(),
                "cash": 0.0,
                "fees": 0.0,
                "traded": 0.0,
            }
        )
        rows.append(
            {
                "period": window,
                "case": "passive",
                "rule": "market",
                **hm.stats(passive, daily.RF, market),
            }
        )
        ref = sp.loc[begin:end]
        total = (1 + ref).prod()
        rows.append(
            {
                "period": window,
                "case": "passive",
                "rule": "sp500",
                "final": hm.CAPITAL * total,
                "cagr": total ** (1 / len(ref)) - 1,
            }
        )
        if window == "full":
            annual["sp500"] = ref
            annual["market"] = aggregate(passive)
            monthly["market"] = passive.nav
        for case, (scale, haircut) in hm.SCENARIOS.items():
            for book in hm.BOOKS:
                path, exits = hm.simulate(
                    t, growth, events, first, last, book, scale, haircut
                )
                rows.append(
                    {
                        "period": window,
                        "case": case,
                        "rule": book,
                        "removed_or_stale": len(exits),
                        "unquoted": sum(x["stale"] for x in exits),
                        "haircut_usd": sum(x["loss"] for x in exits),
                        **hm.stats(path, daily.RF, market),
                    }
                )
                if case == "central" and window == "full":
                    annual[book] = aggregate(path)
                    monthly[book] = path.nav
                    removals.extend({"rule": book, **e} for e in exits)
    table = pd.DataFrame(rows)
    years = pd.DataFrame(annual).rename_axis("year")
    for key in years:
        value = table.loc[
            table.period.eq("full")
            & table.case.isin(["central", "passive"])
            & table.rule.eq(key),
            "final",
        ].item()
        np.testing.assert_allclose(
            value, hm.CAPITAL * (1 + years[key]).prod(), rtol=1e-10
        )
    tests = hm.inference(years)
    verdict = tests.groupby("rule").p.max().rename("p_joint").to_frame()
    verdict["holm2"] = holm(verdict.p_joint)
    for key in verdict.index:

        def beats(period, case, key=key):
            a = (
                table[table.period.eq(period) & table.case.isin([case, "passive"])]
                .set_index("rule")
                .final
            )
            return a[key] > max(a.sp500, a.market)

        hit = beats("full", "central")
        center = (
            table[table.period.eq("full") & table.case.eq("central")]
            .set_index("rule")
            .final
        )
        robust = (
            hit
            and center[key] > center.monthly
            and (key != "H41" or center.H41 > center.H40)
            and beats("full", "double")
            and all(beats(k, "central") for k in ("early", "late"))
        )
        verdict.loc[key, "economic"] = hit
        verdict.loc[key, "robust"] = robust
    levels = pd.DataFrame(monthly)
    return {
        "metrics": table,
        "annual": years.reset_index(),
        "paired": tests,
        "decisions": verdict.reset_index(),
        "counts": pd.DataFrame(counts),
        "monthly": levels.groupby(levels.index.to_period("M"))
        .last()
        .rename_axis("month")
        .reset_index(),
        "exits": pd.DataFrame(removals),
    }


def main():
    for key in ("H40", "H41"):
        require(key)
    manifest = json.loads((BASE / "sources.json").read_text())
    for name, value in manifest["saved"].items():
        if sha(DATA / name) != value:
            raise ValueError(f"{name} révisé")
    periods = pd.read_parquet(DATA / "membership.parquet")
    prices = pd.read_parquet(
        DATA / "prices.parquet", columns=["ticker", "date", "source", "adj_close"]
    )
    factors = pd.read_parquet(FF, columns=["Mkt-RF", "RF"]).loc["1970":"2015"]
    sp = pd.read_csv(DATA / "benchmark.csv", index_col="year").sp500_percent / 100
    if not sp.index.equals(pd.RangeIndex(1971, 2016)) or not np.isfinite(sp).all():
        raise ValueError("Référence annuelle incorrecte")
    t = hm.tape(factors.index, periods, prices)
    del prices
    OUT.mkdir(exist_ok=False)
    files = [
        Path(__file__),
        ROOT / "src/historical_members.py",
        ROOT / "src/index_rotation.py",
        BASE / "PROTOCOLE.md",
        FF,
        BASE / "sources.json",
    ]
    manifest["frozen"] = {str(file.relative_to(ROOT)): sha(file) for file in files}
    (OUT / "inputs.json").write_text(json.dumps(manifest, indent=2) + "\n")
    tables = study(t, factors, sp)
    for name, frame in tables.items():
        frame.to_csv(OUT / f"{name}.csv", index=False)
    print(
        tables["metrics"]
        .query("case in ['central','passive']")
        .round(5)
        .to_string(index=False)
    )
    print(tables["decisions"].to_string(index=False))


if __name__ == "__main__":
    main()
