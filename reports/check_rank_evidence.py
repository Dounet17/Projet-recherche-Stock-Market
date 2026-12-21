"""Tester l'influence des divergences de prix signalées sur les classements archivés.

Calcul local, sans simulation de portefeuille. On repart toujours des positions
ciblées précédemment dans le journal d'origine, jamais d'un classement corrigé.
La sortie standard sert à exporter les contrôles avec --table. Sans ce paramètre
on exige la concordance avec les pièces publiées.
"""

import argparse
import csv
import hashlib
import io
import json
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "reports/lab_2026-11"
HERE = LAB / "controle_2026-12-21/classements"
OUT = LAB / "long_rotation/results"
EARLY = LAB / "early_rotation/results"
FOCUS = HERE.parent / "cotations/divergences.csv"
TABLES = ("signaux", "variations", "choix")
PERIODS = {
    "H55": ("full", 1972, 2024),
    "H55_97": ("post", 1997, 2024),
    "H55_97_17": ("historical", 1997, 2017),
    "H55_18": ("design", 2018, 2024),
    "H53": ("historical", 1972, 1996),
}


def ensure(ok, detail):
    if not ok:
        raise ValueError(detail)


def check_archive():
    manifest = json.loads((OUT / "manifest.json").read_text())
    files = [
        f"data/{folder}/{file}.parquet"
        for folder in ("dated_members", "historical_members")
        for file in ("prices", "membership")
    ]
    files += [
        "data/dated_caps/gspc_long.parquet",
        str((EARLY / "decisions.csv.gz").relative_to(ROOT)),
    ]
    entries = [(ROOT / f, manifest["inputs"][f]) for f in files]
    entries.append((OUT / "decisions.csv.gz", manifest["outputs"]["decisions.csv.gz"]))
    for path, digest in entries:
        with path.open("rb") as stream:
            ensure(hashlib.file_digest(stream, "sha256").hexdigest() == digest, path)


@dataclass(frozen=True)
class Quote:
    name: str
    i: int
    day: str
    factor: float
    basis: str
    bp: float


def observations(path, days, prices):
    """Repérer chaque facteur par ses deux séances, avant examen des scores."""
    result = []
    with path.open() as stream:
        for record in csv.DictReader(stream):
            name = record["ticker"]
            i = days.get_loc(pd.Timestamp(record["date"]))
            ensure(
                i > 0 and days[i - 1] == pd.Timestamp(record["previous"]),
                f"Départ de variation à contrôler pour {name} le {days[i]}",
            )
            ratio = prices[name][i] / prices[name][i - 1]
            new = float(record["reference"])
            bp = float(record["gap_bp"])
            ensure(
                abs(ratio - float(record["archived"])) < 1e-10, f"Ancien cours {name}"
            )
            ensure(
                new > 0 and abs(bp) > 1 and abs(10000 * (ratio - new) - bp) < 1e-6,
                f"Variation de référence incohérente pour {name}",
            )
            result.append(Quote(name, i, record["date"], new, record["basis"], bp))
    ensure(len({(q.i, q.name) for q in result}) == len(result), "Variation en double")
    return result


def data():
    span = [
        ("date", ">=", pd.Timestamp("1970-01-01")),
        ("date", "<=", pd.Timestamp("2024-12-31")),
    ]
    index = pd.read_parquet(ROOT / "data/dated_caps/gspc_long.parquet", filters=span)
    days = pd.DatetimeIndex(index.date)
    ensure(
        days.is_unique and days.is_monotonic_increasing and len(days) == 13871,
        "Dates du marché",
    )
    prices, present = {}, {}
    for folder, lower, upper in [
        ("historical_members", 1970, 1996),
        ("dated_members", 1997, 2024),
    ]:
        path = ROOT / "data" / folder
        start = days.searchsorted(pd.Timestamp(lower, 1, 1))
        stop = days.searchsorted(pd.Timestamp(upper + 1, 1, 1))
        ranges = pd.read_parquet(path / "membership.parquet")
        names = sorted(set(ranges.ticker))
        for name in names:
            if name not in prices:
                prices[name] = np.full(len(days), np.nan)
                present[name] = np.zeros(len(days), bool)
        for row in ranges.itertuples():
            first = max(start, days.searchsorted(row.start))
            last = stop if pd.isna(row.end) else min(stop, days.searchsorted(row.end))
            present[row.ticker][first:last] = True
        prices_in_segment = np.stack([prices[name][start:stop] for name in names])
        pos = {name: j for j, name in enumerate(names)}
        table = pq.read_table(
            path / "prices.parquet",
            columns=["ticker", "date", "adj_close", "source"],
            filters=[("date", ">=", days[start]), ("date", "<=", days[stop - 1])],
        )
        for batch in table.to_batches(max_chunksize=200000):
            frame = batch.to_pandas()
            frame = frame.loc[frame.source.ne("carried-patch") & frame.adj_close.gt(0)]
            idx = days.get_indexer(frame.date)
            ensure(
                (idx >= start).all() and (idx < stop).all(),
                "Séance de cotation non reconnue",
            )
            prices_in_segment[frame.ticker.map(pos).to_numpy(int), idx - start] = (
                frame.adj_close
            )
        for j, name in enumerate(names):
            prices[name][start:stop] = prices_in_segment[j]
        del table, prices_in_segment
    ensure(len(prices) == 1707 and (index.close > 0).all(), "Univers")
    return days, index.close.to_numpy(), prices, present


def part(index):
    """Indice dans les 504 intervalles. Zéro désigne le premier rapport de prix."""
    if not 0 <= index < 504:
        raise ValueError("Variation extérieure aux 504 séances")
    return "beta" if index < 252 else "tendance" if index < 483 else "controle"


def score(changes, market):
    """Pente avec constante. L'ordonnée à l'origine n'est pas retranchée du signal."""
    factors = np.atleast_2d(changes)
    if factors.shape[1] != 504 or market.shape != (504,):
        raise ValueError("Fenêtre de calcul de longueur incorrecte")
    valid = np.isfinite(factors).all(axis=1) & ((factors > 0.5) & (factors < 2)).all(
        axis=1
    )
    result = np.full(len(factors), np.nan)
    y = np.log(factors[valid, :483])
    x = market[:252]
    z = x - x.mean()
    if not z @ z > 0:
        raise ValueError("Indice constant")
    beta = (y[:, :252] * z).sum(axis=1) / (z @ z)
    residual = y[:, 252:483] - beta[:, None] * market[252:483]
    std = residual.std(axis=1, ddof=1)
    levels = np.divide(
        residual.mean(axis=1), std, out=np.full(len(y), np.nan), where=std > 1e-12
    )
    result[valid] = np.round(levels, 10)
    return result


def ranking(values):
    kept = {s: n for s, n in values.items() if np.isfinite(n)}
    ensure(
        len(set(kept.values())) == len(kept), "Égalité de notes à examiner séparément"
    )
    return sorted(kept, key=kept.get, reverse=True)


def slots(order, prior):
    keep = [name for name in order[:40] if name in prior]
    return tuple((keep + [name for name in order if name not in keep])[:20])


def read_logs(days):
    logs = defaultdict(dict)
    new = pd.read_csv(OUT / "decisions.csv.gz", keep_default_na=False)
    early = pd.read_csv(EARLY / "decisions.csv.gz", keep_default_na=False)
    early = early[early.code.eq("H53") & early.case.eq("base")]
    quarter = days.to_period("Q")
    for label, (period, first, last) in PERIODS.items():
        frame = early if label == "H53" else new
        segment = frame.loc[frame.period.eq(period)]
        expected = days[
            (days.year >= first) & (days.year <= last) & ~quarter.duplicated()
        ]
        ensure(
            segment.decision.tolist() == expected.strftime("%Y-%m-%d").tolist(),
            label + " dates",
        )
        previous = ()
        for row in segment.itertuples():
            i = days.get_loc(pd.Timestamp(row.decision))
            ensure(pd.Timestamp(row.execution) == days[i + 1], "Date de clôture")
            logs[i][label] = (row, previous)
            previous = tuple(row.selected.split("|"))
    ensure(
        sum(len(a) for a in logs.values()) == 536 and len(logs) == 212,
        "Comptes archivés",
    )
    return logs


def compare(order, values, records):
    for label, (row, prior) in records.items():
        name = f"{label} au {row.decision}"
        ensure(len(order) == int(row.admissible), name + " admissibilité")
        ensure(order[:40] == row.ranked.split("|"), name + " classement")
        scores = [float(x) for x in row.scores.split("|")]
        ensure(
            len(scores) == 40
            and max(abs(values[s] - v) for s, v in zip(order[:40], scores, strict=True))
            < 1.01e-10,
            name + " notes",
        )
        ensure("|".join(slots(order, prior)) == row.selected, name + " cibles")


def revised(values, changes, market, pos, items):
    """Examen isolé ou conjoint d'une seule fenêtre. Les données d'entrée restent intactes."""
    out = values.copy()
    for name, pairs in items.items():
        if name not in pos:
            continue
        row = changes[pos[name]].copy()
        for index, q in pairs:
            part(index)
            row[index] = q.factor
        out[name] = score(row, market)[0]
    return out


def rank(order, name):
    return order.index(name) + 1 if name in order else ""


def changed(left, right):
    return len(set(left) - set(right))


def decimal(v):
    return f"{v:.10f}" if np.isfinite(v) else ""


def analyze(days, index, prices, present, quotes, logs):
    tables = {key: [] for key in TABLES}
    coverage = Counter()
    for i, records in sorted(logs.items()):
        day = days[i].strftime("%Y-%m-%d")
        window = slice(i - 504, i + 1)
        market = np.diff(np.log(index[window]))
        eligible = [name for name, p in present.items() if p[window].all()]
        panel = np.stack([prices[name][window] for name in eligible])
        pos = {name: k for k, name in enumerate(eligible)}
        ratios = panel[:, 1:] / panel[:, :-1]
        values = dict(zip(eligible, score(ratios, market), strict=True))
        order = ranking(values)
        compare(order, values, records)
        touched = defaultdict(list)
        for q in quotes:
            if i - 504 < q.i <= i:
                touched[q.name].append((q.i - i + 503, q))
                coverage[q] += 1
        joint = revised(values, ratios, market, pos, touched)
        joint_order = ranking(joint)
        tables["signaux"].append(
            {
                "signal": day,
                "comptes": len(records),
                "admissibles": len(order),
                "variations": sum(map(len, touched.values())),
                "titres": len(touched),
                "titres_admissibles": len(set(touched) & set(order)),
                "permutations_40": sum(
                    a != b for a, b in zip(order[:40], joint_order[:40], strict=True)
                ),
                "sorties_40": changed(order[:40], joint_order[:40]),
                "ensemble_rangs_modifies": sum(
                    rank(order, x) != rank(joint_order, x)
                    for x in set(order) | set(joint_order)
                ),
            }
        )
        probes = []
        for name, pairs in sorted(touched.items()):
            if name not in pos:
                reason = "presence"
            elif not np.isfinite(ratios[pos[name]]).all():
                reason = "cours"
            elif name not in order:
                reason = "borne_ou_dispersion"
            else:
                reason = "admis"
            for j, q in pairs:
                one = revised(values, ratios, market, pos, {name: [(j, q)]})
                single_order = ranking(one)
                probes.append((q.day, name, single_order))
                tables["variations"].append(
                    {
                        "signal": day,
                        "symbole": name,
                        "variation": q.day,
                        "source": q.basis,
                        "ecart_pb": f"{q.bp:.6f}",
                        "rang_seance": j + 1,
                        "usage": part(j),
                        "etat": reason,
                        "note": decimal(values.get(name, np.nan)),
                        "note_isolee": decimal(one.get(name, np.nan)),
                        "note_conjointe": decimal(joint.get(name, np.nan)),
                        "rang": rank(order, name),
                        "rang_isole": rank(single_order, name),
                        "rang_conjoint": rank(joint_order, name),
                        "sorties_40_isole": changed(order[:40], single_order[:40]),
                    }
                )
        for label, (row, prior) in records.items():
            previous = row.selected.split("|")
            same = slots(joint_order, prior)
            tested = [
                (a, b)
                for a, b, alt in probes
                if set(slots(alt, prior)) != set(previous)
            ]
            tables["choix"].append(
                {
                    "compte": label,
                    "signal": day,
                    "variations": len(probes),
                    "changements_isoles": len(tested),
                    "divergences_decisives": "|".join(s + " " + d for d, s in tested),
                    "sorties_20_conjoint": changed(previous, same),
                    "titres_sortants": "|".join(sorted(set(previous) - set(same))),
                    "ordre_seul_change": int(
                        set(same) == set(previous) and list(same) != previous
                    ),
                }
            )
    ensure(
        set(coverage) == set(quotes), "Variation sans classement postérieur à examiner"
    )
    return tables


def render(rows):
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=rows[0], lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return out.getvalue()


def compute():
    check_archive()
    days, index, prices, present = data()
    quotes = observations(FOCUS, days, prices)
    ensure(
        Counter(q.basis for q in quotes)
        == {"prix_seuls": 1, "enchere": 32, "barre": 34, "filiale": 1},
        "Couverture des contre-observations",
    )
    lines = FOCUS.read_bytes().splitlines(keepends=True)
    ensure(
        hashlib.sha256(b"".join(lines[:68])).hexdigest()
        == "a083af4be28bfacb105cb37adbe38a254cf08c6c1940b84ff263f6edd8f22c09",
        "Le premier groupe de 67 observations a changé",
    )
    logs = read_logs(days)
    tables = analyze(days, index, prices, present, quotes, logs)
    # Les fenêtres du relevé initial ne chevauchent pas le cas Ford de 1998.
    # Reconstituer les tables du premier passage sans retirer une autre observation.
    additions = {d["signal"] for d in tables["variations"] if d["source"] == "filiale"}
    ensure(
        all(
            d["source"] == "filiale"
            for d in tables["variations"]
            if d["signal"] in additions
        ),
        "Deux sources sur la fenêtre du complément",
    )
    for key, hash_value in (
        ("signaux", "96e988e3fb963a0573434f426f8de5647a45ae4ab108358ceb1d284870dbcd8e"),
        (
            "variations",
            "5bd3b7bbeaf194dc676574ca93a285da26dcd41b60a2b64156dd1c921ad377a4",
        ),
        ("choix", "9c44e201d1fbc0ccad1b6f3c2b56c59703c95d13014ca9b230fe2fa2e0a14b07"),
    ):
        initial = []
        for r in tables[key]:
            if r["signal"] not in additions:
                initial.append(r)
            elif key == "signaux":
                initial.append(
                    {
                        k: v if k in {"signal", "comptes", "admissibles"} else 0
                        for k, v in r.items()
                    }
                )
            elif key == "choix":
                initial.append(
                    {
                        k: v
                        if k in {"signal", "compte"}
                        else ""
                        if isinstance(v, str)
                        else 0
                        for k, v in r.items()
                    }
                )
        ensure(
            hashlib.sha256(render(initial).encode()).hexdigest() == hash_value,
            "Écart au premier relevé " + key,
        )
    extra = observations(FOCUS.with_name("complement.csv"), days, prices)
    supplemental(days, index, prices, present, quotes, extra, logs, tables)
    return tables


def supplemental(days, index, prices, present, quotes, extra, logs, tables):
    """Les dates du second relevé, avec les éventuels recouvrements du premier."""
    ensure(
        extra and not {(q.i, q.name) for q in quotes} & {(q.i, q.name) for q in extra},
        "Complément vide ou redondant",
    )
    partial = {i: g for i, g in logs.items() if any(i - 504 < q.i <= i for q in extra)}
    before = [q for q in quotes if any(i - 504 < q.i <= i for i in partial)]
    check = analyze(days, index, prices, present, before + extra, partial)
    for key, rows in check.items():
        tables["complement_" + key] = rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--table", choices=(*TABLES, *("complement_" + t for t in TABLES))
    )
    args = parser.parse_args()
    tables = compute()
    if args.table:
        sys.stdout.write(render(tables[args.table]))
    else:
        for key, rows in tables.items():
            ensure((HERE / (key + ".csv")).read_text() == render(rows), "Écart " + key)
            print(key, len(rows))


if __name__ == "__main__":
    main()
