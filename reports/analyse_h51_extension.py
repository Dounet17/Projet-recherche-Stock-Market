"""Décrire l'archive de H51. Aucune hypothèse ni simulation supplémentaire.

L'attribution reprend la même identité comptable que l'étude d'origine.
L'option --write alimente uniquement les tableaux dérivés et le bloc de
données de la page autonome. Sans option, vérifier sans modifier les fichiers.
"""

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import attribute_retail

DEST = attribute_retail.LAB / "retail/extension_2026-12-21"
ARCH = DEST / "results"
PAGE = DEST / "lecture.html"
MARKER = re.compile(
    r'(<script type="application/json" id="records">).*?(</script>)', re.DOTALL
)


def original():
    meta = json.loads((ARCH / "manifest.json").read_text())
    for name, digest in meta["outputs"].items():
        if hashlib.sha256((ARCH / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"{name} modifié")
    return [
        pd.read_csv(ARCH / name, keep_default_na=False, float_precision="round_trip")
        for name in ("daily.csv.gz", "orders.csv", "accounts.csv", "decisions.csv")
    ]


def breakdown(window, case, book, trades):
    effects, names = attribute_retail.parts(book)
    split = effects.titres.groupby(names).sum().drop(index="")
    items = [(k, int((names == k).sum()), v) for k, v in split.items()]
    other = effects.drop(columns="titres").sum()
    items.extend((k, None, v) for k, v in other.items())
    np.testing.assert_allclose(
        sum(r[-1] for r in items),
        book.net.iloc[-1] / 100 - book.benchmark.iloc[-1],
        atol=2e-8,
        rtol=0,
    )
    contributions = [
        {
            "window": window,
            "case": case,
            "component": label,
            "intervals": n if n else "",
            "contribution_usd": value,
        }
        for label, n, value in items
    ]
    rows = []
    entries = trades[trades.side == "buy"].itertuples()
    exits = trades[trades.side == "sale"].itertuples()
    for buy, sell in zip(entries, exits, strict=True):
        if not (
            buy.symbol == sell.symbol
            and buy.quantity == sell.quantity
            and buy.date < sell.date
            and buy.outcome == sell.outcome == "filled"
        ):
            raise ValueError("Vérifier la paire d'ordres")
        fees = buy.fee + sell.fee
        income = int(book.at[sell.date, "income"] - book.at[buy.date, "income"])
        price_change = buy.flow + sell.flow + fees
        profit = price_change + income - fees
        rows.append(
            {
                "window": window,
                "case": case,
                "symbol": buy.symbol,
                "quantity": int(buy.quantity),
                "start": buy.date,
                "end": sell.date,
                "entry": buy.price / 10000,
                "exit": sell.price / 10000,
                "price_gain": price_change / 100,
                "income": income / 100,
                "fees": fees / 100,
                "net_gain": profit / 100,
            }
        )
    np.testing.assert_allclose(
        sum(r["net_gain"] for r in rows),
        book.net.iloc[-1] / 100 - 10000,
        atol=1e-8,
        rtol=0,
    )
    return rows, contributions, {k: round(v, 5) for k, v in effects.sum().items()}


def build():
    day, orders, accounts, decisions = original()
    attribution, trips, display = [], [], []
    for w, lines in day.groupby("window", sort=False):
        data = {"window": w, "series": [], "metrics": {}, "trades": {}, "causes": {}}
        selected = orders[orders.window == w]
        books = {k: rows.set_index("date") for k, rows in lines.groupby("case")}
        h, spy = books["base"], books["spy"]
        pd.testing.assert_series_equal(h.benchmark, spy.benchmark, check_exact=True)
        for key, book in books.items():
            statement = accounts.loc[
                (accounts.window == w) & (accounts.case == key)
            ].iloc[0]
            transactions = selected[selected.case == key]
            rows, drivers, total = breakdown(w, key, book, transactions)
            trips.extend(rows)
            attribution.extend(drivers)
            data["causes"][key] = total
            data["trades"][key] = rows
            data["metrics"][key] = [
                round(float(statement[field]), 10)
                for field in ("drawdown", "fees", "income", "orders", "failed")
            ]
        data["metrics"]["index"] = [float(statement.index_drawdown)]
        for row in h.itertuples():
            data["series"].append(
                [
                    row.Index,
                    int(row.net),
                    round(row.benchmark * 100, 6),
                    int(spy.at[row.Index, "net"]),
                    row.symbol,
                    int(row.shares),
                ]
            )
        data["signals"] = [
            [
                s.decision,
                s.as_of,
                s.filed,
                s.accession,
                s.choice,
                round(
                    float(s.scores.split("|")[s.eligible.split("|").index(s.choice)])
                    * 100,
                    4,
                ),
            ]
            for s in decisions.itertuples()
            if s.decision > h.index[0]
        ]
        display.append(data)
    tables = {
        "contributions.csv": pd.DataFrame(attribution),
        "positions.csv": pd.DataFrame(trips),
    }
    return tables, json.dumps(
        display, ensure_ascii=False, separators=(",", ":"), allow_nan=False
    ).replace("<", "\\u003c")


def package(write=False):
    tables, content = build()
    files = {
        DEST / name: frame.to_csv(
            index=False, float_format="%.12g", lineterminator="\n"
        )
        for name, frame in tables.items()
    }
    text = PAGE.read_text()
    files[PAGE], count = MARKER.subn(lambda m: m[1] + content + m[2], text)
    if count != 1:
        raise ValueError("Bloc #records manquant ou dupliqué")
    for path, body in files.items():
        if write:
            path.write_text(body)
        elif body != path.read_text():
            raise ValueError(f"Vérifier {path.name}")
    print("Contributions, positions et courbes conformes aux journaux.")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--write", action="store_true")
    package(cli.parse_args().write)
