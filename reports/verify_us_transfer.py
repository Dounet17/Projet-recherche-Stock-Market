"""H45. Reconstitution indépendante des sorties archivées après l'unique lancement.

OPENBLAS_NUM_THREADS=1 venv/bin/python -IB reports/verify_us_transfer.py
"""

import hashlib
import json
import sys
from collections import defaultdict
from decimal import Decimal as D
from decimal import localcontext
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "reports"))
from verify_country_styles import MARKET, STYLES, reconstruct, require, rows

OUT = ROOT / "reports/lab_2026-11/us_transfer/results"
DATA = ROOT / "data/us_transfer"
MONTHS = tuple(f"{y}-{m:02d}" for y in range(1951, 1991) for m in range(1, 13))
YEARS = tuple(range(1951, 1991))
FIELDS = ("H45", "market", "neutral", "hold", "sp500")
CASES = {
    ("full", 1): (1951, 1990),
    ("full", 2): (1951, 1990),
    ("first", 1): (1951, 1970),
    ("second", 1): (1971, 1990),
    ("since_1958", 1): (1958, 1990),
}


def panel():
    raw = (OUT / "sha256.json").read_bytes()
    require(
        hashlib.sha256(raw).hexdigest()
        == "e700f7271d6658405f5c688c4cd9c8be63c183504b3482e4579f9cab8308ec76",
        "Photographie figée",
    )
    saved = json.loads(raw)
    for name, digest in saved.items():
        require(hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == digest, name)
    rf, sp = {}, {}
    for row in rows(DATA / "rates.csv"):
        key = row["month"]
        require(key not in rf and key in MONTHS, key)
        rf[key] = D(row["RF_percent"]) / 100
    for row in rows(DATA / "benchmark.csv"):
        y = int(row["year"])
        require(y in YEARS and y not in sp, y)
        sp[y] = 1 + D(row["sp_percent"]) / 100
    require(len(rf) == 480 and len(sp) == 40, "Calendriers")
    obs = defaultdict(dict)
    for row in rows(DATA / "terciles.csv"):
        d = row["month"]
        basket = row["name"], int(row["pf"])
        require(
            row["location"] == "usa" and int(row["n"]) > 0 and basket not in obs[d], d
        )
        obs[d][basket] = D(row["ret"]) + rf[d]
    slots = {MARKET} | {(s, j) for s in STYLES for j in (1, 2, 3)}
    require(
        set(obs) == set(MONTHS)
        and all(set(bucket) == slots for bucket in obs.values()),
        "Séries JKP",
    )
    print(len(saved), "empreintes, 480 mois, 40 ans")
    return obs, sp


def balances(obs, sp):
    results = {}
    deltas = []
    for row in rows(OUT / "capital.csv"):
        key = row["window"], int(row["scale"])
        require(key not in results and key in CASES, key)
        first, last = CASES[key]
        require(
            int(row["start"]) == first
            and int(row["end"]) == last
            and int(row["years"]) == last - first + 1,
            key,
        )
        interval = MONTHS[(first - 1951) * 12 : (last - 1950) * 12]
        monthly = reconstruct(obs, interval, key[1])
        index = [D(10000)]
        for y in range(first, last + 1):
            index.append(index[-1] * sp[y])
        output = np.column_stack([monthly[11::12], np.array(index[1:], dtype=float)])
        results[key] = output[-1]
        deltas.extend(abs(output[-1] - np.array([float(row[col]) for col in FIELDS])))
        if key == ("full", 1):
            central = output
            for tab, dt, calendar, values, names in [
                ("annual", "year", YEARS, output, FIELDS),
                ("monthly", "month", MONTHS, monthly, FIELDS[:4]),
            ]:
                for record, expected, date in zip(
                    rows(OUT / f"{tab}.csv"), values, calendar, strict=True
                ):
                    require(record[dt] == str(date), date)
                    deltas.extend(
                        abs(expected - np.array([float(record[col]) for col in names]))
                    )
    require(
        results.keys() == CASES.keys()
        and np.isfinite(deltas).all()
        and max(deltas) < 1e-6,
        "Soldes",
    )
    print("Écart maximal des", len(deltas), "soldes en USD", max(deltas))
    return central, results


def tests(values):
    log_ratio = np.log(values[:, [0]] / values[:, [1, 2, 4]])
    x = np.diff(log_ratio, axis=0, prepend=0)
    obs = log_ratio[-1] / 40
    saved = list(rows(OUT / "tests.csv"))
    checks = {(int(r["block"]), r["ref"]): r for r in saved}
    require(len(checks) == len(saved) == 9, "Tests")
    for length in (1, 2, 4):
        choices = np.random.default_rng(4545).integers(
            0, 40, size=(49_999, 40 // length)
        )
        sums = np.array(
            [sum(x[(j + k) % 40] for k in range(length)) for j in range(40)]
        )
        simulated = sums[choices].sum(axis=1) / 40
        exceed = (simulated >= 2 * obs).sum(axis=0)
        probabilities = (exceed + 1) / 50_000
        for j, key in enumerate(["market", "neutral", "sp500"]):
            s = checks[length, key]
            require(int(s["draws"]) == 49_999 and int(s["seed"]) == 4545, s)
            require(
                int(s["exceedances"]) == exceed[j]
                and float(s["p"]) == probabilities[j],
                s,
            )
            actual = [obs[j], *np.percentile(simulated[:, j], [2.5, 97.5])]
            np.testing.assert_allclose(
                actual,
                [float(s[k]) for k in ("log_gap_annual", "low_95", "high_95")],
                atol=1e-13,
                rtol=0,
            )
        print(length, "ans, p", probabilities)
        if length == 2:
            joint = max(probabilities)
    return joint


def main():
    with localcontext() as ctx:
        ctx.prec = 36
        central, results = balances(*panel())
    p = tests(central)
    passed = {
        key: value[0] > max(value[1], value[2], value[4])
        for key, value in results.items()
    }
    full = passed.pop(("full", 1))
    robust = all(passed.values())
    adjusted = min(1.0, 14 * p)
    status = "echec"
    if full:
        status = "reussie" if robust and adjusted < 0.05 else "nulle"
    (record,) = rows(OUT / "decision.csv")
    require(record["economic"] == str(full) and record["robust"] == str(robust), record)
    require(record["status"] == status and float(record["p_joint"]) == p, record)
    require(abs(float(record["bonferroni14"]) - adjusted) < 1e-13, record)
    print(status, "p conjointe", p, "corrigée", adjusted)


if __name__ == "__main__":
    main()
