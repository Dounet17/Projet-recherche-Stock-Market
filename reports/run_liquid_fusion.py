"""Lancement unique H32 et H33. --verify contrôle les sorties archivées sans simuler de nouveau."""

import argparse
import hashlib
import json
import platform
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import scipy

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "reports")]
from liquid_fusion_book import simulate
from liquid_fusion_data import DATA, INPUTS, calendar, filings, load_tape

from liquid_fusion import MODELS, comparisons, snapshot, summaries, verdicts
from registry import require

LAB = ROOT / "reports/lab_2026-11/liquid_fusion"
OUTPUT = LAB / "results"
LARGE = {"daily", "scores", "executions"}
CODE = [
    "src/liquid_fusion.py",
    "src/literature_portfolios.py",
    "src/literature_account.py",
    "src/night_data.py",
    "src/registry.py",
    "src/events.py",
    "src/lab.py",
    "reports/liquid_fusion_data.py",
    "reports/liquid_fusion_book.py",
    "reports/prepare_literature_assets.py",
    "reports/run_liquid_fusion.py",
    "reports/lab_2026-11/liquid_fusion/PROTOCOLE.md",
]


def sha(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def season(tape, decisions, proofs):
    trace = []
    for day in decisions:
        pool = snapshot(day, tape.closes, tape.raw_close, tape.liquidity, tape.symbols, *proofs)
        # Diagnostics rétrospectifs après construction intégrale de la sélection.
        alerts = tape.alerts.loc[:day, pool.security_id].tail(252).sum()
        pool["alert_days"] = pool.security_id.map(alerts)
        pool["other_symbol"] = pool.symbol.ne(pool.security_id.str.split("#").str[0])
        trace.append(pool)
    return pd.concat(trace, ignore_index=True)


def metrics(daily):
    accounts = summaries(daily)
    tests = comparisons(daily)
    annual = daily.loc[daily.spec.eq("central")].copy()
    annual["year"] = annual.realization.dt.year
    annual["gross"] = 1 + annual.ret
    groups = annual.groupby(["period", "portfolio", "year"])
    years = groups.agg(gross=("gross", "prod"), final_usd=("equity", "last"), fees_usd=("fees", "sum"))
    years["net_return"] = years.pop("gross") - 1
    return {
        "accounts": accounts,
        "comparisons": tests,
        "verdicts": verdicts(accounts, tests),
        "annual": years.reset_index(),
    }


def check_totals(tables):
    daily = tables["daily"]
    trades = tables["executions"]
    attr = tables["attribution"]
    for (period, portfolio), group in attr.groupby(["period", "portfolio"]):
        cohort = daily.loc[daily.period.eq(period)]
        held = cohort.loc[cohort.portfolio.eq(portfolio)]
        central = held.loc[held.spec.eq("central")]
        market = cohort.loc[cohort.portfolio.eq("SPY") & cohort.spec.eq("central")]
        np.testing.assert_allclose(
            [group.contribution_usd.sum(), group.excess_vs_spy_usd.sum()],
            [
                central.equity.iloc[-1] - 10_000,
                central.equity.iloc[-1] - market.equity.iloc[-1],
            ],
            rtol=0,
            atol=1e-6,
        )
        for spec in ("central", "whole_targets"):
            lines = trades.loc[
                trades.period.eq(period) & trades.portfolio.eq(portfolio) & trades.spec.eq(spec)
            ]
            np.testing.assert_allclose(
                lines.fee_usd.sum(),
                held.loc[held.spec.eq(spec), "fees"].sum(),
                atol=1e-7,
            )
            if spec == "whole_targets":
                shares = lines.loc[lines.executable, "filled_usd"] / lines.loc[lines.executable, "raw_open"]
                np.testing.assert_allclose(shares, shares.round(), rtol=0, atol=1e-8)
    scores = tables["scores"]
    assert_size = scores.groupby("decision").cik.nunique()
    if len(assert_size) != 84 or not assert_size.eq(50).all():
        raise ValueError("Nombre de paniers ou d'émetteurs incorrect")
    for model in (*MODELS, "trend"):
        if not scores.groupby("decision")[f"pick_{model}"].sum().eq(10).all():
            raise ValueError(f"{model} : nombre de positions incorrect")


def verify(folder):
    manifest = json.loads((folder / "manifest.json").read_text())
    for name, expected in manifest["outputs"].items():
        if sha(folder / name) != expected:
            raise ValueError(f"Empreinte invalide {name}")
    tables = {}
    for name in (*sorted(LARGE), "attribution"):
        suffix = ".csv.gz" if name in LARGE else ".csv"
        tables[name] = pd.read_csv(
            folder / (name + suffix),
            parse_dates=["entry", "realization"] if name == "daily" else False,
            float_precision="round_trip",
            keep_default_na=False,
            na_values=[""],
        )
    check_totals(tables)
    for name, recalculated in metrics(tables["daily"]).items():
        expected = pd.read_csv(folder / f"{name}.csv", float_precision="round_trip")
        pd.testing.assert_frame_equal(
            expected,
            recalculated,
            check_dtype=False,
            check_exact=False,
            atol=1e-9,
            rtol=1e-9,
        )
    print(
        f"{len(tables['daily'])} intervalles, frais, attributions et tests vérifiés.",
        flush=True,
    )


def publish(tables, registration):
    check_totals(tables)
    tables.update(metrics(tables["daily"]))
    with tempfile.TemporaryDirectory(dir=LAB) as tmp:
        folder = Path(tmp) / OUTPUT.name
        folder.mkdir()
        for name, table in tables.items():
            if name in LARGE:
                table.to_csv(
                    folder / f"{name}.csv.gz",
                    index=False,
                    compression={"method": "gzip", "mtime": 0},
                )
            else:
                table.to_csv(folder / f"{name}.csv", index=False)
        manifest = {
            "created_utc": pd.Timestamp.now(tz="UTC").isoformat(),
            "git": subprocess.check_output(["git", "-C", str(ROOT), "rev-parse", "HEAD"], text=True).strip(),
            "registered": registration,
            "versions": {
                "python": platform.python_version(),
                "numpy": np.__version__,
                "pandas": pd.__version__,
                "pyarrow": pa.__version__,
                "scipy": scipy.__version__,
            },
            "code": {p: sha(ROOT / p) for p in CODE},
            "inputs": {
                **{p: sha(DATA / p) for p in INPUTS.values()},
                **{
                    str(p.relative_to(DATA)): sha(p)
                    for p in sorted((DATA / "night/auctions_raw").glob("batch_*.parquet"))
                },
            },
            "outputs": {p.name: sha(p) for p in sorted(folder.iterdir())},
        }
        (folder / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")
        verify(folder)
        folder.rename(OUTPUT)


def main():
    if OUTPUT.exists():
        raise FileExistsError("Résultats déjà publiés. Utiliser --verify.")
    registration = {name: require(name) for name in MODELS}
    for model, row in registration.items():
        if (ROOT / row["protocole"]).resolve() != LAB / "PROTOCOLE.md":
            raise ValueError(f"Protocole incorrect pour {model}")
    pa.set_cpu_count(2)
    pa.set_io_thread_count(2)
    print("Rapprochement des barres, enchères et dépôts antérieurs.", flush=True)
    dates, decisions = calendar()
    tape = load_tape(dates, decisions)
    scores = season(tape, decisions, filings())
    riskfree = pd.read_parquet(DATA / INPUTS["french"], columns=["RF"]).RF
    print("Simulation des deux comptes et des témoins figés.", flush=True)
    tables = simulate(tape, scores, riskfree)
    tables["scores"] = scores
    publish(tables, registration)
    print(tables["verdicts"].to_string(index=False), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    verify(OUTPUT) if args.verify else main()
