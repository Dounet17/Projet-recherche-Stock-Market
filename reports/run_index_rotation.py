"""Lancement unique H36–H37. Le mode --verify contrôle les archives, sans relancer."""

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import index_rotation as ir
import registry

DATA = ROOT / "data"
BASE = ROOT / "reports/lab_2026-11/index_rotation"
OUT = BASE / "results"
WINDOWS = {
    "full": ("2000", "2024"),
    "early": ("2000", "2015"),
    "recent": ("2016", "2024"),
    "lab": ("2018", "2024"),
}
CASES = {
    "base": {},
    "double": {"bps": 10},
    "stress": {"bps": 25},
    "lag": {"lag": 1},
    "interest": {"interest": True},
    "yahoo": {},
}


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def sources():
    files = [
        Path(__file__),
        ROOT / "src/index_rotation.py",
        BASE / "PROTOCOLE.md",
        DATA / "night/auction_prices.parquet",
        DATA / "french/factors_data.parquet",
    ]
    for symbol, record in json.loads((BASE / "sources.json").read_text())[
        "files"
    ].items():
        file = DATA / f"index_rotation/{symbol}.parquet"
        if digest(file) != record["sha256"]:
            raise ValueError(f"{symbol} différent de la source gelée")
        files.append(file)
    return files


def export_paths(accounts, name):
    """Traces accessibles sans les cours des fournisseurs."""
    monthly = pd.DataFrame({k: np.log1p(a.returns) for k, a in accounts.items()})
    monthly = monthly.groupby(monthly.index.to_period("M")).sum()
    monthly.to_csv(OUT / f"months_{name}.csv", index_label="month")
    if name == "full":
        monthly.groupby(monthly.index.year).sum().pipe(np.expm1).to_csv(
            OUT / "annual.csv", index_label="year"
        )
        for key in ir.PASSIVES:
            a = accounts[key]
            changed = a.held.ne(a.held.shift())
            df = pd.DataFrame(
                {"holding": a.held, "net_value": a.equity, "fees": a.fees}
            )
            df.loc[changed].to_csv(OUT / f"{key}_orders.csv", index_label="execution")
        equity = pd.DataFrame({k: a.equity for k, a in accounts.items()})
        equity.to_csv(OUT / "daily.csv", index_label="date", float_format="%.8f")
    return monthly


def compare(monthly):
    pairs = []
    for key, refs in {
        "H36": ["QQQ", "trend"],
        "H37": ["QQQ", "DIA", "half", "winner"],
        "H36_DIA": ["DIA"],
    }.items():
        for ref in refs:
            for n in (3, 12, 24):
                pairs.append(
                    {
                        "rule": key,
                        "benchmark": ref,
                        "block": n,
                        **ir.bootstrap(monthly[key] - monthly[ref], n),
                    }
                )
    tests = pd.DataFrame(pairs)
    tests.to_csv(OUT / "paired.csv", index=False)
    p = {}
    for key, refs in ir.PASSIVES.items():
        subset = tests[
            (tests.rule == key) & (tests.block == 12) & tests.benchmark.isin(refs)
        ]
        if len(subset) != len(refs):
            raise ValueError("Témoins incomplets")
        p[key] = subset.p.max()
    return pd.DataFrame({"joint": p, "holm2": ir.holm(p)})


def run():
    for key in ir.PASSIVES:
        registry.require(key)
    files = sources()
    if OUT.exists():
        raise FileExistsError("Lancement déjà engagé")
    markets = {k: ir.load_market(DATA, yahoo_only=k) for k in (False, True)}
    OUT.mkdir()
    orders = {
        k: ir.instructions(ir.total_return_levels(m.closes, m.dividends))
        for k, m in markets.items()
    }
    rows = []
    for case, params in CASES.items():
        alt = case == "yahoo"
        for label, (start, end) in WINDOWS.items():
            accounts = ir.simulate(markets[alt], orders[alt], start, end, **params)
            for key, a in accounts.items():
                ref = {
                    "H36_DIA": "DIA",
                    "H36_SPY": "SPY",
                    "H37": "half",
                    "winner": "half",
                }.get(key, "QQQ")
                rows.append(
                    {
                        "period": label,
                        "case": case,
                        "rule": key,
                        "vs": ref,
                        "start": str(a.equity.index[0].date()),
                        "end": str(a.equity.index[-1].date()),
                        **ir.metrics(a, markets[alt].rf, accounts[ref]),
                    }
                )
            if case == "base":
                monthly = export_paths(accounts, label)
                if label == "full":
                    tests = compare(monthly)
    metrics = pd.DataFrame(rows)
    metrics.to_csv(OUT / "metrics.csv", index=False)
    levels = metrics.pivot(index=["period", "case"], columns="rule", values="final")
    for key, refs in ir.PASSIVES.items():
        wins = levels[key] > levels[refs].max(axis=1)
        tests.loc[key, "economic"] = wins.loc["full", "base"]
        tests.loc[key, "robust"] = all(
            wins.loc[i]
            for i in [
                ("full", "base"),
                ("early", "base"),
                ("recent", "base"),
                ("full", "double"),
                ("full", "lag"),
            ]
        )
    tests.to_csv(OUT / "decisions.csv", index_label="rule")
    rolling = []
    for start in pd.period_range("2000-01", "2020-01", freq="M"):
        accounts = ir.simulate(
            markets[False], orders[False], str(start), str(start + 59)
        )
        rolling.append(
            {"start": str(start), **{k: a.equity.iloc[-1] for k, a in accounts.items()}}
        )
    pd.DataFrame(rolling).to_csv(OUT / "five_years.csv", index=False)
    manifest = {
        str(f.relative_to(ROOT)): digest(f)
        for f in [*files, *sorted(OUT.glob("*.csv"))]
    }
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(tests.to_string())
    print(levels.xs("base", level="case").round(2).to_string())


def verify():
    hashes = json.loads((OUT / "manifest.json").read_text())
    for name, value in hashes.items():
        if digest(ROOT / name) != value:
            raise ValueError(name)
    metrics = pd.read_csv(OUT / "metrics.csv")
    for name in WINDOWS:
        sample = metrics[(metrics.period == name) & (metrics.case == "base")].set_index(
            "rule"
        )
        logs = pd.read_csv(OUT / f"months_{name}.csv", index_col=0)
        np.testing.assert_allclose(
            ir.INITIAL * np.exp(logs.sum()), sample.final.loc[logs.columns], rtol=1e-10
        )
    print("Empreintes et capitaux finaux conformes.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true")
    if parser.parse_args().verify:
        verify()
    else:
        run()
