"""Pièces datées d'admission et résultats trimestriels publiés dans les archives SEC."""

import json
from pathlib import Path
import re
import sys
import zipfile

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from universe_clean import FUND_NAME, OPERATING_OVERRIDE, SPAC_NAME

CACHE = ROOT / "data/remaining"
SEC = CACHE / "sec"


def ownership():
    result = []
    flags = re.I
    common = r"\b(common (?:stock|shares?)|ordinary shares?|shares? of (?:class [a-z] )?common stock|class [a-z] (?:voting |subordinate voting )?shares?)\b"
    for path in sorted(SEC.glob("*.zip")):
        with zipfile.ZipFile(path) as z:
            fields = ["ACCESSION_NUMBER", "FILING_DATE", "ISSUERCIK", "ISSUERNAME", "ISSUERTRADINGSYMBOL"]
            sub = pd.read_csv(
                z.open("SUBMISSION.tsv"), sep="\t", usecols=fields, dtype={"ISSUERTRADINGSYMBOL": str}
            )
            sec = pd.concat(
                [
                    pd.read_csv(z.open(filename), sep="\t", usecols=["ACCESSION_NUMBER", "SECURITY_TITLE"])
                    for filename in ("NONDERIV_TRANS.tsv", "NONDERIV_HOLDING.tsv")
                ],
                ignore_index=True,
            ).drop_duplicates()
        a = sub.merge(sec, on="ACCESSION_NUMBER")
        a.columns = a.columns.str.lower()
        nm = a.issuername.fillna("")
        title = a.security_title.fillna("")
        exclude = title.str.contains(
            r"\b(prefer(?:red|ence)|warrants?|rights?|units?|debentures?|convertible|phantom|options?|restricted stock units?)\b",
            flags=flags,
            regex=True,
        )
        fund = nm.str.contains(FUND_NAME) & ~nm.str.contains(OPERATING_OVERRIDE)
        excluded_issuer = (
            fund
            | nm.str.contains(SPAC_NAME)
            | nm.str.contains(r"\b(?:ETF|exchange.traded|closed.end fund)\b", flags=flags)
        )
        adr = title.str.contains(r"\b(?:ADR|ADS|american deposit(?:a|o)ry (?:shares?|receipts?))\b", flags=flags)
        keep = (title.str.contains(common, flags=flags) | adr) & ~exclude & ~excluded_issuer
        a = a[keep].copy()
        a["type"] = adr[keep].map({True: "adr", False: "common"})
        a["symbol"] = a.issuertradingsymbol.fillna("").str.upper().str.strip().str.replace("-", ".", regex=False)
        a = a[a.symbol.str.fullmatch(r"[A-Z][A-Z0-9.]{0,9}") & ~a.symbol.isin(["NONE", "NAN", "N.A.", "NA"])]
        a["filed"] = pd.to_datetime(a.filing_date, format="%d-%b-%Y")
        result.append(
            a.sort_values(["filed", "accession_number"]).drop_duplicates(["symbol", "issuercik", "type"])
        )
    proof = (
        pd.concat(result, ignore_index=True)
        .sort_values(["filed", "accession_number"])
        .drop_duplicates(["symbol", "issuercik", "type"])
    )
    proof[["filed", "symbol", "issuercik", "type", "security_title", "issuername", "accession_number"]].to_parquet(
        SEC / "proof.parquet", index=False
    )
    print("preuves", len(proof), flush=True)


def company_facts():
    data = []
    with zipfile.ZipFile(ROOT / "data/sec/raw/companyfacts.zip") as z:
        for i, file in enumerate(z.namelist()):
            if not file.endswith(".json"):
                continue
            facts = json.loads(z.read(file))
            cik = int(Path(file).stem[3:13])
            for namespace, labels in (
                ("us-gaap", {"EarningsPerShareDiluted": "diluted", "EarningsPerShareBasic": "basic"}),
            ):
                taxonomy = facts.get("facts", {}).get(namespace, {})
                for key, label in labels.items():
                    for unit, facts_list in taxonomy.get(key, {}).get("units", {}).items():
                        if "USD" not in unit.upper():
                            continue
                        for f in facts_list:
                            if (
                                "start" in f
                                and "2022-01-01" <= f.get("filed", "") <= "2026-10-30"
                                and f["end"] >= "2021-01-01"
                            ):
                                data.append(
                                    (cik, label, f["start"], f["end"], f["filed"], f["val"], f.get("accn"))
                                )
            if i % 5000 == 0:
                print("companyfacts", i, flush=True)
    records = pd.DataFrame(data, columns=["cik", "concept", "start", "end", "filed", "value", "accn"])
    records = records.sort_values(["filed", "accn"]).drop_duplicates(["cik", "concept", "start", "end"])
    records.to_parquet(SEC / "eps_facts.parquet", index=False)
    print("BPA", len(records), records.filed.max(), flush=True)


if __name__ == "__main__":
    ownership()
    company_facts()
