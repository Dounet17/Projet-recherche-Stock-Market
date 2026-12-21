"""H38. Un seul lancement sur les paniers de fonds depuis la racine du dépôt.

    OPENBLAS_NUM_THREADS=1 venv/bin/python -I reports/run_factor_etfs.py
"""

import hashlib
import json
import sys
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import factor_etfs as fe
import registry
from global_factors_inference import DRAWS, paired_blocks

WORK = ROOT / "reports/lab_2026-11/factor_etfs"
CACHE = ROOT / "data/factor_etfs"
SEED = 3839


def decision(performance, tests):
    primary = tests.loc[tests.block == 6]
    required = {(region, name) for region in fe.STYLES for name in ("hold", *fe.INDICES[region])}
    if (set(zip(primary.region, primary.benchmark, strict=True)) != required or len(primary) != len(required)
            or not primary.p.between(0, 1).all()):
        raise ValueError("Comparaisons primaires incomplètes")
    joint = float(primary.p.max())
    checks = performance[performance.scenario.isin(["central", "double"])]
    result = {"p_joint": joint, "p_bonferroni_two": min(1.0, 2 * joint)}
    for scheme in ("central", "double"):
        gaps = []
        for region in fe.STYLES:
            sub = checks[(checks.scenario == scheme) & (checks.region == region)].set_index("account")
            if not sub.index.is_unique or set(sub.index) != set(fe.strategies(region)):
                raise ValueError("Compte de comparaison manquant")
            gaps.extend((sub.loc["H38", "final"] - sub.drop(index="H38").final).tolist())
        result[f"min_gap_{scheme}"] = float(min(gaps))
    result["liquidation_complete"] = bool(checks.unliquidated.le(fe.EPS).all())
    if result["min_gap_central"] <= 0:
        outcome = "echec"
    elif result["min_gap_double"] > 0 and result["liquidation_complete"] and joint < 0.025:
        outcome = "transfert_encourageant"
    else:
        outcome = "nulle"
    return {**result, "outcome": outcome}


def study(market, draws=DRAWS):
    market.validate()
    summaries, ledgers, monthly, annual, gaps = [], [], [], [], {}
    for region in fe.STYLES:
        for scenario, friction in fe.SCENARIOS.items():
            paths, returns = {}, {}
            for name, allocation in fe.strategies(region).items():
                history, trades = fe.run_account(market, allocation, name == "H38", friction)
                key = {"region": region, "scenario": scenario, "account": name}
                summaries.append({**key, **fe.summarize(history, trades, market.rf)})
                if scenario != "central":
                    continue
                ledgers.append(trades.assign(region=region, account=name))
                paths[name] = history.nav
                returns[name] = fe.monthly_returns(history)
            if scenario != "central":
                continue
            frame = pd.DataFrame(paths)
            by_month = frame.groupby(frame.index.to_period("M")).last()
            by_year = frame.groupby(frame.index.year).last()
            annual_returns = by_year / by_year.shift(fill_value=fe.CASH) - 1
            annual.append(annual_returns.assign(region=region).rename_axis("year").reset_index())
            monthly.append(by_month.assign(region=region).rename_axis("month").reset_index())
            for name in ("hold", *fe.INDICES[region]):
                gaps[(region, name)] = np.log1p(returns["H38"]) - np.log1p(returns[name])
    differences = pd.DataFrame(gaps)
    differences.columns = pd.MultiIndex.from_tuples(differences.columns, names=["region", "benchmark"])
    tests = pd.concat([
        paired_blocks(differences, length=block, seed=SEED, draws=draws).reset_index()
        for block in (3, 6, 12)
    ], ignore_index=True)
    performance = pd.DataFrame(summaries)
    return {
        "results": pd.DataFrame([decision(performance, tests)]),
        "performance": performance, "tests": tests, "orders": pd.concat(ledgers, ignore_index=True),
        "monthly": pd.concat(monthly, ignore_index=True), "annual": pd.concat(annual, ignore_index=True),
    }


def main():
    row = registry.require("H38")
    folder = WORK / "results"
    if folder.exists():
        raise FileExistsError("Lancement H38 déjà effectué")
    data = fe.load_market(CACHE, WORK / "sources.json")
    files = (
        "src/factor_etfs.py", "src/global_factors_inference.py", "src/global_factors.py",
        "reports/download_factor_etfs.py", "reports/prepare_factor_etfs.py", "reports/run_factor_etfs.py",
        "tests/test_factor_etfs.py", "reports/lab_2026-11/factor_etfs/PROTOCOL.md",
        "reports/lab_2026-11/factor_etfs/sources.json",
    )
    meta = {
        "launched_utc": datetime.now(UTC).isoformat(), "registry": row,
        "numpy": np.__version__, "pandas": pd.__version__, "python": sys.version,
        "sha256": {file: hashlib.sha256((ROOT / file).read_bytes()).hexdigest() for file in files},
    }
    folder.mkdir(exist_ok=False)
    (folder / "launch.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n")
    output = study(data)
    for name, frame in output.items():
        frame.to_csv(folder / f"{name}.csv", index=False, float_format="%.13g")
    print(output["results"].to_string(index=False))


if __name__ == "__main__":
    main()
