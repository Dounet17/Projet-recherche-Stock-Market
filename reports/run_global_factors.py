"""Lancement unique H34–H35, bloqué après clôture du registre.

    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 venv/bin/python -I reports/run_global_factors.py
"""

from __future__ import annotations

import hashlib
import json
import sys
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import global_factors as gf
import global_factors_inference as inference
import registry

WORK = ROOT / "reports/lab_2026-11/global_factors"
SOURCE = ROOT / "data/global_factors"
SCENARIOS = {"free": 0.0, "central": 1.0, "double": 2.0}


def intervals(region):
    return {
        "full": (gf.TESTS[region], gf.END),
        "early": (gf.TESTS[region], "2016-12"),
        "recent": ("2017-01", gf.END),
        "project": ("2018-01", gf.END),
    }


def fit_table(models):
    rows = []
    for year, fit in models.items():
        for key in fit.beta.index:
            rows.append({
                "year": year, "end": str(fit.end), "months": fit.n, "variable": key,
                "mean": fit.mean[key], "scale": fit.scale[key], "beta": fit.beta[key],
            })
    return pd.DataFrame(rows)


def compare(paths, label):
    """Les coûts de chaque scénario s'appliquent aux deux membres de chaque paire."""
    rows = []
    for candidate, benchmarks in gf.BENCHMARKS.items():
        for ref in benchmarks:
            active = paths[candidate].nav.iat[-1]
            passive = paths[ref].nav.iat[-1]
            years = len(paths[candidate]) / 12
            rows.append({
                **label, "candidate": candidate, "benchmark": ref, "difference_usd": active - passive,
                "log_gap_annual": np.log(active / passive) / years,
                "extra_drag_to_tie": 1 - (passive / active) ** (1 / years),
            })
    return rows


def rolling_table(returns, plans, paths, region):
    names = ("H34", "H35", "market", "passive")
    wealth = {key: gf.rolling_capital(returns, plans[key], paths[key]) for key in names}
    return pd.DataFrame({"region": region, **wealth}).rename_axis("end_month").reset_index()


def test_table(spreads, draws):
    frame = pd.DataFrame(spreads)
    frame.columns = pd.MultiIndex.from_tuples(frame.columns, names=["region", "candidate", "benchmark"])
    return pd.concat([
        inference.paired_blocks(frame, length=block, draws=draws).reset_index()
        for block in (6, inference.BLOCK, 24)
    ], ignore_index=True)


def decision(tests, gaps):
    """Les verdicts définitifs nécessitent la correction de campagne par le coordinateur."""
    result = inference.aggregate(tests)
    main = gaps[(gaps.window == "full") & gaps.region.isin(["us", "ex_us"])]
    for scenario in ("central", "double"):
        by_cost = main[main.scenario == scenario]
        min_gap = by_cost.groupby("candidate").difference_usd.min()
        result[f"min_gap_{scenario}"] = min_gap
        if scenario == "central":
            passives = by_cost[by_cost.benchmark != "H34"]
            result["behind_passive"] = passives.groupby("candidate").difference_usd.min() <= 0
    result["meets_economics"] = (result.min_gap_central > 0) & (result.min_gap_double > 0)
    return result.reset_index()


def study(panels, draws=inference.DRAWS):
    """Étude sans écriture sur disque. Le test d'intégration utilise des séries artificielles."""
    models = gf.train_models(panels["us"], range(1991, 2025))
    metrics, comparisons, exposures, rolling, paths_full, forecasts = [], [], [], [], [], []
    paired = {}
    for region, panel in panels.items():
        forecast = gf.forecast(panel, models, gf.TESTS[region])
        forecasts.append(forecast.assign(region=region).rename_axis("month").reset_index())
        for window, (start, end) in intervals(region).items():
            current = panel.loc[start:end]
            returns = gf.assets(current)
            plans = gf.allocations(current, forecast.loc[start:end, "weight"])
            label = {"region": region, "window": window, "start": start, "end": end}
            for scenario, scale in SCENARIOS.items():
                paths = {name: gf.account(returns, plan, scale) for name, plan in plans.items()}
                key = {**label, "scenario": scenario}
                for name, path in paths.items():
                    metrics.append({**key, "account": name, **inference.summarize(path, current.RF)})
                comparisons.extend(compare(paths, key))
                if window != "full" or scenario != "central":
                    continue
                rolling.append(rolling_table(returns, plans, paths, region))
                for name, references in gf.BENCHMARKS.items():
                    for styles in (False, True):
                        exposures.append({
                            "region": region, "account": name, "model": "six_factors" if styles else "market",
                            **inference.attribution(paths[name].net, current, styles),
                        })
                    if region in ("us", "ex_us"):
                        for ref in references:
                            gap = np.log1p(paths[name].net) - np.log1p(paths[ref].net)
                            paired[(region, name, ref)] = gap
                monthly = pd.DataFrame({name: path.nav for name, path in paths.items()})
                monthly["region"] = region
                paths_full.append(monthly.rename_axis("month").reset_index())
    tests = test_table(paired, draws)
    gaps = pd.DataFrame(comparisons)
    performance = pd.DataFrame(metrics)
    free = performance[performance.scenario == "free"].set_index(["region", "window", "account"]).final
    central = performance[performance.scenario == "central"].set_index(["region", "window", "account"]).final
    same = gaps[gaps.scenario == "central"]
    free_passives = []
    for row in same.itertuples(index=False):
        if row.benchmark in {"passive", "market"}:
            key = row.region, row.window
            free_passives.append({
                "region": row.region, "window": row.window, "candidate": row.candidate,
                "benchmark": row.benchmark,
                "gap_vs_free_usd": central[(*key, row.candidate)] - free[(*key, row.benchmark)],
            })
    return {
        "results": decision(tests, gaps), "performance": performance, "comparisons": gaps,
        "monthly": pd.concat(paths_full, ignore_index=True),
        "rolling_5y": pd.concat(rolling, ignore_index=True), "risk": pd.DataFrame(exposures),
        "forecasts": pd.concat(forecasts, ignore_index=True), "coefficients": fit_table(models),
        "tests": tests, "free_benchmarks": pd.DataFrame(free_passives),
    }


def provenance(rows):
    names = (
        "src/global_factors.py", "src/global_factors_inference.py", "reports/run_global_factors.py",
        "reports/download_global_factors.py", "tests/test_global_factors.py",
        "reports/lab_2026-11/global_factors/PROTOCOL.md", "reports/lab_2026-11/global_factors/sources.json",
    )
    return {
        "launched_utc": datetime.now(UTC).isoformat(),
        "registry": rows, "numpy": np.__version__, "pandas": pd.__version__, "python": sys.version,
        "sha256": {file: hashlib.sha256((ROOT / file).read_bytes()).hexdigest() for file in names},
    }


def main():
    rows = [registry.require(name) for name in gf.BENCHMARKS]
    folder = WORK / "results"
    if folder.exists():
        raise FileExistsError("Étude déjà lancée, examiner le journal avant toute correction")
    panels = {name: gf.load_panel(name, SOURCE, WORK / "sources.json") for name in gf.STARTS}
    audit = provenance(rows)
    folder.mkdir(exist_ok=False)
    (folder / "launch.json").write_text(json.dumps(audit, indent=2, ensure_ascii=False) + "\n")
    output = study(panels)
    for name, frame in output.items():
        frame.to_csv(folder / f"{name}.csv", index=False, float_format="%.13g")
    print(output["results"].to_string(index=False))


if __name__ == "__main__":
    main()
