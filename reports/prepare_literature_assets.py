"""H29, deux bilans de la même soumission originale. Aucune lecture de prix."""

import json
import re
import zipfile
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
CACHE = DATA / "literature_portfolios"
LAB = ROOT / "reports" / "lab_2026-11"
OUTPUT = LAB / "literature_portfolios"
END = pd.Timestamp("2024-12-31")
EXCLUDED_NAMES = r"\b(?:etfs?|exchange[- ]traded funds?|special purpose acquisition|blank check|acquisition corp(?:oration)?)\b"


def normalized(symbol):
    return re.sub("[^A-Z0-9]", "", str(symbol).upper())


def filing_table():
    filings = pd.read_parquet(
        DATA / "sec/dev_instances.parquet",
        columns=["cik", "prefix", "adsh", "form", "filed", "period", "sic", "name"],
        filters=[("form", "in", ["10-K", "10-Q"]), ("filed", "<=", END)],
    )
    filings["symbol_key"] = filings.prefix.fillna("").map(normalized)
    filings["allowed"] = ~filings.sic.isin(["6722", "6726", "6770"]) & ~filings.name.fillna("").str.contains(
        EXCLUDED_NAMES, case=False, regex=True
    )
    return filings


def asset_pair(facts, fiscal_period):
    by_end = defaultdict(set)
    dates_filed = defaultdict(set)
    for record in facts:
        if (
            record.get("form") != "10-K"
            or record.get("start")
            or not record.get("filed")
            or not record.get("end")
        ):
            continue
        end = date.fromisoformat(record["end"])
        by_end[end].add(record.get("val"))
        dates_filed[end].add(date.fromisoformat(record["filed"]))
    nearby = sorted(
        (abs((day - fiscal_period).days), day) for day in by_end if abs((day - fiscal_period).days) <= 16
    )
    if not nearby or (len(nearby) > 1 and nearby[0][0] == nearby[1][0]):
        return None, "no_unique_current_period"
    now = nearby[0][1]
    prior = [d for d in by_end if 350 <= (now - d).days <= 380]
    if len(prior) != 1:
        return None, "no_unique_comparative_period"
    old = prior[0]
    if len(by_end[now]) != 1 or len(by_end[old]) != 1:
        return None, "ambiguous_values"
    a, b = next(iter(by_end[now])), next(iter(by_end[old]))
    if a is None or b is None or not np.isfinite([a, b]).all() or min(a, b) <= 0:
        return None, "invalid_value"
    return (now, old, a, b, max(dates_filed[now] | dates_filed[old])), "ok"


def open_archive(path):
    global archive
    archive = zipfile.ZipFile(path)


def issuer_rows(job):
    cik, submissions = job
    try:
        company = json.loads(archive.read(f"CIK{cik:010d}.json"))
        facts = company["facts"]["us-gaap"]["Assets"]["units"]["USD"]
    except KeyError:
        facts = []
    by_accession = defaultdict(list)
    for fact in facts:
        if fact.get("filed", "9999") <= "2024-12-31" and fact.get("form") == "10-K":
            by_accession[fact["accn"]].append(fact)
    output = []
    for accession, filed, period in submissions:
        values, reason = asset_pair(by_accession[accession], period)
        current, previous, assets, comparison, xbrl_date = values or (None,) * 5
        available = max(filed, xbrl_date) if xbrl_date else filed
        output.append(
            (
                cik,
                accession,
                period,
                filed,
                xbrl_date,
                available,
                current,
                previous,
                assets,
                comparison,
                reason,
            )
        )
    return output


def main():
    CACHE.mkdir(exist_ok=True, parents=True)
    filings = filing_table()
    annual = filings.loc[filings.form.eq("10-K"), ["cik", "adsh", "filed", "period"]].drop_duplicates()
    annual["period"] = pd.to_datetime(annual.period, format="%Y%m%d", errors="coerce").dt.date
    annual["filed"] = annual.filed.dt.date
    annual = annual.dropna()
    jobs = [
        (int(cik), list(g[["adsh", "filed", "period"]].itertuples(index=False, name=None)))
        for cik, g in annual.groupby("cik")
    ]
    columns = [
        "cik",
        "accession",
        "fiscal_period",
        "fsds_filed",
        "xbrl_filed",
        "available",
        "current_end",
        "previous_end",
        "assets",
        "previous_assets",
        "status",
    ]
    with ProcessPoolExecutor(
        6, initializer=open_archive, initargs=(DATA / "sec/raw/companyfacts.zip",)
    ) as pool:
        out = pd.DataFrame(
            [row for group in pool.map(issuer_rows, jobs, chunksize=12) for row in group], columns=columns
        )
    for col in ["fiscal_period", "fsds_filed", "xbrl_filed", "available", "current_end", "previous_end"]:
        out[col] = pd.to_datetime(out[col])
    out["growth"] = out.assets.div(out.previous_assets).sub(1)
    temp = CACHE / "annual.tmp"
    out.to_parquet(temp, index=False)
    temp.replace(CACHE / "annual.parquet")
    print(out.status.value_counts().to_dict(), flush=True)


if __name__ == "__main__":
    main()
