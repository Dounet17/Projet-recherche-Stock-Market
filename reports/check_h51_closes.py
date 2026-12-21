"""Source de contrôle uniquement. Relire les clôtures indépendamment du flux d'enchères.

La collecte facultative ne sert jamais aux signaux, à l'exécution ou au calcul
des performances. Les fichiers restent dans le répertoire local des données.
"""

import argparse
import csv
import hashlib
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / "data/h51_extension/controle"
RESULTS = ROOT / "reports/lab_2026-11/retail/extension_2026-12-21/results"
SYMBOLS = (
    "AAPL",
    "AMZN",
    "AVGO",
    "BRK.B",
    "GOOG",
    "GOOGL",
    "META",
    "MSFT",
    "NVDA",
    "SPY",
)


def download():
    import yfinance as yf

    FOLDER.mkdir(parents=True, exist_ok=True)
    for symbol in SYMBOLS:
        file = FOLDER / (symbol + ".csv")
        if file.exists():
            continue
        ticker = "BRK-B" if symbol == "BRK.B" else symbol
        time.sleep(0.65)
        table = yf.Ticker(ticker).history(
            start="2024-01-02",
            end="2026-12-01",
            auto_adjust=False,
            actions=True,
            repair=False,
        )
        if table.empty:
            print("Indisponible", symbol)
            continue
        table.index = table.index.tz_convert("America/New_York").tz_localize(None)
        if not table.index.is_unique or not table.index.is_monotonic_increasing:
            raise ValueError(f"{symbol} calendrier erroné")
        table[["Close", "Dividends", "Stock Splits"]].to_csv(
            file,
            mode="x",
            index_label="date",
            date_format="%Y-%m-%d",
            float_format="%.17g",
        )
        print(symbol, len(table), flush=True)


def history():
    values = {}
    hashes = {}
    for symbol in SYMBOLS:
        file = FOLDER / (symbol + ".csv")
        hashes[file.name] = hashlib.sha256(file.read_bytes()).hexdigest()
        with file.open() as f:
            for row in csv.DictReader(f):
                key = symbol, row["date"]
                if key in values:
                    raise ValueError("Clé en double")
                values[key] = row
    return values, hashes


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--download", action="store_true")
    args = cli.parse_args()
    if args.download:
        download()
    quotes, _ = history()
    with (RESULTS / "orders.csv").open() as f:
        orders = list(csv.DictReader(f))
    print(
        sum(
            abs(
                float(quotes[o["symbol"], o["date"]]["Close"]) - int(o["price"]) / 10000
            )
            < 0.005
            for o in orders
        ),
        "sur",
        len(orders),
        "au demi-cent près",
    )
