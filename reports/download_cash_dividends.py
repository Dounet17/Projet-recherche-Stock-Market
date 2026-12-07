"""Télécharge les dividendes en numéraire d'Alpaca, période de développement seulement.

Le fichier `data/universe/corporate_actions_dev.parquet` n'en contient aucun : son téléchargeur
(`download_universe_gaps.py`) ne les demandait pas. Ce fichier séparé ne le réécrit pas (son hash est épinglé
par l'étude P/E). Fenêtres mensuelles sur la date de détachement, coupées au 31/12/2024 : aucune information
de la validation. Chaque mois est mis en cache et le script reprend après coupure.

Depuis la racine : venv/bin/python -I reports/download_cash_dividends.py
Sortie : data/universe/cash_dividends_dev.parquet
"""

import json
import sys
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
load_dotenv(ROOT / ".env")
import collect
from lab import DEV_END, WARMUP_START

collect.ALPACA_MIN_INTERVAL_S = 0.31
CACHE = ROOT / "data" / "universe" / "cash_dividends_raw"
OUT = ROOT / "data" / "universe" / "cash_dividends_dev.parquet"


def month(start, end):
    path = CACHE / f"{start.date()}.json"
    if path.exists():
        return json.loads(path.read_text())
    rows, params = [], {"start": start.date().isoformat(), "end": end.date().isoformat(), "types": "cash_dividend",
                        "limit": 1000}
    while True:
        page = collect._alpaca_get(f"{collect.ALPACA_DATA_URL}/v1/corporate-actions", params)
        for kind, items in (page.get("corporate_actions") or {}).items():
            rows.extend({"kind": kind, **item} for item in items)
        token = page.get("next_page_token")
        if not token:
            break
        params["page_token"] = token
    path.write_text(json.dumps(rows))
    return rows


def main():
    CACHE.mkdir(parents=True, exist_ok=True)
    rows = []
    for start in pd.date_range(pd.Timestamp(WARMUP_START).replace(day=1), DEV_END, freq="MS"):
        end = min(start + pd.offsets.MonthEnd(0), pd.Timestamp(DEV_END))  # bornes incluses
        rows.extend(month(start, end))
        print("dividendes", start.date(), "| total", len(rows), flush=True)
    frame = pd.DataFrame(rows).drop_duplicates("id")
    frame["ex_date"] = pd.to_datetime(frame.ex_date)
    frame = frame[frame.ex_date <= pd.Timestamp(DEV_END)].sort_values(["ex_date", "symbol"], ignore_index=True)
    frame.to_parquet(OUT, index=False)
    print(len(frame), "lignes ;", frame.columns.tolist(), flush=True)


if __name__ == "__main__":
    main()
