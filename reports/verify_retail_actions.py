"""Vérification H51 en lecture seule, limitée aux dividendes et opérations sur titres.

Par défaut tout est local. --source compare aussi les 28 lignes archivées au
classeur public de State Street. Aucune lecture des cours ou des comptes.
"""

import argparse
import hashlib
import io
import zipfile
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from xml.etree import ElementTree

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "reports/lab_2026-11"
SPY = LAB / "retail/spy_distributions.csv"
CACHE = ROOT / "data/universe"
SOURCE = "https://www.ssga.com/library-content/products/fund-data/etfs/us/spdr-etf-historical-distributions.xlsx"
ARCHIVE = "f0a376e35b7bafa76949a6055751a098aedc430b03877e85e7801e3c69ab0c15"
START, END = pd.Timestamp("2018-01-01"), pd.Timestamp("2024-12-31")

# Les déclarations et annonces de référence sont citées dans retail/DISTRIBUTIONS.md.
CUSIPS = {
    "AAPL": "037833100",
    "MSFT": "594918104",
    "AMZN": "023135106",
    "BRK.B": "084670702",
    "JNJ": "478160104",
    "XOM": "30231G102",
    "JPM": "46625H100",
    "GOOG": "02079K107",
    "GOOGL": "02079K305",
    "TSLA": "88160R101",
    "NVDA": "67066G104",
    "META": "30303M102",
    "SPY": "78462F103",
}
SPLITS = {
    ("AAPL", "2020-08-31"): 4,
    ("TSLA", "2020-08-31"): 5,
    ("NVDA", "2021-07-20"): 4,
    ("AMZN", "2022-06-06"): 20,
    ("GOOG", "2022-07-18"): 20,
    ("GOOGL", "2022-07-18"): 20,
    ("TSLA", "2022-08-25"): 3,
    ("NVDA", "2024-06-10"): 10,
}
# Détachement, inscription, paiement, montant déclaré dans l'unité de l'époque.
CHECKS = [
    ("AAPL", "2020-08-07", "2020-08-10", "2020-08-13", "0.82"),
    ("AAPL", "2020-11-06", "2020-11-09", "2020-11-12", "0.205"),
    ("NVDA", "2021-06-09", "2021-06-10", "2021-07-01", "0.16"),
    ("NVDA", "2021-08-31", "2021-09-01", "2021-09-23", "0.04"),
    ("NVDA", "2024-06-11", "2024-06-11", "2024-06-28", "0.01"),
    ("JPM", "2024-10-04", "2024-10-04", "2024-10-31", "1.25"),
    ("AAPL", "2024-11-08", "2024-11-11", "2024-11-14", "0.25"),
    ("XOM", "2024-11-14", "2024-11-14", "2024-12-10", "0.99"),
    ("MSFT", "2024-11-21", "2024-11-21", "2024-12-12", "0.83"),
    ("JNJ", "2024-11-26", "2024-11-26", "2024-12-10", "1.24"),
    ("NVDA", "2024-12-05", "2024-12-05", "2024-12-27", "0.01"),
    ("GOOG", "2024-12-09", "2024-12-09", "2024-12-16", "0.20"),
    ("GOOGL", "2024-12-09", "2024-12-09", "2024-12-16", "0.20"),
    ("META", "2024-12-16", "2024-12-16", "2024-12-27", "0.50"),
]


def check(test, *context):
    if not test:
        raise ValueError("Écart " + " ".join(map(str, context)))


def official_rows():
    """Relire les colonnes du classeur, hors numéros de ligne qui décalent au fil du temps."""
    import requests

    response = requests.get(SOURCE, timeout=30)
    response.raise_for_status()
    print(
        "Empreinte SHA-256 du classeur distant",
        hashlib.sha256(response.content).hexdigest(),
    )
    with zipfile.ZipFile(io.BytesIO(response.content)) as book:
        strings = [
            "".join(el.itertext())
            for el in ElementTree.fromstring(book.read("xl/sharedStrings.xml"))
        ]
        rows = ElementTree.fromstring(book.read("xl/worksheets/sheet1.xml")).find(
            "{*}sheetData"
        )

    def read(cell):
        value = cell.findtext("{*}v")
        if value is None:
            return ""
        return strings[int(value)] if cell.get("t") == "s" else value

    def as_date(cell):
        return datetime.strptime(read(cell), "%m/%d/%Y").date().isoformat()

    check(
        [read(c) for c in rows[0]][:7]
        == [
            "FUND NAME",
            "TICKER",
            "CUSIP",
            "EX-DATE",
            "RECORD DATE",
            "PAYABLE DATE",
            "DIVIDEND ($)",
        ],
        "schéma du classeur",
    )
    for row in rows:
        if len(row) < 7 or read(row[1]) != "SPY" or read(row[2]) != CUSIPS["SPY"]:
            continue
        ex = as_date(row[3])
        if "2018-01-01" <= ex <= "2024-12-31":
            check(
                all(Decimal(read(cell) or "0") == 0 for cell in row[7:9]),
                ex,
                "plus-value publiée",
            )
            yield ex, as_date(row[4]), as_date(row[5]), Decimal(read(row[6]))


def verify_spy(alpaca, online):
    check(hashlib.sha256(SPY.read_bytes()).hexdigest() == ARCHIVE, "empreinte du CSV")
    table = pd.read_csv(SPY, dtype=str, keep_default_na=False)
    check(
        len(table) == 28
        and table.ex_date.is_unique
        and table.ex_date.is_monotonic_increasing,
        "dates SPY",
    )
    check(
        table.source.eq(SOURCE).all()
        and table.symbol.eq("SPY").all()
        and table.cusip.eq(CUSIPS["SPY"]).all(),
        "source ou titre SPY",
    )
    check(
        (table.ex_date <= table.record_date).all()
        and (table.record_date < table.payable_date).all(),
        "chronologie SPY",
    )
    official = {
        r.ex_date: (r.record_date, r.payable_date, Decimal(r.rate))
        for r in table.itertuples()
    }
    if online:
        remote = sorted(official_rows())
        check(
            remote == [(key, *values) for key, values in official.items()],
            "contenu du classeur",
        )
        print(
            "Les 28 détachements, inscriptions, paiements et montants concordent avec State Street."
        )
    check(
        set(official) - set(alpaca.ex_date) == {"2018-06-15", "2024-12-20"}
        and len(alpaca) == 26,
        "lacunes SPY dans Alpaca",
    )
    extra_precision = {}
    for row in alpaca.itertuples():
        record, pay, amount = official[row.ex_date]
        raw = Decimal(str(row.rate))
        check(
            raw.quantize(Decimal("0.000001")) == amount,
            row.ex_date,
            "montant SPY Alpaca",
        )
        if raw != amount:
            extra_precision[row.ex_date] = raw - amount
        if pd.notna(row.payable_date):
            check(
                record == row.record_date and pay == row.payable_date,
                row.ex_date,
                "dates SPY Alpaca",
            )
    check(extra_precision == {"2020-06-19": Decimal("-0.0000001")}, "précision Alpaca")
    # Projection au niveau du lecteur Parquet, exclusivement la colonne Dividends et son index.
    yahoo = pd.read_parquet(
        ROOT / "data/index_rotation/SPY.parquet",
        columns=["Dividends"],
        filters=[("Date", ">=", START), ("Date", "<=", END)],
    ).Dividends
    div = yahoo[yahoo.ne(0)]
    check(
        list(div.index.strftime("%Y-%m-%d")) == list(official), "détachements SPY Yahoo"
    )
    gaps = {}
    for day, value in div.items():
        ex = day.date().isoformat()
        amount = official[ex][2]
        if amount.quantize(Decimal("0.001")) != Decimal(str(value)):
            gaps[ex] = Decimal(str(value)) - amount
    check(gaps == {"2021-12-17": Decimal("-0.003431")}, "écarts Yahoo SPY", gaps)
    print(
        "SPY, 26 montants Alpaca concordants au millionième, 2 absents. Les 28 dates Yahoo concordent et 27 montants concordent au millième."
    )
    print(
        "Somme nominale des 28 distributions en USD par part",
        sum(x[2] for x in official.values()),
    )


def verify_actions(symbols):
    actions = pd.read_parquet(CACHE / "corporate_actions_dev.parquet")
    date = actions.ex_date.fillna(actions.effective_date).fillna(actions.process_date)
    hits = actions.filter(regex="symbol$").isin(symbols).any(axis=1)
    events = actions[hits & date.between("2018-01-01", "2024-12-31")]
    splits = events[events.kind == "forward_splits"]
    check(len(splits) == 8, "nombre de divisions")
    check(
        {(t.symbol, t.ex_date): t.new_rate for t in splits.itertuples()} == SPLITS
        and splits.old_rate.eq(1).all(),
        "divisions",
    )
    for row in splits.itertuples():
        check(row.cusip == CUSIPS[row.symbol], row.symbol, row.ex_date, "classe")
    changes = events[events.kind == "name_changes"]
    observed = {
        (t.old_symbol, t.new_symbol, t.process_date, t.old_cusip, t.new_cusip)
        for t in changes.itertuples()
    }
    check(
        observed
        == {
            ("META", "METV", "2022-01-31", "53656F417", "53656F417"),
            ("FB", "META", "2022-06-09", "30303M102", "30303M102"),
        },
        "renommages",
    )
    deals = events[events.kind.isin(["stock_mergers", "cash_mergers"])]
    check(
        len(deals) == 7
        and deals.acquirer_symbol.isin(symbols).all()
        and not deals.acquiree_symbol.isin(symbols).any(),
        "opérations d'acquisition",
    )
    check(len(events) == len(splits) + len(changes) + len(deals), "autres opérations")
    print(
        "8 divisions vérifiées par date d'effet, ratio et CUSIP. Les deux opérations sur le symbole META concernent des titres distincts."
    )


def verify_stocks(cash):
    regular = {"AAPL", "JNJ", "JPM", "MSFT", "NVDA", "XOM"}
    counts = dict.fromkeys(regular, 28) | {"GOOG": 3, "GOOGL": 3, "META": 4}
    check(cash.symbol.value_counts().to_dict() == counts, "couverture par action")
    q = pd.to_datetime(cash.ex_date).dt.to_period("Q")
    check(
        not cash.duplicated(["symbol", "ex_date"]).any()
        and not cash.assign(q=q).duplicated(["symbol", "q"]).any(),
        "doublons actions",
    )
    missing = cash[cash.payable_date.isna()]
    check(
        len(missing) == 52 and (missing.ex_date < "2020-05-01").all(),
        "paiements absents",
    )
    dated = cash.dropna(subset=["payable_date"])
    check(
        (dated.ex_date <= dated.record_date).all()
        and (dated.record_date <= dated.payable_date).all()
        and (dated.payable_date <= "2024-12-31").all(),
        "chronologie des paiements",
    )
    by_date = cash.set_index(["symbol", "ex_date"])
    for symbol, day, record, pay, rate in CHECKS:
        row = by_date.loc[(symbol, day)]
        check(
            row.record_date == record
            and row.payable_date == pay
            and Decimal(str(row.rate)) == Decimal(rate),
            symbol,
            day,
            "distribution brute",
        )
    print(
        f"178 dividendes d'actions, dont 52 sans date de paiement. Les {len(CHECKS)} lignes rapprochées des annonces concordent."
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source",
        action="store_true",
        help="Relire le classeur public de State Street en mémoire.",
    )
    args = parser.parse_args()
    states = pd.read_csv(
        LAB / "dated_spy/holdings.csv", usecols=["filed", "rank", "symbol"]
    )
    group = states[
        states.filed.between("2017-11-29", "2024-12-31") & (states["rank"] <= 7)
    ]
    symbols = set(group.symbol)
    check(
        len(group) == 105 and symbols == set(CUSIPS) - {"SPY"} | {"FB"}, "univers N-30D"
    )
    symbols.update(["SPY", "BRK-B", "BRK/B"])
    cash = pd.read_parquet(
        CACHE / "cash_dividends_dev.parquet",
        filters=[
            ("symbol", "in", sorted(symbols)),
            ("ex_date", ">=", START),
            ("ex_date", "<=", END),
        ],
    )
    cash["ex_date"] = cash.ex_date.dt.strftime("%Y-%m-%d")
    check(
        cash.kind.eq("cash_dividends").all()
        and cash.rate.gt(0).all()
        and not cash.special.any()
        and not cash.duplicated(["symbol", "ex_date"]).any(),
        "détachements",
    )
    check(
        (cash.cusip.eq("") | cash.cusip.eq(cash.symbol.map(CUSIPS))).all(),
        "CUSIP des dividendes",
    )
    verify_spy(cash[cash.symbol == "SPY"], args.source)
    verify_actions(symbols)
    verify_stocks(cash[cash.symbol != "SPY"])


if __name__ == "__main__":
    main()
