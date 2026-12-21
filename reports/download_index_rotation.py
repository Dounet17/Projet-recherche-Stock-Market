"""Historique borné des ETF de H36 et H37. Aucun cours de SPY avant 2016."""

import hashlib
import json
from pathlib import Path

import pandas as pd
import yfinance as yf

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "data/index_rotation"
TICKERS = ("QQQ", "DIA", "XLP", "XLU", "XLV", "SPY")


def download():
    CACHE.mkdir(exist_ok=True)
    records = {}
    for symbol in TICKERS:
        file = CACHE / f"{symbol}.parquet"
        first = "2016-01-01" if symbol == "SPY" else "1999-03-10"
        if not file.exists():
            df = yf.Ticker(symbol).history(
                start=first,
                end="2025-01-01",
                auto_adjust=False,
                actions=True,
                repair=False,
            )
            if df.empty:
                raise RuntimeError(f"Aucune donnée pour {symbol}")
            df.index = df.index.tz_convert("America/New_York").tz_localize(None)
            df = df[["Open", "Close", "Dividends", "Capital Gains", "Stock Splits"]]
            if df.index.min() < pd.Timestamp(first) or df.index.max() != pd.Timestamp(
                "2024-12-31"
            ):
                raise ValueError(f"{symbol} hors période")
            df.to_parquet(file)
        df = pd.read_parquet(file)
        records[symbol] = {
            "sha256": hashlib.sha256(file.read_bytes()).hexdigest(),
            "first": str(df.index.min().date()),
            "last": str(df.index.max().date()),
            "n": len(df),
            "missing": int(df.isna().sum().sum()),
            "splits": int(df["Stock Splits"].ne(0).sum()),
            "dividends": int(df.Dividends.ne(0).sum()),
            "gains": int(df["Capital Gains"].ne(0).sum()),
        }
    manifest = {
        "source": f"Yahoo Finance via yfinance {yf.__version__}",
        "files": records,
    }
    (CACHE / "info.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    download()
