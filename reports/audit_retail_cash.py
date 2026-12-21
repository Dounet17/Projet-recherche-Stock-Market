"""Contrôle H51 des règlements et des dividendes. Aucun signal ou cours futur simulé."""

import argparse
import csv
import gzip
import hashlib
import io
import json
from bisect import bisect_right
from collections import Counter, defaultdict
from datetime import date
from decimal import ROUND_CEILING, ROUND_HALF_UP, Decimal
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "reports/lab_2026-11"
HERE = LAB / "controle_2026-12-21/reglements"
STUDY = LAB / "retail"
DATA = STUDY / "results"
START, END, CHANGE = "2017-12-29", "2024-12-31", "2024-05-28"
AUCTION = ROOT / "data/night/auction_prices.parquet"
DIVS = ROOT / "data/universe/cash_dividends_dev.parquet"
SPY = STUDY / "spy_distributions.csv"
CASES = ("base", "delay", "expensive", "h47", "without", "spy", "no_income")


def check(ok, *args):
    if not ok:
        raise ValueError(*args)


def read(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def verify_archives():
    manifest = json.loads((DATA / "manifest.json").read_text())
    for path in (DATA / "orders.csv", DATA / "daily.csv.gz", AUCTION, DIVS, SPY):
        expected = (
            manifest["outputs"][path.name]
            if path.parent == DATA
            else manifest["inputs"][str(path.relative_to(ROOT))]
        )
        with path.open("rb") as stream:
            check(
                hashlib.file_digest(stream, "sha256").hexdigest() == expected,
                "Empreinte",
                path,
            )


def commercial(day):
    """Séance cotée pouvant être comptée pour le règlement entre 2018 et 2024."""
    d = date.fromisoformat(day)
    if d.weekday() > 4:
        return False
    if d.month == 10 and d.weekday() == 0 and 8 <= d.day <= 14:
        return False
    if d.month == 11 and (d.day == 11 or (d.day == 12 and d.weekday() == 0)):
        return False
    return not (
        d.month == 6
        and d.year >= 2022
        and (d.day == 19 or d.day == 20 and d.weekday() == 0)
    )


def due(day, settlement_days):
    """La dernière vente reste à recevoir. Aucune séance ajoutée à l’échantillon."""
    i = bisect_right(settlement_days, day) + int(day < CHANGE)
    return settlement_days[i] if i < len(settlement_days) else None


def half_up(value):
    return int(value.to_integral_value(rounding=ROUND_HALF_UP))


def fee(amount_cents, expensive):
    rate = Decimal("0.001" if expensive else "0.0005")
    return int((rate * amount_cents).to_integral_value(rounding=ROUND_CEILING)) + (
        500 if expensive else 0
    )


def dividends(names):
    """Taux du cache pour chaque détachement, date de paiement corroborée pour tout droit."""
    rows = pd.read_parquet(
        DIVS,
        columns=["symbol", "ex_date", "rate", "payable_date"],
        filters=[
            ("symbol", "in", sorted(names - {"SPY"})),
            ("ex_date", ">", pd.Timestamp(START)),
            ("ex_date", "<=", pd.Timestamp(END)),
        ],
    )
    rights = {}
    for symbol, ex, rate, paid in rows.itertuples(index=False, name=None):
        key = symbol, ex.date().isoformat()
        check(key not in rights and rate > 0, "Dividende ambigu", key)
        rights[key] = Decimal(str(rate)), "" if pd.isna(paid) else str(paid)[:10]
    evidence = set()
    for row in read(HERE / "annonces.csv") + read(SPY):
        key = row["symbol"], row["ex_date"]
        rate, paid = Decimal(row["rate"]), row["payable_date"]
        check(
            key not in evidence
            and paid >= key[1]
            and row["source"].startswith("https://"),
            "Annonce",
            key,
        )
        evidence.add(key)
        if key[0] != "SPY":
            cached, payment = rights[key]
            check(
                cached == rate and payment in ("", paid),
                "Date ou taux",
                key,
                cached,
                payment,
            )
        rights[key] = rate, paid
    check(len(evidence) == 44, "Périmètre des annonces")
    return rights, evidence


def auctions(orders):
    """Seul le symbole de l’époque et la date servent à retrouver l’enchère."""
    keys = {(r["symbol"], r["date"]) for r in orders}
    raw = pd.read_parquet(
        AUCTION,
        columns=[
            "symbol",
            "date",
            "security_id",
            "close_price",
            "close_size",
            "close_exchange",
            "close_time",
        ],
        filters=[
            ("symbol", "in", sorted({k[0] for k in keys})),
            ("date", "in", [pd.Timestamp(d) for d in sorted({k[1] for k in keys})]),
        ],
    )
    out = {}
    for symbol, day, sid, price, size, exchange, utc in raw.itertuples(
        index=False, name=None
    ):
        key = symbol, day.date().isoformat()
        if key not in keys:
            continue
        check(
            key not in out and sid == ("META" if symbol == "FB" else symbol) + "#0",
            "Identité",
            key,
        )
        local = pd.Timestamp(utc).tz_convert("America/New_York")
        check(
            local.date() == day.date() and local.hour == 16 and local.minute < 30,
            "Séance",
            key,
        )
        check(size > 0 and size == int(size), "Taille", key)
        out[key] = Decimal(str(price)), int(size), exchange, local.isoformat()
    check(out.keys() == keys, "Enchère absente")
    return out


def transaction(r, auction, free, held, shares, previous):
    symbol, day = r["symbol"], r["date"]
    price, size, exchange, time = auction
    qty, last, limit = int(r["quantity"]), int(r["last"]), int(r["limit"])
    purchase = r["side"] == "buy"
    expensive = r["case"] == "expensive"
    check(
        r["prepared"] == previous and (not r["signal"] or r["signal"] <= previous),
        "Préparation",
        day,
    )
    check(
        int(r["budget"]) == free and 0 < qty <= size and int(r["size"]) == size,
        "Budget ou volume",
        day,
    )
    check(
        int(r["price"]) == price * 10000 and r["outcome"] == "filled",
        "Prix exécuté",
        day,
    )
    gross = half_up(price * qty * 100)
    charge = fee(gross, expensive)
    flow = (-gross if purchase else gross) - charge
    check(int(r["flow"]) == flow and int(r["fee"]) == charge, "Frais ou mouvement", day)
    reserve = difference = ""
    if purchase:
        check(not held and not shares and limit == last * 105 // 10000, "Limite", day)
        reserve = free - qty * limit - fee(qty * limit, expensive)
        check(
            0 <= reserve
            and (qty + 1) * limit + fee((qty + 1) * limit, expensive) > free,
            "Quantité",
            day,
        )
        check(
            price * 100 < limit and -flow <= free,
            "Achat non finançable au plafond",
            day,
        )
        difference = format((1 - price * 100 / limit) * 100, ".8f")
    else:
        check(
            r["side"] == "sale" and symbol == held and qty == shares and not limit,
            "Position",
            day,
        )
    return {
        "cas": r["case"],
        "execution": day,
        "sens": r["side"],
        "symbole": symbol,
        "quantite": qty,
        "prix_usd": str(price),
        "place": exchange,
        "horodatage_ny": time,
        "volume": size,
        "part_pct": format(Decimal(qty * 100) / size, ".8f"),
        "preparation": previous,
        "solde_centimes": free,
        "marge_limite_centimes": reserve,
        "ecart_limite_pct": difference,
        "frais_centimes": charge,
        "mouvement_centimes": flow,
    }


def reconcile(case, rows, orders, quotes, rates, banking):
    """Deux comptes séparés. Les dividendes, y compris payés, ne financent aucun achat."""
    cash, received, expenses, shares, held = 1_000_000, 0, 0, 0, ""
    proceeds, payouts = Counter(), Counter()
    trades, income = [], []
    previous = last_sale = ""
    for record in rows:
        day = record["date"]
        cash += proceeds.pop(day, 0)
        received += payouts.pop(day, 0)
        amount = 0
        if case != "no_income" and (held, day) in rates:
            rate, pay = rates[held, day]
            check(pay > day and shares, "Paiement sans date ou titre", day)
            amount = half_up(shares * rate * 100)
            payouts[pay] += amount
            income.append(
                {
                    "cas": case,
                    "symbole": held,
                    "detachement": day,
                    "quantite_veille": shares,
                    "taux_usd": str(rate),
                    "droit_centimes": amount,
                    "paiement_prevu": pay,
                    "date_echue_fin": int(pay <= END),
                }
            )
        factor = 10 if held == "NVDA" and day == "2024-06-10" else 1
        check(factor == int(record["factor"]), "Division pendant détention", day)
        shares *= factor
        if day in orders:
            r = orders[day]
            check(not proceeds, "Une vente reste en attente", case, day)
            order = transaction(
                r, quotes[r["symbol"], day], cash, held, shares, previous
            )
            flow = order["mouvement_centimes"]
            expenses += order["frais_centimes"]
            settlement = due(day, banking)
            check(settlement or day == END, "Règlement hors période inattendu")
            order.update(
                reglement_estime=settlement or "après période", vente_reglee_depuis=""
            )
            if flow < 0:
                if last_sale:
                    check(
                        last_sale <= previous,
                        "Vente non réglée à la préparation",
                        day,
                        last_sale,
                    )
                    order["vente_reglee_depuis"] = last_sale
                cash += flow
                held, shares = r["symbol"], order["quantite"]
            else:
                last_sale = settlement
                proceeds[settlement] += flow
                held, shares = "", 0
            trades.append(order)
        value = half_up(Decimal(record["mark"]) * shares / 100)
        actual = (
            held,
            shares,
            cash + sum(proceeds.values()),
            expenses,
            amount,
            received + sum(payouts.values()),
        )
        expected = (
            record["symbol"],
            *(
                int(record[k])
                for k in ("shares", "cash", "fees", "distribution", "income")
            ),
        )
        check(
            cash >= 0 and expected == actual,
            "Incohérence du livre",
            day,
            expected,
            actual,
        )
        check(
            int(record["net"]) == actual[2] + actual[5] + value, "Actif économique", day
        )
        previous = day
    check(
        not held and len(trades) == len(orders) and set(proceeds) == {None},
        "Fin de compte",
        case,
    )
    statement = {
        "cas": case,
        "ordres": len(trades),
        "droits": len(income),
        "achats_apres_vente": sum(bool(t["vente_reglee_depuis"]) for t in trades),
        "solde_hors_dividendes": cash,
        "vente_a_recevoir": sum(proceeds.values()),
        "dividendes_echus": received,
        "dividendes_a_recevoir": sum(payouts.values()),
        "valeur_centimes": int(rows[-1]["net"]),
    }
    return trades, income, statement


def audit():
    verify_archives()
    all_orders = read(DATA / "orders.csv")
    quotes = auctions(all_orders)
    rights, evidence = dividends({r["symbol"] for r in all_orders})
    orders, daily = defaultdict(dict), defaultdict(list)
    for row in all_orders:
        case, day = row["case"], row["date"]
        check(day not in orders[case], "Ordre double", case, day)
        orders[case][day] = row
    for row in read(DATA / "daily.csv.gz"):
        daily[row["case"]].append(row)
    days = [r["date"] for r in daily["base"]]
    check(
        set(CASES) == daily.keys() and set(CASES) - {"no_income"} == orders.keys(),
        "Cas",
    )
    check(
        sorted(set(days)) == days
        and len(days) == 1762
        and (days[0], days[-1]) == (START, END),
        "Dates",
    )
    banking = [d for d in days if commercial(d)]
    deals, distributions, balances = [], [], []
    for case in CASES:
        check(days == [r["date"] for r in daily[case]], "Séances", case)
        trades, incomes, statement = reconcile(
            case,
            daily[case],
            orders["base" if case == "no_income" else case],
            quotes,
            rights,
            banking,
        )
        if case != "no_income":
            deals.extend(trades)
        distributions.extend(incomes)
        balances.append(statement)
    check(len(deals) == len(all_orders) == 274, "Nombre d’ordres")
    check(
        {(x["symbole"], x["detachement"]) for x in distributions} == evidence,
        "Pièces manquantes",
    )
    return {"ordres.csv": deals, "droits.csv": distributions, "soldes.csv": balances}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--publier",
        action="store_true",
        help="Écrit les trois rapprochements de l’audit",
    )
    args = parser.parse_args()
    for name, rows in audit().items():
        buf = io.StringIO()
        out = csv.DictWriter(buf, fieldnames=rows[0], lineterminator="\n")
        out.writeheader()
        out.writerows(rows)
        path = HERE / name
        content = buf.getvalue().encode()
        if args.publier:
            path.write_bytes(content)
        check(path.read_bytes() == content, "Écart avec la publication", name)
        print(name, len(rows))


if __name__ == "__main__":
    main()
