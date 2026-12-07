"""Entrées, sorties et bilan des sélections horodatées de H24 et de leur référence."""

import json

import pandas as pd

from prepare_remaining_data import ROOT, request_market_data, collect
from auction import parse_auction_day

BOOK = ROOT / "reports/lab_2026-11/remaining/H24/prospective"


def write_table(frame, path):
    tmp = path.with_suffix(".tmp")
    frame.to_csv(tmp, index=False)
    tmp.replace(path)


def execution_price(symbol, side, auctions, bars):
    official = auctions.get(symbol, {}).get(side + "_price")
    if pd.notna(official) and official > 0:
        return float(official), "auction"
    bar = bars.get(symbol, {}).get("c" if side == "close" else "o")
    if pd.notna(bar) and bar > 0:
        return float(bar), "bar"
    return None, "missing"


def market_day(symbols, date, now):
    final = min(pd.Timestamp(date + "T23:59:59Z"), now - pd.Timedelta(minutes=16))
    args = dict(symbols=",".join(symbols), start=date, end=final.isoformat(), limit=10000, asof="-", feed="sip")
    auctions = request_market_data(collect.ALPACA_DATA_URL + "/v2/stocks/auctions", args)
    official = {
        symbol: parse_auction_day(symbol, v[0]) for symbol, v in (auctions.get("auctions") or {}).items() if v
    }
    bars = request_market_data(
        collect.ALPACA_DATA_URL + "/v2/stocks/bars", {**args, "timeframe": "1Day", "adjustment": "raw"}
    )
    raw = {symbol: v[0] for symbol, v in (bars.get("bars") or {}).items() if v}
    return official, raw


def settle(path, now):
    info = json.loads(path.read_text())
    date = info["decision_session"]
    peer = json.loads((BOOK / ("reference-" + date[:7] + ".json")).read_text())
    prior = pd.Timestamp(info["created_utc"])
    assert prior < pd.Timestamp(info["deadline_utc"]) and pd.Timestamp(peer["created_utc"]) < pd.Timestamp(
        info["deadline_utc"]
    )
    assert (
        peer["first_compared_decision"] <= date and info["max_input_session"] < date and peer["formation"] < date
    )
    cal = request_market_data(
        collect.ALPACA_TRADING_URL + "/v2/calendar",
        dict(start=date, end=str((pd.Timestamp(date) + pd.Timedelta(days=12)).date())),
    )
    if len(cal) < 2:
        return
    next_day = cal[1]["date"]
    opening = pd.Timestamp(next_day + " " + cal[1]["open"], tz="America/New_York").tz_convert("UTC")
    closing = pd.Timestamp(date + " " + cal[0]["close"], tz="America/New_York").tz_convert("UTC")
    symbols = sorted(set(info["ranked_symbols"]) | set(peer["ranked_symbols"]))
    if now < closing + pd.Timedelta(minutes=20):
        print(date, "en attente de la clôture du", date)
        return
    b, raw0 = market_day(symbols, date, now)
    entry_file = BOOK / (date + "-entry.csv")
    entries = []
    for symbol in symbols:
        value, source = execution_price(symbol, "close", b, raw0)
        entries.append(
            {
                "symbol": symbol,
                "session": date,
                "in_H24": symbol in info["ranked_symbols"],
                "in_H23": symbol in peer["ranked_symbols"],
                "close_price": value,
                "source": source,
            }
        )
    write_table(pd.DataFrame(entries), entry_file)
    if now < opening + pd.Timedelta(minutes=20):
        print(date, "clôtures enregistrées, en attente de l'ouverture du", next_day)
        return
    e, raw1 = market_day(symbols, next_day, now)
    # Les transformations de quantité et les dividendes nécessitent leurs droits
    # documentés. Les lignes en attente seront complétées lorsque le montant sera connu.
    actions = []
    params = dict(start=date, end=str(now.date()), symbols=",".join(symbols), limit=1000)
    while True:
        response = request_market_data(collect.ALPACA_DATA_URL + "/v1/corporate-actions", params)
        actions.extend(dict(kind=k, **v) for k, events in response["corporate_actions"].items() for v in events)
        if not response.get("next_page_token"):
            break
        params["page_token"] = response["next_page_token"]
    rows = []
    for symbol in symbols:
        close, entry_src = execution_price(symbol, "close", b, raw0)
        op, exit_src = execution_price(symbol, "open", e, raw1)
        own = [
            a
            for a in actions
            if (a.get("ex_date") or a.get("effective_date") or a.get("process_date")) == next_day
            and symbol in (a.get("symbol"), a.get("acquiree_symbol"), a.get("source_symbol"), a.get("old_symbol"))
        ]
        cash = sum(a.get("rate", 0) for a in own if a["kind"] == "cash_dividends")
        ratio = 1.0
        for a in own:
            if a["kind"] in ("forward_splits", "reverse_splits"):
                ratio *= a["new_rate"] / a["old_rate"]
            elif a["kind"] == "stock_dividends":
                ratio *= a["rate"]
            elif a["kind"] != "cash_dividends":
                ratio = None
                break
        gain = (
            (op * ratio * (1 - 0.0001) + cash) / (close * (1 + 0.0001)) - 1
            if op and close and ratio is not None
            else None
        )
        rows.append(
            {
                "symbol": symbol,
                "evening": date,
                "morning": next_day,
                "in_H24": symbol in info["ranked_symbols"],
                "in_H23": symbol in peer["ranked_symbols"],
                "entry_price": close,
                "exit_price": op,
                "entry_source": entry_src,
                "exit_source": exit_src,
                "cash": cash,
                "quantity_ratio": ratio,
                "net_return": gain,
            }
        )
    df = pd.DataFrame(rows)
    dest = BOOK / (date + "-outcome.csv")
    write_table(df, dest)
    print(date, df.groupby("in_H24").net_return.count().to_dict(), dest)


def update():
    """Un capital cumulé exige une chaîne complète de nuits et dix lots valorisés par panier."""
    from observe_remaining_night import LAST_MORNING

    now = pd.Timestamp.now(tz="UTC")
    local = now.tz_convert("America/New_York")
    decisions = sorted(BOOK.glob("2???-??-??.json"))
    if not decisions:
        return
    for path in decisions:
        outcome = BOOK / (path.stem + "-outcome.csv")
        if outcome.exists() and local.strftime("%Y-%m-%d") < LAST_MORNING:
            old = pd.read_csv(outcome)
            if old.net_return.notna().all() and (local.date() - pd.Timestamp(path.stem).date()).days > 5:
                continue
        settle(path, now)
    days = request_market_data(
        collect.ALPACA_TRADING_URL + "/v2/calendar",
        dict(start=decisions[0].stem, end=min(str(local.date()), LAST_MORNING)),
    )
    balances = {"H24": 10000.0, "H23": 10000.0}
    journal = []
    for evening, morning in zip(days, days[1:]):
        date = evening["date"]
        opens = pd.Timestamp(morning["date"] + " " + morning["open"], tz="America/New_York")
        if local < opens + pd.Timedelta(minutes=20):
            break
        outcome = BOOK / (date + "-outcome.csv")
        row = {"evening": date, "morning": morning["date"]}
        marked = pd.read_csv(outcome) if outcome.exists() else None
        for name in balances:
            gain = None
            if marked is not None:
                lots = marked.loc[marked["in_" + name], "net_return"]
                if len(lots) == 10 and lots.notna().all():
                    gain = float(lots.mean())
            complete = gain is not None
            balances[name] = balances[name] * (1 + gain) if complete and balances[name] is not None else None
            row[name + "_return"], row[name + "_capital"] = gain, balances[name]
        row["status"] = (
            "complete"
            if all(row[n + "_return"] is not None for n in balances)
            else ("missing_decision" if not (BOOK / (date + ".json")).exists() else "pending_prices_or_action")
        )
        journal.append(row)
    if journal:
        write_table(pd.DataFrame(journal), BOOK / "daily.csv")


if __name__ == "__main__":
    update()
