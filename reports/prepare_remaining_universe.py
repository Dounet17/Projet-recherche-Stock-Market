"""Présélection de collecte sans classement ni rendement. Cotations par symbole du jour."""

from concurrent.futures import ThreadPoolExecutor
import hashlib
import json

import pandas as pd
import requests

from prepare_remaining_data import CACHE, END, ROOT, collect, request_market_data, file_sha256, json_dump
from auction import parse_auction_day, COLUMNS

U = ROOT / "data/universe"
SINCE = "2024-10-01"
COLS = ["symbol", "ts_utc", "open", "high", "low", "close", "volume"]
FOLDER = CACHE / "market"


def actions():
    paths = sorted((CACHE / "actions").glob("*.jsonl.gz"))
    if len(paths) != 25:
        raise ValueError("Mois d'opérations sur titres manquants")
    return pd.concat(
        [pd.read_json(p, lines=True, convert_dates=False) for p in paths], ignore_index=True
    ).drop_duplicates("id")


def candidate_symbols(min_dollars=100e6):
    names = {"SPY", "QQQ", "DIA", "TSLA"}
    # Superset de collecte : une médiane à 100 M exige au moins une séance à 100 M.
    for folder in sorted(U.glob("*holdout_raw")):
        for path in sorted(folder.glob("*.parquet")):
            q = pd.read_parquet(path, columns=["symbol", "volume", "close"])
            names.update(q.symbol[q.close * q.volume >= min_dollars].unique())
    q = pd.read_parquet(
        ROOT / "data/universe_clean/prices_dev.parquet",
        columns=["symbol", "close", "volume"],
        filters=[("ts_utc", ">=", pd.Timestamp(SINCE, tz="UTC"))],
    )
    names.update(q.symbol[q.close * q.volume >= min_dollars].unique())
    a = actions()
    rename = a[a.kind == "name_changes"][["old_symbol", "new_symbol"]].dropna()
    for _ in range(len(rename) + 1):
        more = set(rename.loc[rename.old_symbol.isin(names), "new_symbol"]) | set(
            rename.loc[rename.new_symbol.isin(names), "old_symbol"]
        )
        if more <= names:
            break
        names |= more
    return sorted(names)


def batch(job):
    kind, symbols = job
    query = dict(symbols=",".join(symbols), start=SINCE, end=END + "T23:59:59Z", limit=10000, asof="-", feed="sip")
    if kind != "auctions":
        query.update(timeframe="1Day", adjustment=kind)
    path = (
        FOLDER / kind / (hashlib.sha256(json.dumps(query, sort_keys=True).encode()).hexdigest()[:20] + ".parquet")
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    meta = path.with_suffix(".json")
    if meta.exists() and path.exists():
        saved = json.loads(meta.read_text())
        if saved["query"] == query and saved["sha256"] == file_sha256(path):
            return saved
    params = query.copy()
    rows = []
    ep = "auctions" if kind == "auctions" else "bars"
    pages = 0
    tokens = set()
    while True:
        response = request_market_data(f"{collect.ALPACA_DATA_URL}/v2/stocks/{ep}", params)
        pages += 1
        for symbol, values in (response[ep] or {}).items():
            if symbol not in symbols:
                raise ValueError("Changement de symbole inattendu")
            if kind == "auctions":
                rows.extend(parse_auction_day(symbol, d) for d in values)
            else:
                rows.extend((symbol, d["t"], d["o"], d["h"], d["l"], d["c"], d["v"]) for d in values)
        token = response.get("next_page_token")
        if not token:
            break
        if token in tokens:
            raise ValueError("Page répétée")
        tokens.add(token)
        params["page_token"] = token
    df = pd.DataFrame(rows, columns=COLUMNS if kind == "auctions" else COLS)
    if kind != "auctions":
        df["ts_utc"] = pd.to_datetime(df.ts_utc, utc=True)
    tmp = path.with_suffix(".tmp")
    df.to_parquet(tmp, index=False)
    tmp.replace(path)
    saved = {
        "query": query,
        "pages": pages,
        "rows": len(df),
        "path": str(path.relative_to(CACHE)),
        "sha256": file_sha256(path),
    }
    json_dump(meta, saved)
    return saved


def verified_batch(job):
    kind, symbols = job
    try:
        return [batch(job)]
    except requests.HTTPError as error:
        if error.response.status_code != 400 or "invalid symbol" not in error.response.text.lower():
            raise
        if len(symbols) == 1:
            return [{"unavailable_symbol": symbols[0], "reason": error.response.json()["message"], "rows": 0}]
        middle = len(symbols) // 2
        return verified_batch((kind, symbols[:middle])) + verified_batch((kind, symbols[middle:]))


def completed_kind(folder, kind):
    manifest = folder / "manifest.json"
    if manifest.exists():
        return json.loads(manifest.read_text())[kind]
    names = json.loads((folder / "symbols.json").read_text())
    entries = [json.loads(p.read_text()) for p in sorted((folder / kind).glob("*.json"))]
    seen = [s for row in entries for s in row["query"]["symbols"].split(",")]
    if len(set(seen)) != len(seen):
        raise ValueError(f"Lots en double pour {kind}")
    missing = set(names) - set(seen)
    for symbol in sorted(missing):
        if symbol[0].isdigit():
            # Le serveur refuse explicitement ces identifiants techniques.
            rejected = verified_batch((kind, [symbol]))
            if len(rejected) == 1 and "unavailable_symbol" in rejected[0]:
                entries.extend(rejected)
                continue
        raise ValueError(f"Collecte {kind} en cours, symbole absent {symbol}")
    return entries


def read_kind(kind):
    entries = completed_kind(FOLDER, kind)
    return pd.concat([pd.read_parquet(CACHE / v["path"]) for v in entries if "path" in v], ignore_index=True)


def main():
    FOLDER.mkdir(parents=True, exist_ok=True)
    names = candidate_symbols()
    json_dump(FOLDER / "symbols.json", names)
    print("Symboles à interroger", len(names), flush=True)
    results = {}
    for kind in ("raw", "all", "auctions"):
        jobs = [(kind, names[i : i + 15]) for i in range(0, len(names), 15)]
        with ThreadPoolExecutor(5) as pool:
            results[kind] = [entry for group in pool.map(verified_batch, jobs) for entry in group]
        print(kind, sum(x["rows"] for x in results[kind]), flush=True)
    json_dump(FOLDER / "manifest.json", results)


if __name__ == "__main__":
    main()
