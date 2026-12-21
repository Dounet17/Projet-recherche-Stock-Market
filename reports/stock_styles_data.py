"""Entrées H44. Filtrage des dépôts par date et ajustements documentés avant gel."""

import multiprocessing
import zipfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from liquid_fusion_data import DATA, INPUTS, NY
from prepare_literature_assets import filing_table

from stock_styles import CUTOFF, dated_names, facts_by_accession, snapshot, statement

ARCHIVE = Path("sec/raw/companyfacts.zip")
# Les quatre opérations ont été documentées lors du contrôle de H32–H33, avant H44.
DISTRIBUTIONS = [
    ("2018-06-15", "SPY#0", 1.24557, {}),
    ("2020-04-03", "RTX#0", 0.0, {"CARR#0": 1.0, "OTIS#0": 0.5}),
    ("2020-11-17", "PFE#0", 0.0, {"VTRS#0": 0.1240788849}),
    ("2021-11-04", "IBM#0", 0.0, {"KD#0": 0.2}),
]


def load_splits():
    splits = pd.read_parquet(
        DATA / INPUTS["actions"],
        columns=["symbol", "new_rate", "old_rate", "ex_date", "process_date"],
        filters=[
            ("kind", "in", ["forward_splits", "reverse_splits"]),
            ("ex_date", "<=", CUTOFF),
            ("process_date", "<=", CUTOFF),
        ],
    )
    for col in ["ex_date", "process_date"]:
        splits[col] = pd.to_datetime(splits[col])
    return splits


def original_filings(instances, ciks):
    """Conserver aussi le dernier formulaire non couvert pour empêcher un repli sur le précédent."""
    filings = pd.read_parquet(
        DATA / INPUTS["filings"],
        columns=["cik", "accession", "filing_date"],
        filters=[
            ("form", "=", "10-K"),
            ("filing_date", ">=", "2015-01-01"),
            ("filing_date", "<=", CUTOFF),
            ("cik", "in", sorted(ciks)),
        ],
    )
    filings["filed"] = pd.to_datetime(filings.pop("filing_date")).dt.date
    annual = instances.loc[instances.form.eq("10-K"), ["cik", "adsh", "period", "filed"]].copy()
    annual["period"] = pd.to_datetime(annual.period, format="%Y%m%d", errors="coerce").dt.date
    annual["filed"] = annual.filed.dt.date
    combined = filings.merge(
        annual.rename(columns={"adsh": "accession"}),
        on=["cik", "accession", "filed"],
        how="left",
        validate="1:1",
    )
    return combined.sort_values(["cik", "filed", "accession"])


def start_zip(path):
    global source_zip
    source_zip = zipfile.ZipFile(path)


def extract_one(job):
    cik, submissions = job
    try:
        payload = source_zip.read(f"CIK{cik:010d}.json")
    except KeyError:
        payload = None
    facts = facts_by_accession(payload)
    return [
        {
            "cik": cik,
            "accession": accession,
            "filed": filed,
            "period": period,
            **statement(facts.get(accession), filed, period if pd.notna(period) else None),
        }
        for accession, filed, period in submissions
    ]


def company_statements(filings):
    jobs = [
        (int(cik), list(g[["accession", "filed", "period"]].itertuples(index=False, name=None)))
        for cik, g in filings.groupby("cik")
    ]
    rows = []
    with ProcessPoolExecutor(
        2,
        mp_context=multiprocessing.get_context("spawn"),
        initializer=start_zip,
        initargs=(DATA / ARCHIVE,),
    ) as workers:
        for i, block in enumerate(workers.map(extract_one, jobs, chunksize=4), 1):
            rows.extend(block)
            if i % 200 == 0:
                print(f"Lecture SEC {i} / {len(jobs)}", flush=True)
    table = pd.DataFrame(rows)
    if len(table) != len(filings) or "shares_date" not in table:
        raise ValueError("Aucune couverture annuelle ou dossier absent")
    for col in ("filed", "period", "fiscal_end", "shares_date"):
        table[col] = pd.to_datetime(table[col])
    return table


def child_marks():
    dates = {pd.Timestamp(day, tz=NY) for day, _, _, rights in DISTRIBUTIONS if rights}
    names = {name for _, _, _, rights in DISTRIBUTIONS for name in rights}
    close = pd.read_parquet(
        DATA / INPUTS["prices"],
        columns=["security_id", "ts_utc", "open"],
        filters=[
            ("security_id", "in", sorted(names)),
            ("ts_utc", "in", sorted(dates)),
            ("traded", "=", True),
        ],
    )
    close["day"] = close.ts_utc.dt.tz_convert(NY).dt.tz_localize(None).dt.normalize()
    return close.set_index(["day", "security_id"], verify_integrity=True).open


def apply_distribution(tape, stamp, security, value, is_cash):
    """Remplacer et non cumuler le facteur du fournisseur au jour de distribution."""
    if not np.isfinite(value) or value <= 0:
        raise ValueError("Droit absent")
    dates = tape.raw_close.index
    i = dates.get_loc(stamp)
    if i == 0:
        raise ValueError("Clôture précédente nécessaire")
    record = {"date": stamp, "security_id": security, "distributed_usd": value, "cash": is_cash}
    for kind, opening, closing in [
        ("open", tape.opens, tape.closes),
        ("bar", tape.bar_opens, tape.bar_closes),
    ]:
        prior = dates[i - 1]
        previous = closing.at[prior, security] / tape.raw_close.at[prior, security]
        current = closing.at[stamp, security] / tape.raw_close.at[stamp, security]
        raw_open = opening.at[stamp, security] / current
        replacement = 1 + value / raw_open
        before = current / previous
        if not np.isfinite([before, raw_open, replacement]).all() or min(before, raw_open) <= 0:
            raise ValueError("Historique absent pour la distribution")
        for table in (opening, closing):
            table.loc[stamp:, security] *= replacement / before
        record.update({kind + "_before": before, kind + "_after": replacement, kind + "_raw": raw_open})
    tape.dividend.at[stamp, security] = is_cash
    return record


def corrections(tape):
    shares = child_marks()
    trace = []
    for day, name, cash, rights in DISTRIBUTIONS:
        stamp = pd.Timestamp(day)
        value = cash + sum(qty * shares.at[(stamp, child)] for child, qty in rights.items())
        trace.append(apply_distribution(tape, stamp, name, value, bool(cash)))
    return pd.DataFrame(trace)


def season(tape, decisions):
    instances = filing_table().sort_values(["filed", "adsh"])
    prefix = instances[["symbol_key", "cik", "filed", "allowed"]]
    explicit = pd.read_parquet(
        DATA / INPUTS["insiders"],
        columns=["symbol_key", "cik", "filed"],
        filters=[("filed", "<=", pd.Timestamp(CUTOFF))],
    ).sort_values("filed")
    candidates = {day: dated_names(day, tape.symbols, prefix, explicit) for day in decisions}
    # L'union ne sert qu'à limiter la décompression de l'archive. Les jointures causales
    # et les critères de marché sont réappliqués dans snapshot à chaque date.
    ciks = set()
    for day, pool in candidates.items():
        feasible = tape.raw_close.loc[day, pool.index].ge(5) & tape.liquidity.loc[day, pool.index].ge(100e6)
        ciks.update(pool.loc[feasible, "cik"].tolist())
    print(f"{len(ciks)} émetteurs à documenter", flush=True)
    annual = company_statements(original_filings(instances, ciks))
    splits = load_splits()
    rows, counts = [], []
    for day in decisions:
        pool, n = snapshot(
            day, candidates[day], annual, splits, tape.closes, tape.raw_close, tape.liquidity, tape.dividend
        )
        # Alertes rétrospectives en diagnostic uniquement.
        warnings = tape.alerts.loc[pool.momentum_from.iloc[0] : day, pool.security_id].sum()
        pool["alert_days"] = pool.security_id.map(warnings)
        pool["other_symbol"] = pool.symbol.ne(pool.security_id.str.split("#").str[0])
        rows.append(pool)
        counts.append(n)
    return {"scores": pd.concat(rows, ignore_index=True), "counts": pd.DataFrame(counts), "filings": annual}
