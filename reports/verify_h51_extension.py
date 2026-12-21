"""Audit des pièces et des journaux H51 sans importer le moteur ni simuler d'autres comptes.

Lecture décimale des données brutes, recoupement par les NPORT-P et une seconde
source de clôtures. Le rapprochement comptable est propre à cette archive avec
aucune division pendant le placement, aucun rejet et aucune sortie de l'indice.
"""

import argparse
import csv
import gzip
import hashlib
import json
import sys
from collections import Counter
from datetime import datetime
from decimal import ROUND_CEILING, ROUND_DOWN, ROUND_HALF_UP
from decimal import Decimal as D
from pathlib import Path
from xml.etree import ElementTree
from zoneinfo import ZoneInfo

import pyarrow.parquet as pq

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_h51_closes as second

OUT = second.RESULTS
SRC = OUT.parent / "sources"
RAW = second.ROOT / "data/h51_extension/pieces"
ARCHIVE = OUT.parent / "audit.json"
FULL = "2025-01_2026-11"
ISOLATED = "2026-11"
DATES = {FULL: "2024-12-31", ISOLATED: "2026-10-30"}
NY = ZoneInfo("America/New_York")
CENT = D(".01")
# Bulletin quotidien de la Bourse de Lima, deuxième page du bulletin à ces dates.
LEVELS = {
    "2024-12-31": "12911.82",
    "2025-12-31": "15220.45",
    "2026-10-30": "17011.14",
    "2026-11-30": "16500.53",
}
# Taux unitaires annoncés par les émetteurs. Sources dans RESULTATS.md.
ANNOUNCED = {
    ("META", "2025-03-14"): "0.525",
    ("META", "2025-06-16"): "0.525",
    ("NVDA", "2025-09-11"): "0.01",
    ("GOOGL", "2025-12-08"): "0.21",
    ("GOOGL", "2026-03-09"): "0.21",
    ("MSFT", "2026-11-19"): "0.98",
}


def require(test, *where):
    if not test:
        raise ValueError(f"Vérifier {where}")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", newline="") as stream:
        return list(csv.DictReader(stream))


def raw(name):
    with gzip.open(RAW / (name + ".json.gz"), "rt") as f:
        pages = json.load(f, parse_float=D)["pages"]
    if name == "calendar":
        require(len(pages) == 1, name)
        return pages[0]
    combined = {}
    for data in pages:
        for key, records in data.items():
            combined.setdefault(key, []).extend(records)
    return combined


def verify_hashes():
    seal = json.loads((SRC / "manifest.json").read_text())
    out = json.loads((OUT / "manifest.json").read_text())
    require(out["sources"] == digest(SRC / "manifest.json"), "Manifeste des sources")
    for folder, mapping in (
        (second.ROOT, seal["code"]),
        (SRC, seal["tables"]),
        (RAW, seal["inputs"]),
        (OUT, out["outputs"]),
    ):
        for path, sha in mapping.items():
            require(digest(folder / path) == sha, path)


def closing_data(quotes, calendar):
    prints, bars = raw("auctions"), raw("bars")
    values, alternate, executions = {}, {}, {}
    missing = []
    deltas = []
    for symbol in second.SYMBOLS:
        official = {r["d"]: r["c"] for r in prints[symbol]}
        close = {
            datetime.fromisoformat(r["t"]).astimezone(NY).date().isoformat(): D(r["c"])
            for r in bars[symbol]
        }
        require(set(close) == set(calendar), symbol)
        for day, hour in calendar.items():
            key = (symbol, day)
            choices = [p for p in (official[day] or []) if p["c"] == "6"]
            if choices:
                p = min(choices, key=lambda p: (-p["s"], p["t"], p["x"]))
                clock = datetime.fromisoformat(p["t"]).astimezone(NY)
                cut = datetime.fromisoformat(day + "T" + hour).replace(tzinfo=NY)
                require(
                    0 <= (clock - cut).total_seconds() <= 1800
                    and p["s"] > 0
                    and D(p["p"]) == close[day],
                    key,
                )
                executions[key] = (D(p["p"]), p["s"])
            else:
                missing.append([symbol, day])
            values[key] = close[day]
            # Rétablir l'unité d'époque des prix Yahoo. Ne jamais alimenter le moteur.
            multiple = (
                10
                if (
                    (symbol == "AVGO" and day < "2024-07-15")
                    or (symbol == "NVDA" and day < "2024-06-10")
                )
                else 1
            )
            alt = D(quotes[key]["Close"]) * multiple
            alternate[key] = alt
            if abs(alt - close[day]) > D(".0051"):
                deltas.append(
                    {
                        "symbol": symbol,
                        "date": day,
                        "difference": float(alt - close[day]),
                    }
                )
    return (
        values,
        alternate,
        executions,
        {
            "no_print": missing,
            "price_checks": len(values),
            "differences_above_0.0051_usd": deltas,
        },
    )


def check_xml():
    by_state = {}
    annotations = read(SRC / "holdings.csv")
    for doc in read(SRC / "states.csv"):
        acc = doc["accession"]
        data = (RAW / (doc["comparison"] + ".txt")).read_bytes()
        xml = ElementTree.fromstring(
            data.split(b"<XML>")[1].split(b"</XML>")[0].strip()
        )
        entries = sorted(
            xml.findall(".//{*}invstOrSec"),
            key=lambda e: D(e.findtext("{*}valUSD")),
            reverse=True,
        )
        ranks = sorted(
            (r for r in annotations if r["accession"] == acc),
            key=lambda r: int(r["rank"]),
        )
        require(
            xml.findtext(".//{*}repPdDate") == doc["as_of"] and len(ranks) == 7, acc
        )
        for entry, line in zip(entries[:7], ranks, strict=True):
            require(
                entry.find(".//{*}isin").attrib["value"] == line["isin"],
                acc,
                line["symbol"],
            )
        by_state[doc["filed"]] = (doc["as_of"], acc, [r["symbol"] for r in ranks])
    return by_state


def score(history, symbol, days):
    rolls = []
    for d in days:
        if (symbol, d) in {("AVGO", "2024-07-15"), ("NVDA", "2024-06-10")}:
            rolls = [price / 10 for price in rolls]
        rolls.append(history[symbol, d])
    require(len(rolls) == 200, symbol)
    return round(rolls[-1] / rolls[73] - 1, 10), round(
        rolls[-1] * 200 / sum(rolls) - 1, 10
    ) > 0


def audit_signals(days, values, alternate):
    rows = read(OUT / "decisions.csv")
    snapshots = check_xml()
    sessions = [
        d for k, d in enumerate(days) if d > DATES[FULL] and d[:7] != days[k - 1][:7]
    ]
    require(
        [r["decision"] for r in rows] == sessions and len(sessions) == 23, "Signaux"
    )
    intervals = pq.read_table(RAW / "membership_intervals.parquet").to_pylist()
    decisions = {}
    alternatives = 0
    matching_filters = 0
    for row in rows:
        day = row["decision"]
        filed = max(f for f in snapshots if f < day[:7] + "-01")
        as_of, acc, symbols = snapshots[filed]
        require(
            (filed, as_of, acc) == (row["filed"], row["as_of"], row["accession"])
            and symbols == row["candidates"].split("|") == row["eligible"].split("|"),
            day,
        )
        for symbol in symbols:
            require(
                any(
                    x["ticker"] == symbol.replace(".", "-")
                    and str(x["start"])[:10] <= day
                    and (x["end"] is None or day < str(x["end"])[:10])
                    for x in intervals
                ),
                day,
                symbol,
            )
        end = days.index(day) + 1
        span = days[end - 200 : end]
        for is_second, source in enumerate((values, alternate)):
            tests = [score(source, s, span) for s in symbols]
            lead = max(range(7), key=lambda i: tests[i][0])
            allow = [
                s
                for (change, above), s in zip(tests, symbols, strict=True)
                if change > 0 and above
            ]
            target = symbols[lead] if symbols[lead] in allow else ""
            require(target == row["choice"], day, target, is_second)
            flags = "|".join(str(int(above)) for _, above in tests)
            if is_second:
                alternatives += 1
                matching_filters += sum(
                    int(b) == int(x)
                    for (_, b), x in zip(tests, row["above"].split("|"), strict=True)
                )
            else:
                require(
                    [a for a, _ in tests] == list(map(D, row["scores"].split("|")))
                    and flags == row["above"]
                    and "|".join(allow) == row["passes"],
                    day,
                )
                decisions[day] = target
    return decisions, {
        "signals": len(rows),
        "scores": 7 * len(rows),
        "yahoo_choices_matching": alternatives,
        "yahoo_above_matching": matching_filters,
    }


def cents(amount):
    return int((D(amount) * 100).to_integral_value(rounding=ROUND_HALF_UP))


def dividend_rates(quotes):
    data = raw("corporate_actions")
    require(
        all(r["ex_date"] <= DATES[FULL] for r in data["forward_splits"]),
        "Division pendant le placement",
    )
    rates = {
        (r["symbol"], r["ex_date"]): D(r["rate"])
        for r in data["cash_dividends"]
        if DATES[FULL] < r["ex_date"] <= "2026-11-30"
    }
    for key, rate in ANNOUNCED.items():
        require(rates[key] == D(rate), key, rate)
    for r in read(SRC / "spy_distributions.csv"):
        key = "SPY", r["ex_date"]
        require(rates[key] == D(r["rate"]), key)
    for key, q in quotes.items():
        if key[0] != "SPY" and key[1] > DATES[FULL]:
            require(abs(rates.get(key, 0) - D(q["Dividends"])) < D("0.000001"), key)
    return rates


def instructions(calendar, decisions):
    """Dates attendues en l'absence de refus dans les journaux fournis."""
    expected = {}
    held = ""
    for signal, goal in decisions.items():
        index = calendar.index(signal) + 1
        if goal == held:
            continue
        if held:
            expected[calendar[index]] = (signal, "sale", held, goal)
            index += 3
        if goal:
            expected[calendar[index]] = (signal, "buy", goal, goal)
        held = goal
    if held:
        expected[calendar[-1]] = ("", "sale", held, "")
    return expected


def audit_order(
    order, expected, cash, held, quantity, previous, values, executions, alt
):
    signal, side, symbol, goal = expected
    day = order["date"]
    require(
        (
            order["signal"],
            order["side"],
            order["symbol"],
            order["goal"],
            order["prepared"],
        )
        == (signal, side, symbol, goal, previous)
        and order["outcome"] == "filled",
        day,
        side,
    )
    price, volume = executions[symbol, day]
    require(abs(price - alt[symbol, day]) < D(".005"), day, price)
    last = values[symbol, previous]
    cap = D(0)
    if side == "buy":
        require(not held and quantity == 0, day)
        cap = (last * D("1.05")).quantize(CENT, rounding=ROUND_DOWN)
        # Recherche de la plus grande quantité par coût explicite à la limite.
        qty = int(cash / (cap * 100))
        while (
            qty * (cap * 100)
            + (qty * (cap * 100) / 2000).to_integral_value(rounding=ROUND_CEILING)
            > cash
        ):
            qty -= 1
        require(price < cap, day, "limite")
    else:
        require(held == symbol, day, held)
        qty = quantity
    require(volume >= qty > 0, day, "taille")
    nominal = cents(price * qty)
    fee = int((D(nominal) / 2000).to_integral_value(rounding=ROUND_CEILING))
    change = nominal * (1 if side == "sale" else -1) - fee
    for k, v in (
        ("price", price * 10000),
        ("size", volume),
        ("last", last * 10000),
        ("limit", cap * 100),
        ("budget", cash),
        ("quantity", qty),
        ("flow", change),
        ("fee", fee),
    ):
        require(D(order[k]) == v, day, k, order[k], v)
    return (
        symbol if side == "buy" else "",
        qty if side == "buy" else 0,
        cash + change,
        fee,
    )


def audit_ledger(account, journals, plan, days, sources):
    values, alt, executions, rates, levels = sources
    window, case = account["window"], account["case"]
    start = DATES[window]
    days = days[days.index(start) :]
    signals = (
        {d: s for d, s in plan.items() if d > start}
        if case == "base"
        else {days[1]: "SPY"}
    )
    expected = instructions(days, signals)
    daily, events, months = [
        [r for r in table if (r["window"], r["case"]) == (window, case)]
        for table in journals
    ]
    require(
        [r["date"] for r in daily] == days
        and [r["date"] for r in events] == list(expected),
        window,
        case,
        "Calendrier des paiements",
    )
    orders = {r["date"]: r for r in events}
    cash, shares, held, fees, income, exposed = 1000000, 0, "", 0, 0, 0
    peak = best = D(10000)
    dd = dd_bench = D(0)
    period_ends = {}
    receipts = []
    for i, (day, r) in enumerate(zip(days, daily, strict=True)):
        paid = cents(rates.get((held, day), 0) * shares)
        if paid:
            receipts.append((held, day, paid))
        income += paid
        if day in orders:
            held, shares, cash, fee = audit_order(
                orders[day],
                expected[day],
                cash,
                held,
                shares,
                days[i - 1],
                values,
                executions,
                alt,
            )
            fees += fee
        require(r["symbol"] == held and cash >= 0, day, held)
        exposed += int(shares > 0)
        mark = values[held, day] if held else D(0)
        net = cash + income + cents(mark * shares)
        for k, v in (
            ("net", net),
            ("shares", shares),
            ("mark", mark * 10000),
            ("fees", fees),
            ("cash", cash),
            ("income", income),
            ("distribution", paid),
            ("factor", 1),
        ):
            require(D(r[k]) == v, case, day, k, r[k], v)
        bench = 10000 * levels[day] / levels[start]
        require(abs(D(r["benchmark"]) - bench) < D("1e-9"), day, "indice")
        wealth = D(net) / 100
        peak = max(peak, wealth)
        best = max(best, bench)
        dd = min(dd, wealth / peak - 1)
        dd_bench = min(dd_bench, bench / best - 1)
        period_ends[day[:7]] = (wealth, bench)
    require(
        account["baseline"] == start and account["end"] == days[-1] and shares == 0,
        case,
    )
    for k, v in (
        ("days", len(days) - 1),
        ("net", wealth),
        ("profit", wealth - 10000),
        ("index", bench),
        ("excess", wealth - bench),
        ("return", wealth / 10000 - 1),
        ("index_return", bench / 10000 - 1),
        ("orders", len(events)),
        ("drawdown", dd),
        ("index_drawdown", dd_bench),
        ("failed", 0),
        ("fees", D(fees) / 100),
        ("income", D(income) / 100),
        ("remaining", 0),
        ("exposed", exposed),
    ):
        require(abs(D(account[k]) - v) < D("1e-9"), case, k, v)
    ends = list(period_ends.items())
    ahead = 0
    for i, r in enumerate(months, 1):
        m, (v, index) = ends[i]
        prior, prior_idx = ends[i - 1][1]
        ahead += int(v / prior > index / prior_idx)
        require(m == r["month"], case, m)
        for k, x in (
            ("net", v),
            ("benchmark", index),
            ("change", v - prior),
            ("index_change", index - prior_idx),
            ("return", v / prior - 1),
            ("index_return", index / prior_idx - 1),
        ):
            require(abs(D(r[k]) - x) < D("1e-9"), case, m, k)
    require(len(months) == len(ends) - 1, case)
    if case == "base" and window == FULL:
        require(
            {(s, d) for s, d, _ in receipts} == set(ANNOUNCED), "Liste des dividendes"
        )
    return {
        "window": window,
        "case": case,
        "days_including_start": len(daily),
        "instructions": len(events),
        "fee_cents": fees,
        "receipts": len(receipts),
        "gross_income_cents": income,
        "net_cents": net,
        "winning_months": ahead,
    }


def audit():
    verify_hashes()
    quotes, hashes = second.history()
    calendar = {r["date"]: r["close"] for r in raw("calendar")}
    days = list(calendar)
    values, alt, executions, prices = closing_data(quotes, calendar)
    plan, checks = audit_signals(days, values, alt)
    rates = dividend_rates(quotes)
    index = {r["date"]: D(r["Close"]) for r in read(RAW / "SP500TR.csv")}
    require(
        list(index) == days[days.index(DATES[FULL]) :] and len(index) == 480,
        "Dates indice",
    )
    for day, level in LEVELS.items():
        require(index[day].quantize(CENT) == D(level), day, level)
    journals = [
        read(OUT / file) for file in ("daily.csv.gz", "orders.csv", "monthly.csv")
    ]
    accounts = read(OUT / "accounts.csv")
    require(
        Counter((a["window"], a["case"]) for a in accounts)
        == Counter((w, k) for w in DATES for k in ("base", "spy")),
        "Comptes",
    )
    data = (values, alt, executions, rates, index)
    readouts = [
        audit_ledger(account, journals, plan, days, data) for account in accounts
    ]
    require(
        sum(r["days_including_start"] for r in readouts) == len(journals[0]) == 1002
        and sum(r["instructions"] for r in readouts) == len(journals[1]) == 24
        and len(journals[2]) == 48,
        "Volumes",
    )
    return {
        "reports": readouts,
        "index_controls": LEVELS,
        "closes": prices,
        "choices": checks,
        "unique_fills": len({(r["symbol"], r["date"]) for r in journals[1]}),
        "yahoo_files": hashes,
        "result_manifest": digest(OUT / "manifest.json"),
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--write", action="store_true")
    args = cli.parse_args()
    report = audit()
    if args.write:
        with ARCHIVE.open("x") as stream:
            stream.write(
                json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
            )
    else:
        require(json.loads(ARCHIVE.read_text()) == report, "Archive d’audit")
    print(report["choices"])
    for row in report["reports"]:
        print(row)
