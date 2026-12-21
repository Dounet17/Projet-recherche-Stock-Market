"""Contrôle au moyen des ordres signés, sans simuler les achats ou les ventes.

Les comptes n'ont pas d'indice de rendement total journalier avant 1997.
La décomposition de l'avance utilise donc exclusivement les fins d'année.
"""

import argparse
import csv
import gzip
import hashlib
import io
import json
import math
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "reports/lab_2026-11"
HERE = LAB / "controle_2026-12-21/contributions"
LOGS = {
    "H53": "historical",
    "H55": "full",
    "H55_97": "post",
    "H55_97_17": "historical",
    "H55_18": "design",
}
TABLES = ("bilans", "annees", "segments", "ecarts")
TOL = 1e-5


def require(ok, where):
    if not ok:
        raise ValueError(where)


def certified(file, expected):
    with file.open("rb") as stream:
        require(hashlib.file_digest(stream, "sha256").hexdigest() == expected, file)


def published():
    """Lire les seuls journaux centraux et les montants annuels annoncés."""
    outputs = {}
    for folder in ("early_rotation", "long_rotation"):
        root = LAB / folder / "results"
        meta = json.loads((root / "manifest.json").read_text())
        by_key = defaultdict(dict)
        for key in ("daily.csv.gz", "trades.csv.gz", "annual.csv", "accounts.csv"):
            certified(root / key, meta["outputs"][key])
            loader = gzip.open if key.endswith(".gz") else open
            grouped = defaultdict(list)
            with loader(root / key, "rt") as file:
                for r in csv.DictReader(file):
                    if r.get("case", "base") != "base" or r.get("code", "H53") != "H53":
                        continue
                    grouped[r["period"]].append(r)
            for period, values in grouped.items():
                by_key[period][key.split(".")[0]] = values
        for label, period in LOGS.items():
            if (label == "H53") == (folder == "early_rotation"):
                outputs[label] = by_key[period]
    return outputs


def read_prices(calendar, names):
    """La date de bascule est celle du raccord publié, 31 décembre 1996 inclus."""
    meta = json.loads((LAB / "long_rotation/results/manifest.json").read_text())
    marks = {key: np.full(len(calendar), np.nan) for key in names}
    dates = pd.DatetimeIndex(calendar)
    require(dates.is_unique and dates.is_monotonic_increasing, "Dates de cotation")
    codes = sorted(names)
    numerals = {key: i for i, key in enumerate(codes)}
    for folder, begin, stop in (
        ("historical_members", 1971, 1996),
        ("dated_members", 1997, 2024),
    ):
        source = ROOT / "data" / folder / "prices.parquet"
        certified(source, meta["inputs"][str(source.relative_to(ROOT))])
        subset = pq.read_table(
            source,
            columns=["date", "ticker", "adj_close", "source"],
            filters=[
                ("date", ">=", max(dates[0], pd.Timestamp(begin, 1, 1))),
                ("date", "<=", pd.Timestamp(stop, 12, 31)),
                ("ticker", "in", codes),
            ],
        )
        observed = np.full((len(codes), len(calendar)), np.nan)
        for batch in subset.to_batches(max_chunksize=200000):
            table = batch.to_pandas()
            table = table.loc[table.source.ne("carried-patch") & table.adj_close.gt(0)]
            day = dates.get_indexer(table.date)
            j = table.ticker.map(numerals).to_numpy(int)
            require(
                (day >= 0).all() and np.isnan(observed[j, day]).all(),
                "Double cotation ou date inconnue",
            )
            observed[j, day] = table.adj_close
        for k, pos in numerals.items():
            ok = np.isfinite(observed[pos])
            marks[k][ok] = observed[pos, ok]
        del subset, observed
    return marks


@dataclass(frozen=True)
class Holding:
    units: float
    last: float

    @property
    def value(self):
        return self.units * self.last

    def mark(self, price):
        return Holding(self.units, price if math.isfinite(price) else self.last)


def movement(held, trade, raw):
    """Les quantités sont des unités ajustées à usage comptable seulement."""
    key, side = trade["id"], trade["side"]
    amount, fee, loss = (float(trade[n]) for n in ("amount", "fees", "loss"))
    require(fee >= 0 and loss >= 0 and math.isfinite(amount), "Montant d'ordre")
    if side == "blocked":
        require(not math.isfinite(raw) and amount == fee == loss == 0, "Blocage")
    elif side == "exit":
        position = held.pop(key)
        expected = 0 if math.isfinite(raw) else 0.1 * position.value
        require(
            abs(loss - expected) < TOL and abs(amount + position.value - loss) < TOL,
            "Décote " + key,
        )
    else:
        require(
            side in {"buy", "sell", "final"}
            and math.isfinite(raw)
            and raw > 0
            and loss == 0,
            "Cotation " + key,
        )
        require((side == "buy") == (amount > 0), "Signe du mouvement")
        old = held.get(key, Holding(0, raw))
        remaining = old.units + amount / raw
        if abs(remaining * raw) < 1e-6:
            require(side in {"sell", "final"} and key in held, "Arrondi de sortie")
            del held[key]
        else:
            require(side != "final" and remaining > 0, "Vente excédentaire")
            held[key] = Holding(remaining, raw)
    return -amount - fee, fee, loss


def linked(v0, v1, i0, i1, end, gross, fees, loss):
    """Toutes les composantes d'une année sont exprimées à la même échéance."""
    require(min(v0, v1, i0, i1, end) > 0, "Valeur positive requise")
    require(abs((v1 - v0) - (gross - fees - loss)) < TOL, "Variation annuelle")
    scale = end / i1
    market = v0 * (i1 / i0 - 1)
    result = end * (v1 / i1 - v0 / i0)
    require(
        abs(result - scale * (gross - fees - loss - market)) < 0.001,
        "Contribution annuelle",
    )
    return {
        "brut_titres": gross * scale,
        "decotes": -loss * scale,
        "frais": -fees * scale,
        "indice": -market * scale,
        "avance": result,
    }


def events():
    table = defaultdict(dict)
    for filename in ("divergences", "complement"):
        with (HERE.parent / "cotations" / (filename + ".csv")).open() as f:
            for r in csv.DictReader(f):
                require(r["ticker"] not in table[r["date"]], "Divergence répétée")
                table[r["date"]][r["ticker"]] = r
    return table


def amount(local, label, record, before, after, prior, date):
    """Différence de valeur du jour sur l'exposition réellement enregistrée la veille."""
    key = record["ticker"]
    active = record[label] == "1"
    require(
        active == (key in before) and record["previous"] == prior["date"],
        "Période de détention " + key,
    )
    if not active:
        return
    base = before[key].value
    ratio = after[key].value / base
    diff = ratio - float(record["reference"])
    require(abs(ratio - float(record["archived"])) < 1e-10, "Prix antérieur " + key)
    require(
        abs(diff * 10000 - float(record["gap_bp"])) < 1e-6, "Écart de variation " + key
    )
    net = float(prior["net"])
    local.append(
        {
            "compte": label,
            "date": date,
            "symbole": key,
            "source": record["basis"],
            "position_veille": base,
            "compte_veille": net,
            "difference_jour_usd": base * diff,
            "difference_jour_pb": 10000 * base * diff / net,
        }
    )


def run(label, book, marks, ids, observations, out):
    (summary,) = book["accounts"]
    grouped = defaultdict(list)
    for r in book["trades"]:
        grouped[r["date"]].append(r)
    first, *daily = book["daily"]
    require(float(first["cash"]) == float(first["net"]) == 10000, "Capital au départ")
    require(
        [ids[r["date"]] for r in daily]
        == list(range(ids[first["date"]] + 1, ids[daily[-1]["date"]] + 1)),
        "Continuité des dates",
    )
    annual = {int(r["year"]): r for r in book["annual"]}
    end = float(summary["sp500"])
    totals = defaultdict(Counter)
    held = {}
    cash = 10000.0
    prior = first
    max_diff = max_cash = 0.0
    local = []
    ranks = {}
    for line in daily:
        d = line["date"]
        i = ids[d]
        year = int(d[:4])
        current = {s: holding.mark(marks[s][i]) for s, holding in held.items()}
        for record in observations.get(d, {}).values():
            amount(local, label, record, held, current, prior, d)
        gross = math.fsum(pos.value - held[s].value for s, pos in current.items())
        held = current
        fees = loss = 0.0
        for trade in grouped.pop(d, []):
            change, f, l = movement(held, trade, marks[trade["id"]][i])
            cash += change
            fees += f
            loss += l
        net = math.fsum(pos.value for pos in held.values()) + cash
        max_diff = max(max_diff, abs(net - float(line["net"])))
        max_cash = max(max_cash, abs(cash - float(line["cash"])))
        require(
            max_diff < TOL and max_cash < TOL and cash > -TOL,
            (label, d, max_diff, max_cash),
        )
        totals[year].update(gross=gross, fees=fees, loss=loss)
        ranks[year] = net
        prior = line
    require(not held and not grouped, "Clôture du compte")
    require(abs(cash - float(summary["net"])) < TOL, "Clôture du compte " + label)
    require(set(ranks) == set(annual) - {min(annual)}, "Fin des années")
    require(
        float(annual[min(annual)]["net"])
        == float(annual[min(annual)]["sp500"])
        == 10000,
        "Base de l'indice",
    )
    require(
        abs(end - float(annual[max(annual)]["sp500"])) < TOL, "Point final de l'indice"
    )
    for what in ("loss", "fees"):
        require(
            abs(math.fsum(t[what] for t in totals.values()) - float(summary[what]))
            < TOL,
            "Somme " + what,
        )
    components = []
    for year, net in ranks.items():
        a, b = annual[year - 1], annual[year]
        require(abs(float(b["net"]) - net) < TOL, "Solde annuel")
        t = totals[year]
        v0, v1, i0, i1 = (
            float(a["net"]),
            float(b["net"]),
            float(a["sp500"]),
            float(b["sp500"]),
        )
        items = linked(v0, v1, i0, i1, end, t["gross"], t["fees"], t["loss"])
        components.append(
            {
                "compte": label,
                "an": year,
                "capital": v1,
                "reference": i1,
                "rendement_pct": 100 * (v1 / v0 - 1),
                "marche_pct": 100 * (i1 / i0 - 1),
                **items,
            }
        )
    gap = math.fsum(t["avance"] for t in components)
    require(abs(gap - (cash - end)) < TOL, "Écart final")
    out["annees"].extend(components)
    out["ecarts"].extend(local)
    for start, last in [(1972, 1996), (1997, 2017), (2018, 2024)]:
        chunk = [t for t in components if start <= t["an"] <= last]
        if not chunk:
            continue
        require(len(chunk) == last - start + 1, "Période partielle")
        v0 = float(annual[start - 1]["net"])
        i0 = float(annual[start - 1]["sp500"])
        v1 = float(annual[last]["net"])
        i1 = float(annual[last]["sp500"])
        pieces = {key: math.fsum(t[key] for t in chunk) for key in items}
        require(
            abs(pieces["avance"] - end * (v1 / i1 - v0 / i0)) < TOL,
            "Somme sur le segment",
        )
        out["segments"].append(
            {
                "compte": label,
                "debut": start,
                "fin": last,
                "initial": v0,
                "final": v1,
                "variation_pct": 100 * (v1 / v0 - 1),
                "marche_pct": 100 * (i1 / i0 - 1),
                **pieces,
            }
        )
    out["bilans"].append(
        {
            "compte": label,
            "soldes": len(daily) + 1,
            "ecritures": len(book["trades"]),
            "annees": len(components),
            "erreur_max_usd": max_diff,
            "erreur_especes_usd": max_cash,
            "pieces": len(local),
            "solde": cash,
            "reference": end,
            "avance": gap,
        }
    )


def compute():
    records = published()
    calendar = [r["date"] for r in records["H55"]["daily"]]
    require(
        calendar[0] == "1971-12-31" and calendar[-1] == "2024-12-31",
        "Calendrier central",
    )
    ids = {d: i for i, d in enumerate(calendar)}
    names = {r["id"] for b in records.values() for r in b["trades"]}
    marks = read_prices(calendar, names)
    observations = events()
    result = {k: [] for k in TABLES}
    for label in LOGS:
        run(label, records[label], marks, ids, observations, result)
    actual = {(r["date"], r["symbole"], r["compte"]) for r in result["ecarts"]}
    expected = {
        (d, s, k)
        for d, by_id in observations.items()
        for s, row in by_id.items()
        for k in LOGS
        if row[k] == "1"
    }
    require(
        actual == expected and len(actual) == len(result["ecarts"]),
        "Couverture de la contre-lecture",
    )
    return result


def display(table):
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=table[0], lineterminator="\n")
    writer.writeheader()
    for r in table:
        writer.writerow(
            {k: f"{v:.9f}" if isinstance(v, float) else v for k, v in r.items()}
        )
    return out.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--table", choices=TABLES)
    args = parser.parse_args()
    tables = compute()
    if args.table:
        sys.stdout.write(display(tables[args.table]))
    else:
        for name, rows in tables.items():
            require(
                (HERE / (name + ".csv")).read_text() == display(rows), "Export " + name
            )
            print(name, len(rows))


if __name__ == "__main__":
    main()
