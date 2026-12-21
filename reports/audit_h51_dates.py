"""Attester les dates déjà présentes sans importer de prix ou de rendements des autres études."""

import argparse
import csv
import json
from datetime import datetime
from pathlib import Path

import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "reports/lab_2026-11"
HERE = LAB / "retail/extension_2026-12-21"
LIVE = ROOT / "data/remaining/live/2026-12-02"
REPORT = HERE / "dates.json"


def rows(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def archived_dates(path):
    """Les deux journaux commencent par une date ISO. Lire le premier champ uniquement."""
    with path.open() as f:
        if next(f).partition(",")[0] != "date":
            raise ValueError(path.name)
        return {line.partition(",")[0] for line in f}


def coverage():
    signals = rows(HERE / "results/decisions.csv")
    seven = sorted(signals[-1]["candidates"].split("|"))
    if signals[-1]["decision"] != "2026-11-02" or len(seven) != 7:
        raise ValueError("Dernière liste")
    import gzip

    with gzip.open(HERE / "results/daily.csv.gz", "rt") as f:
        days = {
            x["date"]
            for x in csv.DictReader(f)
            if x["window"] == "2025-01_2026-11" and x["date"] > "2024-12-31"
        }
    previous = {}
    used = set()
    for path in [
        "validation/daily_returns.csv",
        "remaining/H23/daily.csv",
        "remaining/H23/index_daily.csv",
    ]:
        common = archived_dates(LAB / path) & days
        used.update(common)
        previous[path] = {
            "first": min(common),
            "last": max(common),
            "date_count": len(common),
        }
    residual = sorted(days - used)
    if (
        len(days) != 479
        or len(residual) != 20
        or any(d[:7] != "2026-11" for d in residual)
    ):
        raise ValueError("Recoupements des études")
    groups = {}
    for end in ("2026-11-30", "2026-12-01"):
        files = sorted(LIVE.glob(f"2026-10-08_{end}_auctions_*.parquet"))
        if not files:
            raise FileNotFoundError(
                "Métadonnées des préparations de décembre indisponibles"
            )
        ids = pq.read_table(
            files,
            columns=["symbol", "date"],
            filters=[
                ("symbol", "in", seven),
                ("date", ">=", datetime(2026, 11, 1)),
                ("date", "<", datetime(2026, 12, 1)),
            ],
        ).to_pylist()
        count = {}
        for ticker in seven:
            dates = {str(obs["date"])[:10] for obs in ids if obs["symbol"] == ticker}
            if dates != set(residual):
                raise ValueError(ticker)
            count[ticker] = len(dates)
        groups[end] = {"files": len(files), "november_dates_by_symbol": count}
    old = {x["accession"] for x in rows(LAB / "dated_spy/filings.csv")}
    fresh = [
        x["accession"]
        for x in rows(HERE / "sources/states.csv")
        if x["accession"] not in old
    ]
    return {
        "extension_sessions": len(days),
        "previous_return_labels": previous,
        "outside_those_journals": residual,
        "H24_input_coverage": groups,
        "new_n30d_vs_h51": fresh,
        "signals_from_new_n30d": sum(s["accession"] in fresh for s in signals),
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--write", action="store_true")
    args = cli.parse_args()
    evidence = coverage()
    if args.write:
        with REPORT.open("x") as f:
            f.write(json.dumps(evidence, indent=2, ensure_ascii=False) + "\n")
    elif json.loads(REPORT.read_text()) != evidence:
        raise ValueError("Revoir les dates antérieures")
    print(
        "Dates communes avec H03 et H23, couverture des entrées H24 et dépôts vérifiés."
    )
