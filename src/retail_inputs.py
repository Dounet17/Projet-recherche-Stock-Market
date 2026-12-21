"""Lecture bornée des données brutes de H51. Aucune clôture ajustée de titre."""

from pathlib import Path

import numpy as np
import pandas as pd

from retail import Tape

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "reports/lab_2026-11"
HERE = LAB / "retail"
DATA = ROOT / "data"
STATES = LAB / "dated_spy/holdings.csv"
AUCTIONS = DATA / "night/auction_prices.parquet"
DIVS = DATA / "universe/cash_dividends_dev.parquet"
SPLITS = DATA / "universe/corporate_actions_dev.parquet"
SPY_DIVS = HERE / "spy_distributions.csv"
MEMBERS = DATA / "dated_members/membership.parquet"
CALENDAR = DATA / "french/factors_data.parquet"
BENCH = DATA / "rotation_publique/SP500TR.parquet"
H47 = LAB / "rotation_publique/results/decisions.csv.gz"
SOURCES = (STATES, AUCTIONS, DIVS, SPLITS, SPY_DIVS, MEMBERS, CALENDAR, BENCH, H47)


def name(symbol):
    return "META" if symbol == "FB" else symbol


def publications(holdings, days, indices):
    """Limiter le choix aux sept premières lignes de la dernière situation disponible."""
    docs = {}
    for i in indices:
        before = days[i].to_period("M").start_time
        eligible = holdings[
            (holdings.filed < before)
            & (holdings.filed >= before - pd.DateOffset(months=18))
        ]
        if eligible.empty:
            raise ValueError(f"Aucun document dans la fenêtre de {before}")
        top = eligible.sort_values(["as_of", "filed"], ascending=[False, True]).iloc[0]
        block = eligible[
            (eligible.accession == top.accession) & (eligible["rank"] <= 7)
        ].sort_values("rank")
        symbols = tuple(block.symbol.map(name))
        if (
            len(set(symbols)) != 7
            or block["rank"].tolist() != list(range(1, 8))
            or not (block.as_of < block.filed).all()
            or block.filed.nunique() != 1
            or block.as_of.nunique() != 1
        ):
            raise ValueError("État ou rangs non valides")
        docs[i] = top, symbols
    return docs


def integer(series, multiplier):
    scaled = series * multiplier
    if (
        not np.isfinite(scaled).all()
        or (scaled < 0).any()
        or ((scaled - scaled.round()).abs() > 0.00001).any()
    ):
        raise ValueError("Montant négatif, absent ou précision non prévue")
    return scaled.round().astype(np.int64)


def raw_auctions(rows, days, names, clock_names):
    columns = list(names[:-1])
    ids = rows.security_id.str.removesuffix("#0")
    expected = ids.mask(ids.eq("META") & rows.date.lt("2022-06-09"), "FB")
    if (
        not rows.symbol.eq(expected).all()
        or not ids.isin(columns).all()
        or rows.duplicated(["security_id", "date"]).any()
        or not rows.date.isin(days).all()
        or len(rows) != len(days) * len(columns)
    ):
        raise ValueError("Identité, date ou couverture des enchères incorrecte")
    time = pd.to_datetime(rows.close_time, utc=True, format="mixed").dt.tz_convert(
        "America/New_York"
    )
    local = time.dt.tz_localize(None)
    if not local.dt.normalize().eq(rows.date).where(time.notna(), True).all():
        raise ValueError("Enchère d’une autre séance")
    minutes = (local - local.dt.normalize()).dt.total_seconds() / 60
    early = minutes.between(780, 810)
    if not clock_names or not set(clock_names).issubset(columns):
        raise ValueError("Échantillon horaire inconnu")
    mask = ids.isin(clock_names)
    short_days = early[mask].groupby(rows.date[mask]).mean() > 0.5
    short = rows.date.map(short_days)
    session = (short & early) | (~short & minutes.between(960, 990))
    available = session & rows.close_price.gt(0) & rows.close_size.gt(0)
    auction = integer(rows.close_price.where(available, 0), 10_000)
    marks = integer(rows.close_price.where(available, rows.bar_close).fillna(0), 10_000)
    sizes = integer(rows.close_size.where(available, 0), 1)

    def matrix(series):
        frame = series.to_frame("value").assign(day=rows.date, key=ids)
        return (
            frame.pivot(index="day", columns="key", values="value")
            .reindex(index=days, columns=names, fill_value=0)
            .to_numpy()
        )

    quality = {
        "rows": len(rows),
        "missing": int(rows.close_price.isna().sum()),
        "rejected_time": int((~session & rows.close_price.notna()).sum()),
        "divergence_bar": int((available & ~rows.matched).sum()),
        "early_closes": int(rows.loc[short, "date"].nunique()),
        "clock_disagreement": int(
            (short != (early.groupby(rows.date).transform("mean") > 0.5)).sum()
        ),
        "no_mark": int((marks == 0).sum()),
    }
    return matrix(marks), matrix(auction), matrix(sizes), quality


def distributions(days, names, rates, splits):
    div = np.zeros((len(days), len(names)), dtype=np.int64)
    factors = np.ones_like(div)
    for frame in [rates, splits]:
        if (
            not frame.ex_date.isin(days).all()
            or not frame.symbol.isin(names[:-1]).all()
            or frame.duplicated(["ex_date", "symbol"]).any()
        ):
            raise ValueError("Opération dupliquée ou hors calendrier")
    ratios = integer(splits.new_rate / splits.old_rate, 1)
    amounts = integer(rates.rate, 1_000_000)
    if (ratios <= 1).any() or (amounts <= 0).any():
        raise ValueError("Division ou taux inattendu")
    cols = pd.Index(names)
    factors[days.get_indexer(splits.ex_date), cols.get_indexer(splits.symbol)] = ratios
    div[days.get_indexer(rates.ex_date), cols.get_indexer(rates.symbol)] = amounts
    if np.any((factors > 1) & (div > 0)):
        raise ValueError("Vérifier les unités de distribution le jour d’une division")
    return factors, div


def market():
    days = pd.read_parquet(CALENDAR, columns=[]).loc["2016":"2024"].index.as_unit("us")
    sp = pd.read_parquet(BENCH, columns=["Close"]).Close.loc["2016":"2024"]
    if (
        len(days) != 2264
        or days[-1] != pd.Timestamp("2024-12-31")
        or not days.is_unique
        or not days.is_monotonic_increasing
        or not sp.index.as_unit("us").equals(days)
        or not np.isfinite(sp).all()
        or not sp.gt(0).all()
    ):
        raise ValueError("Vérifier le calendrier")
    idx = np.flatnonzero(
        (days.year >= 2018) & ~days.to_period("M").duplicated()
    ).tolist()
    if len(idx) != 84 or days[idx[0] - 1] != pd.Timestamp("2017-12-29"):
        raise ValueError("Début de simulation ou nombre de signaux incorrect")
    docs = publications(pd.read_csv(STATES, parse_dates=["as_of", "filed"]), days, idx)
    # L’union sert uniquement à charger les colonnes. Chaque choix a ses propres candidats.
    stocks = sorted({s for _, symbols in docs.values() for s in symbols})
    names = (*stocks, "SPY", "")
    raw = pd.read_parquet(
        AUCTIONS, filters=[("security_id", "in", [f"{s}#0" for s in names[:-1]])]
    )
    marks, auction, sizes, quality = raw_auctions(
        raw, days, names, (*docs[idx[0]][1], "SPY")
    )
    rates = pd.read_parquet(DIVS, filters=[("symbol", "in", stocks + ["FB"])])
    rates["symbol"] = rates.symbol.map(name)
    official = pd.read_csv(SPY_DIVS, parse_dates=["ex_date"])
    splits = pd.read_parquet(SPLITS, filters=[("symbol", "in", stocks + ["SPY", "FB"])])
    splits["symbol"] = splits.symbol.map(name)
    splits["ex_date"] = pd.to_datetime(splits.ex_date)
    if (
        len(official) != 28
        or not official.symbol.eq("SPY").all()
        or not official.ex_date.dt.to_period("Q").is_unique
        or official.ex_date.min().year != 2018
        or len(splits) != 8
        or not splits.kind.eq("forward_splits").all()
        or not splits.ex_date.eq(pd.to_datetime(splits.process_date)).all()
    ):
        raise ValueError("Couverture des opérations à contrôler")
    ratios, div = distributions(
        days, names, pd.concat([rates, official], ignore_index=True), splits
    )
    members = np.zeros_like(div, dtype=bool)
    history = pd.read_parquet(MEMBERS)
    for j, key in enumerate(stocks):
        periods = history.loc[history.ticker.eq("BRK-B" if key == "BRK.B" else key)]
        if periods.empty:
            raise ValueError(f"Vérifier le raccord {key}")
        for line in periods.itertuples():
            members[:, j] |= (days >= line.start) & (
                pd.isna(line.end) | (days < line.end)
            )
    members[:, len(stocks) :] = True
    quality["exits"] = int((members[:-1] & ~members[1:]).sum())
    quality["splits"] = int((ratios > 1).sum())
    quality["dividends_stocks"] = int((div[idx[0] :, :-2] > 0).sum())
    quality["dividends_spy"] = int((div[idx[0] :, -2] > 0).sum())
    return (
        Tape(days, names, marks, auction, sizes, ratios, div, members),
        docs,
        sp.to_numpy(),
        quality,
    )
