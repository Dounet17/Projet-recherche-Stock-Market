"""Relecture H51 avec une archive de clôtures distincte des enchères.

Le prix close dans la seconde archive est en unités de fin de série. Les
variations et les filtres prennent des rapports invariants par changement
d'unité. Inverser les divisions ultérieures sert exclusivement à rapprocher
les cours nominaux déjà consignés. Aucun coût ni rendement de portefeuille
n'est simulé.
"""

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "reports/lab_2026-11"
ARCH = LAB / "retail/results"
PRICE = ROOT / "data/dated_members/prices.parquet"
SPY = ROOT / "data/index_rotation/SPY.parquet"


def same(a, b, what):
    if a != b:
        raise ValueError(f"{what}, {a} au lieu de {b}")


def verify_file(path, digest):
    with path.open("rb") as stream:
        same(hashlib.file_digest(stream, "sha256").hexdigest(), digest, path.name)


def load():
    source = json.loads((LAB / "dated_members/sources.json").read_text())
    verify_file(PRICE, source["saved"]["prices.parquet"])
    manifest = json.loads((ARCH / "manifest.json").read_text())
    for name in ("decisions.csv", "orders.csv", "daily.csv.gz"):
        verify_file(ARCH / name, manifest["outputs"][name])
    picks = pd.read_csv(
        ARCH / "decisions.csv", parse_dates=["decision"], keep_default_na=False
    )
    symbols = sorted({key(s) for group in picks.candidates for s in group.split("|")})
    data = pd.read_parquet(
        PRICE,
        columns=["date", "ticker", "close", "stock_splits", "source"],
        filters=[
            ("ticker", "in", symbols),
            ("date", ">=", pd.Timestamp("2016-01-01")),
            ("date", "<=", pd.Timestamp("2024-12-31")),
        ],
    )
    same(set(data.source), {"yahoo"}, "Origine")
    values = data.pivot(index="date", columns="ticker", values="close")
    actions = data.pivot(index="date", columns="ticker", values="stock_splits")
    same(values.shape, (2264, 12), "Séances et titres")
    same(actions.gt(0).sum().sum(), 8, "Divisions")
    if (
        values.isna().any().any()
        or values.le(0).any().any()
        or actions.isna().any().any()
    ):
        raise ValueError("Série incomplète")
    spy_source = json.loads((LAB / "index_rotation/sources.json").read_text())
    verify_file(SPY, spy_source["files"]["SPY"]["sha256"])
    spy = pd.read_parquet(SPY, columns=["Close", "Stock Splits"])
    same(spy.index.equals(values.index), True, "Calendrier SPY")
    same(spy["Stock Splits"].eq(0).all(), True, "Divisions SPY")
    if not np.all(np.isfinite(spy.Close) & (spy.Close > 0)):
        raise ValueError("Clôture SPY manquante")
    values["SPY"] = spy.Close
    actions["SPY"] = spy["Stock Splits"]
    return picks, values, actions


def key(symbol):
    return {"BRK.B": "BRK-B", "FB": "META"}.get(symbol, symbol)


def identity(values):
    """Rejoindre par le seul symbole historique, sans choisir d'après le prix."""
    assets = [s.replace("BRK-B", "BRK.B") for s in values.columns]
    fields = ["close_price", "close_size", "close_time", "close_exchange"]
    primary = ROOT / "data/night/auction_prices.parquet"
    manifest = json.loads((ARCH / "manifest.json").read_text())
    verify_file(primary, manifest["inputs"][str(primary.relative_to(ROOT))])
    attached = pd.read_parquet(
        primary,
        filters=[("security_id", "in", [f"{s}#0" for s in assets])],
        columns=["date", "symbol", "security_id", "n_matched", *fields],
    )
    dates = pd.MultiIndex.from_product([values.index, assets], names=["date", "asset"])
    expected = dates.to_frame(index=False)
    expected["security_id"] = expected.asset + "#0"
    expected["symbol"] = expected.asset.mask(
        expected.asset.eq("META") & expected.date.lt("2022-06-09"), "FB"
    )
    joined = expected.merge(
        attached, on=["date", "symbol", "security_id"], validate="1:1"
    )
    same(len(joined), 29432, "Symboles à la date des séances")
    same(joined.n_matched.value_counts().to_dict(), {1: 29428, 0: 4}, "Concurrents")
    raw = pd.read_parquet(
        primary.parent / "auctions_raw",
        columns=["date", "symbol", *fields],
        filters=[
            ("symbol", "in", assets + ["FB"]),
            ("date", ">=", values.index[0]),
            ("date", "<=", values.index[-1]),
        ],
    )
    keyed = expected.merge(raw, on=["date", "symbol"], validate="1:1")
    same(len(keyed), len(joined), "Nombre de séances retrouvées avant rapprochement")

    def fields_by_date(table):
        return table.set_index(["date", "security_id"])[fields].sort_index()

    pd.testing.assert_frame_equal(
        fields_by_date(keyed),
        fields_by_date(joined),
        check_dtype=False,
        check_exact=True,
    )
    print("Clôtures par symbole de séance, sans choix selon le prix", len(joined))


def ranks(picks, values):
    errors = []
    margins = []
    records = []
    for row in picks.itertuples():
        names = row.candidates.split("|")
        same(len(set(names)), 7, "Candidats")
        # Aucune observation après la décision, aucun titre hors du document.
        sample = values.loc[: row.decision, [key(s) for s in names]].tail(200)
        same(sample.shape, (200, 7), "Historique")
        same(sample.index[-1], row.decision, "Date de clôture")
        changes = sample.iloc[-1].to_numpy() / sample.iloc[-127].to_numpy() - 1
        above = (sample.iloc[-1] > sample.mean()).to_numpy()
        original = np.array(row.scores.split("|"), float)
        errors.extend(np.abs(changes - original))
        same(
            above.astype(int).tolist(), list(map(int, row.above.split("|"))), "Moyenne"
        )
        ranking = np.argsort(-changes, kind="stable")
        same(
            ranking.tolist(),
            np.argsort(-original, kind="stable").tolist(),
            "Ordre des sept lignes",
        )
        winner = ranking[0]
        selected = names[winner] if above[winner] and changes[winner] > 0 else ""
        same(selected, row.choice, "Choix")
        margin = original[winner] - original[ranking[1]]
        margins.append(
            (
                float(margin),
                row.decision.date().isoformat(),
                names[winner],
                names[ranking[1]],
            )
        )
        records.append(
            (
                row.decision,
                row.choice,
                len({"Alphabet" if s in {"GOOG", "GOOGL"} else s for s in names}),
            )
        )
    same(len(errors), 588, "Écarts de progression")
    return records, min(margins), float(max(errors))


def nominal_prices(values, actions):
    raw_units = (
        actions.replace(0, 1).shift(-1, fill_value=1).iloc[::-1].cumprod().iloc[::-1]
    )
    return values * raw_units


def check_fills(nominal):
    orders = pd.read_csv(
        ARCH / "orders.csv", parse_dates=["date", "prepared"], keep_default_na=False
    )
    same(len(orders.drop_duplicates(["date", "symbol"])), 126, "Enchères distinctes")
    stats = []
    for case, rows in orders.groupby("case"):
        if case == "spy":
            same(rows.symbol.tolist(), ["SPY", "SPY"], "Témoin SPY")
        errors = []
        for date_field, amount_field in (("prepared", "last"), ("date", "price")):
            pairs = [
                (
                    nominal.at[getattr(r, date_field), key(r.symbol)],
                    getattr(r, amount_field) / 10000,
                )
                for r in rows.itertuples()
            ]
            actual, expected = np.array(pairs).T
            np.testing.assert_array_equal(
                np.rint(actual * 100), np.rint(expected * 100)
            )
            errors.append(float(np.max(abs(actual - expected))))
        stats.append((case, len(rows), *errors))
    same(sum(line[1] for line in stats), 274, "Ordres SPY compris")
    return stats


def marks(nominal):
    """Isoler les traitements différents de deux clôtures intermédiaires de SPY."""
    data = pd.read_csv(ARCH / "daily.csv.gz", parse_dates=["date"])
    held = data[data.shares > 0].copy()
    same(len(held), 10971, "Valorisations des positions")
    held["reference"] = [nominal.at[r.date, key(r.symbol)] for r in held.itertuples()]
    held["gap"] = (held.reference - held.mark / 10000).abs()
    same(len(held.drop_duplicates(["date", "symbol"])), 3699, "Clôtures différentes")
    # Les enchères peuvent être cotées par demi-centime. Les clôtures Yahoo
    # sont en simple précision avant restauration de l'unité de l'action.
    mismatch = held[held.gap > 0.0051]
    changed = [
        (r.date.date().isoformat(), r.symbol, r.mark / 10000, round(r.reference, 2))
        for r in mismatch.itertuples()
    ]
    same(
        changed,
        [
            ("2019-07-16", "SPY", 299.71, 299.78),
            ("2019-08-12", "SPY", 287.93, 288.07),
        ],
        "Différences de valorisation supérieures à 0,0051 USD",
    )
    same(mismatch.shares.tolist(), [35, 35], "Parts SPY")
    dates = [d[0] for d in changed]
    primary = ROOT / "data/night/auction_prices.parquet"
    manifest = json.loads((ARCH / "manifest.json").read_text())
    verify_file(primary, manifest["inputs"][str(primary.relative_to(ROOT))])
    auction = pd.read_parquet(
        primary,
        filters=[("symbol", "=", "SPY"), ("date", "in", list(pd.to_datetime(dates)))],
    ).sort_values("date")
    same(auction.close_price.to_list(), [299.71, 288.07], "Enchères SPY")
    same(auction.bar_close.to_list(), [299.78, 287.93], "Barres SPY")
    local = pd.to_datetime(auction.close_time, utc=True).dt.tz_convert(
        "America/New_York"
    )
    same(local.dt.strftime("%H:%M").tolist(), ["16:00", "20:08"], "Heures SPY")
    return changed, float(held[held.symbol != "SPY"].gap.max())


def main():
    picks, values, actions = load()
    identity(values)
    records, margin, peak = ranks(picks, values)
    print("Concordance des choix et du classement sur", len(records), "mois")
    print("Décisions à six émetteurs", sum(row[2] == 6 for row in records))
    print("Mois en espèces", sum(not row[1] for row in records))
    print("Écart absolu maximal de progression en points de base", 10000 * peak)
    print(
        "Marge la plus étroite entre les deux premiers en points de base",
        margin[0] * 10000,
        *margin[1:],
    )
    nominal = nominal_prices(values, actions)
    for name, n, prior, trade in check_fills(nominal):
        print(
            name,
            n,
            f"ordres. Écarts absolus maximaux en USD avant {prior:.9f} et à l’exécution {trade:.9f}",
        )
    exceptions, max_gap = marks(nominal)
    print("Écart maximal de valorisation par action hors SPY en USD", max_gap)
    print("Valorisations intermédiaires au-delà de 0,0051 USD", exceptions)


if __name__ == "__main__":
    main()
