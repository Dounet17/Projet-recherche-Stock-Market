"""Reconstituer les seules instructions publiées de H51 sans lire les comptes.

Le processus enfant lit les pièces dans l'ordre des séances. Le parent ne
consulte les journaux qu'après sa fin. Les deux calendriers restent inchangés.
Aucun calcul de rendement, nouvel ordre ou fichier de résultats.
"""

import argparse
import csv
import gzip
import json
import os
import subprocess
import sys
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from unittest.mock import patch

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import verify_retail_prefix as raw
from verify_retail_prefix import canonical, check, iso

ARCHIVES = {raw.ACTIONS, raw.FRENCH, raw.RAW, raw.MEMBERS}
METADATA = {raw.SPY / "filings.csv", raw.SPY / "holdings.csv"}
CASES = ("base", "delay")


class Fence:
    """Filtrer les chemins Python et vérifier aussi les données renvoyées par Arrow."""

    def __init__(self):
        self.now = None
        self.file = None
        self.read = raw.subset
        self.count = 0

    def guard(self, event, args):
        if event == "socket.connect":
            raise PermissionError("Pièces locales uniquement")
        if event != "open" or isinstance(args[0], int):
            return
        path = Path(os.path.abspath(os.fsdecode(args[0])))
        if not path.is_relative_to(raw.ROOT):
            return
        if args[2] & (os.O_CREAT | os.O_WRONLY | os.O_RDWR | os.O_TRUNC | os.O_APPEND):
            raise PermissionError("Écriture interdite")
        if path.is_relative_to(Path(sys.prefix) / "lib"):
            return
        if path not in METADATA | ARCHIVES and path != self.file:
            raise PermissionError("Lecture hors pièces autorisées " + str(path))

    def advance(self, day):
        check(
            (self.now is None or day > self.now) and day <= raw.LAST,
            "ordre des séances",
        )
        self.now = day

    def subset(self, path, fields, condition):
        check(path in ARCHIVES, "fichier Arrow non autorisé")
        if path == raw.FRENCH:
            check(fields == ["date"] and self.now is None, "calendrier seul")
        elif path == raw.MEMBERS:
            check(fields == ["ticker"] and self.now is not None, "identifiants seuls")
        else:
            check(self.now is not None, "aucune séance")
        frame = self.read(path, fields, condition)
        if path == raw.RAW:
            check(frame.date.le(self.now).all(), "prix futur")
        if path == raw.ACTIONS:
            for field in ("process_date", "ex_date"):
                check(frame[field].le(iso(self.now)).all(), "division future")
        self.count += 1
        return frame

    def decision(self, days):
        check(len(days) == 200 and days[-1] == self.now, "fenêtre du signal")
        doc = raw.document(self.now.to_period("M").start_time)
        check(doc.filed < iso(self.now)[:7] + "-01", "date du document")
        self.file = raw.ROOT / "data/dated_spy" / (doc.accession + ".txt")
        try:
            group = raw.securities(doc)
        finally:
            self.file = None
        fields, _, _ = raw.signal(days, group)
        fields.update(as_of=doc.as_of, filed=doc.filed, accession=doc.accession)
        return fields


def symbol(asset, day):
    return raw.sec.symbol(asset, iso(day))


@lru_cache(maxsize=4)
def close_price(asset, day):
    data, bars = raw.prices((asset,), [day])
    check(not bars, iso(day), asset, "absence d'enchère dans la chronologie existante")
    price, size = data[asset, day]
    return int(price * 10000), size


def instruction(stock, cash, shares, goal, last):
    """Ici ni date d'exécution ni prix d'achat ou de vente futurs."""
    check(
        stock != goal and bool(stock) == bool(shares) and cash >= 0 and last > 0,
        "position",
    )
    if stock:
        return "sale", shares, 0
    limit = last * 105 // 10000
    check(limit > 0, "plafond")

    def total(n):
        return n * limit + (n * limit + 1999) // 2000

    qty = cash // limit
    while qty > 0 and total(qty) > cash:
        qty -= 1
    check(qty > 0 and total(qty) <= cash < total(qty + 1), "quantité non finançable")
    return "buy", qty, limit


def settle(ticket, price, volume):
    """Lecture de l'enchère de l'instruction déjà figée."""
    qty = ticket["quantity"]
    buy = ticket["side"] == "buy"
    check(0 < qty <= volume and price > 0, "volume ou prix non exploitable")
    check(not buy or price < ticket["limit"] * 100, "prix hors limite")
    gross = (qty * price + 50) // 100
    fee = (gross + 1999) // 2000
    flow = (-gross if buy else gross) - fee
    check(ticket["budget"] + flow >= 0, "découvert")
    return {
        "price": price,
        "size": volume,
        "fee": fee,
        "flow": flow,
        "outcome": "filled",
    }


@dataclass
class Book:
    case: str
    cash: int = 1000000
    shares: int = 0
    stock: str = ""
    fees: int = 0
    processed: object = None
    order: dict | None = None
    prepare_on: int = -1
    signal: str = ""
    goal: str = ""
    splits: int = 0

    def adjust(self, day):
        if self.stock and self.processed is not None and self.processed < day:
            factors = raw.factors((self.stock,), self.processed, day)
            for (asset, when), factor in sorted(factors.items()):
                check(
                    asset == self.stock
                    and self.processed < when <= day
                    and not self.order,
                    "division entre ordre et enchère",
                )
                self.shares *= factor
                self.splits += 1
        self.processed = day

    def schedule(self, step, date, goal, terminal):
        check(not self.order and self.prepare_on < 0, "ordre précédent en attente")
        self.signal = "" if terminal else date
        self.goal = goal
        if goal != self.stock:
            self.prepare_on = step + int(not terminal and self.case == "delay")

    def prepare(self, step, day):
        check(self.order is None and self.prepare_on == step, "préparation")
        asset = self.stock or self.goal
        last, _ = close_price(asset, day)
        side, n, cap = instruction(self.stock, self.cash, self.shares, self.goal, last)
        self.order = {
            "case": self.case,
            "signal": self.signal,
            "prepared": iso(day),
            "side": side,
            "goal": symbol(self.goal, day),
            "symbol": symbol(asset, day),
            "budget": self.cash,
            "last": last,
            "limit": cap,
            "quantity": n,
        }
        self.prepare_on = -1
        # Aucun horodatage ni prix d'exécution à ce stade.

    def observe(self, step, day):
        ticket = self.order
        check(
            ticket is not None
            and ticket["prepared"] < iso(day)
            and self.cash == ticket["budget"],
            "ordre antérieur",
        )
        asset = self.stock or self.goal
        check(symbol(asset, day) == ticket["symbol"], "changement de symbole inattendu")
        result = settle(ticket, *close_price(asset, day))
        self.cash += result["flow"]
        self.fees += result["fee"]
        if self.stock:
            self.shares = 0
            self.stock = ""
            if self.goal:
                self.prepare_on = step + 2
        else:
            self.shares = ticket["quantity"]
            self.stock = asset
        self.order = None
        return {**ticket, "date": iso(day), **result}

    def state(self, day):
        return {
            "case": self.case,
            "date": iso(day),
            "symbol": symbol(self.stock, day),
            "shares": self.shares,
            "cash": self.cash,
            "fees": self.fees,
        }


def stream(fence):
    days = raw.calendar()
    start = days.get_loc(pd.Timestamp("2017-12-29"))
    books = [Book(key) for key in CASES]
    states = []
    orders = []
    decisions = []
    for step in range(start, len(days)):
        day = days[step]
        fence.advance(day)
        first = step > start and days[step - 1].month != day.month
        terminal = iso(day) == "2024-12-30"
        if first:
            decision = fence.decision(days[step - 199 : step + 1])
            decisions.append(decision)
        for book in books:
            if not (
                first or terminal or book.order or step in (start, book.prepare_on)
            ):
                continue
            book.adjust(day)
            if book.order:
                orders.append(book.observe(step, day))
            if first or terminal:
                target = "" if terminal else canonical(decision["choice"])
                book.schedule(step, iso(day), target, terminal)
            if book.prepare_on == step:
                book.prepare(step, day)
            states.append(book.state(day))
    check(len(decisions) == 84 and len(orders) == 108, "séquence incomplète")
    for book in books:
        check(
            not book.stock
            and book.order is None
            and book.prepare_on == -1
            and book.splits == 1,
            book.case,
            "fin d'archive",
        )
    return {
        "decisions": decisions,
        "orders": orders,
        "states": states,
        "reads": fence.count,
    }


def child():
    raw.pa.set_cpu_count(1)
    raw.pa.set_io_thread_count(1)
    fence = Fence()
    sys.addaudithook(fence.guard)
    with patch.object(raw, "subset", fence.subset):
        print(json.dumps(stream(fence), allow_nan=False))


def compare(rows, archive, keys):
    """Confronter chaque champ et refuser les omissions et doublons."""

    def identify(r):
        return tuple(r[k] for k in keys)

    lookup = {identify(r): r for r in archive}
    check(len(lookup) == len(archive) == len(rows), "effectif, doublon")
    for expected in rows:
        key = identify(expected)
        record = lookup.pop(key, None)
        check(record is not None, "absent", key)
        for k, v in expected.items():
            check(k in record and str(record[k]) == str(v), key, k)
    check(not lookup, "lignes ignorées")


def negative_controls(rows, archive, keys, fields):
    # Une seule donnée corrompue à la fois, sans recalculer la moindre transaction.
    lookup = {tuple(r[k] for k in keys): r for r in archive}
    count = 0
    for target in rows:
        actual = lookup[tuple(target[k] for k in keys)]
        for field in fields:
            wrong = actual.copy()
            if field in {
                "cash",
                "shares",
                "fees",
                "quantity",
                "price",
                "limit",
                "size",
                "budget",
                "last",
                "fee",
                "flow",
            }:
                wrong[field] = str(int(wrong[field]) + 1)
            elif field == "filed":
                wrong[field] = target["decision"][:7] + "-01"
            elif field == "prepared":
                wrong[field] = target["date"]
            elif field == "choice":
                wrong[field] = "SPY"
            else:
                raise ValueError(field)
            try:
                compare([target], [wrong], keys)
            except ValueError as exc:
                if not str(exc).endswith(" " + field):
                    raise
                count += 1
            else:
                raise ArithmeticError("Mutation ignorée " + field)
    return count


def verify():
    child_run = subprocess.run(
        [sys.executable, "-IB", str(Path(__file__).resolve()), "--sans-journal"],
        stdout=subprocess.PIPE,
        check=True,
    )
    trace = json.loads(child_run.stdout)
    # Le processus qui détermine les soldes et ordres a déjà terminé.
    raw.fingerprints()
    with (raw.OUT / "decisions.csv").open() as f:
        choices = list(csv.DictReader(f))
    with (raw.OUT / "orders.csv").open() as f:
        orders = [r for r in csv.DictReader(f) if r["case"] in CASES]
    ids = {(r["case"], r["date"]) for r in trace["states"]}
    with gzip.open(raw.OUT / "daily.csv.gz", "rt") as f:
        states = [r for r in csv.DictReader(f) if (r["case"], r["date"]) in ids]
    for key, archive, fields in [
        ("decisions", choices, ("filed", "choice")),
        (
            "orders",
            orders,
            (
                "prepared",
                "budget",
                "last",
                "limit",
                "quantity",
                "price",
                "size",
                "fee",
                "flow",
            ),
        ),
        ("states", states, ("shares", "cash", "fees")),
    ]:
        keys = ("decision",) if key == "decisions" else ("case", "date")
        compare(trace[key], archive, keys)
        detected = negative_controls(trace[key], archive, keys, fields)
        check(detected == len(archive) * len(fields), key, "contrôles")
        print(key, len(archive), "altérations détectées", detected)
    print("Lectures Arrow bornées", trace["reads"])
    for case in CASES:
        case_states = [r for r in states if r["case"] == case]
        print(case, len(case_states), "positions validées")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sans-journal", action="store_true", help=argparse.SUPPRESS)
    if parser.parse_args().sans_journal:
        child()
    else:
        verify()
