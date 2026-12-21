"""Vérification indépendante en lecture seule des soldes et tirages de H43 après 87c97ec.

    OPENBLAS_NUM_THREADS=1 venv/bin/python -IB reports/verify_market_transfer.py

Seul le vérificateur de H42 fournit la comptabilité en dollars décimaux.
Ni le moteur des stratégies ni le lanceur ne sont importés.
"""

import hashlib
import json
import math
import re
import sys
from collections import Counter, defaultdict
from decimal import Decimal as D
from decimal import localcontext
from pathlib import Path
from urllib.parse import unquote

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "reports"))
from verify_country_styles import (
    COUNTRIES,
    HIGH,
    MARKET,
    STYLES,
    reconstruct,
    require,
    rows,
)

WORK = ROOT / "reports/lab_2026-11/market_transfer"
OUT = WORK / "results"
HISTORY = ROOT / "data/market_transfer/terciles.csv"
RATES = ROOT / "data/global_factors/us_factors.csv"
CHECKSUM = "66b3653183bbb4167dc9f2fd831af3db1cda7b470ea556d12314c030aa3f6cb4"
CALENDAR = tuple(f"{y}-{m:02d}" for y in range(2004, 2025) for m in range(1, 13))
DATES = CALENDAR[12:]
BASKETS = {MARKET} | {(s, j) for s in STYLES for j in (1, 2, 3)}
FIELDS = ("H43", "market", "neutral", "hold")
CORE = {
    "bra",
    "chn",
    "idn",
    "ind",
    "isr",
    "kor",
    "kwt",
    "mex",
    "mys",
    "pol",
    "qat",
    "sau",
    "tha",
    "tur",
    "twn",
    "zaf",
}


def manifests():
    frozen = (OUT / "sha256.json").read_bytes()
    require(hashlib.sha256(frozen).hexdigest() == CHECKSUM, "Manifeste des résultats")
    hashes = json.loads(frozen)
    for path, digest in hashes.items():
        with (ROOT / path).open("rb") as stream:
            require(hashlib.file_digest(stream, "sha256").hexdigest() == digest, path)
    source = json.loads((WORK / "sources.json").read_text())
    for path, field in [(RATES, "us_factors_sha256"), (HISTORY, "slice_sha256")]:
        require(hashes[str(path.relative_to(ROOT))] == source[field], field)
    codes = set(source["codes"])
    excluded = set(source["series_unavailable"])
    require(
        len(codes) == 44
        and len(excluded) == 28
        and len(codes | excluded | COUNTRIES) == 95,
        "Pays",
    )
    expected = {}
    for rec in source["files"]:
        code, name, freq, weight = re.findall(r"\[([^\]]+)\]", unquote(rec["url"]))
        require(
            freq == "monthly" and weight == ("vw" if name == "mkt" else "vw_cap"), rec
        )
        require(0 < rec["slice_rows"] <= rec["source_rows_1991_2024"], rec)
        expected[code, name] = rec["slice_rows"]
    require(
        len(source["files"])
        == len({r["full_archive_sha256"] for r in source["files"]})
        == 176,
        "Archives",
    )
    require(
        set(expected) == {(c, k) for c in codes for k in (*STYLES, "mkt")},
        "Séries nationales",
    )
    print(len(hashes), "empreintes vérifiées,", len(expected), "séries")
    return expected


def inputs():
    expected = manifests()
    rf = {}
    for row in rows(RATES):
        key = row["month"][:4] + "-" + row["month"][4:]
        if key in CALENDAR:
            raw = D(row["RF"])
            require(
                raw.is_finite() and raw not in (D("-99.99"), D(-999)) and key not in rf,
                key,
            )
            rf[key] = raw / 100
    require(set(rf) == set(CALENDAR), "Calendrier RF")
    obs = defaultdict(lambda: defaultdict(dict))
    count = Counter()
    sizes, small, values = defaultdict(list), [], []
    for row in rows(HISTORY):
        c, date, style = row["location"], row["month"], row["name"]
        basket = (style, int(row["pf"]))
        stocks = int(row["n"])
        value = D(row["ret"])
        require(date in rf and value.is_finite() and value + rf[date] > -1, row)
        require(basket in BASKETS and basket not in obs[c][date] and stocks > 0, row)
        obs[c][date][basket] = value + rf[date]
        count[c, style] += 1
        if c in CORE and date in DATES:
            values.append(value)
            if basket in HIGH:
                sizes[style].append(stocks)
                if stocks < 5:
                    small.append((c, date, style, stocks))
    require(count == expected, "Effectifs des séries")
    complete = {
        c: {d for d, baskets in panel.items() if set(baskets) == BASKETS}
        for c, panel in obs.items()
    }
    core = {c for c, span in complete.items() if span >= set(DATES)}
    prior = {c for c, span in complete.items() if span >= set(CALENDAR[:12])}
    require(core == CORE and prior == core - {"bra", "qat"} | {"rus"}, "Groupes")
    russian_dates = tuple(m for m in DATES if m <= "2022-07")
    require(
        set(obs["rus"]) == complete["rus"] == set(CALENDAR[:12] + russian_dates),
        "Calendrier russe",
    )
    for record in rows(OUT / "coverage.csv"):
        c = record["country"]
        span = complete.pop(c)
        require(int(record["n2004"]) == len(span.intersection(CALENDAR[:12])), record)
        require(int(record["n2005_2024"]) == len(span.intersection(DATES)), record)
        require(
            record["primary"] == str(c in core) and record["prior"] == str(c in prior),
            record,
        )
    require(not complete, "Pays non publiés")
    print(sum(count.values()), "lignes dont", len(values), "dans les 16 marchés")
    print(
        "Extrêmes des rendements excédentaires",
        min(values),
        max(values),
        "zéros",
        values.count(0),
    )
    for style, n in sorted(sizes.items()):
        print(
            style,
            "terciles hauts",
            len(n),
            "min / médiane / max",
            min(n),
            np.median(n),
            max(n),
        )
    print("Sous cinq titres", small)
    return obs, sorted(prior), russian_dates


def compare(name, expected, columns):
    largest, n = 0.0, len(expected)
    for row in rows(OUT / (name + ".csv")):
        key = tuple(row[c] for c in columns)
        values = expected.pop(key)
        for field, amount in zip(FIELDS, values, strict=True):
            gap = abs(float(row[field]) - amount)
            require(gap < 1e-6, (name, field, key, gap))
            largest = max(largest, gap)
    require(not expected, name)
    print(name, n, "lignes, écart maximal en USD", f"{largest:.5g}")


def accounts(obs, prior, russian_dates):
    cases = [("full", scale, DATES) for scale in (0, 1, 2)]
    cases.extend(
        [
            ("first", 1, DATES[:120]),
            ("second", 1, DATES[120:]),
            ("recent", 1, DATES[-96:]),
        ]
    )
    finals, monthly, group = {}, {}, {}
    for window, scale, dates in cases:
        main = window == "full" and scale == 1
        books = {c: reconstruct(obs[c], dates, scale) for c in sorted(CORE)}
        international = np.mean(list(books.values()), axis=0)
        if main:
            core = books.copy()
            russian = reconstruct(obs["rus"], russian_dates, scale)
            books["rus"] = russian
            rest = np.sum([books[c] for c in prior if c != "rus"], axis=0)
            # La valeur de juillet est avant vente dans le scénario de perte.
            loss, cash = np.zeros_like(rest), np.zeros_like(rest)
            last = len(russian) - 1
            loss[:last] = cash[:last] = russian[:-1]
            loss[last] = russian[-1] / 0.999
            cash[last:] = russian[-1]
            for name, scenario in [("prior_loss", loss), ("prior_cash", cash)]:
                books[name] = (rest + scenario) / len(prior)
                group[name, scale] = books[name][-1]
        books["group"] = international
        group[window, scale] = international[-1]
        for country, path in books.items():
            span = russian_dates if country == "rus" else dates
            finals[country, window, str(scale), span[0], span[-1], str(len(span))] = (
                path[-1]
            )
            if main:
                monthly.update(
                    {(country, m): v for m, v in zip(span, path, strict=True)}
                )
    omitted = {
        (k,): np.mean([v[-1] for c, v in core.items() if c != k], axis=0) for k in core
    }
    print(
        "Écart minimal après retrait d’un pays",
        min(v[0] - max(v[1:3]) for v in omitted.values()),
    )
    compare("leave_one_out", omitted, ["omitted"])
    compare("monthly", monthly, ["country", "month"])
    compare("capital", finals, ["country", "window", "scale", "start", "end", "months"])
    for key, values in group.items():
        print(key, values.round(2))
    return core, group


def inference(core):
    records = list(rows(OUT / "tests.csv"))
    saved = {(int(r["block"]), r["ref"]): r for r in records}
    require(len(saved) == len(records) == 6, "Six comparaisons")
    # Différence de logarithmes des rapports de soldes, avec parité initiale.
    nav = np.stack(list(core.values()))
    ratios = np.log(nav[:, :, [0]] / nav[:, :, 1:3])
    monthly = np.diff(ratios, axis=1, prepend=0).mean(axis=0)
    observed = ratios[:, -1].mean(axis=0) / 20
    np.testing.assert_allclose(observed, monthly.sum(axis=0) / 20, atol=1e-14, rtol=0)
    for length in (6, 12, 24):
        rng = np.random.default_rng(4343)
        draws = np.empty((49999, 2))
        for start in range(0, len(draws), 400):
            batch = draws[start : start + 400]
            anchors = rng.integers(240, size=(len(batch), 240 // length, 1))
            months = (anchors + np.arange(length)) % 240
            batch[:] = monthly[months].sum(axis=(1, 2)) / 20
        above = (draws >= 2 * observed).sum(axis=0)
        p = (above + 1) / (len(draws) + 1)
        print(
            "Blocs",
            length,
            "dépassements",
            above,
            "p",
            p,
            "maximum recentré",
            draws.max(axis=0) - observed,
        )
        if length == 12:
            primary = max(p)
        for j, ref in enumerate(("market", "neutral")):
            row = saved[length, ref]
            require(
                row["draws"] == "49999"
                and row["seed"] == "4343"
                and float(row["p"]) == p[j],
                row,
            )
            actual = [observed[j], *np.percentile(draws[:, j], [2.5, 97.5])]
            stored = [float(row[k]) for k in ("log_gap_annual", "low_95", "high_95")]
            np.testing.assert_allclose(actual, stored, atol=1e-13, rtol=0)
            print(length, ref, np.asarray(actual) * 100)
    return float(primary)


def verdict(core, group, p):
    def ahead(values):
        return bool(values[0] > max(values[1:3]))

    economic = ahead(group["full", 1])
    gates = (
        ("full", 2),
        ("first", 1),
        ("second", 1),
        ("prior_loss", 1),
        ("prior_cash", 1),
    )
    robust = all(ahead(group[k]) for k in gates)
    wins = sum(ahead(v[-1]) for v in core.values())
    adjusted = min(1.0, p * 13)
    status = "echec"
    if economic:
        status = "reussie" if robust and wins >= 11 and adjusted < 0.05 else "nulle"
    (row,) = rows(OUT / "decision.csv")
    require((row["economic"], row["robust"]) == (str(economic), str(robust)), row)
    require(int(row["wins"]) == wins and status == row["status"], row)
    require(
        float(row["p_joint"]) == p
        and math.isclose(float(row["bonferroni13"]), adjusted),
        row,
    )
    print("Victoires H43", wins, "sur", len(core), "p corrigée", adjusted, status)
    print(
        "Avance minimale", min((v[-1, 0] - max(v[-1, 1:3]), c) for c, v in core.items())
    )
    print("Conservation devant H43", sum(v[-1, 3] > v[-1, 0] for v in core.values()))
    print(
        "Conservation devant les deux témoins",
        sum(v[-1, 3] > max(v[-1, 1:3]) for v in core.values()),
    )
    print("Avance de la conservation en USD", group["full", 1][3] - group["full", 1][0])


def main():
    with localcontext() as context:
        context.prec = 36
        core, group = accounts(*inputs())
    verdict(core, group, inference(core))


if __name__ == "__main__":
    main()
