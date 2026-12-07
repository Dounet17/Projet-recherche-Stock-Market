"""Recherche uniforme de couvertures SEC datées pour les symboles liquides non classés, sans lecture des rendements."""

import gzip
import hashlib
import json
import os
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import pandas as pd
import requests
from bs4 import BeautifulSoup

from prepare_remaining_data import CACHE, ROOT
from universe_clean import classify_security
from remaining_identity import all_actions

STORE = CACHE / "sec/listing_evidence"
OUT = ROOT / "reports/lab_2026-11/remaining/H23"
LOCK = threading.Lock()
LAST = 0.0


def get(url, params=None):
    global LAST
    key = hashlib.sha256((url + str(sorted((params or {}).items()))).encode()).hexdigest()
    path = STORE / (key + ".gz")
    if path.exists():
        with gzip.open(path, "rb") as f:
            return f.read()
    for attempt in range(3):
        with LOCK:
            time.sleep(max(0, 0.27 - (time.monotonic() - LAST)))
            LAST = time.monotonic()
        r = requests.get(
            url,
            params=params,
            headers={"User-Agent": "Projet Marches SEC " + os.environ["SEC_CONTACT_EMAIL"]},
            timeout=30,
        )
        if r.status_code == 200:
            with gzip.open(path, "wb") as f:
                f.write(r.content)
            return r.content
        if r.status_code in (403, 404):
            return b""
        time.sleep(2**attempt)
    return b""


def proof(html, symbol, form):
    soup = BeautifulSoup(html, "lxml")
    fields = {}
    for tag in soup.find_all(attrs={"name": re.compile(r"^dei:(?:TradingSymbol|Security12bTitle)$", re.I)}):
        ctx = tag.get("contextref", "")
        fields.setdefault(ctx, {})[tag["name"].lower().split(":")[1]] = " ".join(tag.stripped_strings)
    for values in fields.values():
        ticker = values.get("tradingsymbol", "").upper().replace("-", ".").strip()
        name = values.get("security12btitle", "").strip()
        if ticker == symbol and name:
            cls = security_title(name)
            if cls:
                return cls, name
    head = " ".join(" ".join(soup.stripped_strings).split())[:30000]
    literal = r"(?<![A-Z0-9])" + re.escape(symbol) + r"(?![A-Z0-9])"
    for hit in re.finditer(literal, head):
        before = head[max(0, hit.start() - 300) : hit.start()]
        after = head[hit.end() : hit.end() + 120]
        # Le ticker doit nommer l'instrument de ce prospectus (et non un placement du fonds).
        if (
            form == "497K"
            and hit.start() < 2600
            and re.search(r"\b(?:ETF|exchange.traded fund)\b", before[-220:] + after, re.I)
        ):
            return "fund", (before[-180:] + symbol + after[:65]).strip()
        label = re.search(
            r"(?:trading\s+|ticker\s+)?symbol(?:\s+(?:of|is|will be))?\s*[“‘\"':(\s]{0,8}$", before, re.I
        )
        if label:
            own = before[max(0, before.rfind(". ") + 2) : label.start()]
            cls = security_title(own)
            if cls:
                return cls, (before[-230:] + symbol + after[:28]).strip()
    return None


def security_title(title):
    t = title.lower()
    if re.search(
        r"preferred|preference|depositary shares.{0,100}(?:interest|fraction)|series [a-z].{0,80}(?:perpetual|preferred)",
        t,
    ):
        return "preferred"
    if re.search(r"exchange.traded (?:fund|note)|\bet[fn]\b", t):
        return "fund"
    if re.search(r"warrants?|rights? to |depositary units", t):
        return "derivative"
    if re.search(r"american deposit(?:ary|ory) (?:shares?|receipts?)|\bads[ s]?\b", t):
        return "adr"
    if re.search(r"common (?:stock|shares?)|ordinary shares?|subordinate voting shares?", t):
        return "common"
    return None


def candidate(item):
    symbol, first, classification, ids, earliest = item
    if classification == "fund":
        forms = ["497K", "424B2", "497"]
    elif classification == "preferred":
        forms = ["10-Q", "10-K", "424B5", "8-A12B"]
    else:
        forms = ["424B4", "20-F", "40-F", "10-Q", "10-K", "8-A12B", "497K"]
    for form in forms:
        params = {"q": symbol, "forms": form, "startdt": earliest, "enddt": "2026-10-30"}
        raw = get("https://efts.sec.gov/LATEST/search-index", params)
        if not raw:
            continue
        hits = json.loads(raw).get("hits", {}).get("hits", [])
        hits = [h for h in hits if str(h.get("_source", {}).get("file_date", "")) and ":" in h["_id"]]
        hits.sort(key=lambda hit: (hit["_source"]["file_date"] > first, hit["_source"]["file_date"]))
        # Documents de la forme demandée, en premier lieu à son admission.
        for h in hits[:10]:
            meta = h["_source"]
            if meta.get("form") != form or not meta.get("ciks"):
                continue
            if (meta.get("file_type") or form) != form:
                continue
            acc, file = h["_id"].split(":", 1)
            cik = int(meta["ciks"][0])
            if ids and classification != "fund" and cik not in ids:
                continue
            url = f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc.replace('-', '')}/{file}"
            content = get(url)
            if not content:
                continue
            answer = proof(content, symbol, form)
            if answer:
                cls, title = answer
                if classification in ("preferred", "fund", "derivative") and cls != classification:
                    continue
                if cls == "common" and re.search(
                    rb"(?i)(?:we are|is) a (?:newly (?:organized|incorporated) )?blank check company",
                    content[:1500000],
                ):
                    cls = "spac"
                return dict(
                    symbol=symbol,
                    filed=meta["file_date"],
                    issuercik=cik,
                    type=cls,
                    security_title=title,
                    accession_number=acc,
                    url=url,
                    sha256=hashlib.sha256(content).hexdigest(),
                )
    return None


def main():
    STORE.mkdir(exist_ok=True, parents=True)
    inputs = STORE / "unresolved_initial.csv"
    if not inputs.exists():
        inputs.write_bytes((OUT / "unresolved_symbols.csv").read_bytes())
    unknown = pd.read_csv(inputs)
    lookup = (
        pd.read_parquet(ROOT / "data/universe/assets_all.parquet")
        .drop_duplicates("symbol")
        .set_index("symbol")
        .name
    )
    companies = pd.read_parquet(ROOT / "data/sec/dev_companies.parquet", columns=["cik", "tickers"]).dropna()
    companies["symbol"] = companies.tickers.str.split(",")
    symbol_ciks = companies.explode("symbol").groupby("symbol").cik.agg(set).to_dict()
    events = all_actions()
    work = []
    saved = OUT / "supplementary_filings.csv"
    previous = pd.read_csv(saved).set_index("symbol") if saved.exists() else pd.DataFrame()
    result = []
    for symbol, group in unknown.groupby("symbol", sort=True):
        first = group.date.min()
        cls = classify_security(symbol, lookup.get(symbol), True)
        ids = symbol_ciks.get(symbol, set())
        gone = events.loc[
            (
                events.acquiree_symbol.eq(symbol)
                & events.kind.isin(["cash_mergers", "stock_mergers", "stock_and_cash_mergers"])
            )
            | (events.old_symbol.eq(symbol) & events.kind.eq("name_changes"))
        ]
        ended = gone.effective_date.fillna(gone.process_date).dropna()
        ended = ended[(ended < first) & (ended >= "2024-10-01")]
        earliest = ended.max() if len(ended) else "2022-01-01"
        if symbol in previous.index:
            old = previous.loc[symbol].to_dict()
            if (
                (not ids or old["issuercik"] in ids or cls == "fund")
                and old["filed"] >= earliest
                and symbol != "CCCX"
                and (cls not in ("fund", "preferred", "derivative") or cls == old["type"])
            ):
                result.append(dict(symbol=symbol, **old))
                continue
        work.append((symbol, first, cls, ids, earliest))
    with ThreadPoolExecutor(4) as pool:
        result.extend(r for r in pool.map(candidate, work) if r)
    df = pd.DataFrame(result)
    df.to_csv(OUT / "supplementary_filings.csv", index=False)
    print("Candidats", len(work), "rapports directs", len(df), flush=True)


if __name__ == "__main__":
    main()
