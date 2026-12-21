"""Contrôle par produits exacts des blocs de 3 et 5 ans de H52, H53, H54.

Le compte annuel et ses témoins sont lus tels qu'ils ont été écrits dans le CSV.
On compte toutes les suites de débuts possibles sans arrondir les logarithmes,
sans grille et sans tirage. Les 25 blocs d'un an sont traités séparément par
encadrement dans check_block_probabilities.py.
"""

import csv
import hashlib
import json
from collections import Counter
from decimal import Decimal
from fractions import Fraction
from itertools import combinations_with_replacement
from math import factorial, prod
from pathlib import Path

LAB = Path(__file__).resolve().parent / "lab_2026-11"
ARCH = LAB / "early_rotation/results"
BOUNDS = LAB / "controle_2026-12-21/rotations/bornes.csv"


def products(values, k):
    """Produit de k blocs, nombre d'ordres différents de ces blocs compris."""
    table = Counter()
    for chosen in combinations_with_replacement(range(len(values)), k):
        count = factorial(k) // prod(factorial(n) for n in Counter(chosen).values())
        table[prod((values[i] for i in chosen), start=Fraction(1))] += count
    if sum(table.values()) != len(values) ** k:
        raise ArithmeticError("Masse totale incohérente")
    return sorted(table.items())


def good_pairs(table, limit):
    """Paires ordonnées de groupes dont le produit atteint ou dépasse la limite."""
    pos = len(table)
    right_mass = total = 0
    # Les deux groupes tirent leurs blocs dans la même loi. Parcourir le
    # premier dans l'ordre croissant et le second dans l'ordre décroissant.
    for value, weight in table:
        while (
            pos
            and table[pos - 1][0].numerator * value.numerator * limit.denominator
            >= table[pos - 1][0].denominator * value.denominator * limit.numerator
        ):
            pos -= 1
            right_mass += table[pos][1]
        total += weight * right_mass
    return total


def exact(levels, size):
    n = len(levels) - 1
    if not 1 <= size <= n or min(levels) <= 0:
        raise ValueError("Bloc ou solde incorrect")
    k, extra = divmod(n, size)
    # 25 ans en huit blocs de trois plus un an, ou cinq blocs de cinq.
    if k % 2:
        if extra:
            raise ValueError("Configuration non prévue")
        k -= 1
        extra = size
    ratios = [levels[i + 1] / levels[i] for i in range(n)]

    def starts(span):
        return [prod((ratios * 2)[i : i + span], start=Fraction(1)) for i in range(n)]

    groups = products(starts(size), k // 2)
    threshold = (levels[-1] / levels[0]) ** 2
    hits = sum(
        good_pairs(groups, threshold / value)
        for value in (starts(extra) if extra else [Fraction(1)])
    )
    return hits, n ** (k + int(extra > 0))


def main():
    source = ARCH / "annual.csv"
    manifest = json.loads((ARCH / "manifest.json").read_text())
    if (
        hashlib.sha256(source.read_bytes()).hexdigest()
        != manifest["outputs"]["annual.csv"]
    ):
        raise ValueError("Archive annuelle modifiée")
    with source.open() as stream:
        rows = [r for r in csv.DictReader(stream) if r["period"] == "historical"]
    with BOUNDS.open() as stream:
        limits = {
            (r["id"], r["reference"], int(r["bloc"])): r
            for r in csv.DictReader(stream)
            if r["periode"] == "historical"
        }
    for size in (3, 5):
        joint = {}
        for code in ("H52", "H53", "H54"):
            data = [r for r in rows if r["code"] == code]
            if [int(r["year"]) for r in data] != list(range(1971, 1997)):
                raise ValueError("Années incohérentes")
            for ref in ("sp500", "french"):
                levels = [Fraction(r["net"]) / Fraction(r[ref]) for r in data]
                count, n = exact(levels, size)
                p = Fraction(count, n)
                entry = limits[code, ref, size]
                if not Fraction(entry["p_min"]) <= p <= Fraction(entry["p_max"]):
                    raise ArithmeticError((code, ref, p))
                joint[code] = max(joint.get(code, 0), p)
                print(
                    size, code, ref, count, n, Decimal(count) / Decimal(n), flush=True
                )
        bound = 0
        for rank, code in enumerate(sorted(joint, key=joint.get)):
            bound = min(1, max(bound, joint[code] * (3 - rank)))
            limit = limits[code, "sp500", size]
            if (
                not Fraction(limit["holm3_min"])
                <= bound
                <= Fraction(limit["holm3_max"])
            ):
                raise ArithmeticError((code, bound))
            print("Holm", size, code, float(bound), flush=True)


if __name__ == "__main__":
    main()
