"""Refaire les tests H52–H55 sur les seules références historiques documentées.

Aucun nouvel essai de portefeuille. Voir rotations/METHODE_INDICE.md.
"""

import argparse
import csv
import io
import itertools
import sys
from collections import defaultdict
from decimal import ROUND_CEILING, ROUND_FLOOR, Decimal, localcontext
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_block_probabilities as blocks

INDICES = blocks.AUDIT / "indice"
ROT = blocks.AUDIT / "rotations"
PUBLISHED = ROT / "sensibilite_indice.csv"
COLS = {
    "BRK": "berkshire_pct",
    "FTM": "first_trust_monthly_pct",
    "FTS": "first_trust_semiannual_pct",
    "WIL": "wiley_pct",
    "SD": "sp_dji_pct",
}
EARLY = list(COLS)[:4]
SOURCES = EARLY + [s + "1972_SD" for s in EARLY]
HALF = Decimal("0.005")


def by_year(name):
    result = {}
    for r in blocks.read(INDICES / name):
        year = int(r["year"])
        if year in result:
            raise ValueError(f"{name}, année en double {year}")
        result[year] = r
    return result


def rates(source, year, press, levels):
    """Min, centre, max de la croissance annuelle de la référence."""
    if year >= 1997:
        a, b = [Decimal(levels[k]["tr_level"]) for k in (year - 1, year)]
        return (b - HALF) / (a + HALF), b / a, (b + HALF) / (a - HALF)
    if source not in SOURCES:
        raise ValueError("Série manquante")
    origin = source[:3] if year == 1972 or source in EARLY else "SD"
    value = Decimal(press[year][COLS[origin]])
    delta = Decimal("0.05") if origin == "BRK" else HALF
    return tuple(1 + (value + v) / 100 for v in (-delta, 0, delta))


def growth(rows, sources):
    """Écarts logarithmiques plausible le plus bas, affiché, plausible le plus haut."""
    if len(rows) != len(sources) + 1 or not sources:
        raise ValueError("Séries non alignées")
    out = []
    for (prev, curr), (low, index, high) in zip(
        itertools.pairwise(rows), sources, strict=True
    ):
        if not 0 < low <= index <= high or int(prev["year"]) + 1 != int(curr["year"]):
            raise ValueError("Croissance d’indice ou intervalle incorrect")
        value = Decimal(curr["net"]) / Decimal(prev["net"])
        out.append(tuple((value / mult).ln() for mult in (high, index, low)))
    return out


def bounds(values, block, step=blocks.STEP):
    """Encadrement simultané, même en présence d’années répétées dans un tirage."""
    n = len(values)
    if step <= 0 or not 1 <= block <= n or any(not l <= m <= u for l, m, u in values):
        raise ValueError("Intervalle, taille de bloc ou pas invalide")
    with localcontext() as ctx:
        ctx.prec = 60
        quotient, remainder = divmod(n, block)
        sizes = [block] * quotient + ([remainder] if remainder else [])
        contributions = {}
        for length in set(sizes):
            bias = Decimal(2 * length) / n
            moves = [[], [], []]
            for i in range(n):
                x = [Decimal(0)] * 3
                for j, triple in enumerate(values):
                    weight = int((j - i) % n < length) - bias
                    for k in range(3):
                        x[k] += weight * triple[k if weight >= 0 else 2 - k]
                for k, v in enumerate(x):
                    moves[k].append(
                        int((v / step).to_integral_value(rounding=ROUND_FLOOR))
                    )
            contributions[length] = moves

        def tail(index):
            moves = [contributions[s][index] for s in sizes]
            offset, mass, lost = blocks.floor_mass(moves)
            tolerance = int(
                (blocks.MARGIN / step).to_integral_value(rounding=ROUND_CEILING)
            )
            # Toute somme de mailles >= tolérance est sûrement positive.
            # Une somme réelle peut dépasser la somme des mailles de k pas au plus.
            lo = max(0, tolerance - offset)
            hi = max(0, -tolerance - len(sizes) - offset)
            return (
                Decimal(int(mass[lo:].sum())) / blocks.WEIGHT,
                Decimal(int(mass[hi:].sum()) + lost) / blocks.WEIGHT,
            )

        m0, m1 = tail(1)
        low, high = tail(0)[0], tail(2)[1]
        if not 0 <= low <= m0 <= m1 <= high <= 1:
            raise ArithmeticError("Bornes incohérentes")
        return low, m0, m1, high


LIMITS = ["arrondi_min", "imprime_min", "imprime_max", "arrondi_max"]


def holm(rows, french):
    groups = defaultdict(list)
    for row in rows:
        if row["periode"] == "historical":
            groups[row["indice"], row["bloc"]].append(row)
    for (_, size), group in groups.items():
        if len(group) != 3 or {r["id"] for r in group} != {"H52", "H53", "H54"}:
            raise ValueError("Famille de Holm incomplète")
        for suffix in LIMITS:
            side = suffix.split("_")[-1]
            joint = {
                r["id"]: max(r["p_" + suffix], french[r["id"], size, side])
                for r in group
            }
            adjusted = blocks.holm(joint)
            for r in group:
                r["holm3_" + suffix] = adjusted[r["id"]]


def compute():
    press, levels = by_year("publications.csv"), by_year("niveaux.csv")
    french = {
        (r["id"], int(r["bloc"]), side): Decimal(r["p_" + side])
        for r in blocks.read(ROT / "bornes.csv")
        if r["reference"] == "french" and r["periode"] == "historical"
        for side in ("min", "max")
    }
    rows = []
    periods = [
        ("H52", "historical"),
        ("H53", "historical"),
        ("H54", "historical"),
        ("H55", "post"),
        ("H55", "full"),
    ]
    for code, period in periods:
        base = "early_rotation" if period == "historical" else "long_rotation"
        series = [
            r
            for r in blocks.saved(base, "annual.csv")
            if r.get("code", "H55") == code
            and r["period"] == period
            and r.get("case", "base") == "base"
        ]
        years = range(
            1997 if period == "post" else 1972, 1997 if period == "historical" else 2025
        )
        if [int(s["year"]) for s in series] != [years[0] - 1, *years]:
            raise ValueError("Années non alignées")
        for source in ["niveaux"] if period == "post" else SOURCES:
            with localcontext() as ctx:
                ctx.prec = 60
                indexes = [rates(source, y, press, levels) for y in years]
                diffs = growth(series, indexes)
                ref = Decimal(10000)
                for _, central, _ in indexes:
                    ref *= central
                check_ref = format(ref, ".6f")
            for size in (3, 1, 5):
                limits = bounds(diffs, size)
                rows.append(
                    {
                        "id": code,
                        "periode": period,
                        "bloc": size,
                        "indice": source,
                        "solde_indice": check_ref,
                        **{"p_" + k: v for k, v in zip(LIMITS, limits, strict=True)},
                        **{"holm3_" + k: "" for k in LIMITS},
                    }
                )
            print(code, period, source, flush=True)
    if len(rows) != 99:
        raise ValueError("Nombre de rapprochements incohérent")
    holm(rows, french)
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--publier", action="store_true", help="Enregistrer la table de vérification"
    )
    args = parser.parse_args()
    rows = compute()
    buf = io.StringIO()
    out = csv.DictWriter(buf, fieldnames=rows[0], lineterminator="\n")
    out.writeheader()
    out.writerows(rows)
    expected = buf.getvalue().encode()
    if args.publier:
        PUBLISHED.write_bytes(expected)
    if PUBLISHED.read_bytes() != expected:
        raise ValueError("Désaccord sur les bornes publiées")
    print("Vérifications", len(rows))


if __name__ == "__main__":
    main()
