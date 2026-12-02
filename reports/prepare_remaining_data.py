"""Caches de validation séparés, sans mesure de rendement. Collecte publique SEC et API de données Alpaca."""

import argparse
import concurrent.futures
import fcntl
import time
import gzip
import json
import os
import re
import sys
import zipfile
from pathlib import Path
from urllib.parse import urljoin

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import collect
from minute_study import file_sha256

CACHE = ROOT / "data/remaining"
START = "2025-01-02"
END = "2026-10-30"
SEC_PAGE = "https://www.sec.gov/data-research/sec-markets-data/insider-transactions-data-sets"
ACTION_TYPES = (
    "cash_dividend",
    "forward_split",
    "reverse_split",
    "stock_dividend",
    "name_change",
    "cash_merger",
    "stock_merger",
    "stock_and_cash_merger",
    "worthless_removal",
)


# Les collecteurs qui partagent le même accès Alpaca partagent aussi son quota.
def request_market_data(url, params):
    CACHE.mkdir(parents=True, exist_ok=True)
    with (ROOT / "data" / ".remaining_market_rate").open("a+") as stamp:
        fcntl.flock(stamp, fcntl.LOCK_EX)
        stamp.seek(0)
        previous = float(stamp.read() or 0)
        elapsed = time.monotonic() - previous
        if 0 <= elapsed < 0.35:
            time.sleep(0.35 - elapsed)
        stamp.seek(0)
        stamp.truncate()
        stamp.write(str(time.monotonic()))
        stamp.flush()
    return collect._alpaca_get(url, params)


def json_dump(path, data):
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, sort_keys=True, ensure_ascii=False))
    tmp.replace(path)


def month_job(job):
    kind, start, end = job
    folder = CACHE / kind
    folder.mkdir(parents=True, exist_ok=True)
    file = folder / f"{start:%Y-%m}.jsonl.gz"
    meta = file.with_suffix(".manifest.json")
    if kind == "news":
        url = collect.ALPACA_DATA_URL + "/v1beta1/news"
        params = dict(
            start=f"{start:%Y-%m-%d}T00:00:00Z",
            end=f"{end:%Y-%m-%d}T23:59:59Z",
            sort="asc",
            limit=50,
            include_content="false",
        )
    else:
        url = collect.ALPACA_DATA_URL + "/v1/corporate-actions"
        params = dict(start=str(start.date()), end=str(end.date()), types=",".join(ACTION_TYPES), limit=1000)
    if meta.exists() and file.exists():
        m = json.loads(meta.read_text())
        if m["params"] == params and file_sha256(file) == m["sha256"]:
            return
    original = params.copy()
    # Pages atomiques : un arrêt au milieu d'un mois ne fait pas perdre les pages déjà reçues.
    pages = folder / f"{start:%Y-%m}_pages"
    pages.mkdir(exist_ok=True)
    count = page_no = 0
    tokens = set()
    while True:
        path = pages / f"{page_no:05d}.json.gz"
        if path.exists():
            with gzip.open(path, "rt") as inp:
                saved = json.load(inp)
            if saved["params"] != params:
                raise RuntimeError(f"Page incompatible {path}")
            items, token = saved["items"], saved["next"]
        else:
            body = request_market_data(url, params)
            if kind == "news":
                items = [
                    {k: n.get(k) for k in ("id", "source", "created_at", "updated_at", "headline", "symbols")}
                    for n in body["news"]
                ]
            else:
                items = [
                    dict(kind=group, **n) for group, records in body["corporate_actions"].items() for n in records
                ]
            token = body.get("next_page_token")
            tmp = path.with_suffix(".tmp")
            with gzip.open(tmp, "wt", compresslevel=2) as out:
                json.dump({"params": params, "items": items, "next": token}, out)
            tmp.replace(path)
        count += len(items)
        page_no += 1
        if not token:
            break
        if token in tokens:
            raise RuntimeError("Pagination répétée")
        tokens.add(token)
        params["page_token"] = token
    tmp = file.with_suffix(".tmp")
    with gzip.open(tmp, "wt", compresslevel=3) as out:
        for i in range(page_no):
            with gzip.open(pages / f"{i:05d}.json.gz", "rt") as inp:
                for row in json.load(inp)["items"]:
                    out.write(json.dumps(row) + "\n")
    tmp.replace(file)
    json_dump(meta, dict(url=url, params=original, pages=page_no, rows=count, sha256=file_sha256(file)))
    print(kind, start.date(), count, flush=True)


def sec():
    folder = CACHE / "sec"
    folder.mkdir(parents=True, exist_ok=True)
    headers = {"User-Agent": "Projet-recherche-Stock-Market " + os.environ["SEC_CONTACT_EMAIL"]}
    response = requests.get(SEC_PAGE, headers=headers, timeout=60)
    response.raise_for_status()
    links = re.findall(r'href=["\']([^"\']+\.zip)["\']', response.text, re.I)
    manifest = {}
    for year, quarter in [(2024, 4)] + [(y, q) for y in (2025, 2026) for q in range(1, 5) if (y, q) <= (2026, 3)]:
        key = f"{year}q{quarter}"
        selected = [s for s in links if key in s.lower() and "345" in s.lower()]
        if not selected:
            raise ValueError(f"Archive SEC introuvable {key}")
        url = urljoin(SEC_PAGE, selected[0])
        f = folder / f"{key}.zip"
        if not f.exists():
            response = requests.get(url, headers=headers, timeout=90)
            response.raise_for_status()
            tmp = f.with_suffix(".tmp")
            tmp.write_bytes(response.content)
            with zipfile.ZipFile(tmp) as z:
                if z.testzip():
                    raise RuntimeError("Archive incomplète")
            tmp.replace(f)
        manifest[key] = {"url": url, "sha256": file_sha256(f)}
    json_dump(folder / "manifest.json", manifest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sources", nargs="+", choices=["news", "actions", "sec"])
    args = parser.parse_args()
    jobs = []
    for kind in args.sources:
        if kind == "sec":
            sec()
            continue
        first = "2024-10-01" if kind == "actions" else "2025-01-01"
        for start in pd.date_range(first, END, freq="MS"):
            jobs.append((kind, start, min(start + pd.offsets.MonthEnd(), pd.Timestamp(END))))
    with concurrent.futures.ThreadPoolExecutor(5) as pool:
        list(pool.map(month_job, jobs))
