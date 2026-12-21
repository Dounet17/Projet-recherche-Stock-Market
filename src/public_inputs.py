"""Entrées bornées de la contre-épreuve de H46 et contrôle d'identité des états publiés."""

from pathlib import Path

import numpy as np
import pandas as pd

from public_rules import Filing, Market

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "reports/lab_2026-11"
MEMBERS = ROOT / "data/dated_members"
MARKET = ROOT / "data/rotation_publique"
SECTORS = ("XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY")
STATES = LAB / "dated_spy/holdings.csv"
SOURCES = [
    STATES,
    LAB / "dated_spy/filings.csv",
    MEMBERS / "prices.parquet",
    MEMBERS / "membership.parquet",
    ROOT / "data/french/factors_data.parquet",
    ROOT / "data/passive_indices/sp500.csv",
    MARKET / "SP500TR.parquet",
    *[MARKET / (name + ".parquet") for name in SECTORS],
]


def identifier(symbol, as_of):
    """Traduction de symboles par épisode, limitée aux dix lignes de chaque document."""
    if symbol == "T" and as_of < pd.Timestamp("2005-11-21"):
        return "T-200511"
    if symbol == "GOOG" and as_of < pd.Timestamp("2014-04-03"):
        return "GOOGL"
    return {
        "RD": "RDS-A",
        "LU": "LU-200611",
        "EMC": "EMC-201609",
        "XON": "XOM",
        "SBC": "T",
        "FB": "META",
        "BRK.B": "BRK-B",
    }.get(symbol, symbol)


def reference():
    days = pd.read_parquet(ROOT / "data/french/factors_data.parquet", columns=[]).index
    idx = days[(days >= "1992-01-01") & (days <= "2024-12-31")].as_unit("us")
    if len(idx) != 8311 or not idx.is_unique or idx[-1] != pd.Timestamp("2024-12-31"):
        raise ValueError("Calendrier H47 incomplet")
    sp = pd.read_parquet(MARKET / "SP500TR.parquet").Close.loc["1992":"2024"]
    if not sp.index.as_unit("us").equals(idx):
        raise ValueError("Séances différentes de l’indice")
    months = pd.read_csv(
        ROOT / "data/passive_indices/sp500.csv", index_col="month"
    ).level
    end = sp.groupby(sp.index.to_period("M")).last()
    np.testing.assert_allclose(
        end, months.loc[end.index.astype(str)], rtol=0, atol=0.005
    )
    return idx, sp.to_numpy()


def stocks():
    days, sp = reference()
    prices = pd.read_parquet(
        MEMBERS / "prices.parquet", columns=["ticker", "date", "adj_close", "source"]
    )
    membership = pd.read_parquet(MEMBERS / "membership.parquet")
    names = tuple(sorted(membership.ticker.unique()))
    if (
        prices.date.min() < days[0]
        or prices.date.max() > days[-1]
        or "SPY" in names
        or not set(prices.ticker).issubset(names)
        or prices.duplicated(["date", "ticker"]).any()
    ):
        raise ValueError("Hors périmètre ou doublon")
    valid = prices.source.ne("carried-patch") & prices.adj_close.gt(0)
    frame = prices[valid].pivot(index="date", columns="ticker", values="adj_close")
    mat = frame.reindex(index=days, columns=names).to_numpy()
    flag = np.zeros(mat.shape, dtype=bool)
    ids = {j: i for i, j in enumerate(names)}
    for row in membership.itertuples(index=False):
        stop = days.searchsorted(row.end) if pd.notna(row.end) else len(days)
        flag[days.searchsorted(row.start) : stop, ids[row.ticker]] = True
    if flag.sum() != 4_166_432 or (flag & ~np.isfinite(mat)).sum() != 167:
        raise ValueError("Couverture des membres modifiée")
    return Market(days, names, mat, flag, sp)


def read_filings(market):
    data = pd.read_csv(STATES, parse_dates=["as_of", "filed"])
    if (
        len(data) != 450
        or data.accession.nunique() != 45
        or not (data.as_of < data.filed).all()
        or data.filed.max() > market.days[-1]
    ):
        raise ValueError("Chronologie ou nombre de dépôts incorrect")
    docs = []
    link = []
    for accession, part in data.groupby("accession", sort=False):
        group = part.sort_values("rank")
        head = group.iloc[0]
        if (
            group["rank"].tolist() != list(range(1, 11))
            or not group.value_usd.is_monotonic_decreasing
            or group.filed.nunique() != 1
            or group.as_of.nunique() != 1
        ):
            raise ValueError(accession)
        symbols = tuple(group.symbol)
        keys = tuple(market.names.index(identifier(t, head.as_of)) for t in symbols)
        last = market.days.searchsorted(head.as_of, side="right") - 1
        if (
            last < 0
            or len(set(keys)) != 10
            or not market.member[last, list(keys)].all()
            or not np.isfinite(market.price[last, list(keys)]).all()
        ):
            raise ValueError(f"{accession} titres ou dates à vérifier")
        docs.append(
            Filing(head.as_of, head.filed, accession, keys, symbols, head.source)
        )
        for rank, key in enumerate(keys):
            link.append(
                [
                    accession,
                    head.as_of.date(),
                    head.filed.date(),
                    rank + 1,
                    symbols[rank],
                    market.names[key],
                ]
            )
    return tuple(docs), pd.DataFrame(
        link, columns=["accession", "as_of", "filed", "rank", "symbol", "id"]
    )


def sectors(adjusted=False):
    index, sp = reference()
    use = index >= "1998-12-22"
    days = index[use]
    prices = []
    for symbol in SECTORS:
        f = pd.read_parquet(MARKET / (symbol + ".parquet"))
        if (
            not f.index.as_unit("us").equals(days)
            or f[["Close", "Adj Close", "Dividends"]].isna().any().any()
            or (f.Close <= 0).any()
            or (f["Capital Gains"] != 0).any()
        ):
            raise ValueError(f"Vérifier {symbol}")
        if adjusted:
            path = f["Adj Close"].to_numpy()
        else:
            c = f.Close.to_numpy()
            d = f.Dividends.to_numpy()
            path = np.r_[1.0, np.cumprod((c[1:] + d[1:]) / c[:-1])]
        prices.append(path)
    mat = np.column_stack(prices)
    return Market(days, SECTORS, mat, np.ones(mat.shape, dtype=bool), sp[use])
