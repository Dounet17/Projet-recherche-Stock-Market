"""Contrôle séparé des retraits déjà publiés dans H53 et H55.

Aucune stratégie importée. Aucun calcul de rendement, solde, scénario ou classement.
Sans argument, la vérification hors ligne compare aussi les pièces produites.
"""

import argparse
import csv
import hashlib
import io
import json
import re
import sys
from collections import Counter
from decimal import Decimal
from functools import lru_cache
from pathlib import Path
from statistics import median
from urllib.parse import urlsplit

import pandas as pd
import pyarrow as pa

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify_published_picks as sec

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "reports/lab_2026-11"
HERE = LAB / "controle_2026-12-21/sorties"
H53 = LAB / "early_rotation/results"
H55 = LAB / "long_rotation/results"
DATA = ROOT / "data"
EARLY = DATA / "historical_members"
RECENT = DATA / "dated_members"
FRENCH = DATA / "french/factors_data.parquet"
PERMNO = DATA / "dated_caps/membership.csv"
SNAPSHOTS = DATA / "dated_caps/caps.parquet"
FILINGS = LAB / "dated_spy/filings.csv"
LABELS = HERE / "noms_avant_1996.csv"
UPSTREAM = "https://raw.githubusercontent.com/Johnbrick123/sp500-data/snapshot-2026-12/pre1996/departed_labels.csv"
UP_SHA = "a0d318de08e5c17939bd99f9b2be1d701e1fce6dbd339d82a5a91aadfd013117"
START = pd.Timestamp("1970-01-01")
CUT = pd.Timestamp("1997-01-01")
STOP = pd.Timestamp("2024-12-31")
ZERO = Decimal(0)
EPS = Decimal("0.000001")
# Quelques raccords étudiés dans le rapport. Ce sont des entrées dans
# l'indice, pas nécessairement les titres attribués aux vendeurs.
CHANGES = {
    "SGP-200911": ("BKNG", "2009-11-06"),
    "Q-201103": ("EW", "2011-04-01"),
    "FRX-201406": ("AMG", "2014-07-01"),
    "AGN-201503": ("AAL", "2015-03-23"),
    "CVC-201606": ("FBIN", "2016-06-24"),
    "SE-201702": ("INCY", "2017-02-28"),
    "FOXA-201903": ("FOXA", "2019-03-19"),
    "FOX-201903": ("FOX", "2019-03-19"),
    "TSS": ("CDW", "2019-09-23"),
    "WRK": ("SW", "2024-07-08"),
}


def check(ok, *info):
    if not ok:
        raise ValueError("Écart " + " ".join(map(str, info)))


def day(value):
    return value.date().isoformat()


def verify_files():
    for path in (H53, H55):
        manifest = json.loads((path / "manifest.json").read_text())
        for archive in [EARLY] if path == H53 else [EARLY, RECENT]:
            for name in ("membership.parquet", "prices.parquet"):
                file = archive / name
                check(
                    manifest["inputs"][str(file.relative_to(ROOT))] == sec.digest(file),
                    file,
                )
        check(
            manifest["inputs"][str(FRENCH.relative_to(ROOT))] == sec.digest(FRENCH),
            FRENCH,
        )
        if path == H53:
            check(
                manifest["inputs"][str(SNAPSHOTS.relative_to(ROOT))]
                == sec.digest(SNAPSHOTS),
                SNAPSHOTS,
            )
        for item in ("trades.csv.gz", "decisions.csv.gz"):
            check(manifest["outputs"][item] == sec.digest(path / item), path, item)
    for file, expected in [
        (PERMNO, "5824e89f86d36f89d0b84a7ead19ba06f2c3f249233a11855d6e27614ac9eed6"),
        (LABELS, "7242b1b2febde60eca40cf0516de8e24e445b1895b20f75bac8d36582f1e9a2d"),
        (FILINGS, "fd5cee44f29b732fd92d3d2cc334fe7585ad0fae9630e1d1a378b1d16ed821bd"),
    ]:
        check(sec.digest(file) == expected, file)


def facts():
    with (HERE / "pieces.csv").open() as source:
        rows = list(csv.DictReader(source))
    check(len(rows) == len({r["id"] for r in rows}) == 46, "nombre de fiches")
    for r in rows:
        check(
            r["contrepartie"] in {"espèces", "titres", "mixte", "choix", "à préciser"},
            r["id"],
        )
        check(r["preuve"] in {"établi", "partiel"}, r["id"])
        check(
            r["societe"] and r["operation"] and r["reserve"] and r["source_1"], r["id"]
        )
        check(re.fullmatch(r"\d{4}(-\d\d(-\d\d)?)?", r["date_operation"]), r["id"])
        check(START <= pd.Timestamp(r["date_operation"]) <= STOP, r["id"], "date")
        for i in (1, 2, 3):
            title, url = r[f"source_{i}"], r[f"lien_{i}"]
            parsed = urlsplit(url)
            check(
                bool(title) == bool(url)
                and (not url or (parsed.scheme == "https" and parsed.netloc)),
                r["id"],
                url,
            )
        check(not any("|" in v or "\n" in v for v in r.values()), r["id"], "texte")
    return {r["id"]: r for r in rows}


def names(online):
    old = pd.read_csv(LABELS)
    permanent = pd.read_csv(PERMNO, usecols=["label", "permno"]).drop_duplicates()
    check(
        len(old) == 23 and old.label.is_unique and old.permno.is_unique,
        "ancienne nomenclature",
    )
    check(
        permanent.label.is_unique and permanent.permno.is_unique,
        "identifiants permanents",
    )
    joined = old.merge(permanent, on=["label", "permno"], validate="one_to_one")
    check(len(joined) == 23, "étiquette, PERMNO")
    if online:
        import requests

        response = requests.get(UPSTREAM, timeout=45)
        response.raise_for_status()
        check(
            hashlib.sha256(response.content).hexdigest() == UP_SHA,
            "table des anciennes sociétés",
        )
        raw = pd.read_csv(
            io.BytesIO(response.content), usecols=["label", "permno", "name"]
        )
        filtered = raw.loc[raw.label.isin(old.label)].sort_values(
            "label", ignore_index=True
        )
        pd.testing.assert_frame_equal(old, filtered)
    return old.set_index("label").to_dict("index")


def tape(folder):
    columns = ["period", "date", "id", "side", "amount", "fees", "loss"]
    if folder == H53:
        columns += ["code", "case"]
    rows = pd.read_csv(
        folder / "trades.csv.gz", usecols=columns, keep_default_na=False, dtype=str
    )
    if folder == H53:
        rows = rows[
            (rows.code == "H53") & (rows.period == "historical") & (rows.case == "base")
        ]
    else:
        rows = rows[rows.period == "full"]
    check(
        rows.date.is_monotonic_increasing
        and rows.date.between(
            "1972-01-01", "1996-12-31" if folder == H53 else day(STOP)
        ).all(),
        folder,
        "dates",
    )
    check(not rows.duplicated(["date", "id"]).any(), folder, "doublons du journal")
    rows = rows.copy()
    rows["date"] = pd.to_datetime(rows.date)
    for c in ("amount", "fees", "loss"):
        rows[c] = rows[c].map(Decimal)
    exits = rows[rows.side == "exit"]
    check(
        exits.id.is_unique
        and exits.amount.lt(ZERO).all()
        and exits.loss.ge(ZERO).all(),
        folder,
        "retraits",
    )
    check(
        (rows.loc[rows.side != "exit", "loss"] == 0).all(),
        folder,
        "décote hors retrait",
    )
    check(
        (len(exits), exits.loss.gt(0).sum(), rows.side.eq("blocked").sum())
        == ((32, 24, 4) if folder == H53 else (58, 46, 4)),
        folder,
        "effectifs",
    )
    return rows


def sessions():
    filters = [("date", ">=", START), ("date", "<=", STOP)]
    days = pd.read_parquet(FRENCH, columns=[], filters=filters).index
    check(
        days.is_unique
        and days.is_monotonic_increasing
        and days[-1] == STOP
        and len(days) == 13871,
        "séances",
    )
    return days


def data(keys):
    prices = []
    periods = {}
    for folder, lo, hi in (
        (EARLY, START, CUT - pd.Timedelta(days=1)),
        (RECENT, CUT, STOP),
    ):
        filters = [("ticker", "in", keys), ("date", ">=", lo), ("date", "<=", hi)]
        frame = pd.read_parquet(
            folder / "prices.parquet",
            columns=["ticker", "date", "source", "close", "adj_close", "volume"],
            filters=filters,
        )
        check(
            frame.date.between(lo, hi).all() and set(frame.ticker) <= set(keys),
            "bornes",
            folder,
        )
        prices.append(frame)
        history = pd.read_parquet(
            folder / "membership.parquet",
            columns=["ticker", "start", "end"],
            filters=[("ticker", "in", keys), ("start", "<=", hi)],
        )
        periods[folder] = history
    prices = pd.concat(prices, ignore_index=True).sort_values(["ticker", "date"])
    check(not prices.duplicated(["ticker", "date"]).any(), "clôtures en double")
    return {k: g for k, g in prices.groupby("ticker")}, periods


def audit_row(exit_row, tape, bars, periods, days):
    symbol, date = exit_row.id, exit_row.date
    folder = EARLY if date < CUT else RECENT
    m = periods[folder]
    member = m.loc[(m.ticker == symbol) & (m.end == date)]
    check(
        len(member) == 1 and member.start.iloc[0] < date,
        symbol,
        date,
        "borne de l'indice",
    )
    check(
        date in days and days[days.get_loc(date) - 1] >= member.start.iloc[0],
        symbol,
        "sortie",
    )
    check(
        m.loc[
            (m.ticker == symbol) & (m.start <= date) & (m.end.isna() | (m.end > date))
        ].empty,
        symbol,
        "encore membre",
    )
    series = bars[symbol]
    usable = series[
        (series.source != "carried-patch")
        & series.adj_close.gt(0)
        & series.date.isin(days)
    ]
    valid = usable.loc[usable.date <= date].set_index("date")
    last = valid.index[-1]
    quote = valid.loc[last]
    gap = days.get_loc(date) - days.get_loc(last)
    missing = gap > 0
    check(missing == (exit_row.loss > 0), symbol, "présence de cours et décote")
    if missing:
        check(usable.loc[usable.date >= date].empty, symbol, "cotation après retrait")
        check(quote.close == quote.adj_close, symbol, "unité terminale")
    stale = series[
        (series.date > last) & (series.date <= date) & series.date.isin(days)
    ]
    check(stale.source.eq("carried-patch").all(), symbol, "origine du prix manquant")
    check(len(stale) <= gap and date not in set(stale.date), symbol, "première absence")
    # Les quantités en unités ajustées sont reconstituées uniquement pour cet
    # identifiant et ce mouvement, à partir des achats et ventes déjà inscrits.
    history = tape[(tape.id == symbol) & (tape.date < date)]
    units = ZERO
    blocked = []
    last_order = None
    for op in history.itertuples():
        if op.side == "blocked":
            check(
                op.date > last
                and op.date not in valid.index
                and op.amount == op.loss == op.fees == ZERO,
                symbol,
                "blocage",
            )
            blocked.append(day(op.date))
            continue
        check(
            op.side in {"buy", "sell"} and op.date in valid.index,
            symbol,
            op.date,
            "origine des unités",
        )
        check(
            (op.side == "buy" and op.amount > ZERO)
            or (op.side == "sell" and op.amount < ZERO),
            symbol,
            op.date,
            "sens",
        )
        units += op.amount / Decimal(str(valid.loc[op.date, "adj_close"]))
        last_order = op
    exposure = units * Decimal(str(quote.adj_close))
    deduction = exposure / 10 if missing else ZERO
    proceeds = exposure - deduction
    bps = 50 if date.year <= 2000 else (20 if date.year <= 2010 else 10)
    bill = proceeds * bps / 10000
    errors = (
        abs(exit_row.loss - deduction),
        abs(exit_row.amount + proceeds),
        abs(exit_row.fees - bill),
    )
    check(
        last_order is not None and units > ZERO and max(errors) < EPS,
        symbol,
        "montants",
        errors,
    )
    return {
        "id": symbol,
        "retrait": day(date),
        "derniere_seance": day(last),
        "seances_ecoulees": gap,
        "lignes_reportees_ecartees": len(stale),
        "seances_sans_ligne": gap - len(stale),
        "ordre_bloque": " ".join(blocked),
        "dernier_mouvement": day(last_order.date),
        "sens_dernier_mouvement": last_order.side,
        "seances_jusqu_au_dernier_cours": days.get_loc(last)
        - days.get_loc(last_order.date),
        "source": quote.source,
        "cours": quote.close,
        "cours_ajuste": quote.adj_close,
        "volume": "" if pd.isna(quote.volume) else int(quote.volume),
        "decote_usd": exit_row.loss,
        "cession_avant_frais_usd": -exit_row.amount,
        "frais_usd": exit_row.fees,
        "frais_pb": bps,
        "ecart_max_usd": f"{max(errors):.3E}",
    }


def reconcile(first, full, bars, periods, days):
    purchases = {
        which: pd.DatetimeIndex(t.loc[t.side == "buy", "date"].unique())
        for which, t in (("H53", first), ("H55", full))
    }
    early = {}
    for r in first.loc[first.side == "exit"].itertuples():
        early[r.id] = audit_row(r, first, bars, periods, days)
    output = []
    for r in full.loc[full.side == "exit"].itertuples():
        item = audit_row(r, full, bars, periods, days)
        item["egalement_H53"] = "oui" if r.date < CUT else "non"
        if r.date < CUT:
            other = early.pop(r.id)
            for k, v in other.items():
                if k == "ecart_max_usd":
                    item[k] = max(v, item[k], key=Decimal)
                    continue
                if isinstance(v, Decimal):
                    check(abs(item[k] - v) < EPS, r.id, "H53", k)
                else:
                    check(item[k] == v, r.id, "H53", k)
        # Seule la date de la prochaine inscription d'achat du journal est lue.
        # Elle ne permet pas de savoir quels dollars ont servi à l'achat.
        for which, dates in purchases.items():
            action = ""
            delay = ""
            if which == "H55" or r.date < CUT:
                pos = dates.searchsorted(r.date, side="left")
                if pos < len(dates):
                    action = day(dates[pos])
                    delay = days.get_loc(dates[pos]) - days.get_loc(r.date)
            item[f"prochain_achat_{which}"] = action
            item[f"seances_avant_achat_{which}"] = delay
        if r.date < CUT and item["prochain_achat_H55"] < "1997":
            check(
                item["prochain_achat_H55"] == item["prochain_achat_H53"],
                r.id,
                "prochain achat",
            )
        output.append(item)
    check(not early, "retraits de H53 non retrouvés")
    check(sum(bool(row["ordre_bloque"]) for row in output) == 4, "ordres bloqués")
    return output


def frozen_decisions(folder, cases, days):
    """Lire les seuls libellés choisis, sans réexécuter la règle de sélection."""
    fields = ["period", "decision", "execution", "selected"]
    if folder == H53:
        fields.extend(["case", "code"])
    picks = pd.read_csv(
        folder / "decisions.csv.gz", usecols=fields, dtype=str, keep_default_na=False
    )
    if folder == H53:
        picks = picks[
            picks.period.eq("historical") & picks.code.eq("H53") & picks.case.eq("base")
        ]
    else:
        picks = picks[picks.period == "full"]
    check(
        picks.execution.is_unique
        and picks.execution.between(
            "1972-01-01", "1996-12-31" if folder == H53 else day(STOP)
        ).all(),
        folder,
        "dates des décisions",
    )
    picks = picks.set_index("execution")
    blocked = {}
    for r in cases:
        if folder == H53 and r["egalement_H53"] == "non":
            continue
        for stamp in [r["ordre_bloque"], r["dernier_mouvement"]]:
            if not stamp:
                continue
            observed = picks.loc[stamp]
            check(
                observed.decision == day(days[days.get_loc(pd.Timestamp(stamp)) - 1]),
                r["id"],
                "décision et mouvement",
            )
            chosen = r["id"] in observed.selected.split("|")
            if stamp == r["ordre_bloque"]:
                blocked[r["id"]] = (observed.decision, "oui" if chosen else "non")
            elif r["sens_dernier_mouvement"] == "buy":
                check(chosen, r["id"], stamp, "achat hors cible")
    return blocked


def snapshot_check(cases, known, bars, days):
    """Un seul arrêté semestriel par ancien titre, antérieur ou égal au dernier cours."""
    calendar = days[(days.year < 1996) & days.month.isin([6, 12])]
    checkpoints = calendar[~calendar.to_period("M").duplicated(keep="last")]
    check(len(checkpoints) == 52, "calendrier des arrêtés")
    target = {
        r["id"]: checkpoints.asof(pd.Timestamp(r["derniere_seance"]))
        for r in cases
        if r["id"] in known
    }
    subset = pd.read_parquet(
        SNAPSHOTS,
        columns=["ticker", "date", "PERMNO", "PRC"],
        filters=[
            [("ticker", "==", key), ("date", "==", stamp)]
            for key, stamp in target.items()
        ],
    )
    check(
        len(subset) == len(target) == 23 and subset.ticker.is_unique,
        "points de contrôle semestriels",
    )
    for r in subset.itertuples():
        observations = bars[r.ticker]
        price = observations.loc[observations.date == r.date]
        check(
            r.date == target[r.ticker]
            and r.PERMNO == known[r.ticker]["permno"]
            and len(price) == 1
            and price.iloc[0].source == "crsp"
            and price.iloc[0].close == r.PRC > 0,
            r.ticker,
            r.date,
            "prix et identifiant à l'arrêté",
        )
    return {key: day(stamp) for key, stamp in target.items()}


def event_check(cases, annotations):
    """Compatibilité entre les dates documentées, le fournisseur et le journal."""
    known_dates = 0
    members = pd.read_parquet(
        RECENT / "membership.parquet",
        columns=["ticker", "start"],
        filters=[
            [("ticker", "==", key), ("start", "==", pd.Timestamp(date))]
            for key, date in CHANGES.values()
        ],
    )
    check(
        len(members) == len(CHANGES)
        and {(r.ticker, day(r.start)) for r in members.itertuples()}
        == set(CHANGES.values()),
        "correspondances des entrées dans l'indice",
    )
    for r in cases:
        key = r["id"]
        when = annotations[key]["date_operation"]
        size = len(when)
        check(
            r["derniere_seance"][:size] <= when <= r["retrait"][:size],
            key,
            when,
            "date de l'événement hors de la fenêtre",
        )
        known_dates += size == 10
        check(
            r["seances_avant_achat_H55"] >= 1,
            key,
            "achat simultané ou absent",
        )
        if key in CHANGES:
            is_fox = key in ("FOXA-201903", "FOX-201903")
            check(
                CHANGES[key][1] == r["derniere_seance" if is_fox else "retrait"],
                key,
                "décalage de l'entrée",
            )
    fox = pd.read_parquet(
        RECENT / "prices.parquet",
        columns=["ticker", "dividends", "stock_splits"],
        filters=[
            ("ticker", "in", ["FOXA-201903", "FOX-201903"]),
            ("date", "==", pd.Timestamp("2019-03-19")),
        ],
    )
    check(
        len(fox) == 2 and fox.dividends.eq(0).all() and fox.stock_splits.eq(1).all(),
        "distribution Fox du 19 mars",
    )
    print("Dates au jour près dans l'intervalle de retrait", known_dates)


@lru_cache(maxsize=32)
def disclosure(doc):
    if doc.form == "N-30D":
        return sec.statement(doc)
    # Le prospectus reproduit la situation de 1994. Sa date de dépôt de 1996
    # l'interdit comme source de décision en 1995. Il ne sert qu'à l'identification.
    check(doc.form == "S-6EL24/A" and doc.as_of == "1994-12-31", "prospectus")
    path = DATA / "dated_spy" / f"{doc.accession}.txt"
    check(sec.digest(path) == doc.sha256, path)
    raw = path.read_text(encoding="latin-1")
    check(doc.accession in raw and "19960119" in raw, path)
    matches = re.findall(
        r"^Santa Fe Pacific Corp\.+\s+([0-9,]+)\s+([0-9,]+)\s*$", raw, re.MULTILINE
    )
    check(len(matches) == 1, path, "Santa Fe Pacific")
    return [(*[int(v.replace(",", "")) for v in matches[0]], "santafepacificcorp")]


def crosscheck(records, annotations, bars, days):
    docs = pd.read_csv(FILINGS, keep_default_na=False)
    docs = docs[(docs.filed <= day(STOP)) & docs.form.isin(["N-30D", "S-6EL24/A"])]
    output = []
    for record in records:
        identifier = record["id"]
        fact = annotations[identifier]
        if not fact["libelle_spy"]:
            continue
        doc = next(
            docs[docs.as_of < record["retrait"]]
            .sort_values("as_of", ascending=False)
            .itertuples()
        )
        hits = [row for row in disclosure(doc) if row[2] == fact["libelle_spy"]]
        check(len(hits) == 1, identifier, doc.accession, "nom ou classe")
        shares, price, name = hits[0]
        close_day = days.asof(pd.Timestamp(doc.as_of))
        row = bars[identifier].loc[bars[identifier].date == close_day]
        check(
            len(row) == 1 and row.iloc[0].source != "carried-patch",
            identifier,
            close_day,
        )
        close = Decimal(str(row.iloc[0].close))
        diff = abs(close * shares - price)
        check(diff <= Decimal("0.50001"), identifier, doc.accession, diff)
        output.append(
            {
                "id": identifier,
                "piece": doc.form,
                "situation": doc.as_of,
                "depot": doc.filed,
                "depot_apres_sortie": "oui"
                if doc.filed >= record["retrait"]
                else "non",
                "accession": doc.accession,
                "libelle_normalise": name,
                "quantite": shares,
                "valeur_usd": price,
                "seance": day(close_day),
                "cours_non_ajuste": close,
                "ecart_total_usd": diff,
                "source": doc.source,
            }
        )
    check(len(output) == 25, "contrôles sur déclarations", len(output))
    return output


def emitcsv(items):
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=list(items[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(items)
    return output.getvalue()


def dollars(x):
    return f"{x:,.2f}".replace(",", " ").replace(".", ",")


def render(records, annotations):
    lines = [
        "# Les 46 retraits sans cours, titre par titre",
        "",
        "Les lignes sont rangées de la plus récente à la plus ancienne. Le [rapport](RAPPORT.md) précise les limites de chaque rapprochement. Les prix et décotes viennent de l’archive des comptes. Les paiements annoncés figurent à côté de la pièce qui les décrit. Aucun paiement alternatif n’est imputé.",
        "",
        "Le délai compte les séances de la dernière cotation exclue à la première absence incluse. Un blocage indique qu’une vente ordinaire était déjà impossible selon la simulation. Les montants sont en dollars américains. Les identifiants sont ceux de l’archive, parfois attribués après l’événement.",
        "",
    ]
    for recent, title in [
        (True, "1997–2024 · H55 en continu"),
        (False, "1972–1996 · H53 et H55 en commun"),
    ]:
        lines += [
            "## " + title,
            "",
            "| Identifiant et émetteur | Dernier cours et retrait | Décote du journal | Opération et portée de la preuve |",
            "|---|---|---:|---|",
        ]
        for row in reversed(records):
            if (row["egalement_H53"] == "non") != recent:
                continue
            key = row["id"]
            e = annotations[key]
            label = f"`{key}`<br>{e['societe']}"
            n = row["seances_ecoulees"]
            price = (
                f"{row['derniere_seance']} à {str(row['cours']).replace('.', ',')}<br>Retrait le {row['retrait']}<br>{n} séance"
                + ("s" if n > 1 else "")
            )
            if row["ordre_bloque"]:
                price += f"<br>Blocage le {row['ordre_bloque']}"
                price += (
                    " (encore en cible)"
                    if row["cible_au_blocage"] == "oui"
                    else " (hors cible)"
                )
            links = " · ".join(
                f"[{e[f'source_{i}']}]({e[f'lien_{i}']})"
                for i in (1, 2, 3)
                if e[f"lien_{i}"]
            )
            event = f"**{e['date_operation']}** · {e['preuve']}<br>{e['operation']} {e['reserve']}<br>{links}"
            lines.append(
                f"| {label} | {price} | {dollars(row['decote_usd'])} | {event} |"
            )
        lines.append("")
    return "\n".join(lines)


def audit(online=False):
    verify_files()
    annotations = facts()
    known = names(online)
    first, full = tape(H53), tape(H55)
    days = sessions()
    bars, periods = data(full.loc[full.side == "exit", "id"].tolist())
    output = reconcile(first, full, bars, periods, days)
    cases = [row for row in output if row["seances_ecoulees"]]
    keys = {r["id"] for r in cases}
    check(keys == set(annotations), "fiches et retraits")
    check(
        set(known) == {r["id"] for r in cases if r["derniere_seance"] < "1996"},
        "noms des anciens titres",
    )
    checkpoints = snapshot_check(cases, known, bars, days)
    event_check(cases, annotations)
    blocked = frozen_decisions(H55, cases, days)
    check(
        len(blocked) == 4 and blocked == frozen_decisions(H53, cases, days),
        "décisions aux dates bloquées",
    )
    cross = crosscheck(cases, annotations, bars, days)
    check({r["id"] for r in cross} | set(known) == keys, "couverture des identités")
    for record in output:
        key = record["id"]
        record["decision_au_blocage"], record["cible_au_blocage"] = blocked.get(
            key, ("", "")
        )
        record["permno_ancien"] = known.get(key, {}).get("permno", "")
        record["libelle_ancien"] = known.get(key, {}).get("name", "")
        record["date_controle_permno"] = checkpoints.get(key, "")
        record["societe_verifiee"] = annotations.get(key, {}).get("societe", "")
        record["entree_indice_controlee"], record["date_entree"] = CHANGES.get(
            key, ("", "")
        )
    for name, subset in [
        ("H53", [r for r in cases if r["egalement_H53"] == "oui"]),
        ("H55 après 1996", [r for r in cases if r["egalement_H53"] == "non"]),
        ("H55", cases),
    ]:
        print(name, len(subset), "sans cours")
        print(
            "  Preuves", dict(Counter(annotations[r["id"]]["preuve"] for r in subset))
        )
        print(
            "  Contreparties des dossiers établis",
            dict(
                Counter(
                    annotations[r["id"]]["contrepartie"]
                    for r in subset
                    if annotations[r["id"]]["preuve"] == "établi"
                )
            ),
        )
        gaps = [r["seances_ecoulees"] for r in subset]
        print(
            "  Séances min, médiane, max",
            min(gaps),
            median(gaps),
            max(gaps),
            "une séance",
            gaps.count(1),
        )
        print(
            "  Sans volume",
            sum(r["volume"] == "" for r in subset),
            "lignes reportées écartées",
            sum(r["lignes_reportees_ecartees"] for r in subset),
        )
        print(
            "  Achat du compte dès la séance suivante",
            [r["id"] for r in subset if r["seances_avant_achat_H55"] == 1],
        )
    print(
        "Rapprochements SEC",
        len(cross),
        "dans",
        len({r["accession"] for r in cross}),
        "documents,",
        "dont rapprochements sur dépôt postérieur au retrait",
        sum(r["depot_apres_sortie"] == "oui" for r in cross),
    )
    print(
        "Écart maximal de la décomposition d’un retrait en USD",
        max(Decimal(r["ecart_max_usd"]) for r in output),
    )
    return {
        "retraits.csv": emitcsv(output),
        "identites_sec.csv": emitcsv(cross),
        "TABLEAU.md": render(cases, annotations),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--generer",
        action="store_true",
        help="Recréer uniquement les trois pièces de contrôle de ce dossier",
    )
    parser.add_argument(
        "--verifier-noms",
        action="store_true",
        help="Comparer aussi les noms à la table publique, sans cours",
    )
    args = parser.parse_args()
    pa.set_cpu_count(1)
    pa.set_io_thread_count(1)
    for name, body in audit(args.verifier_noms).items():
        file = HERE / name
        if args.generer:
            file.write_text(body, encoding="utf-8")
        check(file.read_text(encoding="utf-8") == body, file)
    print("Les 32 retraits de H53 et les 58 retraits de H55 concordent.")


if __name__ == "__main__":
    main()
