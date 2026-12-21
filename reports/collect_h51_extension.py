"""Constituer les pièces de H51 jusqu'au dernier mois clos. Aucun ordre ni rendement.

Téléchargements uniquement avec --download. Les nouveaux fichiers de marché
restent dans le cache ignoré. Une pièce existante n'est jamais écrasée.
"""

import argparse
import gzip
import hashlib
import json
import sys
import time
from pathlib import Path

import pandas as pd
import requests

REPORTS = Path(__file__).resolve().parent
ROOT = REPORTS.parent
sys.path.insert(0, str(REPORTS))
sys.path.insert(0, str(ROOT / "src"))
import collect_dated_spy as sec
from collect_dated_members import BASE as MEMBERS_BASE
from collect_dated_members import SOURCES as MEMBERS_HASH
from verify_retail_actions import SOURCE as DISTRIBUTIONS

CACHE = ROOT / "data/h51_extension/pieces"
DEST = REPORTS / "lab_2026-11/retail/extension_2026-12-21"
LEGACY = DEST.parent / "results/manifest.json"
FIRST, BASELINE, END = "2024-01-02", "2024-12-31", "2026-11-30"
# Date du relevé, dépôt N-30D, accession, document, dépôt et accession NPORT-P.
EDGAR = (
    (
        "2024-09-30",
        "2024-11-27",
        "0001193125-24-266771",
        "d814670dn30d.htm",
        "2024-11-25",
        "0001752724-24-264697",
    ),
    (
        "2025-03-31",
        "2025-05-29",
        "0001193125-25-130577",
        "d931023dn30d.htm",
        "2025-05-28",
        "0001752724-25-125179",
    ),
    (
        "2025-09-30",
        "2025-11-25",
        "0001193125-25-297563",
        "d18808dn30d.htm",
        "2025-11-26",
        "0001410368-25-031962",
    ),
    (
        "2026-03-31",
        "2026-05-29",
        "0001193125-26-247066",
        "d75559dn30d.htm",
        "2026-05-28",
        "0001410368-26-055357",
    ),
)
NEXT = ("2026-09-30", "2026-11-27", "0001193125-26-480231")
MEMBERS = ("membership_intervals.parquet", "members.parquet")
SHEET = DISTRIBUTIONS.rsplit("/", 1)[1]
# Union des sept lignes de chaque document, des horloges de 2018 et du témoin.
# Sert uniquement aux requêtes. Les candidats sont extraits à chaque signal.
TICKERS = sorted(
    [
        "AAPL",
        "AMZN",
        "AVGO",
        "BRK.B",
        "GOOG",
        "GOOGL",
        "JNJ",
        "META",
        "MSFT",
        "NVDA",
        "SPY",
        "XOM",
    ]
)
REQUESTS = {
    "calendar": ("/v2/calendar", {"start": FIRST, "end": END}),
    "auctions": (
        "/v2/stocks/auctions",
        {
            "symbols": ",".join(TICKERS),
            "start": FIRST,
            "end": END,
            "feed": "sip",
            "asof": "-",
            "limit": 10000,
        },
    ),
    "bars": (
        "/v2/stocks/bars",
        {
            "symbols": ",".join(TICKERS),
            "start": FIRST,
            "end": END + "T23:59:59Z",
            "feed": "sip",
            "asof": "-",
            "limit": 10000,
            "adjustment": "raw",
            "timeframe": "1Day",
        },
    ),
    "corporate_actions": (
        "/v1/corporate-actions",
        # Le filtre porte sur process_date. Un droit de novembre peut être payé
        # en décembre. Le lecteur limite les droits et divisions à la date ex.
        {
            "symbols": ",".join(TICKERS),
            "start": FIRST,
            "end": "2026-12-21",
            "limit": 1000,
        },
    ),
}
INDEX = "SP500TR.csv"


def check(condition, message):
    if not condition:
        raise ValueError(message)


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def store(path, content):
    with path.open("xb") as f:
        f.write(content)


def get(url):
    response = requests.get(url, headers={"User-Agent": sec.USER_AGENT}, timeout=90)
    response.raise_for_status()
    return response.content


def record(row, form):
    day, filed, accession = row[:3]
    if form == "NPORT-P":
        filed, accession = row[-2:]
    return {
        "form": form,
        "accessionNumber": accession,
        "filingDate": filed,
        "reportDate": day,
    }


def fetch_edgar(row, form):
    item = record(row, form)
    url = sec.MIRROR + "/" + sec.location(item)
    acc = item["accessionNumber"]
    path = CACHE / (acc + ".txt")
    if not path.exists():
        original = sec.RAW / path.name
        if original.exists():
            data = original.read_bytes()
        else:
            time.sleep(0.8)
            data = get(url)
        sec.validate_header(data, item)
        store(path, data)
    sec.validate_header(path.read_bytes(), item)


def api(kind):
    # Seul le calendrier utilise l'hôte paper-api, en GET.
    import collect

    route, query = REQUESTS[kind]
    base = collect.ALPACA_TRADING_URL if kind == "calendar" else collect.ALPACA_DATA_URL
    check(
        base
        == (
            "https://paper-api.alpaca.markets"
            if kind == "calendar"
            else "https://data.alpaca.markets"
        ),
        "Hôte API inattendu",
    )
    params = query.copy()
    pages, seen = [], set()
    while True:
        response = collect._alpaca_get(base + route, params)
        if kind == "calendar":
            pages.append(response)
            break
        pages.append(response[kind])
        nxt = response.get("next_page_token")
        if not nxt:
            break
        check(nxt not in seen and len(seen) < 20, "Pagination inattendue")
        seen.add(nxt)
        params["page_token"] = nxt
    return {"url": base + route, "params": query, "pages": pages}


def load_api(kind):
    route, params = REQUESTS[kind]
    with gzip.open(CACHE / (kind + ".json.gz"), "rt") as f:
        obj = json.load(f)
    check(
        obj["url"].endswith(route) and params == obj["params"] and obj["pages"],
        f"Requête {kind}",
    )
    if kind == "calendar":
        check(len(obj["pages"]) == 1, "Calendrier fragmenté")
        return obj["pages"][0]
    out = {}
    for page in obj["pages"]:
        for sym, items in page.items():
            out.setdefault(sym, []).extend(items)
    return out


def download():
    CACHE.mkdir(parents=True, exist_ok=True)
    for row in EDGAR:
        for form in ("N-30D", "NPORT-P"):
            fetch_edgar(row, form)
    fetch_edgar(NEXT, "N-30D")
    for f in MEMBERS:
        if not (CACHE / f).exists():
            data = get(MEMBERS_BASE + f)
            check(hashlib.sha256(data).hexdigest() == MEMBERS_HASH[f], f)
            store(CACHE / f, data)
    if not (CACHE / SHEET).exists():
        data = get(DISTRIBUTIONS)
        check(data.startswith(b"PK"), "Classeur absent")
        store(CACHE / SHEET, data)
    for kind in REQUESTS:
        path = CACHE / (kind + ".json.gz")
        if not path.exists():
            packet = json.dumps(
                api(kind), sort_keys=True, separators=(",", ":")
            ).encode()
            store(path, gzip.compress(packet, mtime=0))
        data = load_api(kind)
        n = len(data) if isinstance(data, list) else sum(map(len, data.values()))
        print(kind, n, flush=True)
    if not (CACHE / INDEX).exists():
        import yfinance as yf

        # end exclusif. Les deux dates utiles sont contrôlées avant écriture.
        frame = yf.Ticker("^SP500TR").history(
            start=BASELINE,
            end="2026-12-01",
            auto_adjust=False,
            actions=True,
            repair=False,
        )
        frame.index = frame.index.tz_convert("America/New_York").tz_localize(None)
        index = frame[["Close"]]
        check(
            index.index.is_unique
            and index.index.is_monotonic_increasing
            and index.index.min() == pd.Timestamp(BASELINE)
            and index.index.max() == pd.Timestamp(END),
            "Bornes S&P",
        )
        store(
            CACHE / INDEX,
            index.to_csv(
                index_label="date", date_format="%Y-%m-%d", float_format="%.17g"
            ).encode(),
        )


def pieces():
    files = [row[i] + ".txt" for row in EDGAR for i in (2, 5)]
    files.extend([NEXT[2] + ".txt", *MEMBERS, SHEET, INDEX])
    files.extend(k + ".json.gz" for k in REQUESTS)
    for name in MEMBERS:
        check(sha(CACHE / name) == MEMBERS_HASH[name], name)
    return {f: sha(CACHE / f) for f in sorted(files)}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--download", action="store_true")
    args = cli.parse_args()
    if args.download:
        download()
    print(len(pieces()), "pièces locales")
