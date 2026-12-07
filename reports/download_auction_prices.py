"""Télécharge les prix des enchères d'ouverture et de clôture des titres admissibles au portage de nuit (2016-2024).

Titres : actions qui passent au moins une séance les filtres du protocole (cours brut d'au moins 5 USD, montant
échangé médian sur 20 séances d'au moins 100 M USD), plus TSLA, QQQ, SPY et DIA. Seuls des filtres de prix et de
liquidité sont lus : **aucun rendement n'est calculé**.

Chaque symbole est interrogé pour lui-même (`asof=-`), avec les anciens symboles du titre. Une séance est rattachée
au titre quand le prix d'enchère de clôture reproduit la clôture brute de sa barre. Reprise possible : les lots déjà
écrits ne sont pas retéléchargés.

Depuis la racine : venv/bin/python reports/download_auction_prices.py
Sorties : data/night/auctions_raw/, data/night/auction_prices.parquet, reports/lab_2026-11/night/auction_prices_qc.json
"""

import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.compute as pc
import pyarrow.dataset as ds

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import auction
import night_study as ns
from universe_data import load_universe

START, END = "2016-01-01", "2024-12-31"
REFERENCES = ("TSLA", "QQQ", "SPY", "DIA")
BATCH = 10
RAW = ROOT / "data" / "night" / "auctions_raw"
OUT = ROOT / "data" / "night" / "auction_prices.parquet"
QC = ROOT / "reports" / "lab_2026-11" / "night" / "auction_prices_qc.json"


def targets():
    """Titres à couvrir et symboles à interroger pour chacun."""
    market = load_universe(min_price=ns.MIN_PRICE, min_dollar_volume=ns.MIN_DOLLAR_VOLUME)
    ever = market.data.tradable.any()
    securities = pd.read_parquet(ROOT / "data" / "universe_clean" / "securities_dev.parquet")
    keep = securities.security_id.isin(ever.index[ever]) | (securities.symbol.isin(REFERENCES) & (securities.segment == 0))
    rows = []
    for item in securities[keep].itertuples(index=False):
        aliases = [] if item.alias_symbols is None else list(item.alias_symbols)
        for symbol in dict.fromkeys([item.symbol, *aliases]):
            rows.append({"security_id": item.security_id, "symbol": symbol, "own_symbol": symbol == item.symbol})
    return pd.DataFrame(rows)


def download(symbols):
    RAW.mkdir(parents=True, exist_ok=True)
    batches = [symbols[i:i + BATCH] for i in range(0, len(symbols), BATCH)]

    def work(job):
        number, batch = job
        path = RAW / f"batch_{number:04d}.parquet"
        if not path.exists():
            rows = auction.fetch_auctions(batch, START, END)
            frame = pd.DataFrame(rows, columns=["symbol", "date", "open_price", "open_size", "open_time", "open_exchange",
                                                "close_price", "close_size", "close_time", "close_exchange"])
            frame.to_parquet(path.with_suffix(".tmp"), index=False)
            path.with_suffix(".tmp").rename(path)
            print(f"lot {number + 1}/{len(batches)} : {len(frame)} séances", flush=True)
    with ThreadPoolExecutor(6) as pool:
        list(pool.map(work, enumerate(batches)))
    return pd.concat([pd.read_parquet(p) for p in sorted(RAW.glob("batch_*.parquet"))], ignore_index=True)


def bars(security_ids):
    table = ds.dataset(ROOT / "data" / "universe_clean" / "prices_dev.parquet").to_table(
        columns=["security_id", "ts_utc", "open", "close", "traded"],
        filter=pc.field("security_id").isin(list(security_ids)) & pc.field("traded"))
    frame = table.to_pandas()
    frame["date"] = frame.ts_utc.dt.tz_convert("America/New_York").dt.tz_localize(None).dt.normalize()
    return frame.rename(columns={"open": "bar_open", "close": "bar_close"})[["security_id", "date", "bar_open", "bar_close"]]


def gap_summary(bar, auction_price):
    gap = ((bar / auction_price - 1) * 1e4).dropna()
    absolute = gap.abs()
    return {"n": int(len(gap)), "identique": round(float((absolute < 0.05).mean()), 4),
            "ecart_moyen_pb": round(float(gap.mean()), 3), "ecart_absolu_moyen_pb": round(float(absolute.mean()), 3),
            "ecart_absolu_median_pb": round(float(absolute.median()), 3),
            "ecart_absolu_p90_pb": round(float(absolute.quantile(0.9)), 3),
            "ecart_absolu_p99_pb": round(float(absolute.quantile(0.99)), 3),
            "barre_au_dessus": round(float((gap > 0.05).mean()), 4), "barre_au_dessous": round(float((gap < -0.05).mean()), 4)}


def main():
    candidates = targets()
    print("titres :", candidates.security_id.nunique(), "| symboles :", candidates.symbol.nunique(), flush=True)
    auctions = download(sorted(candidates.symbol.unique()))
    daily = bars(candidates.security_id.unique())
    matched = auction.match_to_bars(auctions, daily, candidates)
    matched.to_parquet(OUT, index=False)

    covered = daily.merge(matched[["security_id", "date", "open_price", "close_price", "open_exchange", "close_exchange",
                                   "matched"]], on=["security_id", "date"], how="left")
    covered["matched"] = covered.matched.fillna(False).astype(bool)
    good = covered[covered.matched]
    per_security = covered.groupby("security_id").matched.mean()
    usd = (matched.open_price * matched.open_size)[matched.matched]
    summary = {"titres": int(candidates.security_id.nunique()), "symboles_interroges": int(candidates.symbol.nunique()),
               "seances_avec_barre": int(len(covered)),
               "part_rattachee": round(float(covered.matched.mean()), 4),
               "seances_a_plusieurs_symboles_conformes": int((matched.n_matched > 1).sum()),
               "titres_a_plusieurs_symboles_conformes": sorted(matched.security_id[matched.n_matched > 1].unique()),
               "part_sans_enchere_de_cloture": round(float(covered.close_price.isna().mean()), 4),
               "part_sans_enchere_d_ouverture": round(float(covered.open_price.isna().mean()), 4),
               "titres_sous_90_pour_cent": int((per_security < 0.9).sum()),
               "titres_sous_50_pour_cent": int((per_security < 0.5).sum()),
               "enchere_ouverture_usd": {"mediane": float(usd.median()), "p5": float(usd.quantile(0.05)),
                                         "p1": float(usd.quantile(0.01))},
               "ouverture_barre_contre_enchere": gap_summary(good.bar_open, good.open_price),
               "cloture_barre_contre_enchere": gap_summary(good.bar_close, good.close_price),
               "par_annee_ouverture": {str(year): gap_summary(part.bar_open, part.open_price)
                                       for year, part in good.groupby(good.date.dt.year)},
               "par_bourse_cloture": {place: gap_summary(part.bar_close, part.close_price)
                                      for place, part in good.groupby("close_exchange")}}
    QC.parent.mkdir(parents=True, exist_ok=True)
    QC.write_text(json.dumps(summary, indent=2, ensure_ascii=False))
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
