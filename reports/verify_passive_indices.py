"""Contrôle du S&P 500 Total Return sans accès réseau, ni lecture de fichiers SPY.

Les deux empreintes attendues encodent la colonne S&P 500 des tableaux de
S&P Dow Jones Indices, recopiée indépendamment des clôtures de Yahoo Finance.
Pour chaque période, chaîne ASCII en ordre chronologique, virgules entre les
pourcentages, deux décimales, point décimal, signe uniquement si négatif.
Voir passive_indices/REPERES_ARTICLE.md pour les pages et les millésimes.
"""

import argparse
import csv
import hashlib
import io
import math
from pathlib import Path

BASE = Path(__file__).resolve().parent / "lab_2026-11" / "passive_indices"
EXPECTED = {
    (1991, 2019): "6f8887457a3d9028d4b81545f9cb604aa1351707ab0cec813fec18eaebf7a721",
    (2020, 2024): "4ff90f2204cb1e6665b3e5daa62b7a256bae9d6d58b7f71c9e4d80ae4ca57a66",
}


def read(name):
    with (BASE / name).open(newline="") as stream:
        return list(csv.DictReader(stream))


def check_annual(annual):
    if set(annual) != set(range(1991, 2025)):
        raise ValueError("Année absente ou indue")
    for (first, last), digest in EXPECTED.items():
        values = ",".join(f"{100 * annual[k]:.2f}" for k in range(first, last + 1))
        if hashlib.sha256(values.encode("ascii")).hexdigest() != digest:
            raise ValueError(
                f"{first}–{last} : écart au tableau de S&P Dow Jones Indices"
            )


def comparison():
    curves = read("monthly.csv")
    published = read("summary.csv")
    buffer = io.StringIO()
    out = csv.writer(buffer, lineterminator="\n")
    out.writerow(
        [
            "year",
            "return_total",
            "from_1991_usd",
            "from_2005_usd",
            "sp_dji_rounded_match",
        ]
    )
    cum = {}
    for signal, first in (("H42", 1991), ("H43", 2005)):
        raw = [r for r in curves if r["study"] == signal]
        months = [f"{y}-{m:02d}" for y in range(first, 2025) for m in range(1, 13)]
        if [r["month"] for r in raw] != months:
            raise ValueError(f"{signal} : mois absents ou répétés")
        values = {(first - 1): 10000.0}
        for r in raw:
            if r["month"].endswith("-12"):
                values[int(r["month"][:4])] = float(r["SP500TR"])
        if any(not math.isfinite(x) or x <= 0 for x in values.values()):
            raise ValueError("Niveaux invalides")
        for window, base in (("full", first - 1), ("recent", 2016)):
            (target,) = [
                r
                for r in published
                if r["study"] == signal
                and r["rule"] == "SP500TR"
                and r["window"] == window
            ]
            if not math.isclose(
                10000 * values[2024] / values[base],
                float(target["final"]),
                rel_tol=1e-12,
            ):
                raise ValueError(f"Capital de référence, {signal} {window}")
        cum[signal] = values
    all_years = cum["H42"]
    annual = {k: all_years[k] / all_years[k - 1] - 1 for k in range(1991, 2025)}
    check_annual(annual)
    for k, r in annual.items():
        if k >= 2005 and not math.isclose(
            cum["H43"][k] / cum["H43"][k - 1] - 1, r, abs_tol=1e-12
        ):
            raise ValueError(f"Les périodes ne sont pas alignées en {k}")
        out.writerow(
            [
                k,
                f"{r:.12f}",
                f"{all_years[k]:.6f}",
                f"{cum['H43'][k]:.6f}" if k >= 2005 else "",
                True,
            ]
        )
    decade = all_years[2009] / all_years[1999] - 1
    if round(100 * decade, 1) != -9.1:
        raise ValueError("Décennie 2000–2009")
    for first in (1991, 2005):
        approximate = 10000 * math.prod(
            1 + round(100 * annual[y], 2) / 100 for y in range(first, 2025)
        )
        exact = 10000 * all_years[2024] / all_years[first - 1]
        print(
            f"{first}–2024 · niveaux {exact:.6f} USD, taux arrondis {approximate:.6f} USD"
        )
    print(f"34 années compatibles à 0,01 point près, 2000–2009 {decade:.6%}")
    return buffer.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--write",
        action="store_true",
        help="Exporter les rendements calculés à partir des courbes",
    )
    options = parser.parse_args()
    output = comparison()
    path = BASE / "annual_check.csv"
    if options.write:
        path.write_text(output)
    elif output != path.read_text():
        raise ValueError("Tableau annuel modifié")


if __name__ == "__main__":
    main()
