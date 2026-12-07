"""H26. Reconstituer les paires et leurs variables textuelles, sans ouvrir de cours."""

import gzip
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import sparse

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from earnings_documents import (
    candidate_pairs,
    document_metadata,
    first_pairs,
    sec_utc,
    word_counts,
)

DATA = ROOT / "data"
CACHE = DATA / "earnings_documents"
LAB = ROOT / "reports" / "lab_2026-11"
OUTPUT = LAB / "earnings_documents"
WEIGHTS = "e15a7b5738df7f17553399b6d94c6e2ff69c89245d066e8e5d183f5803a554e3"
REVISION = "4556d13015211d73dccd3fdd39d39232506f3e43"


def read_wires(audit):
    news = pd.read_parquet(
        DATA / "news/news_articles.parquet",
        filters=[
            ("category", "=", "earnings"),
            ("n_symbols", "=", 1),
            ("period", "=", "quarter"),
        ],
    )
    audit["quarterly_single_symbol_headlines"] = len(news)
    # La date d'une reprise est mesurée sur tous les titres identiques du corpus.
    clock = pd.read_parquet(
        DATA / "news/news_articles.parquet", columns=["headline", "available_at"]
    )
    first_time = clock.groupby("headline").available_at.min()
    news["wire_at"] = news[["created_at", "updated_at"]].max(axis=1)
    if not news.wire_at.eq(news.available_at).all() or news.wire_at.max().year > 2024:
        raise ValueError("Horodatage ou borne de développement incorrect")
    news = news[
        news.eps_ok
        & ~news.eps_conflict
        & ~news.correction
        & ~news.late_relay
        & news.quarter.isin([1, 2, 3, 4])
        & np.isfinite(news.eps)
        & np.isfinite(news.eps_estimate)
        & (news.wire_at - news.headline.map(first_time)).lt(pd.Timedelta(days=45))
    ]
    links = pd.read_parquet(DATA / "news/news_links.parquet")
    links = links[links.id.isin(news.id)]
    links = links[
        ~links.id.duplicated(keep=False) & links.link.eq("direct") & ~links.conflict
    ]
    stocks = pd.read_parquet(
        DATA / "universe_clean/securities_dev.parquet",
        columns=["security_id", "security_type", "cik"],
    )
    stocks = stocks[stocks.security_type.isin(["common", "adr"])].dropna(subset="cik")
    result = news.merge(links[["id", "security_id"]], on="id", validate="1:1").merge(
        stocks[["security_id", "cik"]], on="security_id", validate="m:1"
    )
    audit["eligible_wires"] = len(result)
    return result


def read_filings(audit):
    times = pd.concat(
        map(
            pd.read_parquet,
            sorted((DATA / "events/eight_k_times").glob("batch_*.parquet")),
        )
    )
    times = times[times.status.eq("ok")][
        ["accession", "accepted_new_york"]
    ].drop_duplicates()
    times["sec_at"] = sec_utc(times.accepted_new_york)
    times = times[times.sec_at.dt.year.between(2017, 2024)]
    filings = pd.read_parquet(
        DATA / "sec/dev_filings.parquet",
        columns=["cik", "accession", "items"],
        filters=[("form", "=", "8-K")],
    )
    filings = filings[
        filings.accession.isin(times.accession)
        & filings["items"].str.contains(r"(?:^|,)\s*2\.02\s*(?:,|$)", na=False)
    ]
    # Une soumission conjointe peut concerner plusieurs émetteurs.
    filings = (
        filings[["cik", "accession"]]
        .drop_duplicates()
        .merge(times[["accession", "sec_at"]], on="accession", validate="m:1")
    )
    audit["timed_earnings_filings"] = int(filings.accession.nunique())
    return filings


def read_documents(accessions, audit):
    records, blocks, hashes = [], [], {}
    status = {}
    for path in sorted((DATA / "events/exhibits").glob("batch_*.jsonl.gz")):
        batch = []
        with gzip.open(path, "rt") as stream:
            for line in stream:
                item = json.loads(line)
                accession = item["accession"]
                if accession not in accessions:
                    continue
                meta = document_metadata(item)
                if meta is None:
                    status.setdefault(accession, "absent_or_ineligible")
                    continue
                if accession in hashes:
                    if hashes[accession] != meta["doc_hash"]:
                        raise ValueError(f"Deux versions archivées de {accession}")
                    continue
                hashes[accession] = meta["doc_hash"]
                status[accession] = "eligible"
                meta.update(source_batch=path.name, matrix_row=len(records))
                records.append(meta)
                batch.append(item["text"])
        if batch:
            blocks.append(word_counts(batch, headline=False))
        print(path.name, len(records), flush=True)
    audit["candidate_accessions_in_archive"] = len(status)
    audit["eligible_archived_exhibits"] = len(records)
    return pd.DataFrame(records), sparse.vstack(blocks, format="csr")


def main():
    CACHE.mkdir(parents=True, exist_ok=True)
    audit = {}
    wires = read_wires(audit)
    pairs = candidate_pairs(wires, read_filings(audit))
    audit["candidate_pairs_24h"] = len(pairs)
    audit["candidate_accessions_24h"] = int(pairs.accession.nunique())
    docs, counts = read_documents(set(pairs.accession), audit)
    pairs = pairs.merge(docs, on="accession", validate="m:1")
    audit["pairs_with_eligible_exhibits"] = len(pairs)
    pairs = first_pairs(pairs)
    audit["distinct_events"] = len(pairs)
    columns = [
        "id",
        "security_id",
        "headline",
        "basis",
        "eps",
        "eps_estimate",
        "sales",
        "sales_estimate",
        "sales_ok",
        "created_at",
        "updated_at",
    ]
    events = pairs.merge(wires[columns], on="id", validate="1:1").reset_index(drop=True)
    counts = counts[events.pop("matrix_row").to_numpy()]
    events["matrix_row"] = np.arange(len(events))
    events.to_parquet(CACHE / "events.parquet", index=False)
    sparse.save_npz(CACHE / "body_counts.npz", counts)
    (CACHE / "coverage.json").write_text(json.dumps(audit, indent=2) + "\n")
    print(audit, flush=True)


if __name__ == "__main__":
    main()
