"""Rejeu du modèle H17 gelé, sur les informations effectivement archivées de 2025–octobre 2026."""

import gc
import json
import re
import sys

import joblib
import numpy as np
import pandas as pd

from prepare_remaining_data import CACHE, ROOT
from prepare_remaining_universe import completed_kind
from remaining_identity import DEV, all_actions, build_mapping, calendar_day, identify, prices_by_identity
from run_remaining_monthly import event_means

sys.path.insert(0, str(ROOT / "src"))
import analyst_study as analyst
import lab
import ml_rank
import news_filter as news
import pe_eps_study as pe
from night_study import mean_test
from universe_clean import reconstruct_quarterly_eps, exit_returns
from universe_data import COST_BUCKETS, _neutralize

OUT = ROOT / "reports/lab_2026-11/remaining/H17"
START, END = "2025-01-02", "2026-10-30"
CAL = pd.read_parquet(ROOT / "data/lab_holdout/calendar.parquet").set_index("date")


def get_prices(kind):
    pieces = []
    for folder in ("market", "market_h17"):
        entries = completed_kind(CACHE / folder, kind)
        pieces.extend(pd.read_parquet(CACHE / r["path"]) for r in entries if "path" in r)
    return pd.concat(pieces, ignore_index=True)


def dated_splits(events, mapping, sec, index):
    # Même convention d'ajustement du BPA que H12, un changement de quantité daté.
    old = pd.read_parquet(ROOT / "data/universe/corporate_actions_dev.parquet")
    historic = pd.read_parquet(DEV / "securities_dev.parquet")
    prior = old[old.kind.isin(pe.SHARE_ACTIONS)].copy()
    prior["date"] = pd.to_datetime(prior.ex_date, errors="coerce")
    prior = prior[(prior.date >= index[0]) & (prior.date < "2024-10-01")]
    prior = prior.merge(historic[["symbol", "security_id", "cik", "first_trade", "last_trade"]], on="symbol")
    prior = prior[(prior.date >= calendar_day(prior.first_trade)) & (prior.date <= calendar_day(prior.last_trade))]
    recent = events[events.kind.isin(pe.SHARE_ACTIONS)].copy()
    recent["date"] = pd.to_datetime(recent.ex_date, errors="coerce")
    recent = identify(recent, mapping)
    combined = pd.concat([prior, recent], ignore_index=True)
    combined["ratio"] = np.where(
        combined.kind.eq("stock_dividends"), combined.rate, combined.new_rate / combined.old_rate
    )
    combined = combined[
        combined.security_id.isin(sec.index)
        & combined.ratio.gt(0)
        & np.isfinite(combined.ratio)
        & combined.date.between(index[0], index[-1])
    ]
    combined = combined.drop_duplicates(["security_id", "date", "kind", "ratio"])
    arr = np.ones((len(index), len(sec)))
    if len(combined):
        np.multiply.at(
            arr, (index.searchsorted(combined.date), sec.index.get_indexer(combined.security_id)), combined.ratio
        )
    cik_splits = combined[combined.kind.isin(["forward_splits", "reverse_splits"]) & combined.cik.gt(0)].copy()
    cik_splits["factor"] = 1 / cik_splits.ratio
    return arr, cik_splits.drop_duplicates(["date", "cik"])[["cik", "date", "factor"]]


def fundamentals(events, mapping, sec, index):
    ratios, splits = dated_splits(events, mapping, sec, index)
    facts = pd.read_parquet(CACHE / "sec/eps_facts.parquet")
    start_diluted = facts[facts.concept == "diluted"].groupby("cik").filed.min()
    has_diluted = facts.cik.map(start_diluted)
    selected = facts[facts.concept.eq("diluted") | has_diluted.isna() | facts.filed.lt(has_diluted)]
    new = reconstruct_quarterly_eps(selected, splits)
    old = pd.read_parquet(DEV / "fundamentals_quarterly_dev.parquet")
    q = (
        pd.concat([old, new[new.filed >= "2025-01-01"]], ignore_index=True)
        .sort_values("filed")
        .drop_duplicates(["cik", "period_end"])
    )
    return pe.causal_eps_matrix(q, sec.cik, index, ratios), pe.share_multiplier(ratios)


def archived_features(dates, columns, mapping):
    # Le cache de validation a été constitué par requête TSLA. Conserver les
    # liens multiples réellement présents, et la même définition de score FinBERT.
    q = pd.read_parquet(ROOT / "data/lab_holdout/tsla_news.parquet")
    q = q[q.source.str.lower().eq("benzinga")].copy()
    q["available_at"] = q[["created_at", "updated_at"]].max(axis=1)
    q = q[q.available_at >= pd.Timestamp("2024-12-01", tz="UTC")]
    fb = pd.read_parquet(ROOT / "data/lab_holdout/news_finbert.parquet")
    fb["tone"] = fb.p_positive - fb.p_negative
    q = q.merge(fb[["id", "tone"]], on="id", how="left", validate="one_to_one")
    q = q.loc[
        ~q.headline.fillna("").map(news.classify_headline).isin(["market_commentary", "evergreen"])
        & q.headline.fillna("").str.strip().ne("")
    ].copy()
    q["single"] = ~q.symbols.str.contains(",", na=True)
    q["date"] = calendar_day(q.available_at)
    q["symbol"] = q.symbols.str.split(",")
    q = identify(q.explode("symbol"), mapping)
    q = q[q.security_id.isin(columns)]
    hours = pd.DatetimeIndex(CAL.loc[dates, "close"]).tz_localize("America/New_York").tz_convert("UTC")
    earnings = []
    ratings = []
    for r in q[q.single].itertuples():
        if re.match(r"^\s*correct(?:ion|ed)\b", r.headline, re.I) or news.LATE_RELAY.search(r.headline):
            continue
        parsed = news.parse_surprise(r.headline)
        if parsed["period"] == "quarter" and parsed["eps_ok"] and not parsed["eps_conflict"]:
            earnings.append((r.available_at, r.security_id, np.sign(parsed["eps"] - parsed["eps_estimate"])))
        kind = analyst.classify(r.headline)
        if kind in ("upgrade", "downgrade", "target_up", "target_down"):
            ratings.append((r.available_at, r.security_id, 1 if kind in ("upgrade", "target_up") else -1))
    result = [event_means(q, hours, columns, "tone")]
    for rows in (earnings, ratings):
        s = pd.DataFrame(rows, columns=["available_at", "security_id", "direction"])
        result.append(event_means(s, hours, columns, "direction"))
    return result


def liquidation_terms(names, events, columns, dates):
    final = names[names.traded].sort_values("date").groupby("security_id").tail(1).set_index("security_id")
    endings = []
    reference = names.set_index(["symbol", "date"]).close
    mergers = events[
        events.kind.isin(["cash_mergers", "stock_mergers", "stock_and_cash_mergers"])
        & events.acquiree_symbol.ne(events.acquirer_symbol)
    ].copy()
    mergers["symbol"] = mergers.acquiree_symbol
    relevant = pd.concat([mergers, events[events.kind.eq("worthless_removals")]])
    relevant["economic_date"] = pd.to_datetime(
        relevant.effective_date.fillna(relevant.process_date), errors="coerce"
    )
    by_symbol = {s: g for s, g in relevant.groupby("symbol")}
    for sid, r in final.iterrows():
        if r.date >= dates[-1]:
            continue
        a = by_symbol.get(r.symbol, relevant.iloc[:0])
        a = a[
            a.economic_date.between(r.date - pd.Timedelta(days=2), min(dates[-1], r.date + pd.Timedelta(days=45)))
        ]
        if a.empty and r.date >= dates[-20]:
            continue
        reason = "unknown_distress" if r.close < 1 else "unknown"
        value = None
        if not a.empty:
            ev = a.sort_values("economic_date").iloc[0]
            if ev.kind == "worthless_removals":
                reason = "worthless"
            elif ev.kind == "cash_mergers" and ev.rate >= 0:
                reason = "cash_merger"
                value = ev.rate / r.close - 1
            elif ev.kind in ("stock_mergers", "stock_and_cash_mergers") and ev.acquiree_rate > 0:
                peer = reference.get((ev.acquirer_symbol, r.date), np.nan)
                if isinstance(peer, pd.Series):
                    peer = peer.iloc[0]
                if np.isfinite(peer):
                    cash = ev.cash_rate if pd.notna(ev.cash_rate) else 0
                    reason = "stock_merger"
                    value = (peer * ev.acquirer_rate + cash) / ev.acquiree_rate / r.close - 1
        endings.append((sid, r.symbol, r.date, reason, *exit_returns(reason, value)))
    frame = pd.DataFrame(
        endings, columns=["security_id", "symbol", "last_price", "reason", "base", "optimistic", "pessimistic"]
    ).set_index("security_id")
    frame.to_csv(OUT / "holdout_exits.csv.gz", compression={"method": "gzip", "mtime": 0})
    return frame.reindex(columns)[["base", "optimistic", "pessimistic"]]


def main():
    from remaining_protocol import check_registered

    check_registered("H17")
    raw = get_prices("raw")
    raw["date"] = calendar_day(raw.ts_utc)
    assert not raw.duplicated(["symbol", "date"]).any()
    events = all_actions()
    mapping, conflicts = build_mapping(raw, events)
    mapped, names, overlap = prices_by_identity(raw, get_prices("all"), mapping, events)
    test_dates = CAL.loc[START:END].groupby(CAL.loc[START:END].index.to_period("M")).head(1).index
    # Borne supérieure avant les 60 séances d'historique, pour les codes à type non établi.
    turnover = (mapped.close * mapped.volume).where(mapped.traded, 0)
    liquid = (
        turnover.groupby(mapped.symbol).rolling(20, min_periods=10).median().droplevel(0).reindex(mapped.index)
    )
    unknown = mapped.security_type.fillna("unknown").isin(["", "unknown"]) | ~mapped.admitted
    unknown_counts = (
        mapped.loc[mapped.date.isin(test_dates) & unknown & mapped.traded & mapped.close.ge(5) & liquid.ge(1e6)]
        .groupby("date")
        .symbol.nunique()
    )
    del turnover, liquid, unknown
    # Référence SPY conservée sur les mêmes ouvertures.
    spy = mapped[mapped.symbol.eq("SPY")].set_index("date")
    spy_open = (spy.open * spy.adj_close / spy.close).rename("SPY")
    del mapped, raw
    gc.collect()
    sec = names.sort_values("date").groupby("security_id").tail(1).set_index("security_id")[["cik"]].sort_index()
    cols = sec.index

    def wide(key):
        return names.pivot(index="date", columns="security_id", values=key).reindex(columns=cols)

    dates = CAL.loc["2024-10-01":END].index
    close = wide("adj_close").reindex(dates)
    raw_close = wide("close").reindex_like(close)
    raw_open = wide("open").reindex_like(close)
    traded = wide("traded").reindex_like(close).eq(True)
    suspect = wide("suspect_print").reindex_like(close).eq(True)
    admitted = wide("admitted").reindex_like(close).eq(True)
    dollars = raw_close * wide("volume").reindex_like(close)
    liquidity = dollars.mask(~traded & dollars.notna(), 0).mask(suspect).rolling(20, min_periods=10).median()
    op = (raw_open * close / raw_close).where(
        traded & ~suspect & (raw_open / raw_close).ge(1 / 3) & (raw_open / raw_close).le(3)
    )
    close = close.where(traded & ~suspect)
    # Même neutralisation des gains franchissant une cotation jugée aberrante que dans H08/H17.
    factor = close / raw_close
    prices = {
        "open": op.to_numpy(copy=True),
        "close": close.to_numpy(copy=True),
        "high": (wide("high").reindex_like(close) * factor).to_numpy(copy=True),
        "low": (wide("low").reindex_like(close) * factor).to_numpy(copy=True),
    }
    _neutralize(prices, suspect.to_numpy())
    op = pd.DataFrame(prices["open"], index=dates, columns=cols)
    close = pd.DataFrame(prices["close"], index=dates, columns=cols)
    valid = close.notna() & op.notna() & (prices["high"] > 0) & (prices["low"] > 0)
    del prices, factor
    eligible = admitted & (raw_close >= 5) & liquidity.ge(1e6) & valid.rolling(60, min_periods=60).sum().eq(60)
    eps_dates = CAL.loc["2022-01-01":END].index
    eps, scale = fundamentals(events, mapping, sec, eps_dates)
    extra = archived_features(test_dates, cols, mapping)
    frozen = joblib.load(CACHE / "monthly/H17.joblib")
    scores = pd.DataFrame(np.nan, index=test_dates, columns=cols)
    coverage = []
    for m, day in enumerate(test_dates):
        row = dates.get_loc(day)
        e = eps_dates.get_loc(day)
        cl = close.iloc[row - 59 : row + 1].to_numpy()
        allow = eligible.iloc[row].to_numpy()
        with np.errstate(divide="ignore", invalid="ignore"):
            prior = eps.iloc[e - 252].to_numpy() * scale[e - 252] / scale[e]
            cur = eps.iloc[e].to_numpy()
            vals = [
                cl[-1] / cl[-22] - 1,
                cl[-1] / cl[0] - 1,
                np.log(cl[-20:] / cl[-21:-1]).std(0),
                cl[-1] / cl[-50:].mean(0) - 1,
                np.log(liquidity.iloc[row]),
                cur / raw_close.iloc[row],
                (cur - prior) / np.abs(prior),
                *(v[m] for v in extra),
            ]
        X = np.stack([ml_rank.percentile_ranks(np.asarray(v), allow)[allow] for v in vals], axis=1).astype(
            "float32"
        )
        scores.loc[day, cols[allow]] = frozen.predict(X)
        coverage.append(
            {
                "decision": day,
                "eligible": int(allow.sum()),
                "unclassified_liquid_before_history_filter": int(unknown_counts.get(day, 0)),
                "earnings_yield": int(np.isfinite(X[:, 5]).sum()),
                "growth": int(np.isfinite(X[:, 6]).sum()),
                "tone": int(np.isfinite(X[:, 7]).sum()),
                "surprise": int(np.isfinite(X[:, 8]).sum()),
                "rating": int(np.isfinite(X[:, 9]).sum()),
            }
        )
    pd.DataFrame(coverage).to_csv(OUT / "holdout_coverage.csv", index=False)
    exits = liquidation_terms(names, events, cols, dates)
    costs = pd.DataFrame(100, index=dates, columns=cols, dtype="int16")
    for threshold, cost in reversed(COST_BUCKETS):
        costs = costs.mask(liquidity.shift(1) >= threshold, cost)
    panel = lab.Panel(op, None, None, close, None)
    chosen = scores.rank(axis=1, ascending=False, method="first").le(50)
    chosen.where(chosen).stack().dropna().reset_index().iloc[:, :2].to_csv(
        OUT / "holdout_selections.csv", index=False
    )
    returns = {}
    for name, mask in (("model", chosen), ("buy_hold", scores.iloc[:1].notna()), ("monthly_all", scores.notna())):
        w = mask.div(mask.sum(axis=1), axis=0).reindex(dates)
        for scenario in ("base", "optimistic", "pessimistic"):
            ret = lab.backtest(w, panel, start=START, end=END, cost_bps=costs, exits=exits[scenario]).returns
            returns[name if scenario == "base" else name + "_" + scenario] = ret
    b = spy_open.reindex(dates).to_frame()
    w = pd.DataFrame(np.nan, index=dates, columns=b.columns)
    w.loc[test_dates[0]] = 1.0
    returns["SPY"] = lab.backtest(
        w, lab.Panel(b, None, None, b, None), start=START, end=END, cost_bps=5, exits=pd.Series(dtype=float)
    ).returns
    df = pd.DataFrame(returns)
    assert len(test_dates) == 22 and df.notna().all().all() and chosen.sum(axis=1).eq(50).all()
    df.to_csv(OUT / "holdout_daily.csv", index_label="date")
    capitals = ((1 + df).prod() * 10000).to_dict()
    stats = {
        "start": START,
        "end": END,
        "months": len(scores),
        "initial_universe": coverage[0]["eligible"],
        "capital": capitals,
        "mean_paired": mean_test(df.model - df.buy_hold),
        "news_scope": "archived TSLA-tagged Benzinga only",
        "median_monthly_tone_coverage": float(np.median([r["tone"] / r["eligible"] for r in coverage])),
        "unresolved_identity_overlaps": len(overlap),
        "documented_or_assumed_exits": int(exits.base.notna().sum()),
    }
    (OUT / "holdout_summary.json").write_text(json.dumps(stats, indent=2))
    print(stats, flush=True)


if __name__ == "__main__":
    main()
