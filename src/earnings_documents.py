"""H26. Disponibilité des sources, représentation textuelle et calendrier des prévisions."""

import hashlib
import re

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import HashingVectorizer

NY = "America/New_York"
QUARTER = re.compile(r"\b(?:quarter(?:ly)?|q[1-4]|three months)\b", re.IGNORECASE)
PASSAGES = (
    (
        "guidance",
        re.compile(
            r"\b(?:guidance|outlook|we (?:now )?expect|we anticipate)\b", re.IGNORECASE
        ),
    ),
    (
        "exceptional",
        re.compile(
            r"\b(?:impairment|restructuring|write[- ]down|one[- ]time)\b", re.IGNORECASE
        ),
    ),
    (
        "results",
        re.compile(
            r"\b(?:net (?:income|loss)|earnings per share|revenues?|sales)\b",
            re.IGNORECASE,
        ),
    ),
)


def passage(text):
    for category, pattern in PASSAGES:
        match = pattern.search(text)
        if match:
            start, end = max(0, match.start() - 80), min(len(text), match.end() + 320)
            return category, start, end, text[start:end]
    return "opening", 0, min(320, len(text)), text[:320]


def document_metadata(record):
    body = record["text"]
    if (
        record["status"] != "ok"
        or not all(t.startswith("EX-99") for t in record["types"])
        or not record["types"]
        or not 500 <= len(body) < 500_000
        or record["bytes"] >= 30_000_000
        or not QUARTER.search(body)
    ):
        return None
    category, start, end, excerpt = passage(body)
    normalized = " ".join(body.lower().split()).encode()
    return {
        "accession": record["accession"],
        "doc_hash": hashlib.sha256(normalized).hexdigest(),
        "doc_length": len(body),
        "exhibit_types": "|".join(record["types"]),
        "passage_kind": category,
        "passage_start": start,
        "passage_end": end,
        "passage": excerpt,
    }


def word_counts(texts, *, headline):
    return HashingVectorizer(
        n_features=2 ** (16 if headline else 17),
        ngram_range=(1, 2 if headline else 1),
        token_pattern=r"(?u)\b[a-zA-Z]{2,}\b",
        norm=None,
        alternate_sign=False,
        dtype=np.float32,
    ).transform(texts)


def sec_utc(values):
    local = pd.to_datetime(values, format="%Y%m%d%H%M%S", errors="raise")
    return local.dt.tz_localize(NY, ambiguous="NaT", nonexistent="NaT").dt.tz_convert(
        "UTC"
    )


def candidate_pairs(wires, filings):
    pairs = wires[["cik", "id", "wire_at", "quarter"]].merge(filings, on="cik")
    pairs["gap"] = (pairs.sec_at - pairs.wire_at).abs()
    pairs = pairs.loc[pairs.gap.le(pd.Timedelta(hours=24))].copy()
    pairs["available"] = pairs[["sec_at", "wire_at"]].max(axis=1)
    return pairs


def first_pairs(pairs):
    """Chaque décision ne dépend que des paires devenues disponibles à cet instant."""
    order = pairs.sort_values(["available", "gap", "accession", "id"], kind="stable")
    used_ids, used_filings, used_hashes = set(), set(), set()
    seen_issuer, seen_quarter, keep = {}, {}, []
    for row in order.itertuples():
        quarter_key = row.cik, row.quarter
        if (
            row.id in used_ids
            or row.accession in used_filings
            or row.doc_hash in used_hashes
        ):
            continue
        if row.cik in seen_issuer and row.available - seen_issuer[
            row.cik
        ] < pd.Timedelta(days=45):
            continue
        if quarter_key in seen_quarter and row.available - seen_quarter[
            quarter_key
        ] < pd.Timedelta(days=245):
            continue
        keep.append(row.Index)
        seen_issuer[row.cik] = seen_quarter[quarter_key] = row.available
        used_ids.add(row.id)
        used_filings.add(row.accession)
        used_hashes.add(row.doc_hash)
    return order.loc[keep].reset_index(drop=True)


def session_windows(available, calendar):
    opens = pd.DatetimeIndex(calendar.open).tz_localize(NY).tz_convert("UTC")
    if opens.has_duplicates or not opens.is_monotonic_increasing:
        raise ValueError("Calendrier non ordonné ou en double")
    dates = pd.to_datetime(calendar.date).to_numpy(dtype="datetime64[ns]")
    positions = opens.searchsorted(
        pd.DatetimeIndex(available) + pd.Timedelta(minutes=15)
    )
    result = pd.DataFrame(index=available.index)
    for name, shift in (("prior_day", -1), ("entry_day", 0), ("end_day", 5)):
        offsets = positions + shift
        result[name] = np.where(
            (offsets >= 0) & (offsets < len(dates)),
            dates[np.clip(offsets, 0, len(dates) - 1)],
            np.datetime64("NaT", "ns"),
        )

    def split(date):
        year = date.dt.year
        return np.select(
            [year.between(2018, 2021), year.eq(2022), year.between(2023, 2024)],
            ["train", "calibration", "test"],
            default="",
        )

    period = split(result.entry_day)
    result["split"] = np.where(period == split(result.end_day), period, "")
    return result


def numeric_features(events):
    sales = events.sales.where(events.sales_ok)
    estimate = events.sales_estimate.where(events.sales_ok)
    gap = events.eps - events.eps_estimate
    values = pd.DataFrame(
        {
            "eps": events.eps,
            "est_eps": events.eps_estimate,
            "eps_gap": gap,
            "relative_eps_gap": gap / events.eps_estimate.abs().clip(lower=0.05),
            "sales": sales,
            "est_sales": estimate,
            "relative_sales_gap": (sales - estimate) / estimate.abs().clip(lower=1),
        }
    )
    values = np.sign(values) * np.log1p(values.abs())
    values["adjusted"] = events.basis.eq("adjusted").astype(float)
    values["gaap"] = events.basis.eq("gaap").astype(float)
    return values
