"""Marques exactes des cinq séances et traitement des sorties de cote de H26."""

import pandas as pd
import pyarrow.parquet as pq

from earnings_documents import NY, session_windows
from falling_markets import prior_below_average

SCENARIOS = ("base", "pessimistic", "optimistic")
BENCHMARK = "SPY#0"


def price_marks(frame):
    raw = (
        frame.traded.eq(True)
        & frame.suspect_print.eq(False)
        & frame.close.gt(0)
        & frame.volume.gt(0)
    )
    adjusted = raw & frame.adj_close.gt(0)
    return frame.assign(
        raw_close=frame.close.where(raw),
        dollars=(frame.close.astype(float) * frame.volume).where(raw),
        adjusted_close=frame.adj_close.where(adjusted),
        adjusted_open=(
            frame.open.astype(float) * (frame.adj_close.astype(float) / frame.close)
        ).where(adjusted & frame.open.gt(0)),
    )[
        [
            "security_id",
            "ts_utc",
            "raw_close",
            "dollars",
            "adjusted_close",
            "adjusted_open",
        ]
    ]


def load_marks(path, requests):
    wanted = requests.copy()
    wanted["ts_utc"] = wanted.day.dt.tz_localize(NY).dt.tz_convert("UTC")
    keys = wanted[["security_id", "ts_utc"]].drop_duplicates()
    columns = [
        "security_id",
        "ts_utc",
        "open",
        "close",
        "adj_close",
        "volume",
        "traded",
        "suspect_print",
    ]
    parts = []
    for batch in pq.ParquetFile(path).iter_batches(batch_size=250_000, columns=columns):
        prices = batch.to_pandas()
        selected = prices.merge(keys, on=["security_id", "ts_utc"], how="inner")
        spy = prices.loc[prices.security_id.eq(BENCHMARK)]
        if len(selected) or len(spy):
            parts.append(price_marks(pd.concat([selected, spy], ignore_index=True)))
    marks = pd.concat(parts, ignore_index=True)
    marks["day"] = marks.ts_utc.dt.tz_convert(NY).dt.tz_localize(None).dt.normalize()
    marks = marks.set_index(["security_id", "day"]).drop(columns="ts_utc")
    if marks.index.has_duplicates:
        raise ValueError("Plusieurs cours pour la même action et la même séance")
    return marks


def event_returns(events, marks):
    """Le dernier cours intervient seulement quand le titre sort entre les deux ouvertures."""

    def value(day, column):
        keys = pd.MultiIndex.from_arrays([events.security_id, events[day]])
        return pd.Series(marks[column].reindex(keys).to_numpy(), index=events.index)

    events = events.copy()
    events["liquid"] = value("prior_day", "raw_close").ge(5) & value(
        "prior_day", "dollars"
    ).ge(1e6)
    start, end = value("entry_day", "adjusted_open"), value("end_day", "adjusted_open")
    last = value("last_day", "adjusted_close")
    events["observed_entry"] = start.notna()
    events["exit_imputed"] = (
        end.isna()
        & ~events.alive_at_end
        & events.last_day.ge(events.entry_day)
        & events.last_day.lt(events.end_day)
        & last.notna()
        & events.exit_return_base.ge(-1)
    )
    for scenario in SCENARIOS:
        factor = 1 + events["exit_return_" + scenario]
        terminal = end.mask(events.exit_imputed, last * factor.where(factor.ge(0)))
        events["ret_" + scenario] = terminal / start - 1
    return events


def market_windows(events, market, calendar):
    # Le calendrier inclut même les séances où une barre SPY pourrait manquer.
    market = market.sort_index()
    prehistory = market.index[market.index < pd.Timestamp(calendar.date.iloc[0])]
    sessions = prehistory.append(pd.DatetimeIndex(pd.to_datetime(calendar.date)))
    spy = market.reindex(sessions)
    events = events.copy()
    events["spy_return"] = (
        events.end_day.map(spy.adjusted_open) / events.entry_day.map(spy.adjusted_open)
        - 1
    )
    events["prior_weak_spy"] = events.entry_day.map(
        prior_below_average(spy.adjusted_close)
    )
    return events


def label_events(events, data):
    calendar = pd.read_parquet(data / "calendar.parquet")
    if pd.to_datetime(calendar.date).max() > pd.Timestamp("2024-12-31"):
        raise ValueError("Calendrier extérieur à la conception")
    windows = session_windows(events.available, calendar)
    dates = pd.concat([events, windows], axis=1)
    sec_cols = ["security_id", "last_trade", "alive_at_end"] + [
        "exit_return_" + s for s in SCENARIOS
    ]
    stocks = pd.read_parquet(
        data / "universe_clean/securities_dev.parquet", columns=sec_cols
    )
    stocks["last_day"] = (
        stocks.last_trade.dt.tz_convert(NY).dt.tz_localize(None).dt.normalize()
    )
    dates = dates.merge(
        stocks.drop(columns="last_trade"), on="security_id", validate="m:1"
    )
    requests = dates.loc[
        dates.split.ne(""), ["security_id", "prior_day", "entry_day", "end_day"]
    ].melt(id_vars="security_id", value_name="day")[["security_id", "day"]]
    near_exit = ~dates.alive_at_end & dates.last_day.between(
        dates.entry_day, dates.end_day
    )
    last_requests = dates.loc[near_exit, ["security_id", "last_day"]].rename(
        columns={"last_day": "day"}
    )
    marks = load_marks(
        data / "universe_clean/prices_dev.parquet",
        pd.concat([requests, last_requests]).dropna(),
    )
    return market_windows(event_returns(dates, marks), marks.loc[BENCHMARK], calendar)
