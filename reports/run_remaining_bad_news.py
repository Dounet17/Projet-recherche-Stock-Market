"""H14/H20. Journal apparié, détention, protection et vente à découvert conditionnelle."""

import json
from pathlib import Path
import re
import sys

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import collect
import minute_study as ms
import news_filter as nf
from run_minute_study import load_session

O = ROOT / "reports/lab_2026-11/remaining"
CACHE = ROOT / "data/remaining/event_quotes"
CACHE.mkdir(parents=True, exist_ok=True)
CAL = ms.session_table(
    pd.read_parquet(ROOT / "data/lab_holdout/calendar.parquet"), start="2018-01-01", end="2026-10-30"
)
OPEN = CAL.open_ns.to_numpy()
CLOSE = CAL.close_ns.to_numpy()
MINUTE = ms.MINUTE


def measures(bars, known, idx, hyp):
    ready = known + 5 * MINUTE if hyp == "H14" else OPEN[idx]
    t1, entry = bars.first_open(ready, min(ready + 5 * MINUTE + 1, CLOSE[idx]))
    t2, exit_price = bars.last_close(CLOSE[idx] - 5 * MINUTE, CLOSE[idx])
    if (
        t1 is None
        or t2 is None
        or t2 < t1
        or not (np.isfinite(entry) and np.isfinite(exit_price) and entry > 0 and exit_price > 0)
    ):
        return {"priced": False}
    ratio = exit_price / entry
    gain = (
        (1 - 0.0015) / (1 + 0.0005) - ratio if hyp == "H14" else (1 - ratio - 0.0005 * (1 + ratio)) / (1 + 0.0005)
    )
    return {
        "priced": True,
        "entry_utc": pd.Timestamp(t1, tz="UTC"),
        "exit_bar_utc": pd.Timestamp(t2, tz="UTC"),
        "entry_adj": entry,
        "exit_adj": exit_price,
        "return_held": ratio - 1,
        "net_difference": gain,
    }


def quotes(symbol, start, end, unit="1Min", adjustment="all"):
    key = f"{symbol}_{start}_{end}_{unit}_{adjustment}"
    path = CACHE / (key + ".parquet")
    if not path.exists():
        params = dict(
            symbols=symbol,
            start=str(start),
            end=str(end) + "T23:59:59Z",
            limit=10000,
            asof="-",
            feed="sip",
            timeframe=unit,
            adjustment=adjustment,
        )
        items = collect._paginate(collect.ALPACA_DATA_URL + "/v2/stocks/bars", params, "bars", symbol=symbol)
        table = pd.DataFrame(items, columns=["t", "o", "c", "v"])
        table["t"] = pd.to_datetime(table.t, utc=True)
        table.to_parquet(path, index=False)
    return pd.read_parquet(path)


def validation():
    source = pd.read_parquet(ROOT / "data/lab_holdout/news_2025_2026.parquet")
    source = source.loc[source.source.str.lower().eq("benzinga")].copy()
    source["available_at"] = source[["created_at", "updated_at"]].max(axis=1)
    source = source[
        (source.available_at >= pd.Timestamp("2025-01-02", tz="UTC"))
        & (source.available_at < pd.Timestamp("2026-10-31", tz="UTC"))
    ]
    valid = []
    for r in source.itertuples():
        if not isinstance(r.symbols, str) or "," in r.symbols or nf.classify_headline(r.headline) != "earnings":
            continue
        parsed = nf.parse_surprise(r.headline)
        if (
            parsed["eps_ok"]
            and parsed["basis"] in ("gaap", "adjusted")
            and parsed["period"] == "quarter"
            and not parsed["verb_conflict"]
            and parsed["eps"] < parsed["eps_estimate"]
            and not nf.LATE_RELAY.search(r.headline)
            and not re.match(r"^\s*correct(?:ion|ed)\b", r.headline, re.I)
        ):
            valid.append(
                {
                    "id": r.id,
                    "symbol": r.symbols,
                    "available_at": r.available_at,
                    "reported_eps": parsed["eps"],
                    "expected_eps": parsed["eps_estimate"],
                    "source_url": r.url,
                }
            )
    rows = pd.DataFrame(valid)
    assert rows.symbol.eq("TSLA").all(), "Vérifier l'identité datée du nouvel émetteur dans le registre"
    assembled = []
    for r in rows.itertuples(index=False):
        known = r.available_at.value
        prev = CAL.date.iloc[np.searchsorted(CLOSE, known, side="right") - 1]
        quotes_day = quotes(r.symbol, (prev - pd.Timedelta(days=48)).date(), prev.date(), "1Day", "raw")
        liquidity = (quotes_day.c * quotes_day.v).tail(20)
        if len(liquidity) < 10 or liquidity.median() < 1e8:
            continue
        for hyp, delay in (("H14", 0), ("H20", 5 * MINUTE)):
            idx = np.searchsorted(OPEN, known + delay, side="right" if hyp == "H14" else "left")
            if idx == len(CAL):
                continue
            local = r.available_at.tz_convert("America/New_York").date()
            source_bars = quotes(r.symbol, local, CAL.date.iloc[idx].date())
            bars = ms.Bars(source_bars.t.dt.as_unit("ns").astype("int64"), source_bars.o, source_bars.c)
            assembled.append(
                {
                    **r._asdict(),
                    "hypothesis": hyp,
                    "session": CAL.date.iloc[idx],
                    "past_liquidity": liquidity.median(),
                    **measures(bars, known, idx, hyp),
                }
            )
    return pd.DataFrame(assembled), {
        "benzinga_wires": len(source),
        "single_symbol": int((~source.symbols.str.contains(",", na=True)).sum()),
        "eligible_headlines": len(rows),
    }


def development():
    # Série des dépêches H10 avec annonces rapprochées des documents source,
    # contenant aussi des annonces dont les minutes pourraient manquer.
    t = pd.read_parquet(ROOT / "data/events/minute_study/events.parquet")
    t = t[
        (t.surprise < 0)
        & t.basis.isin(["gaap", "adjusted"])
        & t.period.eq("quarter")
        & ~t.correction
        & ~t.late_relay
        & ~t.eps_conflict
        & t.n_stocks.eq(1)
        & t.eps_ok
    ].copy()
    # Une annonce mono-action de H10 peut encore citer plusieurs symboles (fonds, classes).
    arts = pd.read_parquet(ROOT / "data/news/news_articles.parquet", columns=["id", "n_symbols", "verb_conflict"])
    t = t.merge(arts, on="id")
    t = t[t.n_symbols.eq(1) & ~t.verb_conflict]
    daily = pd.read_parquet(
        ROOT / "data/universe_clean/prices_dev.parquet",
        columns=["security_id", "ts_utc", "adj_close", "close", "volume", "traded", "suspect_print"],
        filters=[("security_id", "in", list(t.event_security.unique()))],
    )
    daily["date"] = daily.ts_utc.dt.tz_convert("America/New_York").dt.tz_localize(None).dt.normalize()
    daily["factor"] = (daily.adj_close / daily.close).where(~daily.suspect_print)
    daily["dollars"] = (daily.close * daily.volume).where(daily.traded, 0).mask(daily.suspect_print)
    wide = daily.pivot(index="date", columns="security_id", values="dollars").rolling(20, min_periods=10).median()
    factors = daily.pivot(index="date", columns="security_id", values="factor")
    known = pd.DatetimeIndex(t.available_at).as_unit("ns").asi8
    prior = np.searchsorted(CLOSE, known, side="right") - 1
    t = t.loc[prior >= 0].copy()
    positions = wide.index.get_indexer(CAL.date.iloc[prior[prior >= 0]])
    t["past_liquidity"] = wide.to_numpy()[np.maximum(positions, 0), wide.columns.get_indexer(t.event_security)]
    t = t[(positions >= 0) & (t.past_liquidity >= 100e6)].sort_values("available_at")
    cache = {}
    out = []
    for r in t.itertuples():
        known = r.available_at.value
        for hyp, delay in (("H14", 0), ("H20", 5 * MINUTE)):
            idx = np.searchsorted(OPEN, known + delay, side="right" if hyp == "H14" else "left")
            if idx >= len(CAL) or CAL.date.iloc[idx].year > 2024:
                continue
            start_day = r.available_at.tz_convert("America/New_York").tz_localize(None).normalize()
            pieces = []
            for day in {start_day, CAL.date.iloc[idx]}:
                if day not in cache:
                    cache[day] = load_session(day)
                day_data = cache[day].get(r.symbol)
                if day_data is None or day not in factors.index:
                    continue
                factor = factors.at[day, r.event_security]
                pieces.append((day_data[0], day_data[1] * factor, day_data[2] * factor))
            bars = ms.Bars(*(np.concatenate(v) for v in zip(*pieces))) if pieces else ms.EMPTY
            out.append(
                {
                    "id": r.id,
                    "symbol": r.symbol,
                    "available_at": r.available_at,
                    "hypothesis": hyp,
                    "session": CAL.date.iloc[idx],
                    "past_liquidity": r.past_liquidity,
                    **measures(bars, known, idx, hyp),
                }
            )
        if len(cache) > 8:
            for day in sorted(cache)[:-4]:
                del cache[day]
    return pd.DataFrame(out), {"eligible_headlines": len(t)}


def summarize(table):
    full = table.sort_values(["available_at", "id"]).drop_duplicates(["symbol", "session"])
    priced = full[full.priced]
    session = priced.groupby("session").net_difference.mean()
    n = len(session)
    spread = (
        stats.t.interval(0.95, n - 1, loc=session.mean(), scale=stats.sem(session)) if n > 1 else (np.nan, np.nan)
    )
    p = float(stats.ttest_1samp(session, 0).pvalue) if n > 1 else np.nan
    return full, {
        "announcements": len(full),
        "priced": len(priced),
        "issuers": priced.symbol.nunique(),
        "active_sessions": n,
        "mean_event_pct": 100 * priced.net_difference.mean(),
        "mean_session_pct": 100 * session.mean(),
        "interval95_pct": (100 * np.asarray(spread)).tolist(),
        "p": p,
    }


def main():
    from remaining_protocol import check_registered

    check_registered("H14", "H20")
    from events import holm
    from remaining_loan_records import inventory, attach

    loan_records, loan_sources = inventory(ROOT / "data")
    (O / "H20").mkdir(exist_ok=True, parents=True)
    (O / "H20" / "loan_inventory.json").write_text(json.dumps(loan_sources, indent=2))
    for sample, read in (("validation", validation), ("development", development)):
        records, counts = read()
        stats_by = {}
        for name, g in records.groupby("hypothesis"):
            folder = O / name
            folder.mkdir(parents=True, exist_ok=True)
            selected, stats_by[name] = summarize(g)
            if name == "H20":
                selected["break_even_loan_bps_per_roundtrip"] = selected.net_difference * 10000
                selected = attach(selected, loan_records)
                stats_by[name]["priced_with_confirmed_loan"] = int(
                    (selected.priced & selected.available_shares.gt(0)).sum()
                )
                stats_by[name]["known_roundtrip_costs"] = int(selected.net_after_documented_loan.notna().sum())
            selected.to_csv(
                folder / (sample + "_events.csv.gz"), index=False, compression={"method": "gzip", "mtime": 0}
            )
        corrected = holm([s["p"] for s in stats_by.values()])
        for (name, stat), p in zip(stats_by.items(), corrected):
            stat.update(p_holm=float(p), source_counts=counts)
            (O / name / (sample + ".json")).write_text(json.dumps(stat, indent=2))
            print(name, sample, stat, flush=True)


if __name__ == "__main__":
    main()
