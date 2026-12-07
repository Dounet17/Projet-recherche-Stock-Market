"""H23, calcul de validation sur les nouveaux émetteurs documentés et le registre de décembre 2024."""

import json
import sys

import numpy as np
import pandas as pd

from prepare_remaining_data import CACHE, ROOT
from prepare_remaining_universe import read_kind
from remaining_identity import all_actions, build_mapping, calendar_day, identify, prices_by_identity

sys.path.insert(0, str(ROOT / "src"))
import night_data as nd
import night_study as ns

FOLDER = CACHE / "night_validation"
OUT = ROOT / "reports/lab_2026-11/remaining/H23"
START, END = "2025-01-02", "2026-10-30"
# Le lot vendu le 2 janvier a été acheté en décembre, donc classé en novembre.
FIRST_FORMATION, LAST_FORMATION = "2024-11-29", "2026-09-30"


def mapped_actions(events, mapping):
    # Chaque opération est attribuée au porteur du symbole à sa date d'effet
    # avant de présenter les identifiants stables au chargeur de dividendes.
    special = []
    for kind, symbol, date in nd.QUANTITY_ACTIONS:
        if symbol not in events:
            continue
        part = events[events.kind.eq(kind)].copy()
        if part.empty:
            continue
        part["date"] = pd.to_datetime(part[date], errors="coerce")
        treated = identify(part, mapping, symbol=symbol)
        treated = treated[treated.security_id.fillna("").ne("")].copy()
        treated[symbol] = treated.security_id
        special.append(treated[[symbol, date, "kind"]])
    dividends = events[events.kind.eq("cash_dividends")].copy()
    dividends["date"] = pd.to_datetime(dividends.ex_date, errors="coerce")
    dividends = identify(dividends, mapping)
    dividends = dividends[dividends.security_id.fillna("").ne("")].copy()
    dividends["symbol"] = dividends.security_id
    dividends.to_parquet(FOLDER / "cash.parquet", index=False)
    pd.concat(special, ignore_index=True).to_parquet(FOLDER / "actions.parquet", index=False)


def prepare():
    FOLDER.mkdir(exist_ok=True, parents=True)
    OUT.mkdir(exist_ok=True, parents=True)
    raw = read_kind("raw")
    raw["date"] = calendar_day(raw.ts_utc)
    assert not raw.duplicated(["symbol", "date"]).any()
    events = all_actions()
    late = sorted((CACHE / "late_actions/actions").glob("*.jsonl.gz"))
    if len(late) != 3:
        raise ValueError("Paiements postérieurs manquants")
    events = pd.concat(
        [events, *[pd.read_json(f, lines=True, convert_dates=False) for f in late]], ignore_index=True
    ).drop_duplicates("id")
    mapping, conflicts = build_mapping(raw, events)
    mapping.to_parquet(FOLDER / "mapping.parquet", index=False)
    conflicts.to_csv(OUT / "identity_conflicts.csv", index=False)
    mapped, names, overlap = prices_by_identity(raw, read_kind("all"), mapping, events)
    names.loc[
        names.rename_factor_raw.notna(),
        ["security_id", "symbol", "date", "rename_factor_raw", "rename_factor_used"],
    ].to_csv(OUT / "rename_factors.csv", index=False)
    overlap.to_csv(OUT / "overlapping_prices.csv", index=False)
    # Vérifier la population à chaque formation, y compris les symboles non classés.
    f = mapped.sort_values(["date", "symbol"]).copy()
    f["usd"] = f.close * f.volume
    dollars = f.pivot(index="date", columns="symbol", values="usd")
    liquid = (
        dollars.rolling(20, min_periods=10).median().ge(100e6)
        & f.pivot(index="date", columns="symbol", values="close").ge(5)
        & dollars.gt(0)
    )
    qualified = f.pivot(index="date", columns="symbol", values="security_type").reindex_like(liquid)
    identified = f.pivot(index="date", columns="symbol", values="admitted").reindex_like(liquid).eq(True)
    unknown = liquid & ((~identified) | qualified.isin(["unknown", ""]))
    formation = liquid.groupby(liquid.index.to_period("M")).tail(1).index
    coverage = pd.DataFrame(
        {
            "liquid_symbols": liquid.sum(axis=1),
            "common_adr_with_type": (liquid & identified & qualified.isin(["common", "adr"])).sum(axis=1),
            "unknown_type_or_identity": unknown.sum(axis=1),
            "known_other_types": (liquid & identified & ~qualified.isin(["common", "adr", "unknown", ""])).sum(
                axis=1
            ),
        }
    )
    coverage.loc[formation].to_csv(OUT / "coverage.csv", index_label="formation")
    unknown.loc[formation].where(unknown.loc[formation]).stack().dropna().reset_index().iloc[:, :2].to_csv(
        OUT / "unresolved_symbols.csv", index=False
    )
    del f, mapped, raw
    prices = names.sort_values(["security_id", "date"]).copy()
    sec = (
        prices.groupby("security_id")
        .tail(1)[["security_id", "security_type", "symbol", "cik"]]
        .rename(columns={"symbol": "last_symbol"})
    )
    sec["symbol"] = sec.security_id
    sec["alias_symbols"] = [[] for _ in range(len(sec))]
    sec["too_short"] = False
    sec["alive_at_end"] = True  # aucune libération de capital fondée sur une disparition ultérieure
    for scenario in ("base", "optimistic", "pessimistic"):
        sec["exit_return_" + scenario] = np.nan
    sec.to_parquet(FOLDER / "securities.parquet", index=False)
    prices.to_parquet(FOLDER / "prices.parquet", index=False)
    mapped_actions(events, mapping)


def match_auctions():
    prices = pd.read_parquet(FOLDER / "prices.parquet", columns=["date", "symbol", "security_id", "open", "close"])
    aq = read_kind("auctions")
    aq = aq.merge(
        prices[["date", "symbol", "security_id", "open", "close"]], on=["symbol", "date"], validate="one_to_one"
    )
    aq["matched"] = ((aq.close_price / aq.close - 1).abs() <= 0.02) | (
        aq.close_price.isna() & ((aq.open_price / aq.open - 1).abs() <= 0.02)
    )
    aq.to_parquet(FOLDER / "auction.parquet", index=False)


def dated_settlements(panel, names, members):
    """Remboursement des titres encore détenus à leur dernier cours, dans l'unité des enchères."""
    events = all_actions()
    cash = events.loc[
        events.kind.eq("cash_mergers")
        & events.acquiree_symbol.ne(events.acquirer_symbol)
        & events.rate.ge(0)
        & events.payable_date.notna()
    ].copy()
    cash["symbol"] = cash.acquiree_symbol
    removals = events.loc[events.kind.eq("worthless_removals")].copy()
    removals["effective_date"] = removals["payable_date"] = removals.process_date
    removals["rate"] = 0.0
    by_symbol = {s: g for s, g in pd.concat([cash, removals]).groupby("symbol")}
    prices = names.set_index(["date", "security_id"]).symbol
    payment = pd.DataFrame(np.nan, index=panel.close.index, columns=members.columns)
    receipts = []
    prev = members.shift(1, fill_value=False)
    for sid in members.columns[members.any()]:
        last = panel.close[sid].last_valid_index()
        if last is None or not pd.Timestamp(START) <= last < pd.Timestamp(END):
            continue
        if not (members.at[last, sid] or prev.at[last, sid]):
            continue
        symbol = prices.at[(last, sid)]
        candidates = by_symbol.get(symbol)
        if candidates is None:
            continue
        effective = pd.to_datetime(candidates.effective_date)
        payable = pd.to_datetime(candidates.payable_date)
        identified = candidates.loc[
            effective.between(last - pd.Timedelta(days=2), last + pd.Timedelta(days=45)) & payable.ge(last)
        ]
        if identified.empty:
            continue
        if len(identified.drop_duplicates(["payable_date", "rate"])) != 1:
            raise ValueError(f"Conditions de remboursement contradictoires pour {symbol} après {last}")
        event = identified.iloc[0]
        available = max(pd.Timestamp(event.payable_date), pd.Timestamp(event.process_date))
        idx = payment.index.searchsorted(available)
        factor = panel.bar_close.at[last, sid] / panel.raw_close.at[last, sid]
        if not np.isfinite(factor) or factor <= 0:
            raise ValueError(f"Unité de remboursement inconnue pour {symbol}")
        booked = payment.index[idx] if idx < len(payment) else pd.NaT
        if pd.notna(booked):
            payment.at[booked, sid] = float(event.rate) * factor
        receipts.append(
            dict(
                security_id=sid,
                symbol=symbol,
                last_trade=last,
                kind=event.kind,
                raw_last_close=panel.raw_close.at[last, sid],
                cash_per_share=event.rate,
                adjusted_price_factor=factor,
                payable_date=event.payable_date,
                process_date=event.process_date,
                booked_after_orders=booked,
                source_id=event.id,
            )
        )
    return payment, pd.DataFrame(receipts)


def calculate():
    from remaining_protocol import check_registered

    check_registered("H23")
    panel = nd.load_panel(
        FOLDER / "prices.parquet",
        FOLDER / "securities.parquet",
        FOLDER / "auction.parquet",
        end=END,
        dividends_path=FOLDER / "cash.parquet",
        actions_path=FOLDER / "actions.parquet",
    )
    names = pd.read_parquet(
        FOLDER / "prices.parquet", columns=["date", "security_id", "admitted", "symbol", "evidence"]
    )
    admitted = (
        names.pivot(index="date", columns="security_id", values="admitted").reindex_like(panel.eligible).eq(True)
    )
    eligible = panel.eligible & admitted & panel.traded.cumsum().ge(20)
    signal, _ = ns.night_day(panel.open, panel.close, panel.factor_jump, panel.cash)
    night, day = ns.night_day(panel.open, panel.close, panel.undetermined, panel.cash)
    score = ns.past_night_score(signal)
    hi = ns.monthly_members(score, eligible, ns.quantile(0.8, 1))
    lo = ns.monthly_members(score, eligible, ns.quantile(0, 0.2))
    ten = ns.monthly_members(score, eligible, ns.top_n(10))
    # Les conventions de novembre attribuent la première nuit de janvier au
    # portefeuille détenu le 31 décembre. Toutes les références démarrent ensemble.
    columns = ten.columns[ten.any()]
    start = panel.open.index[panel.open.index.searchsorted(START) - 1]
    obs = slice(start, END)
    choose = ten.loc[obs, columns]
    args = [
        panel.open.loc[obs, columns],
        panel.close.loc[obs, columns],
        choose,
        None,
        panel.alert.loc[obs, columns],
        panel.undetermined.loc[obs, columns],
        10,
    ]
    paid = panel.cash.loc[obs, columns]
    op = panel.factor_jump.loc[obs, columns]
    settlement, receipts = dated_settlements(panel, names, ten)
    receipts.to_csv(OUT / "settlements.csv", index=False)
    books = {
        str(cost): ns.night_account(*args, cost / 1e4, cost / 1e4, paid, op, settlement) for cost in (1, 2, 5)
    }
    held = ns.basket_account(panel.close.loc[obs, columns], choose, None, 10, 0.0001, paid, settlement)
    central = books["1"]
    display_slice = slice(START, END)
    returns = pd.DataFrame({**{"night_" + c: b.returns for c, b in books.items()}, "held": held}).loc[
        display_slice
    ]
    gap = night - day
    touching = panel.alert | panel.alert.shift(1, fill_value=False) | panel.factor_jump
    prudent = gap.mask(touching)
    returns["spread"] = ns.group_spread(gap, hi, lo).loc[display_slice]
    returns["prudent_spread"] = ns.group_spread(prudent, hi, lo).loc[display_slice]
    returns["top_gap"] = ns.group_mean(gap, hi).loc[display_slice]
    returns["prudent_top_gap"] = ns.group_mean(prudent, hi).loc[display_slice]
    returns.to_csv(OUT / "daily.csv", index_label="date")
    capital = (returns[["night_1", "night_2", "night_5", "held"]].add(1).prod() * 10000).to_dict()
    formation = choose.groupby(choose.index.to_period("M")).head(1)
    formation.where(formation).stack().dropna().reset_index().iloc[:, :2].to_csv(OUT / "baskets.csv", index=False)
    held_dates = choose.where(choose).stack().dropna().reset_index().iloc[:, :2]
    symbols = held_dates.merge(names[["date", "security_id", "symbol"]], on=["date", "security_id"], how="left")
    flags = pd.read_csv(OUT / "identity_conflicts.csv", parse_dates=["date"]).rename(columns={"date": "flagged"})
    affected = symbols.merge(flags, on="symbol")
    affected = affected[affected.date.ge(affected.flagged)]
    quote = panel.auction_close.shift(1, fill_value=False) & panel.auction_open
    prev = ten.shift(1, fill_value=False).loc[display_slice]
    quoted = float((prev & quote.loc[display_slice]).sum().sum() / prev.sum().sum())
    # Cas où un prix final pourrait immobiliser un lot ou affecter le panier conservé.
    terminal = []
    for col in columns:
        last = panel.close[col].last_valid_index()
        if last is None or last >= pd.Timestamp(END) or last < start:
            continue
        if ten.at[last, col] or (last > start and ten.shift(1, fill_value=False).at[last, col]):
            terminal.append(
                {
                    "security_id": col,
                    "last_price": str(last.date()),
                    "member_at_last_trade": bool(ten.at[last, col]),
                }
            )
    pd.DataFrame(terminal, columns=["security_id", "last_price", "member_at_last_trade"]).to_csv(
        OUT / "terminal_members.csv", index=False
    )
    cover = pd.read_csv(OUT / "coverage.csv").set_index("formation").loc[FIRST_FORMATION:LAST_FORMATION]
    both = ns.mean_test(returns.spread)
    safe = ns.mean_test(returns.prudent_spread)
    cut = {
        "positive_sign_significant": bool(both["moyenne_pb"] > 0 and both["p"] < 0.05),
        "prudent_sign_significant": bool(safe["moyenne_pb"] > 0 and safe["p"] < 0.05),
        "beats_held": bool(capital["night_1"] > capital["held"]),
    }
    result = {
        "start": START,
        "end": END,
        "sessions": len(returns),
        "capital": capital,
        "prudent_capital": ns.window_capital(central.prudent, START, END),
        "worst_doubtful_capital": ns.window_capital(central.doubtful_lost, START, END),
        "doubtful_lots": central.doubtful_lots,
        "spread": both,
        "prudent_spread": safe,
        "top_gap": ns.mean_test(returns.top_gap),
        "prudent_top": ns.mean_test(returns.prudent_top_gap),
        "night_minus_held": ns.mean_test(returns.night_1 - returns.held),
        "checks": cut,
        "unknown_liquid_range": [
            int(cover.unknown_type_or_identity.min()),
            int(cover.unknown_type_or_identity.max()),
        ],
        "both_auctions": quoted,
        "formation_dates": len(cover),
        "identity_flags_on_selected_symbol_days": len(affected),
        "terminal_members": len(terminal),
        "dated_terminal_settlements": len(receipts),
        "scope": "dated, documented population",
    }
    from remaining_h23_controls import dividend_timing, references, unresolved_ranks

    result["dividend_timing_sensitivity"] = dividend_timing(panel, score, eligible, ten, names, settlement)
    result["index_capital"] = references()
    result["shadow_unknowns"] = unresolved_ranks(score, eligible)
    (OUT / "summary.json").write_text(json.dumps(result, indent=2))
    print(result, flush=True)


if __name__ == "__main__":
    stages = sys.argv[1:] or ["prepare", "match", "calculate"]
    for stage in stages:
        {"prepare": prepare, "match": match_auctions, "calculate": calculate}[stage]()
