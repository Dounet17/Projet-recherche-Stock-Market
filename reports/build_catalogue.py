"""Importer les résultats existants dans SQLite puis produire les fiches hors ligne."""

import csv
import json
import sqlite3
import sys
import tempfile
from collections import Counter, defaultdict
from contextlib import closing
from math import isclose, isfinite, prod
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
LAB = HERE / "lab_2026-11"
WEB = ROOT / "web"
PAGE = WEB / "catalogue.html"
sys.path[:0] = [str(ROOT / "src"), str(HERE)]

from catalogue_checks import add_checks
from catalogue_verdicts import check_verdicts

import registry
from catalogue import DEFAULT, Catalogue

OTHER = {
    "H09": "evenement",
    "H14": "evenement",
    "H16": "operation",
    "H20": "evenement",
    "H26": "prevision",
}


def ordinal(month):
    year, num = map(int, month.split("-"))
    return 12 * year + num - 1


def iso(index):
    year, m = divmod(index, 12)
    return f"{year:04}-{m + 1:02}"


def indices(raw):
    result = {}
    for name in ("monthly", "annual", "long"):
        interval = 1 if name == "monthly" else 12
        origin = ordinal("1990-12" if interval == 1 else "1927-12")
        result[name] = {origin + k * interval: v for k, v in enumerate(raw[name])}
    return result


def annual(start, values, sp):
    """Années civiles, incluant la première ou dernière fraction d’année clairement étiquetée."""
    left = 0
    for right in range(1, len(values)):
        end = start + right - 1
        if end % 12 != 11 and right + 1 != len(values):
            continue
        begin = start + left
        if values[left] <= 0:
            raise ValueError("Impossible de mesurer un rendement après une ruine")
        ratio = (
            100 * (sp[end] / sp[begin - 1] - 1)
            if end in sp and begin - 1 in sp
            else None
        )
        yield (
            end // 12,
            iso(begin),
            iso(end),
            values[left],
            values[right],
            100 * (values[right] / values[left] - 1),
            ratio,
            int(begin % 12 == 0 and end % 12 == 11),
        )
        left = right


def paths(row):
    yield row["start"], row["end"], row.get("values")
    for start, values in row.get("origins", {}).items():
        yield start, row["end"], values
    for limits, values in row.get("spans", {}).items():
        start, end = limits.split("/")
        yield start, end, values


def add_account(db, bench, row, first, last, values):
    a, b = ordinal(first), ordinal(last)
    if iso(a) != first or iso(b) != last or not "1928-01" <= first <= last <= "2024-12":
        raise ValueError("Fenêtre hors calendrier")
    if not row["start"] <= first <= last <= row["end"]:
        raise ValueError("Fenêtre hors série")
    which = (
        "monthly" if first >= "1991-01" else "long" if last > "2015-12" else "annual"
    )
    sp = bench[which]
    if a - 1 not in sp or b not in sp:
        raise ValueError(f"Référence indisponible {first} à {last}")
    final = values[-1] if values is not None else row["final"]
    if not isfinite(final) or final < 0:
        raise ValueError("Solde final invalide")
    details = row.get("details", {}).get(first + "/" + last, {})
    drop = details.get("drawdown")
    # Les départs archivés peuvent utiliser des notes et des sources distinctes.
    note = row.get("originNotes", {}).get(first, row["note"])
    source = row.get("originSources", {}).get(first, row["source"])
    cur = db.execute(
        """INSERT INTO compte
           (serie,debut,fin,type,initial,final,indice,sp500,reference_etude,frais,dividendes,ordres,baisse_max_pct,note,source)
           VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        (
            row["key"],
            first,
            last,
            "courbe" if values is not None else "solde",
            10_000,
            final,
            which,
            10_000 * sp[b] / sp[a - 1],
            details.get("reference"),
            details.get("fees"),
            details.get("income"),
            details.get("orders"),
            None if drop is None else 100 * drop,
            note,
            source,
        ),
    )
    cid = cur.lastrowid
    if values is None:
        return
    if (
        len(values) != b - a + 2
        or values[0] != 10000
        or not all(isfinite(x) and x >= 0 for x in values)
    ):
        raise ValueError(f"Courbe invalide {row['key']} {first} {last}")
    db.executemany(
        "INSERT INTO solde VALUES(?,?,?)",
        ((cid, iso(i), v) for i, v in enumerate(values, a - 1)),
    )
    db.executemany(
        "INSERT INTO annee VALUES(?,?,?,?,?,?,?,?,?)",
        ((cid, *r) for r in annual(a, values, sp)),
    )


def add_journal(db, docs):
    """Classer les candidats avec les pièces qui étaient déjà publiées au signal."""
    seen = {}
    for code, slots in (("H47", 1), ("H48", 3), ("H51", 1)):
        for (
            day,
            close,
            as_of,
            filed,
            doc,
            names,
            ordered,
            scores,
            above,
            target,
        ) in docs[code]:
            record = (doc, as_of, filed, docs["links"][doc])
            if seen.get(doc, record) != record or filed >= day[:7] + "-01":
                raise ValueError(f"{code} {day} dépôt incohérent ou tardif")
            if doc not in seen:
                db.execute("INSERT INTO depot VALUES(?,?,?,?)", record)
                seen[doc] = record
            db.execute("INSERT INTO decision VALUES(?,?,?,?)", (code, day, close, doc))
            candidates = names.split("|")
            choices = target.split("|") if target else []
            ranks = ordered.split("|")
            if sorted(ranks) != sorted(candidates):
                raise ValueError("Écart avec la composition du dépôt")
            expected = []
            previous = float("inf")
            for rank, (symbol, score, ma) in enumerate(
                zip(ranks, scores.split("|"), above.split("|"), strict=True), start=1
            ):
                change = float(score)
                if not isfinite(change) or change > previous:
                    raise ValueError(f"Ordre de classement erroné {code} {day}")
                previous = change
                if rank <= slots and change > 0 and ma == "1":
                    expected.append(symbol)
                db.execute(
                    "INSERT INTO candidat VALUES(?,?,?,?,?,?,?,?)",
                    (
                        code,
                        day,
                        symbol,
                        candidates.index(symbol) + 1,
                        rank,
                        change,
                        int(ma),
                        int(symbol in choices),
                    ),
                )
            if expected != choices:
                raise ValueError(f"{code} {day} choix incohérent")
    for case, book in docs["orderBooks"].items():
        serie = "h51-" + case
        for day, rows in book.items():
            for o in rows:
                buy = o["side"] == "buy"
                if o["side"] not in ("sale", "buy") or (
                    buy and o["result"] == "filled" and o["price"] >= o["limit"]
                ):
                    raise ValueError("Sens ou limite de l’ordre incohérents")
                db.execute(
                    "INSERT INTO ordre VALUES(NULL,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (
                        "H51",
                        serie,
                        day or None,
                        o["placed"],
                        o["date"],
                        "achat" if buy else "vente",
                        o["symbol"],
                        o["qty"],
                        o["last"],
                        o["limit"] or None,
                        o["price"],
                        o["fee"],
                        o["cash"],
                        o["after"],
                        o["result"],
                    ),
                )
        n, fees = db.execute(
            "SELECT COUNT(*),sum(frais) FROM ordre WHERE serie=?", (serie,)
        ).fetchone()
        expected = db.execute(
            "SELECT ordres,frais FROM comparaison WHERE serie=?", (serie,)
        ).fetchone()
        if (
            expected is None
            or n != expected[0]
            or not isclose(fees, expected[1], abs_tol=0.001)
        ):
            raise ValueError("Ordres incohérents avec le compte H51")
    for serie, total, dividends in db.execute(
        "SELECT serie,final,dividendes FROM comparaison WHERE hypothese_id='H51'"
    ):
        book = "h51-base" if serie == "h51-no_income" else serie
        closing_cash = db.execute(
            "SELECT apres FROM ordre WHERE serie=? AND signal IS NULL AND sens='vente'",
            (book,),
        ).fetchall()
        if (
            len(closing_cash) != 1
            or dividends is None
            or not isclose(closing_cash[0][0] + dividends, total, abs_tol=0.001)
        ):
            raise ValueError("Liquidation et dividendes incompatibles " + serie)


def add_snapshots(db, docs):
    """Rapprocher le compte avant chaque décision avec ses seuls mouvements passés."""
    for case in ("base", "delay"):
        key = "h51-" + case
        book = docs["orderBooks"][case]
        snapshots = docs["atDecision"][case]
        dates = [entry[0] for entry in docs["H51"]]
        if len(dates) != 84 or sorted(snapshots) != dates:
            raise ValueError(f"{key} situations au choix incomplètes")
        for day, close, *_, target in docs["H51"]:
            r = snapshots[day]
            prior = db.execute(
                """SELECT execution,sens,symbole,quantite,apres,frais FROM ordre
                   WHERE serie=? AND execution<=? ORDER BY execution""",
                (key, day),
            ).fetchall()
            symbol, shares, cash = "", 0, 1000000
            if prior:
                date, side, title, size, after, _ = prior[-1]
                cash = round(100 * after)
                if side == "achat":
                    symbol = title
                    shares = size * prod(
                        s["factor"]
                        for s in docs["heldSplits"][case]
                        if s["symbol"] == title and date < s["date"] <= day
                    )
            fees = sum(round(100 * order[5]) for order in prior)
            rights = db.execute(
                """SELECT coalesce(sum(droit_centimes),0) FROM droit
                   JOIN compte ON compte_id=id WHERE serie=? AND detachement<=?""",
                (key, day),
            ).fetchone()[0]
            amount = cash + rights + (r["mark"] * shares + 50) // 100
            if (symbol, shares, cash, fees, rights, amount) != (
                r["symbol"],
                r["shares"],
                r["cash"],
                r["fees"],
                r["income"],
                r["net"],
            ):
                raise ValueError(f"{key} situation incohérente au {day}")
            # Après le contrôle du solde précédent, vérifier le rattachement au bon ordre.
            orders = book.get(day, [])
            expected = []
            if target != symbol:
                if symbol:
                    expected.append(("sale", symbol))
                if target:
                    expected.append(("buy", target))
            if [(o["side"], o["symbol"]) for o in orders] != expected or (
                orders
                and (
                    orders[0]["placed"] != (day if case == "base" else close)
                    or round(100 * orders[0]["cash"]) != cash
                    or (symbol and orders[0]["qty"] != shares)
                )
            ):
                raise ValueError(f"{key} ordre incompatible avec le choix du {day}")
            db.execute(
                "INSERT INTO situation_choix VALUES(?,?,?,?,?,?,?,?,?,?)",
                (
                    "H51",
                    key,
                    day,
                    symbol or None,
                    shares,
                    r["mark"] / 10000,
                    cash,
                    rights,
                    fees,
                    amount,
                ),
            )


def populate(
    db,
    data,
    *,
    registered=registry.PATH,
    measured=LAB / "mesures_sans_portefeuille.csv",
):
    """Une seule transaction, avec contrôles des identifiants, dates et capitaux."""
    db.executescript((HERE / "catalogue.sql").read_text())
    studies = registry.load(registered)
    issues = registry.check(studies)
    if issues:
        raise ValueError(issues)
    display = {d["id"]: d for d in data["registry"]}
    if set(display) != set(studies.id) or len(display) != len(data["registry"]):
        raise ValueError("Registre et export désynchronisés")
    check_verdicts(data["registry"], data["series"])
    curves = {r["id"] for r in data["series"] if "values" in r}
    balances = {r["id"] for r in data["series"]}
    refs = {}
    for row in studies.to_dict("records"):
        key = row["id"]
        page = display[key]
        kind = (
            "portefeuille"
            if key in curves
            else "solde"
            if key in balances
            else page.get("kind") or OTHER[key]
        )
        if (
            row["rapport"] != page["report"]
            or (
                row["statut"] == "reussie"
                and page["verdict"] not in {"historique", "confirmee"}
            )
            or (row["statut"] != "reussie" and page["verdict"] != row["statut"])
        ):
            raise ValueError("Verdict ou rapport divergent " + key)
        if (row["titre"], row["statut"], row["resultat"]) != (
            page["title"],
            page["status"],
            page["result"],
        ):
            raise ValueError("Verdict ou résumé divergent " + key)
        refs[key] = row["rapport"]
        fields = tuple(row[k] for k in registry.COLUMNS) + (
            page["verdict"],
            kind,
            page["info"],
            page.get("testedKey"),
        )
        db.execute(
            "INSERT INTO hypothese VALUES(" + ",".join("?" * len(fields)) + ")", fields
        )
    db.executemany(
        "INSERT INTO lien VALUES(?,?)",
        (
            (row.id, parent)
            for row in studies.itertuples()
            for parent in row.liee_a.split()
        ),
    )
    order = Counter()
    with measured.open() as stream:
        measures = list(csv.DictReader(stream))
    for study in display.values():
        for m in study.get("measures", []):
            measures.append({**m, "id": study["id"]})
    for record in measures:
        h = record["id"]
        order[h] += 1
        if (
            not isfinite(float(record["valeur"]))
            or not 0 <= int(record["decimales"]) <= 10
        ):
            raise ValueError("Valeur de mesure invalide")
        db.execute(
            "INSERT INTO mesure VALUES(?,?,?,?,?,?,?,?)",
            (
                h,
                order[h],
                record["periode"],
                record["indicateur"],
                float(record["valeur"]),
                record["unite"],
                int(record["decimales"]),
                display[h].get("measureSource", refs[h]),
            ),
        )
    pending = {
        k
        for k, page in display.items()
        if page.get("kind") == "sans_resultat"
        and page["status"] in {"proposee", "protocole_fige", "abandonnee"}
    }
    if set(studies.id) - balances - pending != set(order):
        raise ValueError(
            "Certaines études sans compte n’ont pas leur mesure spécifique"
        )
    bench = indices(data["sp"])
    for name, d in bench.items():
        db.executemany(
            "INSERT INTO indice VALUES(?,?,?)",
            ((name, iso(m), value) for m, value in d.items()),
        )
    for r in data["series"]:
        tested = r["key"] == display[r["id"]].get("testedKey")
        db.execute(
            "INSERT INTO serie VALUES(?,?,?,?,?,?,?)",
            (
                r["key"],
                r["id"],
                r["name"],
                int(not r.get("extra")),
                int(tested),
                r["start"],
                r["end"],
            ),
        )
        for start, end, values in paths(r):
            add_account(db, bench, r, start, end, values)
    add_journal(db, data["public"])
    add_checks(db)
    add_snapshots(db, data["public"])
    validate(db)


def validate(db):
    if (
        db.execute("PRAGMA foreign_key_check").fetchall()
        or db.execute("PRAGMA integrity_check").fetchone()[0] != "ok"
    ):
        raise ValueError("Catalogue incomplet ou corrompu")
    if (
        db.execute("""SELECT count(*) FROM comparaison WHERE test_reussi""").fetchone()
        != db.execute(
            """SELECT count(*) FROM hypothese WHERE statut='reussie'"""
        ).fetchone()
    ):
        raise ValueError("Dates du test de référence absentes")
    if db.execute("""SELECT 1 FROM hypothese h LEFT JOIN serie s ON s.cle=h.cle_testee AND s.hypothese_id=h.id
                     WHERE h.statut='reussie' AND (s.cle IS NULL OR NOT s.test_reussi) LIMIT 1""").fetchone():
        raise ValueError("Compte de réussite absent")
    for a, b in db.execute("""SELECT c.final,s.capital FROM compte c LEFT JOIN solde s
                           ON s.compte_id=c.id AND s.mois=c.fin WHERE c.type='courbe'"""):
        if b is None or not isclose(a, b, abs_tol=1e-8):
            raise ValueError("Solde archivé différent du dernier point")
    if db.execute(
        """SELECT 1 FROM compte c JOIN annee a ON a.compte_id=c.id WHERE c.type='solde' LIMIT 1"""
    ).fetchone():
        raise ValueError("Trajectoire inventée")


def projection(db_path):
    """Les fiches proviennent uniquement des mêmes tables que les requêtes SQL."""
    with Catalogue(db_path) as catalogue:
        studies = catalogue.fiches()
        by_study = {r["id"]: r for r in studies}
        for study in studies:
            study.update(comptes=[], mesures=[])
            check = catalogue.verification(study["id"])
            if check:
                study["verification"] = check
        by_study["H51"]["spy"] = catalogue.comparaison_spy()
        by_study["H53"]["cumuls"] = [
            dict(r)
            for r in catalogue.db.execute(
                "SELECT * FROM indice_cumule ORDER BY fin_observation"
            )
        ]
        for m in catalogue.db.execute(
            "SELECT * FROM mesure ORDER BY hypothese_id,rang"
        ):
            by_study[m["hypothese_id"]]["mesures"].append(dict(m))
        annuals = defaultdict(list)
        for record in catalogue.db.execute("""SELECT compte_id,an,round(rendement_pct,5),round(sp500_pct,5),
                    round(capital_fin,4),debut,fin,complete FROM annee ORDER BY compte_id,an"""):
            annuals[record[0]].append(tuple(record)[1:])
        series = {}
        for account in catalogue.db.execute("""SELECT * FROM comparaison
              ORDER BY hypothese_id, principal DESC, test_reussi DESC, compte_id"""):
            c = dict(account)
            key = c["serie"]
            if key not in series:
                series[key] = {
                    "key": key,
                    "name": c["nom"],
                    "main": bool(c["principal"]),
                    "tested": bool(c["regle_reussie"]),
                    "cases": [],
                }
                by_study[c["hypothese_id"]]["comptes"].append(series[key])
            case = {
                k: c[k]
                for k in (
                    "test_reussi",
                    "debut",
                    "fin",
                    "final",
                    "sp500",
                    "frais",
                    "dividendes",
                    "ordres",
                    "baisse_max_pct",
                    "reference_etude",
                    "source",
                    "note",
                )
            }
            case["annual"] = annuals[c["compte_id"]]
            audit = catalogue.diagnostics(c["compte_id"])
            case.update({k: v for k, v in audit.items() if v})
            series[key]["cases"].append(case)
        n_accounts = catalogue.db.execute("SELECT count(*) FROM compte").fetchone()[0]
        return {"studies": studies, "series": len(series), "accounts": n_accounts}


def build(data, *, overview=None):
    with tempfile.TemporaryDirectory(dir=WEB) as tmp:
        database = Path(tmp) / DEFAULT.name
        page = Path(tmp) / PAGE.name
        with closing(sqlite3.connect(database)) as conn, conn:
            populate(conn, data)
        info = projection(database)
        template = (HERE / "catalogue_template.html").read_text()
        assert template.count("CATALOGUE_DATA") == 1
        marker = "/* VERIFICATION_JS */"
        if template.count(marker) != 1:
            raise ValueError("Section de vérification absente ou ambiguë")
        template = template.replace(
            marker, (HERE / "catalogue_verifications.js").read_text()
        )
        payload = json.dumps(
            info, ensure_ascii=False, allow_nan=False, separators=(",", ":")
        ).replace("<", r"\u003c")
        page.write_text(template.replace("CATALOGUE_DATA", payload))
        if overview is not None:
            curve_page = Path(tmp) / "toutes_hypotheses.html"
            curve_page.write_text(overview)
            curve_page.replace(WEB / curve_page.name)
        database.replace(DEFAULT)
        page.replace(PAGE)
        print(PAGE, len(info["studies"]), "fiches,", info["accounts"], "comptes datés")


def published(path=WEB / "toutes_hypotheses.html"):
    """Lire le JSON déjà publié sans interpréter le HTML ni exécuter de JavaScript."""
    html = path.read_text()
    marker = '<script type="application/json" id="payload">'
    if html.count(marker) != 1:
        raise ValueError("Export introuvable ou ambigu")
    return json.loads(html.split(marker, 1)[1].split("</script>", 1)[0])


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--depuis-export",
        action="store_true",
        help="Recréer les fiches et SQLite avec le comparateur local publié",
    )
    if parser.parse_args().depuis_export:
        build(published())
    else:
        sys.path.insert(0, str(HERE))
        from build_overview import collect

        build(collect())
