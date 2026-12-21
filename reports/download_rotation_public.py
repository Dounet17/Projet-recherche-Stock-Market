"""Constitution des cours des neuf premiers fonds sectoriels et de l’indice."""

import hashlib
import json
from pathlib import Path

import pandas as pd
import yfinance as yf

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data/rotation_publique"
SECTORS = ("XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY")


def collect():
    OUT.mkdir(exist_ok=True)
    records = {}
    for symbol in ("^SP500TR", *SECTORS):
        first = "1991-01-01" if symbol.startswith("^") else "1998-12-16"
        file = OUT / (symbol.strip("^") + ".parquet")
        if not file.exists():
            df = yf.Ticker(symbol).history(
                start=first,
                end="2025-01-01",
                auto_adjust=False,
                actions=True,
                repair=False,
            )
            df.index = df.index.tz_convert("America/New_York").tz_localize(None)
            if (
                df.empty
                or df.index.min() < pd.Timestamp(first)
                or df.index.max() != pd.Timestamp("2024-12-31")
                or not df.index.is_unique
            ):
                raise ValueError(f"{symbol} hors période ou calendrier incorrect")
            df.to_parquet(file)
        df = pd.read_parquet(file)
        records[symbol] = {
            "sha256": hashlib.sha256(file.read_bytes()).hexdigest(),
            "first": df.index[0].date().isoformat(),
            "last": df.index[-1].date().isoformat(),
            "rows": len(df),
            "missing": int(df.Close.isna().sum()),
            "splits": int(df["Stock Splits"].ne(0).sum()),
            "dividends": int(df.Dividends.ne(0).sum()),
        }
        print(symbol, records[symbol], flush=True)
    (OUT / "sources.json").write_text(
        json.dumps(
            {
                "provider": f"Yahoo Finance via yfinance {yf.__version__}",
                "files": records,
            },
            indent=2,
        )
        + "\n"
    )


if __name__ == "__main__":
    collect()
