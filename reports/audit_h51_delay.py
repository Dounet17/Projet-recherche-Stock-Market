"""Rapprocher H51 décalée des enchères et du compte central, sans simuler de nouveaux ordres."""

import argparse
import csv
import io
import json
import sys
from decimal import ROUND_CEILING, ROUND_DOWN
from decimal import Decimal as D
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify_h51_extension as v
from verify_h51_extension import read, require

HERE = v.OUT.parent / "decalage"
OUT = HERE / "results"


def controls():
    v.verify_hashes()
    manifest = json.loads((OUT / "manifest.json").read_text())
    for name, digest in manifest["outputs"].items():
        require(v.digest(OUT / name) == digest, name)
    quotes, hashes = v.second.history()
    require(
        hashes == json.loads((v.OUT.parent / "audit.json").read_text())["yahoo_files"],
        "Cours de contrôle",
    )
    calendar = {row["date"]: row["close"] for row in v.raw("calendar")}
    marks, secondary, prints, _ = v.closing_data(quotes, calendar)
    targets, _ = v.audit_signals(list(calendar), marks, secondary)
    rates = v.dividend_rates(quotes)
    index = {r["date"]: D(r["Close"]) for r in read(v.RAW / "SP500TR.csv")}
    return list(calendar), targets, marks, secondary, prints, rates, index


def refused(order, cash, prev, qty, held, quotes, prints, alt):
    key = order["symbol"], order["date"]
    price, size = prints[key]
    last = quotes[order["symbol"], prev]
    limit = (last * D("1.05")).quantize(D(".01"), rounding=ROUND_DOWN)
    n = int(order["quantity"])

    def charge(shares):
        nominal = shares * 100 * limit
        return nominal + (nominal / 2000).to_integral_value(rounding=ROUND_CEILING)

    require(
        order["outcome"] == "limit"
        and order["side"] == "buy"
        and held == ""
        and qty == 0
        and order["prepared"] == prev
        and 0 < n <= size
        and charge(n) <= cash < charge(n + 1)
        and price >= limit
        and abs(alt[key] - price) < D(".005"),
        key,
    )
    for k, value in (
        ("price", price * 10000),
        ("size", size),
        ("budget", cash),
        ("fee", 0),
        ("flow", 0),
        ("last", last * 10000),
        ("limit", limit * 100),
    ):
        require(D(order[k]) == value, key, k)
    return {
        "date": key[1],
        "symbol": key[0],
        "last": str(last),
        "price": str(price),
        "limit": str(limit),
        "quantity": n,
    }


def audit(account, raw):
    window = account["window"]
    dates, targets, values, alt, prints, rates, index = raw
    start = v.DATES[window]
    days = dates[dates.index(start) :]

    def group(filename):
        return [r for r in read(OUT / filename) if r["window"] == window]

    daily, orders, months = map(group, ("daily.csv.gz", "orders.csv", "monthly.csv"))
    require(
        days == [r["date"] for r in daily]
        and len(orders) == len({o["date"] for o in orders}),
        window,
    )
    by_day = {r["date"]: r for r in orders}
    pending = {}
    held = ""
    qty = fees = income = exposed = 0
    cash = 1000000
    peak = D(10000)
    dd = D(0)
    refused_orders = []
    ends = {}
    signals = 0
    for i, r in enumerate(daily):
        day = r["date"]
        if i == len(days) - 1 and held:
            pending[day] = ("", "sale", held, "")
        distribution = v.cents(rates.get((held, day), 0) * qty)
        income += distribution
        require((day in by_day) == (day in pending), day, "Calendrier")
        if day in by_day:
            order = by_day[day]
            expected = pending.pop(day)
            require(
                tuple(order[k] for k in ("signal", "side", "symbol", "goal"))
                == expected,
                day,
            )
            if order["outcome"] == "filled":
                held, qty, cash, fee = v.audit_order(
                    order, expected, cash, held, qty, days[i - 1], values, prints, alt
                )
                fees += fee
                if order["side"] == "sale" and order["goal"]:
                    pending[days[i + 3]] = (
                        order["signal"],
                        "buy",
                        order["goal"],
                        order["goal"],
                    )
            else:
                refused_orders.append(
                    refused(order, cash, days[i - 1], qty, held, values, prints, alt)
                )
        if day in targets:
            signals += 1
            require(not pending, day, "Ordre antérieur à examiner")
            goal = targets[day]
            if held != goal:
                pending[days[i + 2]] = (
                    day,
                    "sale" if held else "buy",
                    held or goal,
                    goal,
                )
        mark = values[held, day] if held else D(0)
        exposed += int(qty > 0)
        net = cash + income + v.cents(mark * qty)
        require(held == r["symbol"] and cash >= 0, day)
        for k, x in (
            ("net", net),
            ("cash", cash),
            ("shares", qty),
            ("fees", fees),
            ("mark", mark * 10000),
            ("factor", 1),
            ("distribution", distribution),
            ("income", income),
        ):
            require(D(r[k]) == x, day, k)
        benchmark = 10000 * index[day] / index[start]
        require(abs(D(r["benchmark"]) - benchmark) < D("1e-9"), day, "Référence")
        capital = D(net) / 100
        peak = max(peak, capital)
        dd = min(dd, capital / peak - 1)
        ends[day[:7]] = (capital, benchmark)
    require(
        not held and not pending and len(ends) - 1 == signals == len(months), window
    )
    wins = 0
    balances = list(ends.values())
    for j, item in enumerate(months, 1):
        a, b = balances[j - 1]
        x, y = balances[j]
        wins += int(x / a > y / b)
        require(list(ends)[j] == item["month"], window)
        for k, z in (
            ("net", x),
            ("benchmark", y),
            ("return", x / a - 1),
            ("index_return", y / b - 1),
            ("change", x - a),
            ("index_change", y - b),
        ):
            require(abs(D(item[k]) - z) < D("1e-9"), window, k)
    for k, x in (
        ("net", capital),
        ("return", capital / 10000 - 1),
        ("profit", capital - 10000),
        ("drawdown", dd),
        ("income", D(income) / 100),
        ("fees", D(fees) / 100),
        ("excess", capital - benchmark),
        ("index", benchmark),
        ("index_return", benchmark / 10000 - 1),
        ("days", len(days) - 1),
        ("remaining", qty),
        ("exposed", exposed),
        ("orders", len(orders) - len(refused_orders)),
        ("failed", len(refused_orders)),
    ):
        require(abs(D(account[k]) - x) < D("1e-9"), window, k)
    return {
        "window": window,
        "signals": signals,
        "daily_rows": len(daily),
        "instructions": len(orders),
        "rejected": refused_orders,
        "ahead_months": wins,
        "net_cents": net,
        "paid_fees_cents": fees,
        "dividend_cents": income,
    }


def episodes():
    def full(path):
        return [
            r
            for r in read(path)
            if r["window"] == v.FULL and r["case"] in {"base", "delay"}
        ]

    original = full(v.OUT.parent / "positions.csv")
    events = full(OUT / "orders.csv")
    dividends = {r["date"]: int(r["income"]) for r in full(OUT / "daily.csv.gz")}
    pairs = []
    for base, buy, sell in zip(original, events[::2], events[1::2], strict=True):
        require(
            base["symbol"] == buy["symbol"] == sell["symbol"]
            and buy["side"] == "buy"
            and sell["side"] == "sale"
            and buy["quantity"] == sell["quantity"]
            and buy["outcome"] == sell["outcome"] == "filled",
            buy["date"],
        )
        net = (
            int(buy["flow"])
            + int(sell["flow"])
            + dividends[sell["date"]]
            - dividends[buy["date"]]
        )
        own = D(net) / 100
        delta = own - D(base["net_gain"])
        pairs.append(
            {
                "symbol": buy["symbol"],
                "base_entry": base["start"],
                "base_exit": base["end"],
                "delay_entry": buy["date"],
                "delay_exit": sell["date"],
                "base_qty": base["quantity"],
                "delay_qty": buy["quantity"],
                "base_profit": base["net_gain"],
                "delay_profit": own,
                "delta": delta,
            }
        )
    observed = lambda p: D(full(p / "accounts.csv")[0]["profit"])
    require(
        sum(r["delta"] for r in pairs) == observed(OUT) - observed(v.OUT), "Écart final"
    )
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=list(pairs[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(pairs)
    return out.getvalue()


def reports():
    raw = controls()
    stats = [audit(r, raw) for r in read(OUT / "accounts.csv")]
    require([r["window"] for r in stats] == [v.FULL, v.ISOLATED], "Fenêtres")
    return {
        "audit.json": json.dumps(stats, indent=2, ensure_ascii=False) + "\n",
        "positions.csv": episodes(),
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--write", action="store_true")
    args = cli.parse_args()
    for name, value in reports().items():
        if args.write:
            with (HERE / name).open("x") as stream:
                stream.write(value)
        else:
            require((HERE / name).read_text() == value, name)
    print("Ordres, refus, 501 soldes et neuf écarts de résultat vérifiés.")
