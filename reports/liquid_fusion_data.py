"""Entrées 2016–2024 de H32–H33. Le lanceur appelle le registre avant toute préparation."""

import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "reports")]
from prepare_literature_assets import DATA, END, filing_table, normalized

from literature_portfolios import ETF, calendar_flags
from night_data import QUANTITY_ACTIONS

NY = "America/New_York"
INPUTS = {
    "calendar": "calendar.parquet",
    "prices": "universe_clean/prices_dev.parquet",
    "securities": "universe_clean/securities_dev.parquet",
    "auctions": "night/auction_prices.parquet",
    "dividends": "universe/cash_dividends_dev.parquet",
    "actions": "universe/corporate_actions_dev.parquet",
    "instances": "sec/dev_instances.parquet",
    "filings": "sec/dev_filings.parquet",
    "insiders": "literature_portfolios/explicit_symbols.parquet",
    "french": "french/factors_data.parquet",
}
SCENARIOS = ("base", "optimistic", "pessimistic")


@dataclass(frozen=True)
class Tape:
    """Prix et identités datées. Les sorties et alertes ne sont jamais passées aux règles."""

    closes: pd.DataFrame
    opens: pd.DataFrame
    raw_open: pd.DataFrame
    raw_close: pd.DataFrame
    bar_opens: pd.DataFrame
    bar_closes: pd.DataFrame
    liquidity: pd.DataFrame
    from_auction: pd.DataFrame
    alerts: pd.DataFrame
    gap_bps: pd.DataFrame
    symbol_changed: pd.DataFrame
    dividend: pd.DataFrame
    unsettled_jump: pd.DataFrame
    exits: pd.DataFrame
    symbols: pd.DataFrame


def calendar():
    first = pd.read_parquet(
        DATA / INPUTS["prices"],
        columns=["ts_utc"],
        filters=[
            ("security_id", "=", ETF["SPY"]),
            ("ts_utc", "<", pd.Timestamp("2018-01-01", tz=NY)),
        ],
    )
    warm = pd.DatetimeIndex(first.ts_utc).tz_convert(NY).tz_localize(None).normalize().sort_values()
    main = pd.DatetimeIndex(pd.read_parquet(DATA / INPUTS["calendar"], columns=["date"]).date)
    dates = warm.append(main).as_unit("ns")
    if dates[-1] != END or dates.has_duplicates or not dates.is_monotonic_increasing:
        raise ValueError("Calendrier de développement incorrect")
    flags = calendar_flags(dates)
    decisions = dates[flags.last_month & (dates >= "2017-12-01") & (dates < "2024-12-01")]
    if len(decisions) != 84:
        raise ValueError("Nombre de fins de mois incorrect")
    return dates, decisions


def filings():
    prefix = filing_table().sort_values(["filed", "adsh"])
    named = pd.read_parquet(DATA / INPUTS["insiders"], columns=["symbol_key", "cik", "filed"]).sort_values(
        "filed"
    )
    report = pd.read_parquet(
        DATA / INPUTS["filings"],
        columns=["cik", "filing_date", "items", "accession"],
        filters=[
            ("form", "=", "8-K"),
            ("filing_date", ">=", "2016-01-01"),
            ("filing_date", "<=", "2024-12-31"),
        ],
    )
    events = report[report["items"].fillna("").str.contains(r"\b2\.02\b")].copy()
    events["filed"] = pd.to_datetime(events.filing_date)
    return (
        prefix[["symbol_key", "cik", "filed", "allowed"]],
        named,
        events[["cik", "filed", "accession"]].sort_values(["filed", "accession"]),
    )


def dated_symbols(auctions, decisions):
    """Le symbole enregistré à l'enchère du jour remplace le symbole final du fichier."""
    eligible = (
        auctions.date.isin(decisions)
        & auctions.matched
        & auctions.n_matched.eq(1)
        & auctions.close_price.gt(0)
        & ~auctions.security_id.isin(ETF.values())
    )
    table = auctions.loc[eligible, ["date", "security_id", "symbol"]].copy()
    table["symbol_key"] = table.symbol.map(normalized)
    unique = ~table.duplicated(["date", "symbol_key"], keep=False)
    return table.loc[unique].sort_values(["date", "symbol_key"])


def distributions(symbols):
    """Montants et opérations contemporaines, rattachés par symbole observé à l'ex-date."""
    cash = pd.read_parquet(
        DATA / INPUTS["dividends"],
        columns=["symbol", "ex_date", "rate"],
        filters=[("ex_date", "<=", END)],
    )
    # Le même montant peut apparaître avec deux dates de paiement. Si les montants
    # eux-mêmes diffèrent, le facteur original est conservé sans addition conjecturale.
    cash = cash.rename(columns={"ex_date": "date"}).drop_duplicates(["symbol", "date", "rate"])
    cash = cash[~cash.duplicated(["symbol", "date"], keep=False)]
    changes = pd.read_parquet(DATA / INPUTS["actions"])
    pieces = []
    for kind, symbol, date in QUANTITY_ACTIONS:
        if symbol not in changes or date not in changes:
            continue
        selected = changes.loc[changes.kind.eq(kind), [symbol, date]].dropna()
        pieces.append(selected.rename(columns={symbol: "symbol", date: "date"}))
    qty = pd.concat(pieces, ignore_index=True).drop_duplicates()
    qty["date"] = pd.to_datetime(qty.date)
    both = cash.merge(qty.assign(quantity=True), on=["symbol", "date"], how="outer", validate="1:1")
    return symbols.merge(both, on=["symbol", "date"], how="inner", validate="m:1")


def reinvest(raw_close, adjusted_close, raw_open, dividends, changes):
    """Remplacer le saut du facteur par 1 + D / ouverture à un détachement confirmé.

    Le produit cumulatif ne lit que les détachements présents ou passés. La constante de
    changement d'unité éventuellement induite par un split futur s'annule dans les rapports.
    """
    factor = adjusted_close / raw_close
    step = factor / factor.ffill().shift(1)
    previous = raw_close.ffill().shift(1)
    implied = 1 / (1 - dividends / previous)
    confirmed = (
        (dividends > 0)
        & (dividends < previous)
        & ~changes
        & (raw_open > 0)
        & ((step / implied - 1).abs() <= 0.005)
    )
    correction = ((1 + dividends / raw_open) / step).where(confirmed, 1.0)
    unresolved = ((step - 1).abs() > 0.02) & ~confirmed & ~changes
    return factor * correction.cumprod(), confirmed, unresolved


def opening_keys(auctions, dates, names):
    """Ne lire que le symbole de la séance précédente. Jamais de report à travers un trou."""
    eligible = (
        auctions.matched
        & auctions.n_matched.eq(1)
        & auctions.close_price.gt(0)
        & ~auctions.security_id.isin(ETF.values())
    )
    verified = auctions.loc[eligible, ["security_id", "symbol", "date"]]
    verified = verified.loc[~verified.duplicated(["symbol", "date"], keep=False)]
    # Trancher les ambiguïtés avant le préfiltre de mémoire qui dépend de la liste complète.
    verified = verified.loc[verified.security_id.isin(names)]
    where = dates.get_indexer(verified.date)
    if (where < 0).any():
        raise ValueError("Enchère hors calendrier")
    use = where + 1 < len(dates)
    prior = verified.loc[use].copy()
    prior["date"] = dates[where[use] + 1]
    fixed = [
        pd.DataFrame({"security_id": ETF[symbol], "symbol": symbol, "date": dates})
        for symbol in ("SPY", "QQQ")
    ]
    keys = pd.concat([prior, *fixed], ignore_index=True)
    if keys.duplicated(["security_id", "date"]).any():
        raise ValueError("Plusieurs enchères pour une même clé d'ouverture")
    return keys


def raw_auctions():
    """Lire les seuls champs d'ouverture bruts pour ne pas dépendre de la clôture du jour."""
    batches = []
    for path in sorted((DATA / "night/auctions_raw").glob("batch_*.parquet")):
        frame = pd.read_parquet(
            path,
            columns=["symbol", "date", "open_price", "open_time", "open_size"],
            filters=[("date", "<=", END), ("open_size", ">", 0), ("open_price", ">", 0)],
        )
        sessions = pd.to_datetime(frame.open_time, format="mixed", utc=True).dt.tz_convert(NY)
        if not sessions.dt.tz_localize(None).dt.normalize().eq(frame.date).all():
            raise ValueError(f"Heure d'enchère incorrecte dans {path.name}")
        batches.append(frame[["symbol", "date", "open_price"]])
    if not batches:
        raise FileNotFoundError("Lots bruts d'enchères absents")
    return pd.concat(batches, ignore_index=True)


def load_tape(dates, decisions):
    auctions = pd.read_parquet(
        DATA / INPUTS["auctions"],
        columns=[
            "security_id",
            "date",
            "symbol",
            "close_price",
            "matched",
            "n_matched",
        ],
        filters=[("date", "<=", END)],
    )
    symbols = dated_symbols(auctions, decisions)
    # Préfiltre mémoire seulement. À chaque date une enchère et deux preuves SEC sont obligatoires.
    names = pd.Index(sorted(set(symbols.security_id) | {ETF["SPY"], ETF["QQQ"]}), name="security_id")
    bars = pd.read_parquet(
        DATA / INPUTS["prices"],
        columns=[
            "security_id",
            "ts_utc",
            "open",
            "close",
            "volume",
            "adj_close",
            "suspect_print",
        ],
        filters=[("security_id", "in", names.tolist()), ("traded", "=", True)],
    )
    if bars.ts_utc.max() >= pd.Timestamp("2025-01-01", tz=NY):
        raise ValueError("Cours hors développement")
    index = dates.get_indexer(pd.DatetimeIndex(bars.ts_utc).tz_convert(NY).tz_localize(None).normalize())
    cols = names.get_indexer(bars.security_id)
    if (index < 0).any() or (cols < 0).any() or bars.duplicated(["ts_utc", "security_id"]).any():
        raise ValueError("Barres hors calendrier ou en double")
    if not (bars.close.gt(0) & bars.volume.gt(0) & bars.adj_close.gt(0)).all():
        raise ValueError("Barres échangées invalides")

    def matrix(values, indices, default=np.nan):
        if (indices[0] < 0).any() or (indices[1] < 0).any():
            raise ValueError("Événement hors calendrier ou titre absent")
        array = np.full((len(dates), len(names)), default)
        array[indices] = np.asarray(values)
        return pd.DataFrame(array, index=dates, columns=names, copy=False)

    raw = matrix(bars.close, (index, cols))
    adjusted = matrix(bars.adj_close, (index, cols))
    bar = matrix(bars.open.where(bars.open.gt(0)), (index, cols))
    liquidity = matrix(bars.close * bars.volume, (index, cols)).rolling(20, min_periods=20).median()
    alerts = matrix(bars.suspect_print, (index, cols), False)
    del bars, index, cols

    prior = opening_keys(auctions, dates, names)
    raw_prices = raw_auctions()
    taken = prior.merge(raw_prices, on=["symbol", "date"], how="inner", validate="m:1")
    del raw_prices
    ids = dates.get_indexer(taken.date), names.get_indexer(taken.security_id)
    auction = matrix(taken.open_price, ids)
    from_auction = auction.gt(0) & raw.notna()
    opening = auction.where(from_auction, bar)
    gap_bps = (auction / bar - 1) * 10_000

    # Les divergences après changement de symbole sont seulement des contrôles ex post.
    current = auctions.loc[auctions.matched & auctions.n_matched.eq(1), ["security_id", "date", "symbol"]]
    comparison = taken.merge(
        current, on=["security_id", "date"], how="left", suffixes=("", "_current"), validate="1:1"
    )
    changed = comparison.symbol_current.notna() & comparison.symbol.ne(comparison.symbol_current)
    symbol_changed = matrix(changed, ids, False)
    del auctions, comparison, taken, current
    dist = distributions(prior)
    keys = dates.get_indexer(dist.date), names.get_indexer(dist.security_id)
    cash = matrix(dist.rate, keys)
    changes = matrix(dist.quantity.eq(True), keys, False)
    del dist, prior
    factor, confirmed, unresolved = reinvest(raw, adjusted, opening, cash, changes)
    factor_bar, _, _ = reinvest(raw, adjusted, bar, cash, changes)
    sec = (
        pd.read_parquet(
            DATA / INPUTS["securities"],
            columns=[
                "security_id",
                "alive_at_end",
                *["exit_return_" + s for s in SCENARIOS],
            ],
            filters=[("security_id", "in", names.tolist())],
        )
        .set_index("security_id")
        .loc[names]
    )
    exits = sec[["exit_return_" + s for s in SCENARIOS]].set_axis(SCENARIOS, axis=1)
    exits.loc[sec.alive_at_end] = np.nan
    return Tape(
        raw * factor,
        opening * factor,
        opening,
        raw,
        bar * factor_bar,
        raw * factor_bar,
        liquidity,
        from_auction,
        alerts,
        gap_bps,
        symbol_changed,
        confirmed,
        unresolved,
        exits,
        symbols,
    )
