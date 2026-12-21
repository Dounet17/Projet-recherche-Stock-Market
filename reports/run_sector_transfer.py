"""H39, transfert historique de H36 sur les séries sectorielles de French."""

import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import registry
from index_rotation import CASH, account, bootstrap, instructions, metrics

BASE = ROOT / "reports/lab_2026-11/sector_transfer"
SECTORS = ROOT / "data/french/ind12_value.parquet"
FACTORS = ROOT / "data/french/factors_data.parquet"
CASES = {
    "base": (5, False),
    "stress": (25, False),
    "historic": (100, False),
    "interest": (5, True),
}


def targets(returns):
    """Correspondance des supports. Les rôles QQQ et DIA reprennent la règle gelée, sans rotation."""
    prices = (1 + returns).cumprod()
    internal = prices.rename(
        columns={
            "BusEq": "QQQ",
            "Market": "DIA",
            "NoDur": "XLP",
            "Hlth": "XLV",
            "Utils": "XLU",
        }
    )
    plan = instructions(internal)
    return (
        plan[["H36", "trend", "H36_DIA", "QQQ", "DIA"]]
        .rename(
            columns={
                "H36": "H39",
                "H36_DIA": "filtered_market",
                "QQQ": "BusEq",
                "DIA": "Market",
            }
        )
        .replace({"QQQ": "BusEq", "DIA": "Market"})
    )


def study(returns, rf):
    if (
        not returns.index.equals(rf.index)
        or not returns.index.is_unique
        or not returns.index.is_monotonic_increasing
    ):
        raise ValueError("Calendriers incohérents")
    if (
        not np.isfinite(returns).all().all()
        or not np.isfinite(rf).all()
        or (returns <= -1).any().any()
    ):
        raise ValueError("Rendements manquants ou perte totale")
    plan = targets(returns)
    rows = []
    for period, start, end in (
        ("full", "1928", "1998"),
        ("early", "1928", "1962"),
        ("late", "1963", "1998"),
    ):
        selected = plan.loc[start:end]
        index = selected.index
        scale = (len(index) - 1) / ((index[-1] - index[0]).days / 365.25) / 252
        for case, (bps, interest) in CASES.items():
            gains = 1 + returns.loc[index]
            gains[CASH] = 1 + rf.loc[index] if interest else 1.0
            books = {k: account(selected[k], gains, bps) for k in selected}
            for name, book in books.items():
                ref = "Market" if name in ("Market", "filtered_market") else "BusEq"
                values = metrics(book, rf, books[ref])
                values["alpha"] *= scale
                values["sharpe"] *= np.sqrt(scale)
                values["volatility"] *= np.sqrt(scale)
                rows.append(
                    {
                        "period": period,
                        "case": case,
                        "rule": name,
                        "vs": ref,
                        "start": str(index[0].date()),
                        "end": str(index[-1].date()),
                        **values,
                    }
                )
            if period == "full" and case == "base":
                paths = pd.DataFrame({k: np.log1p(a.returns) for k, a in books.items()})
                monthly = paths.groupby(index.to_period("M")).sum()
    diff = monthly.H39 - monthly.BusEq
    return pd.DataFrame(rows), monthly, bootstrap(diff, seed=39)


def main():
    registry.require("H39")
    folder = BASE / "results"
    folder.mkdir(exist_ok=False)
    files = [
        Path(__file__),
        ROOT / "src/index_rotation.py",
        SECTORS,
        FACTORS,
        BASE / "PROTOCOLE.md",
    ]
    hashes = {
        str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in files
    }
    (folder / "inputs.json").write_text(json.dumps(hashes, indent=2) + "\n")
    filters = [("date", "<", pd.Timestamp("1999-01-01"))]
    returns = pd.read_parquet(
        SECTORS, columns=["BusEq", "NoDur", "Hlth", "Utils"], filters=filters
    )
    factors = pd.read_parquet(FACTORS, columns=["Mkt-RF", "RF"], filters=filters)
    returns["Market"] = factors["Mkt-RF"] + factors.RF
    if len(returns) != 19360 or returns.index.max() != pd.Timestamp("1998-12-31"):
        raise ValueError("Couverture historique modifiée")
    table, monthly, paired = study(returns, factors.RF)
    table.to_csv(folder / "metrics.csv", index=False)
    monthly.to_csv(folder / "monthly.csv", index_label="month")
    pd.DataFrame([paired]).to_csv(folder / "paired.csv", index=False)
    print(
        table.pivot(index=["period", "case"], columns="rule", values="final")
        .round()
        .to_string()
    )
    print(paired)


if __name__ == "__main__":
    main()
