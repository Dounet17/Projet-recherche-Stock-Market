"""Lancement unique H44, vérification hors simulation avec --verify."""

import argparse
import json
import platform
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "reports")]

from liquid_fusion_book import RECORDS, SPECS, book, replay
from liquid_fusion_data import DATA, INPUTS, calendar, load_tape
from run_liquid_fusion import sha
from stock_styles_data import ARCHIVE, corrections, season

from liquid_fusion import STARTS, summaries
from literature_portfolios import END
from registry import require
from stock_styles import STYLES, allocations, comparisons, decision

LAB = ROOT / "reports/lab_2026-11/stock_styles"
OUTPUT = LAB / "results"
LARGE = {"daily", "scores", "executions", "filings"}
CODE = [
    "src/stock_styles.py",
    "src/liquid_fusion.py",
    "src/literature_portfolios.py",
    "src/literature_account.py",
    "src/night_data.py",
    "src/registry.py",
    "src/lab.py",
    "src/events.py",
    "reports/liquid_fusion_data.py",
    "reports/liquid_fusion_book.py",
    "reports/run_liquid_fusion.py",
    "reports/stock_styles_data.py",
    "reports/prepare_literature_assets.py",
    "reports/run_stock_styles.py",
    "tests/test_stock_styles.py",
    "reports/lab_2026-11/stock_styles/PROTOCOLE.md",
]


def run_accounts(tape, scores, riskfree):
    daily, executions, attribution, exceptions = [], [], [], []
    dates = tape.opens.index
    scenarios = {**SPECS, "free": {"cost_factor": 0.0}}
    for period, start in STARTS.items():
        orders = allocations(scores, dates[dates.get_loc(start) - 1])
        ids = sorted({sid for rule in orders.values() for series in rule.values() for sid in series})
        central = book(tape, ids, "central")
        other = {key: book(tape, ids, key) for key in ["no_alert", "bar_open"]}
        spy = central.simulate(orders["SPY"], start, END)[0].ret.to_numpy()
        for name, plan in orders.items():
            ident = {"period": period, "portfolio": name}
            for spec, kwargs in scenarios.items():
                path, unusual = other.get(spec, central).simulate(plan, start, END, **kwargs)
                daily.append(path[RECORDS].assign(spec=spec, **ident))
                if spec == "central":
                    original, lines, attr = replay(central, tape, plan, start, END, spy)
                    pd.testing.assert_frame_equal(
                        path[RECORDS], original, check_exact=False, rtol=1e-10, atol=1e-9
                    )
                    executions.append(lines.assign(spec=spec, **ident))
                    attribution.append(attr.assign(**ident))
                    exceptions.extend((period, name, *event) for event in unusual)
            rounded, lines, _ = replay(central, tape, plan, start, END, spy, rounding=True)
            executions.append(lines.assign(spec="whole_targets", **ident))
            daily.append(rounded.assign(spec="whole_targets", **ident))
    paths = pd.concat(daily, ignore_index=True)
    paths["rf"] = paths.realization.map(riskfree)
    if paths.rf.isna().any():
        raise ValueError("Taux RF absent")
    return {
        "daily": paths,
        "executions": pd.concat(executions, ignore_index=True),
        "attribution": pd.concat(attribution, ignore_index=True),
        "exceptions": pd.DataFrame(
            exceptions, columns=["period", "portfolio", "entry", "security_id", "factor", "prior_weight"]
        ),
    }


def diagnostics(daily):
    accounts = summaries(daily)
    paired = comparisons(daily)
    central = daily.loc[daily.spec.eq("central")].copy()
    central["year"] = central.realization.dt.year
    central["gross"] = central.ret.add(1)
    annual = central.groupby(["period", "portfolio", "year"]).agg(
        gross=("gross", "prod"), final_usd=("equity", "last"), fees_usd=("fees", "sum")
    )
    annual["net_return"] = annual.pop("gross") - 1
    return {
        "accounts": accounts,
        "comparisons": paired,
        "verdict": decision(accounts, paired),
        "annual": annual.reset_index(),
    }


def validate(tables):
    scores = tables["scores"]
    counts = tables["counts"].set_index("decision")
    by_day = scores.groupby("decision")
    if len(counts) != 84 or not counts.index.is_unique:
        raise ValueError("Dates des décisions incorrectes")
    for col in ["security_id", "cik"]:
        if not by_day[col].nunique().eq(by_day.size()).all():
            raise ValueError("Titre ou émetteur en double")
    if not (
        scores.filed.lt(scores.decision)
        & scores.shares_date.le(scores.filed)
        & scores.fiscal_end.le(scores.shares_date)
        & scores.status.eq("ok")
    ).all():
        raise ValueError("Dépôt inutilisable")
    np.testing.assert_array_equal(by_day.size(), counts.eligible)
    np.testing.assert_array_equal((by_day.size() + 2) // 3, counts.tercile)
    for name in STYLES:
        np.testing.assert_array_equal(by_day["pick_" + name].sum(), counts.tercile)
    np.testing.assert_allclose(by_day.weight.sum(), 1, atol=1e-12, rtol=0)
    expected = sum(scores["pick_" + name] * w for name, w in STYLES.items()) / scores.decision.map(
        counts.tercile
    )
    np.testing.assert_allclose(expected, scores.weight, atol=1e-12, rtol=0)
    market = tables["daily"]
    trades = tables["executions"]
    for (period, name), group in tables["attribution"].groupby(["period", "portfolio"]):
        cohort = market[market.period.eq(period)]
        paths = cohort[cohort.portfolio.eq(name)]
        end = paths.loc[paths.spec.eq("central"), "equity"].iloc[-1]
        spy = cohort.loc[cohort.portfolio.eq("SPY") & cohort.spec.eq("central"), "equity"].iloc[-1]
        np.testing.assert_allclose(
            [group.contribution_usd.sum(), group.excess_vs_spy_usd.sum()],
            [end - 10_000, end - spy],
            rtol=0,
            atol=1e-6,
        )
        for spec in ("central", "whole_targets"):
            lines = trades.loc[trades.period.eq(period) & trades.portfolio.eq(name) & trades.spec.eq(spec)]
            np.testing.assert_allclose(
                lines.fee_usd.sum(), paths.loc[paths.spec.eq(spec), "fees"].sum(), rtol=0, atol=1e-7
            )
            if spec == "whole_targets":
                lots = lines.loc[lines.executable, "filled_usd"] / lines.loc[lines.executable, "raw_open"]
                np.testing.assert_allclose(lots, lots.round(), rtol=0, atol=1e-8)


def verify(folder):
    archive = json.loads((folder / "manifest.json").read_text())
    for item, signature in archive["outputs"].items():
        if sha(folder / item) != signature:
            raise ValueError(f"{item} modifié")
    tables = {}
    dates = {
        "daily": ["entry", "realization"],
        "counts": ["decision"],
        "scores": ["filed", "decision", "shares_date", "fiscal_end"],
    }
    for name in ("scores", "daily", "executions", "attribution", "counts"):
        tables[name] = pd.read_csv(
            folder / (name + (".csv.gz" if name in LARGE else ".csv")),
            parse_dates=dates.get(name, False),
            keep_default_na=False,
            na_values=[""],
            float_precision="round_trip",
        )
    validate(tables)
    for name, actual in diagnostics(tables["daily"]).items():
        previous = pd.read_csv(folder / f"{name}.csv", float_precision="round_trip")
        pd.testing.assert_frame_equal(
            actual, previous, check_exact=False, check_dtype=False, rtol=1e-9, atol=1e-9
        )
    print(f"{len(tables['daily'])} intervalles, poids, frais et tests vérifiés.", flush=True)


def publish(tables, registration):
    validate(tables)
    tables.update(diagnostics(tables["daily"]))
    with tempfile.TemporaryDirectory(dir=LAB) as tmp:
        folder = Path(tmp) / OUTPUT.name
        folder.mkdir()
        for name, table in tables.items():
            if name in LARGE:
                table.to_csv(
                    folder / f"{name}.csv.gz", index=False, compression={"method": "gzip", "mtime": 0}
                )
            else:
                table.to_csv(folder / f"{name}.csv", index=False)
        manifest = {
            "created_utc": pd.Timestamp.now(tz="UTC").isoformat(),
            "git": subprocess.check_output(
                ["git", "-C", str(ROOT), "rev-parse", "HEAD"], text=True
            ).strip(),
            "registered": registration,
            "versions": {
                "python": platform.python_version(),
                "numpy": np.__version__,
                "pandas": pd.__version__,
                "pyarrow": pa.__version__,
            },
            "code": {file: sha(ROOT / file) for file in CODE},
            "inputs": {
                **{file: sha(DATA / file) for file in INPUTS.values()},
                str(ARCHIVE): sha(DATA / ARCHIVE),
                **{
                    str(p.relative_to(DATA)): sha(p)
                    for p in sorted((DATA / "night/auctions_raw").glob("batch_*.parquet"))
                },
            },
            "outputs": {p.name: sha(p) for p in sorted(folder.iterdir())},
        }
        (folder / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
        verify(folder)
        folder.rename(OUTPUT)


def main():
    if OUTPUT.exists():
        raise FileExistsError("Résultats déjà publiés. Employer --verify.")
    registration = require("H44")
    if (ROOT / registration["protocole"]).resolve() != LAB / "PROTOCOLE.md":
        raise ValueError("Registre incohérent pour H44")
    pa.set_cpu_count(2)
    pa.set_io_thread_count(2)
    dates, decisions = calendar()
    print("Rapprochement des barres et enchères.", flush=True)
    tape = load_tape(dates, decisions)
    tables = {"corrections": corrections(tape)}
    tables.update(season(tape, decisions))
    print("Comptes des règles et des témoins figés.", flush=True)
    riskfree = pd.read_parquet(
        DATA / INPUTS["french"],
        columns=["RF"],
        filters=[("date", ">=", dates[0]), ("date", "<=", dates[-1])],
    ).RF
    tables.update(run_accounts(tape, tables["scores"], riskfree))
    publish(tables, registration)
    print(tables["verdict"].to_string(index=False), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    verify(OUTPUT) if args.verify else main()
