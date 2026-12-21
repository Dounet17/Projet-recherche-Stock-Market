"""Chronologie de H51. Lecture seule, sans simulateur, rendement de compte ni indice."""

import csv
import json
import sys
from collections import Counter
from decimal import Decimal
from functools import lru_cache
from pathlib import Path
from xml.etree import ElementTree

import pandas as pd
import pyarrow as pa
import pyarrow.dataset as ds

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify_published_picks as sec

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "reports/lab_2026-11"
SPY = LAB / "dated_spy"
OUT = LAB / "retail/results"
RAW = ROOT / "data/night/auction_prices.parquet"
ACTIONS = ROOT / "data/universe/corporate_actions_dev.parquet"
MEMBERS = ROOT / "data/dated_members/membership.parquet"
FRENCH = ROOT / "data/french/factors_data.parquet"
LAST = pd.Timestamp("2024-12-31")
FIRST = pd.Timestamp("2016-01-01")
F = ds.field


def check(ok, *info):
    if not ok:
        raise ValueError("Écart " + " ".join(map(str, info)))


def iso(day):
    return day.date().isoformat()


def subset(path, fields, condition):
    # Le filtre Arrow intervient avant la matérialisation des seules lignes utiles.
    table = ds.dataset(str(path), format="parquet").to_table(
        columns=fields, filter=condition, use_threads=False
    )
    return table.to_pandas(ignore_metadata=True, use_threads=False)


def calendar():
    dates = subset(FRENCH, ["date"], (F("date") >= FIRST) & (F("date") <= LAST))
    days = pd.DatetimeIndex(dates.date)
    check(
        days.is_unique and days.is_monotonic_increasing and days[-1] == LAST,
        "calendrier",
    )
    return days


def key(asset):
    return "BRK.B" if asset == "BRK-B" else asset


def canonical(label):
    return {"FB": "META", "BRK.B": "BRK-B"}.get(label, label)


def document(cut):
    # Ce répertoire de métadonnées n'intervient que pour retrouver les dépôts accessibles.
    earliest = iso(cut - pd.DateOffset(months=18))
    with (SPY / "filings.csv").open() as source:
        rows = []
        for r in csv.DictReader(source):
            if r["filed"] >= iso(cut):
                break
            if r["form"] == "N-30D" and r["filed"] >= earliest:
                rows.append(r)
    eligible = list(
        pd.DataFrame(rows)
        .astype({"raw_rows": int, "holdings": int, "total_usd": int})
        .itertuples(index=False)
    )
    check(eligible, cut, "aucun dépôt")
    doc = max(eligible, key=lambda x: x.as_of)
    check(
        doc.as_of < doc.filed < iso(cut) and doc.accepted_header_et[:10] <= doc.filed,
        doc.accession,
    )
    return doc


@lru_cache(maxsize=18)
def securities(doc):
    # Le lecteur indépendant vérifie l'en-tête brut, l'empreinte et le total.
    raw = sec.statement(doc)
    check(all(raw[i][1] > raw[i + 1][1] for i in range(7)), doc.accession, "ex æquo")
    with (SPY / "holdings.csv").open() as source:
        lines = []
        for r in csv.DictReader(source):
            if r["filed"] > doc.filed:
                break
            if r["accession"] == doc.accession and int(r["rank"]) <= 7:
                lines.append(r)
    picks = pd.DataFrame(lines).astype({"rank": int, "shares": int, "value_usd": int})
    group = []
    for i, row in enumerate(picks.sort_values("rank").itertuples(), 1):
        qty, dollars, label = raw[i - 1]
        name = label.rsplit("commonstockssharesvalue", 1)[-1]
        if name not in sec.BY_NAME:
            name = name.removesuffix("a")
        asset = sec.BY_NAME[name]
        check(
            (i, qty, dollars, name)
            == (row.rank, row.shares, row.value_usd, sec.compact(row.name)),
            doc.accession,
            i,
        )
        check(
            (doc.as_of, doc.filed, doc.source) == (row.as_of, row.filed, row.source),
            doc.accession,
        )
        check(
            row.symbol == sec.symbol(asset, doc.as_of)
            and row.symbol_at_filing == sec.symbol(asset, doc.filed),
            doc.accession,
            asset,
        )
        group.append(asset)
    check(len(group) == len(set(group)) == 7, doc.accession)
    return tuple(group)


def candidates(group, day):
    # Les dates futures de retrait ne sont même pas projetées dans le résultat.
    active = (
        F("ticker").isin(group)
        & (F("start") <= day)
        & ((F("end") > day) | F("end").is_null())
    )
    rows = subset(MEMBERS, ["ticker"], active)
    check(set(rows.ticker) == set(group) and len(rows) == 7, day, "appartenance")


def factors(group, first, last):
    labels = [key(asset) for asset in group]
    if "META" in group:
        labels.append("FB")
    rows = subset(
        ACTIONS,
        ["symbol", "ex_date", "process_date", "kind", "new_rate", "old_rate"],
        F("symbol").isin(labels)
        & (F("ex_date") > iso(first))
        & (F("ex_date") <= iso(last))
        & (F("process_date") <= iso(last)),
    )
    ratios = {}
    for r in rows.itertuples():
        check(
            r.kind == "forward_splits" and r.ex_date == r.process_date,
            r.ex_date,
            r.symbol,
        )
        ratio = Decimal(str(r.new_rate)) / Decimal(str(r.old_rate))
        pair = canonical(r.symbol), pd.Timestamp(r.ex_date)
        check(ratio > 1 and ratio == int(ratio) and pair not in ratios, pair)
        ratios[pair] = int(ratio)
    return ratios


def prices(group, days):
    first, last = days[0], days[-1]
    check(FIRST <= first <= last <= LAST and len(group) in (1, 7), first, last)
    ids = [key(asset) + "#0" for asset in group]
    raw = subset(
        RAW,
        [
            "date",
            "security_id",
            "symbol",
            "close_price",
            "bar_close",
            "close_time",
            "close_size",
        ],
        (F("date") >= first) & (F("date") <= last) & F("security_id").isin(ids),
    )
    check(
        len(raw) == len(days) * len(ids)
        and set(raw.security_id) == set(ids)
        and not raw.duplicated(["security_id", "date"]).any()
        and set(raw.date) == set(days),
        last,
        "couverture",
    )
    local = (
        pd.to_datetime(raw.close_time, utc=True, format="mixed")
        .dt.tz_convert("America/New_York")
        .dt.tz_localize(None)
    )
    check(
        (local.isna() | local.dt.normalize().eq(raw.date)).all(), last, "autre séance"
    )
    minutes = (local - raw.date).dt.total_seconds() / 60
    early = minutes.between(780, 810)
    closing = minutes.between(960, 990)
    # Contrôle avec les seuls sept candidats, sans l'ETF ni aucun futur candidat.
    if len(group) == 7:
        short = early.groupby(raw.date).transform("sum") >= 4
        session = (short & early) | (~short & closing)
    else:
        # Ces observations d'ordres ont toutes une clôture ordinaire.
        session = closing
    raw["valid"] = session & raw.close_price.gt(0) & raw.close_size.gt(0)
    marks = {}
    replacement = set()
    for r in raw.itertuples():
        asset = canonical(r.security_id.removesuffix("#0"))
        check(sec.symbol(asset, iso(r.date)) == r.symbol, r.date, asset)
        if not r.valid:
            replacement.add((asset, iso(r.date)))
        p = Decimal(str(r.close_price if r.valid else r.bar_close))
        check(p > 0 and p * 10000 == int(p * 10000), r.date, asset, "précision")
        marks[asset, r.date] = (p, int(r.close_size) if r.valid else 0)
    return marks, replacement


def signal(days, group):
    check(len(days) == 200, "fenêtre")
    now = days[-1]
    candidates(group, now)
    marks, replaced = prices(group, days)
    changes = factors(group, days[0], now)
    scores, trends = [], []
    for asset in group:
        # Une unité d'origine, multipliée seulement aux divisions déjà effectives.
        adjusted = []
        units = 1
        for day in days:
            units *= changes.get((asset, day), 1)
            adjusted.append(marks[asset, day][0] * units)
        scores.append(round(adjusted[-1] / adjusted[-127] - 1, 10))
        trends.append(round(200 * adjusted[-1] / sum(adjusted) - 1, 10) > 0)
    names = [sec.symbol(asset, iso(now)) for asset in group]
    best = scores.index(max(scores))
    valid = [
        name
        for name, score, above in zip(names, scores, trends, strict=True)
        if score > 0 and above
    ]
    winner = names[best] if names[best] in valid else ""
    return (
        {
            "decision": iso(now),
            "candidates": "|".join(names),
            "eligible": "|".join(names),
            "scores": "|".join(f"{z:.10f}" for z in scores),
            "above": "|".join(str(int(x)) for x in trends),
            "passes": "|".join(valid),
            "choice": winner,
        },
        replaced,
        changes,
    )


def decisions(days):
    expected = []
    publications = {}
    replacements, changes = set(), set()
    for month in pd.period_range("2018-01", "2024-12", freq="M"):
        cut = month.start_time
        i = days.searchsorted(cut)
        d = document(cut)
        group = securities(d)
        publications.setdefault(d.accession, (d, days[i], group))
        record, bars, splits = signal(days[i - 199 : i + 1], group)
        expected.append(
            dict(record, as_of=d.as_of, filed=d.filed, accession=d.accession)
        )
        replacements.update(bars)
        changes.update(splits)
    # Ouvrir les choix publiés seulement après les 84 calculs indépendants.
    with (OUT / "decisions.csv").open() as source:
        for record, actual in zip(expected, csv.DictReader(source), strict=True):
            for field, value in record.items():
                check(
                    actual[field] == value,
                    record["decision"],
                    field,
                    actual[field],
                    value,
                )
            check(
                record["choice"] == actual["h47"],
                record["decision"],
                "écart de cible H47",
            )
    common = list(publications.values())
    gaps = [(day - pd.Timestamp(d.filed)).days for d, day, _ in common]
    acceptance = [
        (day + pd.Timedelta(hours=16) - pd.Timestamp(d.accepted_header_et))
        for d, day, _ in common
    ]
    print(
        "Décisions et candidats",
        len(expected),
        7 * len(expected),
        Counter(x["choice"] for x in expected),
    )
    print(
        "Dépôts",
        len(common),
        "titres distincts",
        sorted({a for _, _, g in common for a in g}),
    )
    print(
        "Dépôt à première utilisation",
        min(gaps),
        max(gaps),
        "acceptation à 16h",
        min(acceptance),
    )
    print(
        "Barres",
        sorted(replacements),
        "divisions",
        sorted((a, iso(day)) for a, day in changes),
    )
    for d, day, _ in common:
        print(d.as_of, d.accepted_header_et, iso(day))
    return {
        pd.Timestamp(x["decision"]): canonical(x["choice"]) for x in expected
    }, common


def crosscheck_names(common):
    from verify_retail_actions import CUSIPS

    # Contrôle tardif, indépendant des décisions, à partir des formulaires XML bruts.
    docs = pd.read_csv(SPY / "nport_check.csv", keep_default_na=False)
    observed = set()
    count = 0
    for d, _, group in common:
        subset = docs[docs.as_of == d.as_of]
        if subset.empty:
            check(d.as_of < "2019-09-30", d.accession)
            continue
        meta = subset.iloc[0]
        check(d.as_of < meta.nport_filed <= iso(LAST), d.accession)
        path = ROOT / "data/dated_spy" / f"{meta.nport_accession}.txt"
        check(sec.digest(path) == meta.sha256, path)
        document = path.read_bytes().partition(b"<XML>")[2].partition(b"</XML>")[0]
        xml = ElementTree.fromstring(document.strip())
        check(
            xml.findtext(".//{*}repPdDate") == d.as_of
            and int(xml.findtext(".//{*}regCik")) == 884394,
            d.accession,
        )
        positions = sorted(
            xml.findall(".//{*}invstOrSec"),
            key=lambda x: -Decimal(x.findtext("{*}valUSD")),
        )
        for asset, position in zip(group, positions[:7], strict=True):
            isin = position.find(".//{*}isin").get("value")
            check(
                isin[2:-1] == CUSIPS[key(asset)] and isin.startswith("US"),
                d.as_of,
                asset,
                isin,
            )
            observed.add(asset)
            count += 1
    check(count == 77, "couverture XML")
    print("Rangs et ISIN NPORT-P", count, sorted(observed))


def positions(case):
    # Ne projeter ni valorisation, ni cours, ni résultat, ni flux de transaction.
    with pd.read_csv(
        OUT / "daily.csv.gz",
        usecols=["case", "date", "symbol", "cash", "shares"],
        keep_default_na=False,
        chunksize=128,
    ) as history:
        for chunk in history:
            yield from chunk.loc[
                (chunk.case == case) & (chunk.date < iso(LAST))
            ].itertuples()


def ticket(case, signal, day, execution, target, row):
    # L'entrée de cette fonction ignore toute valeur du jour d'exécution.
    check(iso(day) == row.date and day < execution <= LAST, case, day)
    held = canonical(row.symbol)
    check(
        held != target and bool(row.shares) == bool(held) and row.cash >= 0,
        case,
        day,
        "position",
    )
    asset = held or target
    data, bars = prices((asset,), [day])
    check(not bars, case, day, "cours de préparation")
    last = data[asset, day][0]
    if held:
        limit, qty = 0, row.shares
    else:
        limit = int(last * 105)

        def bill(n):
            gross = n * limit
            return gross + (gross + 1999) // 2000

        # Recherche entière indépendante de la formule de production.
        lo, hi = 0, 1 + row.cash // limit
        while hi - lo > 1:
            mid = (lo + hi) // 2
            if bill(mid) <= row.cash:
                lo = mid
            else:
                hi = mid
        check(bill(lo) <= row.cash < bill(lo + 1) and lo > 0, day, "financement")
        qty = lo
    return {
        "case": case,
        "signal": signal,
        "prepared": iso(day),
        "date": iso(execution),
        "side": "sale" if held else "buy",
        "goal": sec.symbol(target, iso(day)),
        "symbol": sec.symbol(asset, iso(day)),
        "budget": row.cash,
        "last": int(last * 10000),
        "limit": limit,
        "quantity": qty,
    }


def plan(case, days, choices):
    # Parcourir uniquement la position arrêtée au soir de la préparation.
    # Les dates d'ordre se déduisent des signaux et du délai, sans lire le journal.
    records = []
    scheduled = {}
    start = days.get_loc(pd.Timestamp("2017-12-29"))
    offset = {"base": 0, "delay": 1}[case]
    for i, row in enumerate(positions(case), start):
        day = days[i]
        check(row.date == iso(day), case, day, "calendrier du compte")
        if i == start:
            check(row.cash == 1000000 and row.shares == 0, case, "dépôt")
        if day in choices:
            target = choices[day]
            held = canonical(row.symbol)
            check(not scheduled, case, day, "instruction en attente")
            if target != held:
                scheduled[i + offset] = iso(day), target, held
                if held and target:
                    # Vente à la prochaine clôture. Deux séances entières d'attente.
                    scheduled[i + offset + 3] = iso(day), target, ""
        if i == len(days) - 2 and row.symbol:
            check(not scheduled, case, "liquidation")
            scheduled[i] = "", "", canonical(row.symbol)
        if i in scheduled:
            signal, target, prior = scheduled.pop(i)
            check(
                canonical(row.symbol) == prior, day, "position lors de la préparation"
            )
            records.append(ticket(case, signal, day, days[i + 1], target, row))
    check(i == len(days) - 2 and not scheduled, case, "instruction manquante")
    return records


def verify_orders(plans):
    # Le journal (exécutions comprises) est ouvert pour la première fois ici.
    with (OUT / "orders.csv").open() as source:
        results = [r for r in csv.DictReader(source) if r["case"] in {"base", "delay"}]
    for expected, record in zip(plans, results, strict=True):
        for label, value in expected.items():
            check(str(value) == record[label], record["case"], record["date"], label)
    print(
        "Instructions avant consultation de l'exécution",
        Counter((p["case"], p["side"]) for p in plans),
        flush=True,
    )
    for expected, record in zip(plans, results, strict=True):
        day = pd.Timestamp(expected["date"])
        asset = canonical(expected["symbol"])
        obs, bars = prices((asset,), [day])
        p, size = obs[asset, day]
        check(
            not bars
            and int(p * 10000) == int(record["price"])
            and size == int(record["size"]),
            day,
            "enchère",
        )
        check(
            not factors((asset,), pd.Timestamp(expected["prepared"]), day),
            day,
            "division le jour de l'ordre",
        )
        check(
            size >= expected["quantity"] and record["outcome"] == "filled",
            day,
            "disponibilité",
        )
        if expected["side"] == "buy":
            check(p * 100 < expected["limit"], day, "limite")
    print("Enchères vérifiées après préparation", len(results))


def fingerprints():
    manifest = json.loads((OUT / "manifest.json").read_text())
    for name in ("orders.csv", "decisions.csv", "daily.csv.gz"):
        check(sec.digest(OUT / name) == manifest["outputs"][name], name, "empreinte")
    for path in (RAW, MEMBERS, FRENCH, ACTIONS, SPY / "holdings.csv"):
        check(
            sec.digest(path) == manifest["inputs"][str(path.relative_to(ROOT))],
            path,
            "empreinte",
        )


def main():
    pa.set_cpu_count(1)
    pa.set_io_thread_count(1)
    days = calendar()
    picks, common = decisions(days)
    plans = plan("base", days, picks) + plan("delay", days, picks)
    verify_orders(plans)
    crosscheck_names(common)
    fingerprints()
    print("Toutes les vérifications de chronologie ont réussi.")


if __name__ == "__main__":
    main()
