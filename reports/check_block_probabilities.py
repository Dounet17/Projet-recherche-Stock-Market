"""Contrôle numérique des probabilités par blocs déjà publiées pour H51 à H55.

La récurrence porte sur les sommes discrétisées de toutes les trajectoires
possibles du rééchantillonnage. Elle n'ajoute aucun tirage ni aucune stratégie.
Voir controle_2026-12-21/rotations/METHODE_BLOCS.md.
"""

import argparse
import csv
import hashlib
import io
import itertools
import json
from collections import defaultdict
from decimal import ROUND_CEILING, ROUND_FLOOR, Decimal, localcontext
from pathlib import Path

import numpy as np

LAB = Path(__file__).resolve().parent / "lab_2026-11"
AUDIT = LAB / "controle_2026-12-21"
OUT = AUDIT / "rotations/bornes.csv"
WEIGHT = 10**16
MARGIN = Decimal("1e-9")
STEP = Decimal("0.00001")


def read(path):
    with path.open() as stream:
        return list(csv.DictReader(stream))


def saved(db, name):
    folder = LAB / db / "results"
    file = folder / name
    digest = json.loads((folder / "manifest.json").read_text())["outputs"][name]
    if hashlib.sha256(file.read_bytes()).hexdigest() != digest:
        raise ValueError(f"{name} modifié")
    return read(file)


def differentials(levels, reference):
    if not len(levels) == len(reference) > 1:
        raise ValueError("Dates incohérentes")
    with localcontext() as context:
        context.prec = 60
        ratios = [
            (Decimal(a) / Decimal(b)).ln()
            for a, b in zip(levels, reference, strict=True)
        ]
        return [r - l for l, r in itertools.pairwise(ratios)]


def floor_mass(steps, scale=WEIGHT):
    """Renvoie la maille minimale de somme, les masses tronquées, le déficit maximal."""
    if not 1 <= scale <= np.iinfo(np.int64).max:
        raise ValueError("Échelle incompatible avec les masses entières")
    distribution = np.array([scale], dtype=np.int64)
    lo = 0
    for moves in steps:
        n = len(moves)
        if not n or not 1 <= scale <= np.iinfo(np.int64).max // n:
            raise ValueError("Débordement entier possible")
        smallest, largest = min(moves), max(moves)
        lo += smallest
        out = np.zeros(len(distribution) + largest - smallest, dtype=np.int64)
        # Chaque départ du bloc est équiprobable. La somme intermédiaire
        # de toutes les cases ne peut dépasser n × scale.
        for value in moves:
            start = value - smallest
            out[start : start + len(distribution)] += distribution
        out //= n
        distribution = out
    lost = scale - int(distribution.sum())
    if not 0 <= lost <= scale:
        raise ArithmeticError("Masse incohérente")
    return lo, distribution, lost


def limits(values, block, step=STEP, scale=WEIGHT):
    n = len(values)
    if not 1 <= block <= n or step <= 0:
        raise ValueError("Taille de bloc ou pas invalide")
    with localcontext() as context:
        context.prec = 60
        values = list(map(Decimal, values))
        ring = values * 2
        k, r = divmod(n, block)
        sizes = [block] * k + ([r] if r else [])
        steps = {}
        for size in set(sizes):
            steps[size] = [
                int(
                    (sum(ring[i : i + size]) / step).to_integral_value(
                        rounding=ROUND_FLOOR
                    )
                )
                for i in range(n)
            ]
        lo, mass, gone = floor_mass([steps[s] for s in sizes], scale)
        threshold = 2 * sum(values)
        yes = int(
            ((threshold + MARGIN) / step).to_integral_value(rounding=ROUND_CEILING)
        )
        possible = int(
            ((threshold - MARGIN) / step).to_integral_value(rounding=ROUND_CEILING)
        ) - len(sizes)
        minimum = int(mass[max(0, yes - lo) :].sum())
        maximum = int(mass[max(0, possible - lo) :].sum()) + gone
        if not 0 <= minimum <= maximum <= scale:
            raise ArithmeticError("Encadrement impossible")
        return tuple(Decimal(x) / Decimal(scale) for x in [minimum, maximum, gone])


def cases():
    for db in ["early_rotation", "long_rotation"]:
        annual = saved(db, "annual.csv")
        for r in saved(db, "inference.csv"):
            code, period = r.get("code", "H55"), r.get("period", "historical")
            sample = [
                s
                for s in annual
                if s["period"] == period and s.get("code", "H55") == code
            ]
            start, end = {
                "historical": (1971, 1996),
                "post": (1996, 2024),
                "full": (1971, 2024),
            }[period]
            if [int(s["year"]) for s in sample] != list(range(start, end + 1)):
                raise ValueError("Calendrier annuel incomplet")
            ref = r["ref"]
            values = differentials([s["net"] for s in sample], [s[ref] for s in sample])
            if abs(sum(values) / len(values) - Decimal(r["log_gap"])) > Decimal(
                "1e-12"
            ):
                raise ArithmeticError("Écart annuel")
            yield code, period, ref, int(r["block"]), r["p"], values
    levels = {}
    for s in saved("retail", "monthly.csv"):
        key = s["case"]
        levels.setdefault(key, []).append(s)
    for r in read(AUDIT / "selection/blocs.csv"):
        name = r["serie"]
        if name not in ("h51-base", "h51-delay", "h51-spy", "h51-delay-sur-base"):
            continue
        direct = name.endswith("-sur-base")
        scenario = name.split("-")[1]
        records = levels[scenario]
        if len(records) != 85 or [s["month"] for s in records] != [
            s["month"] for s in levels["base"]
        ]:
            raise ValueError("Calendrier mensuel incomplet")
        ref = (
            [s["net"] for s in levels["base"]]
            if direct
            else [s["benchmark"] for s in records]
        )
        values = differentials([s["net"] for s in records], ref)
        if abs(
            sum(values) * 100 / 7 - Decimal(r["moyenne_log_annuelle_pct"])
        ) > Decimal("5.1e-9"):
            raise ArithmeticError("Écart mensuel")
        yield (
            "H51",
            scenario,
            "base" if direct else "sp500",
            int(r["bloc_mois"]),
            r["p_seule"],
            values,
        )


def holm(values):
    result = {}
    bound = Decimal(0)
    for i, code in enumerate(sorted(values, key=values.get)):
        bound = max(bound, min(Decimal(1), (len(values) - i) * values[code]))
        result[code] = bound
    return result


def estimate(entries, step):
    rows = []
    for code, period, ref, block, p, values in entries:
        low, high, missing = limits(values, block, step)
        rows.append(
            {
                "id": code,
                "periode": period,
                "reference": ref,
                "observations": len(values),
                "bloc": block,
                "pas": step,
                "p_49999": Decimal(p),
                "p_min": low,
                "p_max": high,
                "masse_perdue": missing,
                "holm3_min": "",
                "holm3_max": "",
            }
        )
        print(code, period, ref, block, p, low, high, flush=True)
    family = defaultdict(list)
    for r in rows:
        if r["id"] in {"H52", "H53", "H54"}:
            family[r["bloc"]].append(r)
    for group in family.values():
        members = {r["id"] for r in group}
        if len(group) != 6 or len(members) != 3:
            raise ValueError("Famille de l'étude ancienne incomplète")
        for suffix in ("min", "max"):
            joint = {
                c: max(r["p_" + suffix] for r in group if r["id"] == c)
                for c in sorted(members)
            }
            adjusted = holm(joint)
            for r in group:
                r["holm3_" + suffix] = adjusted[r["id"]]
    return rows


def compute():
    entries = list(cases())
    keys = [e[:4] for e in entries]
    if not len(keys) == len(set(keys)) == 42:
        raise ValueError("Champ modifié")
    first = estimate(entries, STEP)
    refine = set()
    for r in first:
        for comparison in ("p", "holm3"):
            if (
                r[comparison + "_min"] != ""
                and r[comparison + "_min"] <= Decimal(".05") <= r[comparison + "_max"]
            ):
                refine.add((r["id"], r["periode"], r["reference"], r["bloc"]))
    for code, period, ref, size in list(refine):
        if code in {"H52", "H53", "H54"}:
            refine.update(
                k for k in keys if k[3] == size and k[0] in {"H52", "H53", "H54"}
            )
    rows = first + estimate([e for e in entries if e[:4] in refine], STEP / 5)
    stream = io.StringIO()
    table = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
    table.writeheader()
    for row in rows:
        table.writerow(
            {k: format(v, "f") if isinstance(v, Decimal) else v for k, v in row.items()}
        )
    return stream.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--publier", action="store_true", help="Consigner une fois les bornes."
    )
    args = parser.parse_args()
    if args.publier and OUT.exists():
        raise FileExistsError("Bornes déjà publiées")
    result = compute()
    if args.publier:
        with OUT.open("x") as stream:
            stream.write(result)
    elif OUT.read_text() != result:
        raise ValueError("Bornes différentes des archives")
    print("Vérification des masses terminée")


if __name__ == "__main__":
    main()
