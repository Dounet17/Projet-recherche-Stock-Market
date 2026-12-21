"""Contrôle H51 en lecture seule. Pas d'import du moteur ni d'accès hors des sources figées.

Depuis la racine, exécuter venv/bin/python -IB reports/reconcile_retail.py.
Les calculs portent uniquement sur les cibles et scénarios déjà publiés.
"""

import csv
import gzip
import hashlib
import json
import math
import statistics
from collections import Counter, defaultdict
from datetime import datetime, time
from decimal import Decimal
from itertools import pairwise
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "reports/lab_2026-11"
HERE = LAB / "retail"
DATA = ROOT / "data"
OUT = HERE / "results"
BEGIN = datetime(2016, 1, 1)
END = datetime(2024, 12, 31)
NY = ZoneInfo("America/New_York")
D = Decimal


def rows(path):
    reader = gzip.open if path.suffix == ".gz" else open
    with reader(path, "rt", encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def compare(x, expected, key):
    if x != expected:
        raise ValueError(f"{key} obtenu {x!r}, attendu {expected!r}")


def close(x, expected, key):
    if not math.isclose(float(x), float(expected), rel_tol=0, abs_tol=1e-9):
        raise ValueError(f"{key} obtenu {x}, attendu {expected}")


def fingerprints():
    manifest = json.loads((OUT / "manifest.json").read_text())
    for group in ("inputs", "code", "outputs"):
        for relative, expected in manifest[group].items():
            f = (OUT if group == "outputs" else ROOT) / relative
            with f.open("rb") as stream:
                compare(
                    hashlib.file_digest(stream, "sha256").hexdigest(),
                    expected,
                    relative,
                )
        print(group, len(manifest[group]), "empreintes confirmées")


def load(path, columns, key="date", where=()):
    low, high = BEGIN, END
    if key and path.name == "corporate_actions_dev.parquet":
        low, high = BEGIN.date().isoformat(), END.date().isoformat()
    span = [(key, ">=", low), (key, "<=", high)] if key else []
    return pq.read_table(
        DATA / path, columns=columns, filters=span + list(where)
    ).to_pylist()


def fixed(x, digits):
    exact = D(str(x)).scaleb(digits)
    if abs(exact - round(exact)) > D("0.000001") or exact < 0:
        raise ValueError(f"Unité inattendue {x}")
    return round(exact)


def security(s):
    return "META" if s == "FB" else s


def symbol(s, day):
    return "FB" if s == "META" and day < "2022-06-09" else s


def calendar():
    dates = [r["date"] for r in load(Path("french/factors_data.parquet"), ["date"])]
    compare(len(dates), 2264, "séances")
    compare(dates, sorted(set(dates)), "calendrier")
    sp = load(Path("rotation_publique/SP500TR.parquet"), ["Date", "Close"], "Date")
    compare([r["Date"] for r in sp], dates, "calendrier de l'indice")
    days = [d.date().isoformat() for d in dates]
    signals = [
        i
        for i in range(1, len(days))
        if days[i] >= "2018" and days[i][:7] != days[i - 1][:7]
    ]
    compare(len(signals), 84, "choix mensuels")
    start = signals[0] - 1
    compare((days[start], days[-1]), ("2017-12-29", "2024-12-31"), "bornes")
    if min(b - a for a, b in zip(signals, [*signals[1:], len(days) - 1])) <= 5:
        raise ValueError("Des fenêtres d'exécution se chevauchent")
    benchmark = [10000 * r["Close"] / sp[start]["Close"] for r in sp]
    return days, signals, benchmark


def documents(days, signals):
    groups = defaultdict(list)
    for r in rows(LAB / "dated_spy/holdings.csv"):
        groups[r["accession"]].append(r)
    filings = []
    for acc, block in groups.items():
        first = block[0]
        as_of, filed = first["as_of"], first["filed"]
        compare({(r["as_of"], r["filed"]) for r in block}, {(as_of, filed)}, acc)
        if not as_of < filed <= "2024-12-31":
            raise ValueError("Chronologie des dépôts")
        # Classement indépendant par montant, la position originale tranche les égalités.
        by_size = sorted(
            block, key=lambda r: (-int(r["value_usd"]), int(r["raw_line"]))
        )
        compare([int(r["rank"]) for r in by_size], list(range(1, 11)), acc)
        names = tuple(security(r["symbol"]) for r in by_size[:7])
        compare(len(set(names)), 7, acc)
        filings.append((as_of, filed, acc, names))
    result = {}
    for i in signals:
        y, m = map(int, days[i][:7].split("-"))
        ly, lm = divmod(y * 12 + m - 1 - 18, 12)
        lower = f"{ly:04d}-{lm + 1:02d}-01"
        eligible = [x for x in filings if lower <= x[1] < days[i][:7] + "-01"]
        latest = max(x[0] for x in eligible)
        result[i] = min(x for x in eligible if x[0] == latest)
    return result


def actions(days, names):
    idx = {s: i for i, s in enumerate(days)}
    names_with_aliases = sorted(set(names) | {"FB"})
    split_rows = load(
        Path("universe/corporate_actions_dev.parquet"),
        ["symbol", "ex_date", "old_rate", "new_rate", "kind", "process_date"],
        "ex_date",
        [("symbol", "in", names_with_aliases)],
    )
    dividends = load(
        Path("universe/cash_dividends_dev.parquet"),
        ["symbol", "ex_date", "rate"],
        "ex_date",
        [("symbol", "in", [s for s in names_with_aliases if s != "SPY"])],
    )
    official = rows(HERE / "spy_distributions.csv")
    compare(len(official), 28, "détachements SPY")
    dividends.extend(official)
    events = defaultdict(dict)
    for r in split_rows:
        compare(r["kind"], "forward_splits", "type de division")
        compare(r["process_date"], r["ex_date"], "date de division")
        k, s = idx[r["ex_date"]], security(r["symbol"])
        factor = D(str(r["new_rate"])) / D(str(r["old_rate"]))
        if factor <= 1 or factor != int(factor) or s in events[k]:
            raise ValueError("Division non entière ou simultanée")
        events[k][s] = (int(factor), 0)
    for r in dividends:
        ex = r["ex_date"]
        k = idx[ex if isinstance(ex, str) else ex.date().isoformat()]
        s = security(r["symbol"])
        if s in events[k] or s not in names:
            raise ValueError("Doublon ou quantité de distribution à revoir")
        events[k][s] = (1, fixed(r["rate"], 6))
    return dict(events)


def membership(days, names):
    mapping = {s.replace("BRK.B", "BRK-B"): s for s in names if s != "SPY"}
    items = load(
        Path("dated_members/membership.parquet"),
        ["ticker", "start", "end"],
        None,
        [("ticker", "in", list(mapping))],
    )
    present = {s: set() for s in names}
    for r in items:
        lo = r["start"].date().isoformat()
        hi = r["end"].date().isoformat() if r["end"] else "9999"
        present[mapping[r["ticker"]]].update(
            i for i, d in enumerate(days) if lo <= d < hi
        )
    for s, k in present.items():
        if s != "SPY":
            compare(sorted(k), list(range(min(k), len(days))), f"absence de sortie {s}")
    return present


def quotes(days, names, clock):
    data = load(
        Path("night/auction_prices.parquet"),
        [
            "date",
            "security_id",
            "symbol",
            "close_time",
            "close_size",
            "close_price",
            "bar_close",
            "matched",
            "n_matched",
        ],
        where=[("security_id", "in", [s + "#0" for s in names])],
    )
    groups = defaultdict(dict)
    for r in data:
        d = r["date"].date().isoformat()
        s = r["security_id"].split("#")[0]
        compare(r["symbol"], symbol(s, d), d)
        if r["n_matched"] > 1:
            raise ValueError(f"Enchère concurrente {d} {s}")
        if s in groups[d]:
            raise ValueError("Enchère dupliquée")
        local = None
        if r["close_time"]:
            t = datetime.fromisoformat(r["close_time"]).astimezone(NY)
            compare(t.date().isoformat(), d, "horodatage")
            local = t.time()
        groups[d][s] = (local, r)
    q = {}
    quality = Counter(rows=len(data))
    fallback = []
    divergent = []
    for i, d in enumerate(days):
        g = groups[d]
        compare(set(g), set(names), d)
        early = {s for s, (t, _) in g.items() if t and time(13) <= t <= time(13, 30)}
        short = len(early.intersection(clock)) > len(clock) / 2
        quality["early_closes"] += int(short)
        quality["clock_disagreement"] += len(g) * int(
            short != (len(early) > len(g) / 2)
        )
        h = 13 if short else 16
        for s, (t, r) in g.items():
            right = bool(t and time(h) <= t <= time(h, 30))
            p = r["close_price"]
            size = r["close_size"]
            if right and p and p > 0 and size and size > 0:
                value = fixed(p, 4)
                quantity = fixed(size, 0)
                mark = value
                gap = p / r["bar_close"] - 1
                compare(abs(gap) <= 0.02, r["matched"], f"comparaison barre {d} {s}")
                if abs(gap) > 0.02:
                    quality["divergence_bar"] += 1
                    divergent.append((d, s, p, r["bar_close"], gap))
            else:
                if p is not None and right:
                    raise ValueError(f"Prix ou taille incorrecte {d} {s}")
                quality["missing" if p is None else "rejected_time"] += 1
                fallback.append((i, s))
                mark = fixed(r["bar_close"], 4)
                value = quantity = 0
            if mark <= 0:
                raise ValueError("Marque manquante")
            q[i, s] = (mark, value, quantity)
    print("Barres de secours", [(days[i], s) for i, s in fallback])
    print("Écarts à la barre supérieurs à 2 %", divergent)
    return q, quality, fallback


def selections(days, docs, members, q, events, fallback):
    archive = {
        r["decision"]: r
        for r in rows(LAB / "rotation_publique/results/decisions.csv.gz")
        if r["code"] == "H47" and r["period"] == "design"
    }
    logged = rows(OUT / "decisions.csv")
    compare(len(archive), 84, "choix H47")
    compare(len(logged), 84, "choix H51")
    # Une unité d'origine est représentée par un nombre croissant de titres.
    # Les multiplicateurs s'accumulent chronologiquement, sans division rétroactive.
    level = {}
    for s in members:
        factor = 1
        series = []
        for i in range(len(days)):
            factor *= events.get(i, {}).get(s, (1, 0))[0]
            series.append(q[i, s][0] * factor)
        level[s] = series
    choices = []
    previous = []
    excluded = []
    pools = []
    touched = Counter()
    for (i, (as_of, filed, acc, ordered)), row in zip(
        docs.items(), logged, strict=True
    ):
        day = days[i]
        h = archive[day]
        labels = "|".join(symbol(s, day) for s in ordered)
        compare(
            (h["accession"], h["as_of"], h["filed"], h["candidates"]),
            (acc, as_of, filed, labels),
            day + " H47",
        )
        scores = {}
        above = {}
        for s in ordered:
            if i not in members[s]:
                continue
            path = level[s][i - 199 : i + 1]
            compare(len(path), 200, "préchauffage")
            for j, ticker in fallback:
                if ticker == s and i - 199 <= j <= i:
                    touched[days[j], s] += 1
            scores[s] = round(D(path[-1] - path[73]) / D(path[73]), 10)
            above[s] = round(D(200 * path[-1] - sum(path)) / D(sum(path)), 10) > 0
        passed = tuple(s for s in scores if scores[s] > 0 and above[s])

        def pick(omit=(), scores=scores, passed=passed):
            best = max((s for s in scores if s not in omit), key=scores.get, default="")
            return best if best in passed else ""

        chosen = pick()
        alternative = pick({"NVDA", "TSLA"})
        prior = security(h["selected"])
        checks = {
            "decision": day,
            "as_of": as_of,
            "filed": filed,
            "accession": acc,
            "candidates": labels,
            "eligible": "|".join(symbol(s, day) for s in scores),
            "scores": "|".join(f"{r:.10f}" for r in scores.values()),
            "above": "|".join(str(int(v)) for v in above.values()),
            "passes": "|".join(symbol(s, day) for s in passed),
            "choice": symbol(chosen, day),
            "h47": symbol(prior, day),
            "without": symbol(alternative, day),
        }
        compare(row, checks, day)
        choices.append(chosen)
        previous.append(prior)
        excluded.append(alternative)
        pools.append((tuple(scores), passed))
    print(
        "Cibles communes H47/H51",
        sum(a == b for a, b in zip(choices, previous, strict=True)),
    )
    print("Activité", Counter(choices))
    print(
        "Dépôts et scores",
        len({d[2] for d in docs.values()}),
        sum(len(p[0]) for p in pools),
    )
    print("Fenêtres touchées par les barres", touched)
    return choices, previous, excluded, pools


def rounded(numerator, denominator):
    whole, rem = divmod(numerator, denominator)
    return whole + int(2 * rem >= denominator)


def evaluate(days, signals, targets, events, q, case, verbose):
    """Calcul scalaire par événements. Les intervalles entre signaux dépassent cinq séances."""
    start = signals[0] - 1
    end = len(days) - 1
    rate, extra = (10, 500) if case == "expensive" else (5, 0)
    offset = 2 if case == "delay" else 1
    trigger = {s + offset: (s, k) for s, k in zip(signals, targets, strict=True)}
    trigger[end] = (None, "")
    if verbose:
        dates = range(start, end + 1)
    else:
        dates = sorted(
            {i for i in events if i > start}
            | set(trigger)
            | {i + 3 for i in trigger if i < end}
        )
    balance = 1_000_000
    paid = received = filled = rejected = shares = 0
    position = ""
    orders = []
    daily = []
    for i in dates:
        factor, dividend = events.get(i, {}).get(position, (1, 0))
        distribution = rounded(shares * dividend, 10000) if case != "no_income" else 0
        received += distribution
        shares *= factor
        if i in trigger:
            signal, target = trigger[i]
            if target != position:
                sell = bool(position)
                key = position if sell else target
                _, price, size = q[i, key]
                last = q[i - 1, key][0]
                cap = 0 if sell else last * 21 // 2000
                count = shares if sell else balance // cap
                # Commencer à la capacité hors frais puis réduire jusqu'à solvabilité.
                if not sell:
                    while (
                        count
                        and count * cap + extra - (-(count * cap * rate) // 10000)
                        > balance
                    ):
                        count -= 1
                status = "filled"
                if not sell and events.get(i, {}).get(key, (1, 0))[0] != 1:
                    status = "split"
                elif not count:
                    status = "quantity"
                elif not price:
                    status = "missing"
                elif count > size:
                    status = "size"
                elif not sell and 100 * cap <= price:
                    status = "limit"
                fee = flow = 0
                if status == "filled":
                    amount = rounded(price * count, 100)
                    fee = extra - (-(rate * amount) // 10000)
                    flow = (amount if sell else -amount) - fee
                    filled += 1
                    if sell:
                        shares = 0
                        position = ""
                        if target:
                            trigger[i + 3] = (signal, target)
                    else:
                        shares = count
                        position = target
                else:
                    rejected += 1
                if verbose:
                    orders.append(
                        (
                            days[signal] if signal is not None else "",
                            days[i - 1],
                            days[i],
                            "sale" if sell else "buy",
                            symbol(target, days[i]),
                            symbol(key, days[i]),
                            balance,
                            last,
                            cap,
                            count,
                            price,
                            size,
                            fee,
                            flow,
                            status,
                        )
                    )
                balance += flow
                paid += fee
                if balance < 0:
                    raise ValueError(f"{case} découvert le {days[i]}")
        if verbose or i == end:
            mark = q[i, position][0] if position else 0
            net = balance + received + rounded(shares * mark, 100)
            if verbose:
                daily.append(
                    (
                        days[i],
                        symbol(position, days[i]),
                        shares,
                        mark,
                        balance,
                        distribution,
                        received,
                        factor,
                        paid,
                        net,
                    )
                )
    return (net, filled, rejected, paid, received), daily, orders


def risk(dates, wealth):
    peak = 0
    worst = (0, 0, 0)
    for i, level in enumerate(wealth):
        if level > wealth[peak]:
            peak = i
        decline = level / wealth[peak] - 1
        if decline < worst[0]:
            worst = (decline, peak, i)
    drawdown, high, low = worst
    recovery = next(
        (dates[k] for k in range(low + 1, len(dates)) if wealth[k] >= wealth[high]), ""
    )
    return drawdown, dates[high], wealth[high], dates[low], wealth[low], recovery


def pivots(dates, wealth, bench):
    print("Baisse H51", risk(dates, wealth))
    print("Baisse indice", risk(dates, bench))
    pair = list(zip(wealth, bench, strict=True))
    for label, metric in [
        ("Écart en dollars", [x - y for x, y in pair]),
        ("Écart relatif", [x / y - 1 for x, y in pair]),
    ]:
        for value in (min(metric), max(metric)):
            i = metric.index(value)
            print(label, dates[i], value, pair[i])
    last = max(i for i, (x, y) in enumerate(pair) if x <= y)
    print("Dernière séance sans avance", dates[last], dates[last + 1])
    print("Plus haut H51", dates[wealth.index(max(wealth))], max(wealth))
    print("Fin moins plus haut", wealth[-1] / max(wealth) - 1)


def deterministic(days, signals, bench, targets, events, q, fallback):
    balances = {r["case"]: r for r in rows(OUT / "accounts.csv")}
    tape = rows(OUT / "daily.csv.gz")
    ledger = rows(OUT / "orders.csv")
    months = rows(OUT / "monthly.csv")
    compare(set(balances), set(targets), "liste des comptes")
    compare((len(tape), len(months)), (7 * 1762, 7 * 85), "journaux")
    order_count = 0
    dates = days[signals[0] - 1 :]
    ref = bench[signals[0] - 1 :]
    worst_cash = 0
    worst_bench = 0
    for case, choices in targets.items():
        sig = signals[:1] if case == "spy" else signals
        summary, history, orders = evaluate(days, sig, choices, events, q, case, True)
        logged = [r for r in tape if r["case"] == case]
        entries = [
            r for r in ledger if r["case"] == ("base" if case == "no_income" else case)
        ]
        if case != "no_income":
            order_count += len(entries)
        compare(len(entries), len(orders), case)
        for actual, record in zip(orders, entries, strict=True):
            stored = tuple(v for k, v in record.items() if k != "case")
            compare(tuple(map(str, actual)), stored, case + " " + record["date"])
        nav = []
        held_fallback = []
        for j, (actual, record, b) in enumerate(zip(history, logged, ref, strict=True)):
            stored = tuple(
                v for k, v in record.items() if k not in ("case", "benchmark")
            )
            compare(tuple(map(str, actual)), stored, case + " " + record["date"])
            close(b, record["benchmark"], case + " indice quotidien")
            worst_cash = max(worst_cash, abs(actual[-1] - int(record["net"])))
            worst_bench = max(worst_bench, abs(b - float(record["benchmark"])))
            nav.append(actual[-1] / 100)
            if (j + signals[0] - 1, security(actual[1])) in fallback:
                held_fallback.append((actual[0], actual[1]))
        month_end = {d[:7]: k for k, d in enumerate(dates)}
        for (m, j), r in zip(
            month_end.items(), [x for x in months if x["case"] == case], strict=True
        ):
            compare(
                (m, history[j][-1]), (r["month"], fixed(r["net"], 2)), case + " mois"
            )
            close(ref[j], r["benchmark"], case + " indice mensuel")
        year_end = [j for m, j in month_end.items() if m.endswith("-12")]
        wins = [
            dates[k][:4]
            for j, k in pairwise(year_end)
            if nav[k] * ref[j] > nav[j] * ref[k]
        ]
        r = balances[case]
        compare(
            summary,
            (
                fixed(r["net"], 2),
                int(r["orders"]),
                int(r["failed"]),
                fixed(r["fees"], 2),
                fixed(r["income"], 2),
            ),
            case + " solde et décomptes",
        )
        compare(
            int(r["exposed"]), sum(bool(x[2]) for x in history), case + " exposition"
        )
        compare(int(r["remaining"]), history[-1][2], case + " liquidation")
        compare(len(wins), int(r["years_ahead"]), case + " années gagnées")
        close(ref[-1], r["index"], case + " indice")
        close((nav[-1] / nav[0]) ** (1 / 7) - 1, r["cagr"], case + " rendement composé")
        close(risk(dates, nav)[0], r["drawdown"], case + " baisse")
        close(risk(dates, ref)[0], r["index_drawdown"], case + " baisse de l'indice")
        print(case, summary, wins, "barres en portefeuille", held_fallback)
        if case == "base":
            pivots(dates, nav, ref)
            base = summary[0]
            print("Divisions détenues", [x for x in history if x[7] != 1])
            payments = [x for x in history if x[5]]
            print("Distributions", len(payments), payments[0], payments[-1])
            print(
                "Achat le plus proche de la limite",
                min(
                    (1 - x[10] / (100 * x[8]), x[2], x[5])
                    for x in orders
                    if x[3] == "buy"
                ),
            )
            print(
                "Plus grande part de l'enchère",
                max((x[9] / x[11], x[2], x[5]) for x in orders),
            )
        elif case == "spy":
            print("Après achat de SPY", next(x for x in history if x[2] > 0))
    compare(order_count, len(ledger), "total des ordres")
    print(
        "Journaux",
        len(tape),
        len(months),
        order_count,
        "écarts maximaux",
        worst_cash,
        worst_bench,
    )
    return base


def controls(days, signals, events, q, pools, choices, benchmark, base):
    bank = rows(OUT / "random.csv.gz")
    compare(len(bank), 20000, "témoins")
    summaries = {r["case"]: r for r in rows(OUT / "controls.csv")}
    rng = np.random.Generator(np.random.PCG64(5101))
    for kind in ("draw", "activity"):
        columns = []
        for (all_names, passed), chosen in zip(pools, choices, strict=True):
            if kind == "draw":
                columns.append(
                    tuple(s if s in passed else "" for s in all_names) or ("",)
                )
            else:
                columns.append(passed if chosen else ("",))
        levels = []
        orders = []
        uniforms = rng.random(840000).reshape(-1, 84)
        saved = [r for r in bank if r["case"] == kind]
        for j, (u, record) in enumerate(zip(uniforms, saved, strict=True), start=1):
            compare(int(record["path"]), j, kind)
            targets = [
                options[int(v * len(options))]
                for options, v in zip(columns, u, strict=True)
            ]
            totals, _, _ = evaluate(days, signals, targets, events, q, kind, False)
            expected = (
                fixed(record["net"], 2),
                int(record["orders"]),
                int(record["failed"]),
                fixed(record["fees"], 2),
                fixed(record["income"], 2),
            )
            compare(totals, expected, f"{kind} compte {j}")
            levels.append(totals[0])
            orders.append(totals[1])
        quantiles = statistics.quantiles(levels, n=20, method="inclusive")
        r = summaries[kind]
        for field, k in (("low", 0), ("median", 9), ("high", 18)):
            close(quantiles[k] / 100, r[field], kind + " " + field)
        compare(int(r["n"]), len(levels), kind + " effectif")
        compare(
            int(r["ahead_account"]), sum(x > base for x in levels), kind + " devant H51"
        )
        compare(
            int(r["ahead_index"]),
            sum(x / 100 > benchmark for x in levels),
            kind + " devant indice",
        )
        close(statistics.median(orders), r["orders_median"], kind + " ordres")
        print(
            kind,
            len(levels),
            "devant H51",
            r["ahead_account"],
            "ex æquo",
            levels.count(base),
            "devant indice",
            r["ahead_index"],
        )


def main():
    fingerprints()
    days, signals, bench = calendar()
    docs = documents(days, signals)
    names = {s for d in docs.values() for s in d[-1]} | {"SPY"}
    clock = set(docs[signals[0]][-1]) | {"SPY"}
    events = actions(days, names)
    members = membership(days, names)
    q, quality, fallback = quotes(days, names, clock)
    for i, actions_on_day in events.items():
        for s, (factor, payout) in actions_on_day.items():
            quality["splits"] += int(factor > 1)
            if payout and i >= signals[0]:
                quality["dividends_spy" if s == "SPY" else "dividends_stocks"] += 1
    compare(
        quality, Counter(json.loads((OUT / "coverage.json").read_text())), "couverture"
    )
    choices, previous, excluded, pools = selections(
        days, docs, members, q, events, fallback
    )
    targets = {
        "base": choices,
        "no_income": choices,
        "spy": ["SPY"],
        "h47": previous,
        "expensive": choices,
        "delay": choices,
        "without": excluded,
    }
    base = deterministic(days, signals, bench, targets, events, q, fallback)
    controls(days, signals, events, q, pools, choices, bench[-1], base)
    print("H51 réconcilié")


if __name__ == "__main__":
    main()
