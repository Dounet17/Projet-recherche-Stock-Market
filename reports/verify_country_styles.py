"""Vérification en lecture seule de H42 après le lancement du commit 52e6b5b.

    venv/bin/python -I reports/verify_country_styles.py

Aucun import du moteur. Lecture des lignes CSV, encours en dollars décimaux,
financement par identification des ventes, tirages explicites de mois.
"""

import csv
import hashlib
import json
import math
import re
from collections import Counter, defaultdict
from decimal import Decimal as D
from decimal import localcontext
from itertools import groupby
from pathlib import Path
from urllib.parse import unquote

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / "reports/lab_2026-11/country_styles"
OUT = WORK / "results"
HISTORY = ROOT / "data/country_styles/terciles.csv"
RATES = ROOT / "data/global_factors/us_factors.csv"
CHECKSUM = "f56c2a5474bd143cc058bfa19de7fe539a2527f8d7c672171927605afd1cee36"
COUNTRIES = {
    "aus",
    "aut",
    "bel",
    "can",
    "che",
    "deu",
    "dnk",
    "esp",
    "fin",
    "fra",
    "gbr",
    "grc",
    "hkg",
    "irl",
    "ita",
    "jpn",
    "nld",
    "nor",
    "nzl",
    "prt",
    "sgp",
    "swe",
    "usa",
}
SHORT = {"grc", "irl", "nzl", "prt"}
MONTHS = tuple(f"{y}-{m:02d}" for y in range(1991, 2025) for m in range(1, 13))
STYLES = {"ret_12_1": D("0.50"), "ope_be": D("0.25"), "be_me": D("0.25")}
HIGH = {(style, 3): weight for style, weight in STYLES.items()}
MARKET = ("mkt", 0)
ACCOUNTS = ("H42", "market", "neutral", "hold")
START = D(10_000)


def require(condition, label):
    if not condition:
        raise ValueError(label)


def rows(path):
    with path.open(encoding="utf-8", newline="") as stream:
        yield from csv.DictReader(stream)


def inputs():
    frozen = (OUT / "sha256.json").read_bytes()
    require(hashlib.sha256(frozen).hexdigest() == CHECKSUM, "Manifeste modifié")
    hashes = json.loads(frozen)
    for path, digest in hashes.items():
        with (ROOT / path).open("rb") as stream:
            require(hashlib.file_digest(stream, "sha256").hexdigest() == digest, path)
    meta = json.loads((WORK / "sources.json").read_text())
    for path, key in [(HISTORY, "slice_sha256"), (RATES, "us_factors_sha256")]:
        require(hashes[str(path.relative_to(ROOT))] == meta[key], key)
    expected = {}
    for entry in meta["files"]:
        code, name, freq, weight = re.findall(r"\[([^\]]+)\]", unquote(entry["url"]))
        require(
            freq == "monthly" and weight == ("vw" if name == "mkt" else "vw_cap"), name
        )
        expected[code, name] = entry["slice_rows"]
    require(len(expected) == len(meta["files"]) == 92, "Archives JKP")

    rf = {}
    for row in rows(RATES):
        key = row["month"][:4] + "-" + row["month"][4:]
        if key in MONTHS:
            rate = D(row["RF"])
            require(
                key not in rf
                and rate.is_finite()
                and rate not in {D("-99.99"), D(-999)},
                key,
            )
            rf[key] = rate / 100
    require(set(rf) == set(MONTHS), "Mois RF")

    obs = defaultdict(lambda: defaultdict(dict))
    count = Counter()
    sizes = []
    small = []
    for row in rows(HISTORY):
        country, date, style = row["location"], row["month"], row["name"]
        key = style, int(row["pf"])
        stocks = int(row["n"])
        value = D(row["ret"]) + rf[date]
        bucket = obs[country][date]
        require(
            key not in bucket and stocks > 0 and value.is_finite() and value > -1, row
        )
        bucket[key] = value
        count[country, style] += 1
        if country not in SHORT | {"usa"}:
            if key in HIGH:
                sizes.append(stocks)
            if stocks < 5:
                small.append((country, date, style, key[1], stocks))
    require(count == expected and set(obs) == COUNTRIES, "Couverture des 92 archives")
    slots = {MARKET} | {(s, j) for s in STYLES for j in (1, 2, 3)}
    periods = {}
    for code, panel in obs.items():
        require(all(set(v) <= slots for v in panel.values()), code)
        runs = groupby(MONTHS, lambda m, data=panel: set(data.get(m, {})) == slots)
        periods[code] = max((tuple(g) for valid, g in runs if valid), key=len)
    require({k for k, v in periods.items() if v != MONTHS} == SHORT, "Pays incomplets")
    print(
        sum(count.values()),
        "observations,",
        len(rf),
        "mois,",
        len(hashes),
        "empreintes",
    )
    print(
        "Titres dans les terciles hauts des 18 pays, minimum",
        min(sizes),
        "cas sous 5 titres",
        sum(s < 5 for s in sizes),
        "sur",
        len(sizes),
    )
    print("Séries principales avec moins de cinq titres", small)
    for code in sorted(SHORT):
        span = periods[code]
        print(code, span[0], span[-1], len(span))
    return obs, periods


def rebalance(positions, fee):
    """Les plus grands encours rapportés au poids cible sont les premiers vendeurs."""
    wealth = sum(positions.values())
    order = sorted(HIGH, key=lambda k: positions[k] / HIGH[k], reverse=True)
    sold, share = D(0), D(0)
    # Pour les vendeurs, l'ordre vaut encours précédent moins encours cible.
    # Pour les acheteurs, son signe est inversé. Le budget devient linéaire.
    for k in order:
        budget = (wealth * (1 + fee) - 2 * fee * sold) / (1 + fee * (1 - 2 * share))
        if positions[k] <= budget * HIGH[k]:
            target = {j: w * budget for j, w in HIGH.items()}
            cost = fee * sum(abs(target[j] - positions[j]) for j in HIGH)
            require(abs(sum(target.values()) + cost - wealth) < D("1e-22"), "Budget")
            return target
        sold += positions[k]
        share += HIGH[k]
    raise ArithmeticError("Aucune répartition financée")


def reconstruct(panel, dates, scale):
    fee = D("0.001") * scale
    budget = START / (1 + fee)
    active = {k: budget * w for k, w in HIGH.items()}
    held = active.copy()
    broad = {
        (style, j): budget * w / 3 for style, w in STYLES.items() for j in (1, 2, 3)
    }
    index = {MARKET: budget}
    drag = {
        s: (1 - scale * D(cost)) ** (D(1) / 12)
        for s, cost in [
            ("ret_12_1", "0.01"),
            ("be_me", "0.005"),
            ("ope_be", "0.005"),
            ("mkt", "0"),
        ]
    }
    capital = []
    for day in dates:
        if day != dates[0]:
            active = rebalance(active, fee)
        closing = []
        for positions in (active, index, broad, held):
            for key in positions:
                positions[key] *= (1 + panel[day][key]) * drag[key[0]]
            gross = sum(positions.values())
            closing.append(float(gross - gross * fee if day == dates[-1] else gross))
        capital.append(closing)
    return np.array(capital)


def compare(name, expected, columns):
    largest = 0.0
    n = len(expected)
    for row in rows(OUT / (name + ".csv")):
        key = tuple(row[c] for c in columns)
        values = expected.pop(key)
        for field in ACCOUNTS:
            gap = abs(float(row[field]) - values[ACCOUNTS.index(field)])
            require(gap < 1e-6, (name, field, key, gap))
            largest = max(largest, gap)
    require(not expected, name)
    print(name, n, "lignes, écart maximal en USD", f"{largest:.4g}")


def accounts(obs, periods):
    full = sorted(COUNTRIES - SHORT - {"usa"})
    require(len(full) == 18, full)
    cases = [("full", scale, MONTHS) for scale in (0, 1, 2)]
    cases += [
        ("first", 1, MONTHS[:204]),
        ("second", 1, MONTHS[204:]),
        ("recent", 1, MONTHS[-96:]),
    ]
    finals, monthly, group = {}, {}, {}
    for window, scale, dates in cases:
        main = window == "full" and scale == 1
        books = {}
        for country in sorted(COUNTRIES) if main else full:
            span = periods[country] if main else dates
            books[country] = reconstruct(obs[country], span, scale)
        books["group"] = np.mean([books[k] for k in full], axis=0)
        group[window, scale] = books["group"][-1]
        print(
            window, scale, dict(zip(ACCOUNTS, group[window, scale].round(2).tolist()))
        )
        for country, path in books.items():
            span = periods.get(country, dates) if main else dates
            finals[country, window, str(scale), span[0], span[-1], str(len(span))] = (
                path[-1]
            )
            if main:
                monthly.update(
                    {(country, m): v for m, v in zip(span, path, strict=True)}
                )
        if main:
            core = {k: books[k] for k in full}
    omitted = {
        (k,): np.mean([v[-1] for c, v in core.items() if c != k], axis=0) for k in full
    }
    print("Sans Danemark", omitted["dnk",])
    compare("leave_one_out", omitted, ["omitted"])
    compare("monthly", monthly, ["country", "month"])
    compare("capital", finals, ["country", "window", "scale", "start", "end", "months"])
    return core, group


def inference(core):
    """Rejouer les tirages par indices de mois explicites, sans sommes de blocs précalculées."""
    records = list(rows(OUT / "tests.csv"))
    stored = {(int(r["block"]), r["ref"]): r for r in records}
    require(len(stored) == len(records) == 6, "Nombre de comparaisons")
    spreads = []
    for path in core.values():
        old = np.vstack((np.full(4, float(START)), path[:-1]))
        relative = path / old
        spreads.append(np.log(relative[:, :1] / relative[:, 1:3]))
    monthly = np.mean(spreads, axis=0)
    observed = monthly.sum(axis=0) / 34
    direct = (
        np.mean([np.log(p[-1, 0] / p[-1, 1:3]) for p in core.values()], axis=0) / 34
    )
    np.testing.assert_allclose(observed, direct, atol=1e-14, rtol=0)
    for length in (6, 12, 24):
        rng = np.random.default_rng(4242)
        draws = np.empty((49999, 2))
        for start in range(0, len(draws), 400):
            batch = draws[start : start + 400]
            anchors = rng.integers(
                len(monthly), size=(len(batch), len(monthly) // length, 1)
            )
            months = (anchors + np.arange(length)) % len(monthly)
            batch[:] = monthly[months].sum(axis=(1, 2)) / 34
        above = (draws >= 2 * observed).sum(axis=0)
        p = (above + 1) / (len(draws) + 1)
        print("Blocs", length, "dépassements", above, "p", p)
        if length == 12:
            primary = max(p)
        for j, ref in enumerate(("market", "neutral")):
            row = stored[length, ref]
            require(row["draws"] == "49999" and row["seed"] == "4242", row)
            require(float(row["p"]) == p[j], row)
            actual = [observed[j], *np.percentile(draws[:, j], [2.5, 97.5])]
            saved = [float(row[k]) for k in ("log_gap_annual", "low_95", "high_95")]
            np.testing.assert_allclose(actual, saved, atol=1e-13, rtol=0)
    return float(primary)


def verdict(core, group, p):
    def ahead(values):
        return bool(values[0] > values[1] and values[0] > values[2])

    center = group["full", 1]
    economic = ahead(center)
    robust = all(ahead(group[k]) for k in (("full", 2), ("first", 1), ("second", 1)))
    wins = sum(ahead(v[-1]) for v in core.values())
    adjusted = min(1.0, p * 11)
    status = "echec"
    if economic:
        status = "reussie" if robust and wins >= 12 and adjusted < 0.05 else "nulle"
    (row,) = rows(OUT / "decision.csv")
    require((row["economic"], row["robust"]) == (str(economic), str(robust)), row)
    require(int(row["wins"]) == wins and status == row["status"], row)
    require(
        float(row["p_joint"]) == p
        and math.isclose(float(row["bonferroni11"]), adjusted),
        row,
    )
    delta = {c: v[-1, 3] - v[-1, 0] for c, v in core.items()}
    print(
        "H42 devant les deux références",
        wins,
        "sur",
        len(core),
        "p corrigée",
        adjusted,
        status,
    )
    print(
        "Conservation devant H42", sum(d > 0 for d in delta.values()), "sur", len(core)
    )
    print(
        "Conservation devant les deux références",
        sum(v[-1, 3] > max(v[-1, 1:3]) for v in core.values()),
    )
    print("Avance de la conservation en USD", center[3] - center[0])
    print(
        "Contribution du Danemark en USD",
        delta["dnk"] / len(core),
        "part de l'écart net",
        delta["dnk"] / sum(delta.values()),
    )


def main():
    with localcontext() as context:
        context.prec = 36
        obs, periods = inputs()
        core, group = accounts(obs, periods)
    verdict(core, group, inference(core))


if __name__ == "__main__":
    main()
