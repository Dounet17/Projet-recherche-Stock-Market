"""Données du développement seulement. Tableaux de signal séparés des règlements des radiations."""

import sys
from dataclasses import dataclass

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from prepare_literature_assets import CACHE, DATA, END, ROOT, filing_table, normalized

sys.path.insert(0, str(ROOT / "src"))
from literature_portfolios import ETF

NY = "America/New_York"
SCENARIOS = ("base", "optimistic", "pessimistic")


@dataclass
class Market:
    opens: pd.DataFrame
    closes: pd.DataFrame
    raw: pd.DataFrame
    liquidity: pd.DataFrame
    symbol_keys: pd.Series
    proofs: pd.DataFrame
    explicit_symbols: pd.DataFrame
    settlements: pd.DataFrame


def load_market():
    proofs = filing_table().sort_values(["filed", "adsh"])
    path = DATA / "universe_clean/prices_dev.parquet"
    warm = pd.read_parquet(
        path,
        columns=["ts_utc"],
        filters=[("security_id", "=", ETF["SPY"]), ("ts_utc", "<", pd.Timestamp("2018-01-01", tz=NY))],
    )
    warm_dates = pd.DatetimeIndex(warm.ts_utc).tz_convert(NY).tz_localize(None).normalize().sort_values()
    calendar = pd.DatetimeIndex(
        pd.to_datetime(pd.read_parquet(DATA / "calendar.parquet", columns=["date"]).date)
    )
    dates = warm_dates.append(calendar).as_unit("ns")
    if dates[-1] != END or dates.has_duplicates or not dates.is_monotonic_increasing:
        raise ValueError("Calendrier de développement incorrect")
    sec = pd.read_parquet(
        DATA / "universe_clean/securities_dev.parquet",
        columns=["security_id", "symbol", "alive_at_end", *["exit_return_" + s for s in SCENARIOS]],
    )
    keys = sec.symbol.map(normalized)
    # Préfiltre de mémoire uniquement ; chaque décision redemande une pièce déjà publique.
    sec = (
        sec[keys.isin(proofs.symbol_key) | sec.security_id.isin(ETF.values())]
        .set_index("security_id")
        .sort_index()
    )
    keys = sec.symbol.map(normalized)
    if not set(ETF.values()).issubset(sec.index):
        raise ValueError("ETF de référence absent")
    shape = (len(dates), len(sec))
    opens, closes, raw, turnover = (np.full(shape, np.nan) for _ in range(4))
    cols = ["security_id", "ts_utc", "open", "close", "adj_close", "volume", "traded"]
    for batch in pq.ParquetFile(path).iter_batches(batch_size=200_000, columns=cols):
        frame = batch.to_pandas()
        ids = sec.index.get_indexer(frame.security_id)
        use = (
            (ids >= 0)
            & frame.traded.to_numpy()
            & frame.volume.gt(0).to_numpy()
            & frame.close.gt(0).to_numpy()
        )
        if not use.any():
            continue
        selected = frame.loc[use]
        days = pd.DatetimeIndex(selected.ts_utc).tz_convert(NY).tz_localize(None).normalize()
        idx = dates.get_indexer(days)
        if (idx < 0).any():
            raise ValueError("Barre hors calendrier")
        dest = idx, ids[use]
        raw[dest] = selected.close
        turnover[dest] = selected.close.to_numpy() * selected.volume.to_numpy(dtype=float)
        adj = selected.adj_close.where(selected.adj_close.gt(0)).to_numpy()
        closes[dest] = adj
        opens[dest] = (selected.open.where(selected.open.gt(0)).to_numpy() / selected.close.to_numpy()) * adj

    def wide(array):
        return pd.DataFrame(array, index=dates, columns=sec.index, copy=False)

    liquidity = wide(turnover).rolling(20, min_periods=20).median()
    settlements = sec[["exit_return_" + s for s in SCENARIOS]].set_axis(SCENARIOS, axis=1)
    settlements.loc[sec.alive_at_end] = np.nan
    return Market(
        wide(opens),
        wide(closes),
        wide(raw),
        liquidity,
        keys.drop(list(ETF.values())),
        proofs[["symbol_key", "cik", "filed", "allowed"]],
        pd.read_parquet(
            CACHE / "explicit_symbols.parquet", columns=["symbol_key", "cik", "filed"]
        ).sort_values("filed"),
        settlements,
    )
