"""Historique H38, données gérées uniquement en lecture chez les fournisseurs.

    venv/bin/python -I reports/download_factor_etfs.py

Les enchères permettent de vérifier leur couverture. Les prix de simulation
proviennent des fenêtres de 10 h à 12 h 30. Aucune mesure de performance.
"""

import html
import io
import json
import sys
import time
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

SYMBOLS = ("MTUM", "QUAL", "VLUE", "ITOT", "IMTM", "IQLT", "IVLU", "IEFA", "IDEV")
CACHE = ROOT / "data/factor_etfs"
START, END = "2018-01-01", "2024-12-31"
SPDR = "https://www.ssga.com/library-content/products/fund-data/etfs/us/spdr-etf-historical-distributions.xlsx"
ISSUER = {
    "MTUM": "251614/ishares-msci-usa-momentum-factor-etf",
    "QUAL": "256101/ishares-msci-usa-quality-factor-etf",
    "VLUE": "251616/ishares-msci-usa-value-factor-etf",
    "ITOT": "239724/ishares-core-s-p-total-u-s-stock-market-etf-itot",
    "IMTM": "271538/ishares-msci-intl-momentum-factor-etf",
    "IQLT": "271540/ishares-msci-intl-quality-factor-etf",
    "IVLU": "275382/ishares-msci-intl-value-factor-etf",
    "IEFA": "244049/ishares-core-msci-eafe-etf",
    "IDEV": "286762/fund",
}


def save(frame, target):
    tmp = target.with_suffix(".tmp")
    frame.to_parquet(tmp, index=False)
    tmp.replace(target)


def auction_sample():
    import auction

    file = CACHE / "auctions.parquet"
    if file.exists():
        return
    rows = auction.fetch_auctions(SYMBOLS, START, END, asof="-")
    data = pd.DataFrame(rows, columns=auction.COLUMNS).sort_values(["symbol", "date"])
    if (set(data.symbol.unique()) != set(SYMBOLS) or not data.date.between(START, END).all()
            or data.duplicated(["symbol", "date"]).any()):
        raise ValueError("Identités ou dates invalides")
    save(data, file)
    print(data.groupby("symbol")[["date", "open_price", "close_price"]].count().to_string())


def sessions():
    calendar = pd.read_parquet(ROOT / "data/french/factors_data.parquet", columns=[]).loc[START:END].index
    if not calendar.is_monotonic_increasing or not calendar.is_unique or calendar[-1] != pd.Timestamp(END):
        raise ValueError("Calendrier de référence invalide")
    return calendar


def bars(day, minutes):
    """Intervalle local fixe, dernière borne exclue."""
    from collect import ALPACA_DATA_URL, _alpaca_get

    start = day.tz_localize("America/New_York") + pd.Timedelta(hours=10)
    stop = start + pd.Timedelta(minutes=minutes)
    query = {
        "symbols": ",".join((*SYMBOLS, "SPY")), "timeframe": "1Min", "adjustment": "raw",
        "feed": "sip", "asof": "-", "limit": 10000,
        "start": start.isoformat(), "end": (stop - pd.Timedelta(seconds=1)).isoformat(),
    }
    data = _alpaca_get(f"{ALPACA_DATA_URL}/v2/stocks/bars", query)
    if data.get("next_page_token"):
        raise ValueError("Pagination inattendue")
    rows = [{"symbol": symbol, "ts_utc": row["t"], "volume": row["v"], "vwap": row["vw"]}
            for symbol, values in data["bars"].items() for row in values]
    frame = pd.DataFrame(rows)
    frame["ts_utc"] = pd.to_datetime(frame.ts_utc, utc=True)
    if (not frame.ts_utc.between(start, stop, inclusive="left").all()
            or frame.duplicated(["ts_utc", "symbol"]).any()):
        raise ValueError("Horodatage ou doublon dans la fenêtre")
    return frame


def market_windows(minutes):
    dest = CACHE / f"minutes_{minutes}.parquet"
    if dest.exists():
        return
    parts = CACHE / f"parts_{minutes}"
    parts.mkdir(exist_ok=True)
    calendar = sessions()
    dates = calendar[~calendar.to_period("M").duplicated()].union(calendar[-1:])
    frames = []
    for i, day in enumerate(dates, 1):
        file = parts / f"{day.date()}.parquet"
        if not file.exists():
            save(bars(day, minutes), file)
        frames.append(pd.read_parquet(file))
        if i % 10 == 0:
            print(i, "séances traitées", flush=True)
    full = pd.concat(frames, ignore_index=True)
    print(full.groupby("symbol").size().to_string(), flush=True)
    save(full, dest)


def ishares_table(symbol):
    """Seulement les distributions de l'émetteur dont le détachement est dans la fenêtre."""
    for attempt in range(3):
        try:
            response = requests.get("https://www.ishares.com/us/products/" + ISSUER[symbol], timeout=50)
            response.raise_for_status()
            break
        except requests.RequestException:
            if attempt == 2:
                raise
            time.sleep(2**attempt)
    page = html.unescape(response.text)
    start = page.index('{"exDate":{"name":"exDate"')
    table, _ = json.JSONDecoder().raw_decode(page[start:])
    rows = []
    for i, stamp in enumerate(table["exDate"]["value"]):
        if 20180101 <= int(stamp) <= 20241231:
            rows.append({
                "symbol": symbol, "ex_date": pd.to_datetime(str(stamp), format="%Y%m%d"),
                "payable_date": pd.to_datetime(str(table["payableDate"]["value"][i]), format="%Y%m%d"),
                "rate": float(table["totalDistribution"]["value"][i]),
            })
    if not rows or symbol not in page:
        raise ValueError(f"{symbol} – aucune distribution valide")
    return pd.DataFrame(rows)


def spdr_table():
    """Extraction des distributions du SPY par date de détachement, dans l'unité d'époque."""
    response = requests.get(SPDR, timeout=60)
    response.raise_for_status()
    with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
        strings = [a.findtext("{*}t") for a in ET.fromstring(archive.read("xl/sharedStrings.xml")).findall("{*}si")]
        data = ET.fromstring(archive.read("xl/worksheets/sheet1.xml")).find("{*}sheetData")

    def field(cell):
        value = cell.findtext("{*}v")
        return strings[int(value)] if cell.get("t") == "s" and value else value

    if [field(c) for c in data[0]][1:7] != ["TICKER", "CUSIP", "EX-DATE", "RECORD DATE", "PAYABLE DATE", "DIVIDEND ($)"]:
        raise ValueError("Format des distributions de State Street modifié")
    rows = []
    for row in data[1:]:
        if len(row) < 9 or field(row[1]) != "SPY":
            continue
        stamp = pd.to_datetime(field(row[3]), format="%m/%d/%Y")
        if not (pd.Timestamp(START) <= stamp <= pd.Timestamp(END)):
            continue
        if field(row[2]) != "78462F103" or any(float(field(c) or 0) != 0 for c in row[7:9]):
            raise ValueError("Identité ou revenus du SPY inattendus")
        rows.append({
            "symbol": "SPY", "ex_date": stamp,
            "payable_date": pd.to_datetime(field(row[5]), format="%m/%d/%Y"), "rate": float(field(row[6])),
        })
    if len(rows) != 28:
        raise ValueError("Il faut 28 distributions SPY pour 2018–2024")
    return pd.DataFrame(rows)


def distributions():
    if not (CACHE / "spy.parquet").exists():
        save(spdr_table(), CACHE / "spy.parquet")
    dest = CACHE / "distributions.parquet"
    if dest.exists():
        return
    parts = CACHE / "parts"
    parts.mkdir(exist_ok=True)
    frames = []
    for symbol in SYMBOLS:
        file = parts / f"{symbol}.parquet"
        if not file.exists():
            save(ishares_table(symbol), file)
        frames.append(pd.read_parquet(file))
        print(symbol, len(frames[-1]), "distributions", flush=True)
    save(pd.concat(frames, ignore_index=True), dest)


def main():
    CACHE.mkdir(parents=True, exist_ok=True)
    auction_sample()
    market_windows(30)
    market_windows(150)
    distributions()


if __name__ == "__main__":
    main()
