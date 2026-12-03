"""Deuxième preuve datée du symbole : champ explicite des déclarations originales SEC 3, 4 et 5."""

import hashlib
import json
import os
import time
import zipfile

import pandas as pd
import requests
from dotenv import dotenv_values
from prepare_literature_assets import CACHE, DATA, ROOT, normalized

BASE = "https://www.sec.gov/files/structureddata/data/insider-transactions-data-sets/"
HISTORICAL = DATA / "remaining/sec/2024q4.zip"


def fetch(label, session, folder):
    local = HISTORICAL if label == "2024q4" and HISTORICAL.exists() else folder / (label + ".zip")
    if local.exists():
        return local
    url = BASE + label + "_form345.zip"
    for attempt in range(4):
        try:
            response = session.get(url, timeout=45)
            response.raise_for_status()
            temp = local.with_suffix(".partial")
            temp.write_bytes(response.content)
            with zipfile.ZipFile(temp) as archive:
                archive.getinfo("SUBMISSION.tsv")
            temp.replace(local)
            return local
        except (requests.RequestException, zipfile.BadZipFile):
            if attempt == 3:
                raise
            time.sleep(2**attempt)


def main():
    directory = CACHE / "insider_archives"
    directory.mkdir(exist_ok=True, parents=True)
    email = os.getenv("SEC_CONTACT_EMAIL") or dotenv_values(ROOT / ".env")["SEC_CONTACT_EMAIL"]
    session = requests.Session()
    session.headers["User-Agent"] = "Projet-recherche-Stock-Market " + email
    tables, manifest = [], {}
    for year in range(2016, 2025):
        for quarter in range(1, 5):
            label = f"{year}q{quarter}"
            local = fetch(label, session, directory)
            with local.open("rb") as f:
                manifest[label] = {
                    "url": BASE + label + "_form345.zip",
                    "sha256": hashlib.file_digest(f, "sha256").hexdigest(),
                }
            with zipfile.ZipFile(local) as z:
                with z.open("SUBMISSION.tsv") as member:
                    df = pd.read_csv(
                        member,
                        sep="\t",
                        usecols=[
                            "ACCESSION_NUMBER",
                            "FILING_DATE",
                            "DOCUMENT_TYPE",
                            "ISSUERCIK",
                            "ISSUERTRADINGSYMBOL",
                        ],
                        dtype="string",
                        keep_default_na=False,
                    )
                qualified = set()
                for table in ("NONDERIV_TRANS.tsv", "NONDERIV_HOLDING.tsv"):
                    with z.open(table) as member:
                        holdings = pd.read_csv(
                            member,
                            sep="\t",
                            usecols=["ACCESSION_NUMBER", "SECURITY_TITLE"],
                            dtype="string",
                            keep_default_na=False,
                        )
                    title = holdings.SECURITY_TITLE.str.lower()
                    share = title.str.contains(
                        r"\b(?:common (?:stock|shares?)|ordinary shares?|american deposit(?:ary|ory) (?:shares?|receipts?)|adr|ads)\b"
                    )
                    other = title.str.contains(
                        r"\b(?:prefer(?:red|ence)|warrants?|rights?|units?|debentures?|convertible|phantom|options?)\b"
                    )
                    qualified.update(holdings.loc[share & ~other, "ACCESSION_NUMBER"])
            df = df[df.DOCUMENT_TYPE.isin(["3", "4", "5"]) & df.ACCESSION_NUMBER.isin(qualified)]
            df = df.rename(
                columns={
                    "ISSUERCIK": "cik",
                    "ISSUERTRADINGSYMBOL": "symbol_key",
                    "FILING_DATE": "filed",
                    "ACCESSION_NUMBER": "accession",
                }
            )
            df["filed"] = pd.to_datetime(df.filed, format="%d-%b-%Y")
            df["cik"] = pd.to_numeric(df.cik, errors="coerce")
            df["symbol_key"] = df.symbol_key.map(normalized)
            df = df[
                df.symbol_key.str.fullmatch(r"[A-Z][A-Z0-9]{0,9}")
                & ~df.symbol_key.isin(["NONE", "NAN", "NA"])
                & df.cik.notna()
                & df.filed.le("2024-12-31")
            ]
            tables.append(
                df.sort_values("accession")[["symbol_key", "cik", "filed", "accession"]].drop_duplicates(
                    ["symbol_key", "cik", "filed"]
                )
            )
            print(label, len(tables[-1]), flush=True)
    proof = pd.concat(tables, ignore_index=True).drop_duplicates().sort_values(["filed", "symbol_key", "cik"])
    proof["cik"] = proof.cik.astype(int)
    proof.to_parquet(CACHE / "explicit_symbols.parquet", index=False)
    (CACHE / "insider_sources.json").write_text(json.dumps(manifest, indent=2) + "\n")


if __name__ == "__main__":
    main()
