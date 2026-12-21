"""Vérification indépendante H47 et H48. Lecture seule après publication du manifeste.

Exécuter venv/bin/python -IB reports/verify_published_picks.py. Aucun import des
simulateurs ni du collecteur SEC. Seuls les choix existants et la chronologie
des ordres sont vérifiés. Aucun calcul de montant, de solde ou de rendement du compte.
"""

import hashlib
import html
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "reports/lab_2026-11"
SPY = LAB / "dated_spy"
OUT = LAB / "rotation_publique/results"
MANIFEST = OUT / "manifest.json"
PRICES = ROOT / "data/dated_members/prices.parquet"
MEMBERS = ROOT / "data/dated_members/membership.parquet"
FRENCH = ROOT / "data/french/factors_data.parquet"
INDEX = ROOT / "data/rotation_publique/SP500TR.parquet"

# Correspondances par nom d'émetteur et classe, indépendantes de la colonne
# symbol et de links.csv. Les justificatifs figurent dans dated_spy/README.md.
ISSUERS = {
    "GE": "generalelectricco",
    "T-200511": "attcorp",
    "T": "sbccommunicationsinc attinc",
    "XOM": "exxoncorp exxonmobilcorp",
    "KO": "cocacolaco cocacolacothe thecocacolaco",
    "MRK": "merckcoinc",
    "MO": "philipmorriscompaniesinc philipmorriscosinc altriagroupinc",
    "RDS-A": "royaldutchpetroleumco",
    "PG": "proctergambleco theproctergambleco",
    "JNJ": "johnsonjohnson johnsonjohnsoncompany johnsonjohnsonco",
    "IBM": "internationalbusinessmachinescorp",
    "INTC": "intelcorp",
    "MSFT": "microsoftcorp",
    "PFE": "pfizerinc",
    "WMT": "walmartstoresinc",
    "CSCO": "ciscosystemsinc",
    "LU-200611": "lucenttechnologiesinc",
    "C": "citigroupinc",
    "ORCL": "oraclecorp",
    "AIG": "americaninternationalgroupinc",
    "EMC-201609": "emccorp",
    "BAC": "bankofamericacorp",
    "JPM": "jpmorganchaseco",
    "CVX": "chevroncorp",
    "AAPL": "appleinc",
    "WFC": "wellsfargoco",
    "GOOGL": "googleincclassa alphabetincclassa",
    "GOOG": "alphabetincclassc",
    "BRK-B": "berkshirehathawayincclassb",
    "META": "facebookincclassa metaplatformsincclassa",
    "AMZN": "amazoncominc",
    "V": "visaincclassa",
    "TSLA": "teslainc",
    "NVDA": "nvidiacorp",
    "UNH": "unitedhealthgroupinc",
    "LLY": "elilillyco",
    "AVGO": "broadcominc",
}
BY_NAME = {name: asset for asset, names in ISSUERS.items() for name in names.split()}


def symbol(asset, day):
    # Le changement de symbole de SBC a lieu après la fusion, le 1er décembre.
    # https://www.sec.gov/Archives/edgar/data/1333976/000087562605002021/s487.txt (note 4)
    dated = {
        "XOM": ("1999-12-01", "XON"),
        "T": ("2005-12-01", "SBC"),
        "GOOGL": ("2014-04-03", "GOOG"),
        "META": ("2022-06-09", "FB"),
    }
    if asset in dated and day < dated[asset][0]:
        return dated[asset][1]
    if asset == "RDS-A":
        return "RD"
    if asset == "BRK-B":
        return "BRK.B"
    return asset.split("-")[0]


def check(ok, *info):
    if not ok:
        raise ValueError("Écart " + " ".join(map(str, info)))


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def require_manifest():
    if not MANIFEST.is_file():
        raise SystemExit("Vérification interdite avant la publication du manifeste.")


def verify_files():
    require_manifest()
    archive = json.loads(MANIFEST.read_text())
    for path in (
        PRICES,
        MEMBERS,
        FRENCH,
        INDEX,
        SPY / "filings.csv",
        SPY / "holdings.csv",
    ):
        check(
            digest(path) == archive["inputs"][str(path.relative_to(ROOT))],
            "empreinte",
            path,
        )
    for name in ("decisions.csv.gz", "links.csv", "trades.csv.gz"):
        check(digest(OUT / name) == archive["outputs"][name], "empreinte", name)
    protocol = OUT.parent / "PROTOCOLE.md"
    check(
        digest(protocol) == archive["code"][str(protocol.relative_to(ROOT))],
        "protocole",
    )


def compact(text):
    return re.sub(r"[^a-z0-9]", "", text.lower())


def statement(doc):
    """Lire les paires quantité, valeur en texte continu, sans dépendre des cellules HTML."""
    path = ROOT / "data/dated_spy" / f"{doc.accession}.txt"
    check(digest(path) == doc.sha256, path)
    raw = path.read_text(encoding="latin-1").partition("</DOCUMENT>")[0]
    header = raw.partition("<DOCUMENT>")[0]
    for key, expected in {
        "CENTRAL INDEX KEY:": "0000884394",
        "ACCESSION NUMBER:": doc.accession,
        "CONFORMED SUBMISSION TYPE:": doc.form,
        "FILED AS OF DATE:": doc.filed.replace("-", ""),
        "<ACCEPTANCE-DATETIME>": compact(doc.accepted_header_et),
    }.items():
        check(re.search(re.escape(key) + r"\s*(\S+)", header)[1] == expected, path, key)
    base = (
        "https://www.sec.gov/Archives/edgar/data/884394/"
        + doc.accession.replace("-", "")
        + "/"
    )
    check(
        doc.source.startswith(base) and doc.source[len(base) :] in raw,
        path,
        "lien EDGAR",
    )
    body = " ".join(html.unescape(re.sub(r"<[^>]*>", " ", raw)).split())
    # La date dans le corps prévaut sur la métadonnée erronée de septembre 2014.
    start = re.search(
        r"Sch?edule of Investments\s+(March 31|September 30|December 31),\s*(\d{4})",
        body,
        re.IGNORECASE,
    )
    month = {"march 31": "03-31", "september 30": "09-30", "december 31": "12-31"}
    check(
        doc.as_of
        == start[2] + "-" + month[start[1].lower()]
        < doc.filed
        <= "2024-12-31",
        path,
        "date de situation",
    )
    table = body[start.end() :]
    head = re.search("Common Stocks Shares Value", table, re.IGNORECASE)
    total = re.search("Total (?:Common Stocks|Investments)", table, re.IGNORECASE)
    check(
        f"{doc.total_usd:,}" in table[total.start() : total.start() + 120],
        path,
        "total publié",
    )
    text = table[head.end() : total.start()].replace("Phillips 66 ", "Phillips66 ")
    pattern = r"(?<!\S)([0-9]{1,3}(?:,[0-9]{3})*)\s+\$?\s*([0-9]{1,3}(?:,[0-9]{3})*)\b"
    rows = []
    prev = 0
    for pair in re.finditer(pattern, text):
        qty, value = [int(g.replace(",", "")) for g in pair.groups()]
        label = compact(text[prev : pair.start()])
        # Deux numéros de page consécutifs dans des dépôts en texte brut.
        if label.rstrip("s") != "seeaccompanyingnotestofinancialstatement":
            rows.append((qty, value, label))
        prev = pair.end()
    check(len(rows) == doc.raw_rows, path, "nombre brut de lignes")
    if doc.as_of == "2019-09-30":
        # Deux blocs identiques de trois lignes dans le même dépôt.
        repeat = [r for r, count in Counter(rows).items() if count == 2]
        check(
            len(repeat) == 3 and sum(r[1] for r in repeat) == 3_619_448_116,
            path,
            "doublons",
        )
        rows = list(dict.fromkeys(rows))
    check(
        len(rows) == doc.holdings and sum(r[1] for r in rows) == doc.total_usd,
        path,
        "somme des lignes",
    )
    return sorted(rows, key=lambda r: -r[1])


def published():
    require_manifest()
    docs = pd.read_csv(SPY / "filings.csv", keep_default_na=False)
    names = pd.read_csv(SPY / "holdings.csv", keep_default_na=False)
    links = pd.read_csv(OUT / "links.csv", keep_default_na=False)
    check(len(names) == len(links) == 450, "nombre de positions")
    check(not links.duplicated(["accession", "rank"]).any(), "identifiants répétés")
    keys = links.set_index(["accession", "rank"])
    originals = {}
    history = {}
    for doc in (
        docs[docs.form.isin(["N-30D", "N-30D/A"])].sort_values("filed").itertuples()
    ):
        rows = statement(doc)
        if doc.form.endswith("/A"):
            check(originals[doc.as_of] == rows, doc.accession, "amendement")
            continue
        check(doc.as_of not in originals, doc.accession, "original répété")
        originals[doc.as_of] = rows
        check(
            rows[9][1] == doc.tenth_usd > doc.eleventh_usd == rows[10][1],
            doc.accession,
            "seuil",
        )
        check(
            sum(x[1] for x in rows[:10]) == doc.top10_usd,
            doc.accession,
            "total des dix lignes",
        )
        ids = []
        group = names[names.accession == doc.accession].sort_values("rank")
        for i, pick in enumerate(group.itertuples(), 1):
            qty, value, label = rows[i - 1]
            # Retirer une éventuelle répétition de l'en-tête et le renvoi (a).
            # Le « A » d'une classe A fait partie du nom et doit rester présent.
            name = label.rsplit("commonstockssharesvalue", 1)[-1]
            if name not in BY_NAME:
                name = name.removesuffix("a")
            asset = BY_NAME[name]
            check(
                i == pick.rank
                and (qty, value) == (pick.shares, pick.value_usd)
                and name == compact(pick.name),
                doc.accession,
                i,
                label,
                pick.name,
            )
            check(
                (doc.as_of, doc.filed, doc.source)
                == (pick.as_of, pick.filed, pick.source),
                doc.accession,
                i,
                "preuve",
            )
            check(
                pick.symbol == symbol(asset, doc.as_of)
                and pick.symbol_at_filing == symbol(asset, doc.filed),
                doc.accession,
                i,
                "nom à la date",
            )
            link = keys.loc[(doc.accession, i)]
            check(
                (link.as_of, link.filed, link.symbol, link.id)
                == (doc.as_of, doc.filed, pick.symbol, asset),
                doc.accession,
                i,
                "identité",
            )
            ids.append(asset)
        check(len(set(ids)) == len(ids) == 10, doc.accession, "classes d'actions")
        history[doc.accession] = (doc, ids)
    check(
        len(history) == 45
        and sum(map(len, originals.values())) == 22600
        and (docs.form == "N-30D/A").sum() == 2,
        "couverture SEC",
    )
    print(
        "45 états, 2 amendements, 22 600 lignes originales et 450 identités vérifiées."
    )
    return history


def observations(history):
    require_manifest()
    # Deux calendriers indépendants. Aucun niveau de l'indice n'intervient.
    french = pd.read_parquet(FRENCH, columns=[]).index
    index = pd.read_parquet(INDEX, columns=[]).index
    days = french[(french.year >= 1992) & (french.year <= 2024)]
    check(
        days.equals(index[(index.year >= 1992) & (index.year <= 2024)])
        and days.is_unique
        and days.is_monotonic_increasing,
        "calendriers",
    )
    ids = sorted({key for _, keys in history.values() for key in keys})
    filters = [("ticker", "in", ids)]
    membership = pd.read_parquet(MEMBERS, filters=filters)
    intervals = {
        key: list(group[["start", "end"]].itertuples(index=False, name=None))
        for key, group in membership.groupby("ticker")
    }
    data = pd.read_parquet(
        PRICES,
        columns=["date", "ticker", "adj_close", "source"],
        filters=[*filters, ("date", ">=", days[0]), ("date", "<=", days[-1])],
    )
    check(not data.duplicated(["date", "ticker"]).any(), "clôtures en double")
    # Dictionnaires clairsemés. Un jour manquant ne correspond jamais à la veille.
    known = data[
        (data.source != "carried-patch")
        & (data.adj_close > 0)
        & (data.adj_close < math.inf)
    ]
    values = {
        key: dict(zip(group.date, group.adj_close, strict=True))
        for key, group in known.groupby("ticker")
    }

    def member(key, date):
        return any(
            lo <= date and (pd.isna(hi) or date < hi) for lo, hi in intervals[key]
        )

    for doc, keys in history.values():
        day = days.asof(pd.Timestamp(doc.as_of))
        for key in keys:
            check(
                member(key, day) and day in values[key],
                day,
                key,
                "appartenance et cours à la situation",
            )
    print(
        f"{len(days)} séances communes aux deux calendriers, {len(ids)} séries identifiées."
    )
    return days, values, member


def compare(actual, expected):
    for field, want in expected.items():
        got = actual[field]
        check(
            got == want,
            actual["code"],
            actual["decision"],
            field,
            "journal",
            repr(got),
            "vérification",
            repr(want),
        )


def review_picks(code, full, history, days, values, member):
    full = full.to_dict("records")
    months = pd.period_range("1997-01", "2024-12", freq="M")
    check(len(full) == len(months) == 336, code, "nombre de décisions")
    count, slots = (7, 1) if code == "H47" else (10, 3)
    dates = list(days)
    stats = Counter()
    allocation = Counter()
    filings = set()
    lag = []
    choices = {}
    for month, row in zip(months, full, strict=True):
        first = month.start_time
        earliest = (month - 18).start_time
        j = days.searchsorted(first)
        decision, execution = dates[j : j + 2]
        stamp = decision.date().isoformat()
        # La date de dépôt fixe la disponibilité, la situation détermine la priorité.
        available = [
            (doc, ids)
            for doc, ids in history.values()
            if earliest <= pd.Timestamp(doc.filed) < first
        ]
        check(available, code, stamp, "absence d'état sur cette archive")
        doc, ids = max(available, key=lambda pair: pair[0].as_of)
        filings.add(doc.accession)
        lag.append((first - pd.Timestamp(doc.filed)).days)
        keys = ids[:count]
        window = dates[j - 199 : j + 1]
        check(len(window) == 200 and window[-1] == decision, code, stamp, "historique")
        ranking = []
        for key in keys:
            if not member(key, decision):
                stats["hors_indice"] += 1
                continue
            series = values[key]
            if not all(d in series for d in window):
                stats["incomplet"] += 1
                continue
            stats["classés"] += 1
            base = series[window[-127]]
            mean = math.fsum(series[d] for d in window) / 200
            score = round(series[decision] / base, 10) - 1
            trend = round(series[decision] / mean, 10) > 1
            ranking.append((key, score, trend))
        # Le tri Python demeure stable, donc les ex aequo conservent leur rang du fonds.
        ranking.sort(key=lambda triple: -triple[1])
        chosen = [k for k, score, trend in ranking[:slots] if score > 0 and trend]
        allocation[len(chosen)] += 1
        stats["places_refusées"] += len(ranking[:slots]) - len(chosen)
        if len(chosen) < slots and any(
            score > 0 and trend for _, score, trend in ranking[slots:]
        ):
            stats["mois_sans_repêchage"] += 1

        def labels(sequence, date=stamp):
            return "|".join(symbol(k, date) for k in sequence)

        compare(
            row,
            {
                "decision": stamp,
                "execution": execution.date().isoformat(),
                "accession": doc.accession,
                "as_of": doc.as_of,
                "filed": doc.filed,
                "source": doc.source,
                "universe": str(len(keys)),
                "slots": str(slots),
                "candidates": labels(keys),
                "ranked": labels(k for k, _, _ in ranking),
                "scores": "|".join(f"{score:.10f}" for _, score, _ in ranking),
                "filter": "|".join(str(int(trend)) for _, _, trend in ranking),
                "selected": labels(chosen),
                "asset_ids": "|".join(chosen),
            },
        )
        choices[execution] = set(chosen)
    check(filings == set(history), code, "états non exploités")
    print(
        f"{code} · {len(full)} décisions, {stats['classés']} lignes classées, {stats['hors_indice']} hors indice, {stats['incomplet']} historiques incomplets."
    )
    print(
        f"  Du dépôt au premier jour civil, {min(lag)} à {max(lag)} jours. Mois par nombre de titres ciblés {dict(sorted(allocation.items()))}."
    )
    print(
        f"  {stats['places_refusées']} places écartées par les filtres, dont {stats['mois_sans_repêchage']} mois avec une autre ligne admissible non repêchée."
    )
    return choices


def review_orders(code, trades, choices, days, values, member):
    """Vérifier les événements du journal sans établir les poids ni les soldes."""
    check(
        trades.date.is_monotonic_increasing
        and not trades.duplicated(["date", "asset"]).any(),
        code,
        "chronologie des transactions",
    )
    events = {
        pd.Timestamp(day): dict(zip(tape.asset, tape.side, strict=True))
        for day, tape in trades.groupby("date")
    }
    check(events.keys() <= choices.keys() | {days[-1]}, code, "ordre hors date")
    previous = set()
    for day in days[days.year >= 1997]:
        target = set() if day == days[-1] else choices.get(day, previous)
        for key in previous | target:
            # Aucun blocage ni sortie d'indice n'est déclaré dans les deux comptes.
            check(
                member(key, day) and day in values[key],
                code,
                day,
                key,
                "prix ou présence dans l'indice",
            )
        tape = events.get(day, {})
        for key in target - previous:
            check(tape.get(key) == "buy", code, day, key, "entrée")
        for key in previous - target:
            check(
                tape.get(key) == ("final" if day == days[-1] else "sell"),
                code,
                day,
                key,
                "vente ou clôture",
            )
        for key, side in tape.items():
            allowed = {
                "buy": target,
                "sell": previous,
                "final": previous if day == days[-1] else set(),
            }
            check(
                key in allowed.get(side, set()),
                code,
                day,
                key,
                side,
                "mouvement imprévu",
            )
        previous = target
    print(
        f"  {len(trades)} ordres vérifiés, aucun cours manquant entre entrée et sortie."
    )


def main():
    if len(sys.argv) != 1:
        raise SystemExit("Aucun paramètre autorisé.")
    verify_files()
    history = published()
    days, values, member = observations(history)
    log = pd.read_csv(OUT / "decisions.csv.gz", dtype=str, keep_default_na=False)
    tape = pd.read_csv(
        OUT / "trades.csv.gz",
        usecols=["code", "period", "date", "asset", "side"],
        dtype=str,
        keep_default_na=False,
    )
    for code in ("H47", "H48"):
        group = log[log.code == code]
        full = group[group.period == "full"].drop(columns="period")
        choices = review_picks(code, full, history, days, values, member)
        review_orders(
            code,
            tape[(tape.period == "full") & (tape.code == code)],
            choices,
            days,
            values,
            member,
        )
        # Les comptes redémarrés publient les mêmes choix sur les mois communs.
        for term, lo, hi in [
            ("historical", "1997", "2017"),
            ("design", "2018", "2024"),
            ("first", "1997", "2006"),
            ("second", "2007", "2017"),
        ]:
            expected = full[full.decision.str[:4].between(lo, hi)]
            actual = group[group.period == term].drop(columns="period")
            check(
                actual.reset_index(drop=True).equals(expected.reset_index(drop=True)),
                code,
                term,
                "choix communs",
            )
    print(
        "672 décisions conformes, sous-périodes concordantes. Les montants ne sont pas contrôlés ici."
    )


if __name__ == "__main__":
    main()
