"""Extraction H40. Ne conserver ni ETF, ni observation après le 31/12/2015."""

import hashlib
import io
import json
from datetime import datetime
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq
import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data/historical_members"
BASE = "https://github.com/Johnbrick123/sp500-data/releases/download/snapshot-2026-12/"
SOURCES = {
    "membership_intervals.parquet": "c6397dfba383aa5eee97caaf6bed2f4a84d6f94224c1988915651086fbe8dd9a",
    "prices.parquet": "d078a56d7b1c36ebe5119023adc65dbce778eabf29304529607d8be417e6b395",
}
STOP = datetime(2016, 1, 1)


def remote(name):
    response = requests.get(BASE + name, timeout=180)
    response.raise_for_status()
    if hashlib.sha256(response.content).hexdigest() != SOURCES[name]:
        raise ValueError(f"{name} modifié")
    return io.BytesIO(response.content)


ANNUAL = "https://pages.stern.nyu.edu/~adamodar/New_Home_Page/datafile/histretSP.html"


def benchmark():
    """Conserver les seules années entières testées, en pourcentages."""
    page = requests.get(ANNUAL, timeout=60)
    page.raise_for_status()
    rows = {}
    ready = False
    for line in BeautifulSoup(page.content, "html.parser").find_all("tr"):
        cells = [c.get_text(strip=True) for c in line.find_all("td", recursive=False)]
        if len(cells) < 2:
            continue
        if cells[:2] == ["Year", "S&P 500 (includes dividends)"]:
            ready = True
        if ready and cells[0].isdigit() and 1971 <= int(cells[0]) <= 2015:
            if not cells[1].endswith("%") or cells[0] in rows:
                raise ValueError("Format des performances S&P inattendu")
            rows[cells[0]] = cells[1][:-1]
            if cells[0] == "2015":
                break
    if list(map(int, rows)) != list(range(1971, 2016)):
        raise ValueError("Années manquantes")
    pd.Series(rows, name="sp500_percent").to_csv(
        OUT / "benchmark.csv", index_label="year"
    )
    return hashlib.sha256((OUT / "benchmark.csv").read_bytes()).hexdigest()


def main():
    if OUT.exists():
        raise FileExistsError(OUT)
    dates = pq.read_table(
        remote("membership_intervals.parquet"), filters=[("start", "<", STOP)]
    ).to_pandas()
    dates["end"] = dates.end.fillna(STOP).clip(upper=STOP)
    tickers = dates.ticker.unique().tolist()
    if not set(tickers).isdisjoint({"SPY", "QQQ", "DIA"}):
        raise ValueError("Un fonds de référence figure parmi les membres")
    data = pq.read_table(
        remote("prices.parquet"),
        filters=[("date", "<", STOP), ("ticker", "in", tickers)],
        columns=["date", "ticker", "adj_close", "volume", "close", "source"],
    )
    OUT.mkdir()
    dates.to_parquet(OUT / "membership.parquet", index=False)
    pq.write_table(data, OUT / "prices.parquet", compression="zstd")
    manifest = {
        "release": BASE,
        "sources": SOURCES,
        "saved": {
            f.name: hashlib.sha256(f.read_bytes()).hexdigest()
            for f in OUT.glob("*.parquet")
        },
    }
    manifest["annual"] = ANNUAL
    manifest["saved"]["benchmark.csv"] = benchmark()
    (OUT / "sources.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(
        len(dates),
        "intervalles",
        len(tickers),
        "symboles",
        data.num_rows,
        "observations",
    )


if __name__ == "__main__":
    main()
