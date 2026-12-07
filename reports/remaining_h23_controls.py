"""Contrôles annexes de prix et de disponibilité des dividendes pour le portefeuille H23."""

import json
import numpy as np
import pandas as pd

from prepare_remaining_data import CACHE
from remaining_identity import all_actions, calendar_day
from run_remaining_h23 import FOLDER, OUT, START, END, FIRST_FORMATION, LAST_FORMATION, ns, nd, dated_settlements


def symbol_panel(wanted, folder_name):
    folder = FOLDER / folder_name
    folder.mkdir(exist_ok=True, parents=True)
    manifest = json.loads((CACHE / "market/manifest.json").read_text())

    def use(kind):
        files = [
            CACHE / r["path"]
            for r in manifest[kind]
            if "path" in r and set(wanted) & set(r["query"]["symbols"].split(","))
        ]
        return pd.concat(
            [pd.read_parquet(f, filters=[("symbol", "in", wanted)]) for f in files], ignore_index=True
        )

    prices = use("raw").merge(
        use("all")[["ts_utc", "symbol", "close"]].rename(columns={"close": "adj_close"}), on=["ts_utc", "symbol"]
    )
    prices["date"] = calendar_day(prices.ts_utc)
    prices = prices.sort_values(["symbol", "date"])
    prices["ret_adj"] = prices.groupby("symbol").adj_close.pct_change(fill_method=None)
    prices["suspect_print"] = False
    prices["traded"] = prices.volume.gt(0)
    prices["security_id"] = prices.symbol
    prices.to_parquet(folder / "prices.parquet", index=False)
    sec = pd.DataFrame(
        {
            "symbol": wanted,
            "security_id": wanted,
            "security_type": "fund",
            "too_short": False,
            "alive_at_end": True,
            "alias_symbols": [[] for _ in wanted],
        }
    )
    for s in ("base", "optimistic", "pessimistic"):
        sec["exit_return_" + s] = np.nan
    sec.to_parquet(folder / "securities.parquet", index=False)
    a = use("auctions").merge(prices[["symbol", "date", "open", "close"]], on=["symbol", "date"])
    a["security_id"] = a.symbol
    a["matched"] = ((a.close_price / a.close - 1).abs() <= 0.02) | (
        a.close_price.isna() & ((a.open_price / a.open - 1).abs() <= 0.02)
    )
    a.to_parquet(folder / "auctions.parquet", index=False)
    events = all_actions()
    late = [
        pd.read_json(f, lines=True, convert_dates=False)
        for f in (CACHE / "late_actions/actions").glob("*.jsonl.gz")
    ]
    events = pd.concat([events, *late], ignore_index=True).drop_duplicates("id")
    events = events[events.ex_date.fillna("").lt("2026-10-31")]
    events.to_parquet(folder / "actions.parquet", index=False)
    events[events.kind.eq("cash_dividends")].to_parquet(folder / "cash.parquet", index=False)
    panel = nd.load_panel(
        folder / "prices.parquet",
        folder / "securities.parquet",
        folder / "auctions.parquet",
        types=("fund",),
        end=END,
        dividends_path=folder / "cash.parquet",
        actions_path=folder / "actions.parquet",
    )
    return panel


def references():
    wanted = ["SPY", "QQQ", "DIA"]
    panel = symbol_panel(wanted, "reference")
    start = panel.open.index[panel.open.index.searchsorted(START) - 1]
    result = {}
    for sym in wanted:
        op, cl, cash = (f.loc[start:END, [sym]] for f in (panel.open, panel.close, panel.cash))
        held = pd.DataFrame(True, index=op.index, columns=op.columns)
        night = ns.night_account(op, cl, held, None, None, None, 1, 0.0001, 0.0001, cash)
        result[sym + "_night"] = night.returns.loc[START:END]
        result[sym + "_held"] = ns.basket_account(cl, held, None, 1, 0.0001, cash).loc[START:END]
    df = pd.DataFrame(result)
    df.to_csv(OUT / "index_daily.csv", index_label="date")
    return ((1 + df).prod() * 10000).to_dict()


def dividend_timing(panel, score, eligible, central_ten, names, settlements):
    # Le fichier donne parfois la première preuve du montant seulement au paiement.
    # Vérifier les paniers si le rendement brut remplace la correction cash jusque-là.
    cash = pd.read_parquet(FOLDER / "cash.parquet")
    cash["process"] = pd.to_datetime(cash.process_date, errors="coerce")
    latest = cash.groupby(["date", "security_id"]).process.max().unstack()
    latest = latest.reindex(index=panel.close.index, columns=panel.close.columns)
    raw_factor = panel.bar_close / panel.raw_close
    raw_night = (panel.open / raw_factor) / (panel.close / raw_factor).shift(1) - 1
    original, _ = ns.night_day(panel.open, panel.close, panel.factor_jump, panel.cash)
    altered = score.copy()
    rows = []
    formations = score.groupby(score.index.to_period("M")).tail(1).index
    for date in formations:
        end = score.index.get_loc(date) + 1
        cut = slice(max(0, end - ns.NIGHT_WINDOW), end)
        late = (latest.iloc[cut] > date) & panel.cash.iloc[cut].notna()
        known = original.iloc[cut].mask(late, raw_night.iloc[cut])
        altered.loc[date] = np.log1p(known).sum(min_count=ns.NIGHT_MIN)
        rows.append(
            {
                "formation": date,
                "late_cash_observations_in_eligible": int(late.loc[:, eligible.loc[date]].sum().sum()),
            }
        )
    other = ns.monthly_members(altered, eligible, ns.top_n(10))
    for r in rows:
        mask = score.index.to_period("M") == pd.Period(r["formation"], freq="M") + 1
        if mask.any():
            r["different_top10_slots"] = int((central_ten[mask].iloc[0] & ~other[mask].iloc[0]).sum())
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "dividend_timing.csv", index=False)
    changes = int(df[df.formation.between(FIRST_FORMATION, LAST_FORMATION)].different_top10_slots.sum())
    selected = other.columns[other.any()]
    start = panel.open.index[panel.open.index.searchsorted(START) - 1]
    sub = other.loc[start:END, selected]
    frames = [
        f.loc[start:END, selected]
        for f in (panel.open, panel.close, panel.alert, panel.undetermined, panel.cash, panel.factor_jump)
    ]
    op, cl, alert, doubt, cash, actions = frames
    if changes:
        settlements, _ = dated_settlements(panel, names, other)
    night = ns.night_account(
        op, cl, sub, None, alert, doubt, 10, 0.0001, 0.0001, cash, actions, settlements
    ).returns
    held = ns.basket_account(cl, sub, None, 10, 0.0001, cash, settlements)
    return {
        "different_top10_slots": changes,
        "night_capital": float(10000 * (1 + night.loc[START:END]).prod()),
        "held_capital": float(10000 * (1 + held.loc[START:END]).prod()),
    }


def unresolved_ranks(score, eligible):
    unknown = pd.read_csv(OUT / "unresolved_symbols.csv", parse_dates=["date"])
    unknown = unknown[unknown.date.between(FIRST_FORMATION, LAST_FORMATION)]
    if unknown.empty:
        return {"symbol_months": 0, "could_displace": 0, "unpriced": 0}
    panel = symbol_panel(sorted(unknown.symbol.unique()), "unresolved")
    night, _ = ns.night_day(panel.open, panel.close, panel.factor_jump, panel.cash)
    shadow = ns.past_night_score(night)
    rows = []
    for r in unknown.itertuples():
        known = score.loc[r.date].where(eligible.loc[r.date]).nlargest(10)
        value = shadow.at[r.date, r.symbol] if r.symbol in shadow else np.nan
        rows.append(
            {
                "formation": r.date,
                "symbol": r.symbol,
                "counterfactual_score": value,
                "tenth_identified_score": known.min(),
                "could_displace": bool(value >= known.min()) if np.isfinite(value) else None,
            }
        )
    table = pd.DataFrame(rows)
    table.to_csv(OUT / "unresolved_possible_top10.csv", index=False)
    return {
        "symbol_months": len(table),
        "could_displace": int(table.could_displace.eq(True).sum()),
        "unpriced": int(table.counterfactual_score.isna().sum()),
    }
