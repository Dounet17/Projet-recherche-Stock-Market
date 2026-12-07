"""Recherche de cotations de prêt datées. Un indicateur d'actif courant ne suffit pas."""

import csv
import gzip

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

FIELDS = {
    "symbol": {"symbol", "ticker", "asset_symbol"},
    "recorded_at": {
        "observed_at",
        "recorded_at",
        "as_of",
        "asof",
        "fee_as_of",
        "available_at",
        "timestamp",
        "ts_utc",
    },
    "available_shares": {
        "available_shares",
        "shares_available",
        "shortable_shares",
        "borrowable_shares",
        "shares_to_borrow",
    },
    "annual_fee_pct": {
        "annual_fee_pct",
        "annual_borrow_fee_pct",
        "borrow_fee_pct",
        "fee_rate_pct",
        "borrow_rate_pct",
    },
}
OPTIONAL = {"broker", "roundtrip_cost_bps", "valid_until"}


def inventory(root):
    """Accepte les séries portant explicitement l'unité de taux. Cherche aussi dans les fichiers sans nom de prêt."""
    populated = []
    inspected = {"parquet": 0, "csv_or_tsv": 0, "candidate_other_units": []}
    files = (
        list(root.rglob("*.parquet"))
        + list(root.rglob("*.csv"))
        + list(root.rglob("*.csv.gz"))
        + list(root.rglob("*.tsv"))
    )
    for f in files:
        if f.is_symlink():
            continue
        if f.suffix == ".parquet":
            cols = pq.read_schema(f).names
            inspected["parquet"] += 1
        else:
            opener = gzip.open if f.suffix == ".gz" else open
            with opener(f, "rt", errors="replace") as stream:
                cols = next(csv.reader(stream, delimiter="\t" if f.suffix == ".tsv" else ","), [])
            inspected["csv_or_tsv"] += 1
        fields = {col.lower().strip(): col for col in cols}
        normalized = {}
        for name, aliases in FIELDS.items():
            found = sorted(aliases & fields.keys())
            if found:
                normalized[fields[found[0]]] = name
        if "available_shares" in normalized.values() and "annual_fee_pct" not in normalized.values():
            inspected["candidate_other_units"].append(str(f.relative_to(root)))
        if set(normalized.values()) != set(FIELDS):
            continue
        for opt in OPTIONAL & fields.keys():
            normalized[fields[opt]] = opt
        df = (
            pd.read_parquet(f, columns=list(normalized))
            if f.suffix == ".parquet"
            else pd.read_csv(f, usecols=list(normalized), sep="\t" if f.suffix == ".tsv" else ",")
        ).rename(columns=normalized)
        df["file"] = str(f.relative_to(root))
        populated.append(df)
    frame = pd.concat(populated, ignore_index=True) if populated else pd.DataFrame(columns=[*FIELDS, "file"])
    inspected["quoted_files"] = sorted(frame.file.unique().tolist())
    return frame, inspected


def attach(events, records):
    """Dernière offre avant l'ouverture de la séance et quantité positive. Les taux annualisés restent indicatifs."""
    result = events.copy()
    result["loan_source"] = ""
    for col in ("available_shares", "annual_fee_pct", "net_one_day_at_quoted_fee", "net_after_documented_loan"):
        result[col] = np.nan
    if records.empty:
        return result
    records = records.copy()
    records["recorded_at"] = pd.to_datetime(records.recorded_at, utc=True)
    for i, r in result[result.priced].iterrows():
        # L'offre doit être connue avant la décision à l'ouverture, même si sa barre manque quelques minutes.
        local = pd.Timestamp(r.session).normalize().tz_localize("America/New_York")
        cutoff = (local + pd.Timedelta(hours=9, minutes=30)).tz_convert("UTC")
        quotes = records[records.symbol.eq(r.symbol) & (records.recorded_at <= cutoff)]
        valid = quotes.recorded_at.ge(local.tz_convert("UTC"))
        if "valid_until" in quotes:
            expiry = pd.to_datetime(quotes.valid_until, utc=True)
            valid = valid.where(expiry.isna(), expiry.ge(cutoff))
        quotes = quotes[valid].sort_values("recorded_at")
        if quotes.empty:
            continue
        q = quotes.iloc[-1]
        result.loc[i, ["available_shares", "annual_fee_pct", "loan_source"]] = [
            q.available_shares,
            q.annual_fee_pct,
            q.file,
        ]
        if pd.isna(q.available_shares) or q.available_shares <= 0:
            continue
        if pd.notna(q.annual_fee_pct):
            result.at[i, "net_one_day_at_quoted_fee"] = r.net_difference - q.annual_fee_pct / 100 / 360
        if pd.notna(q.get("roundtrip_cost_bps")):
            result.at[i, "net_after_documented_loan"] = r.net_difference - q.roundtrip_cost_bps / 10000
    return result
