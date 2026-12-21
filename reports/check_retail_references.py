"""Contrôle des comptes H51 contre les deux témoins publiés, sans rejouer les ordres."""

import argparse
import csv
import gzip
import hashlib
import io
import json
import math
import sys
from decimal import Decimal as D
from itertools import pairwise
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from check_block_probabilities import AUDIT, MARGIN, STEP, differentials, limits, saved

FOLDER = HERE / "lab_2026-11/retail/results"
DEST = AUDIT / "temoins"
NAMES = ("base", "delay", "spy")
MONTHS = ["2017-12"] + [
    f"{y:04d}-{m:02d}" for y in range(2018, 2025) for m in range(1, 13)
]


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read_gzip(name):
    file = FOLDER / name
    expected = json.loads((FOLDER / "manifest.json").read_text())["outputs"][name]
    require(
        hashlib.sha256(file.read_bytes()).hexdigest() == expected, name + " modifié"
    )
    with gzip.open(file, "rt") as stream:
        return list(csv.DictReader(stream))


def calendar(daily, monthly, finals):
    """Les sommes en centimes viennent des livres quotidiens."""
    levels = {}
    for case in NAMES:
        records = [row for row in daily if row["case"] == case]
        dates = [r["date"] for r in records]
        require(
            len(dates) == 1762
            and dates == sorted(set(dates))
            and dates[0] == "2017-12-29"
            and dates[-1] == "2024-12-31",
            "Calendrier " + case,
        )
        nav = [D(r["net"]) / 100 for r in records]
        index = [D(r["benchmark"]) for r in records]
        require(min(nav + index) > 0 and nav[0] == index[0] == 10000, "Départ " + case)
        if not levels:
            levels["sp500"] = index
            days = dates
        require(
            levels["sp500"] == index and dates == days, "Référence quotidienne " + case
        )
        levels[case] = nav
        ends = list({d[:7]: i for i, d in enumerate(days)}.values())
        rows = [r for r in monthly if r["case"] == case]
        require(
            [r["month"] for r in rows] == [days[k][:7] for k in ends] == MONTHS,
            "Mois " + case,
        )
        for k, r in zip(ends, rows, strict=True):
            require(
                nav[k] == D(r["net"]) and index[k] == D(r["benchmark"]),
                "Fin de mois " + days[k],
            )
        require(
            nav[-1] == D(finals[case]["net"]) and index[-1] == D(finals[case]["index"]),
            "Solde " + case,
        )
        require(
            abs((float(nav[-1]) / 10000) ** (1 / 7) - 1 - float(finals[case]["cagr"]))
            < 1e-12,
            "Taux " + case,
        )
    return days, levels, ends


def ahead(a, b):
    """Rendements périodiques strictement supérieurs, même sans croisement des capitaux."""
    return sum(
        y * u > x * v for (x, y), (u, v) in zip(pairwise(a), pairwise(b), strict=True)
    )


def lag(days, x, y):
    require(
        len(days) == len(x) == len(y) > 1 and x[0] == y[0],
        "Comparaison de capitaux incompatibles",
    )
    peak_length = length = below = ahead_days = 0
    start = end = ""
    gaps = []
    for i, (a, b) in enumerate(zip(x, y, strict=True)):
        if not i:
            continue
        gaps.append((a - b, 100 * (a / b - 1), days[i]))
        if a < b:
            below += 1
            length += 1
            if length > peak_length:
                peak_length = length
                start, end = days[i - length + 1], days[i]
        else:
            length = 0
            ahead_days += a > b
    worst = min(gaps, key=lambda row: row[0])
    lowest = min(gaps, key=lambda row: row[1])
    return {
        "seances": len(gaps),
        "devant": ahead_days,
        "egalite": len(gaps) - ahead_days - below,
        "derriere": below,
        "suite": peak_length,
        "debut_suite": start,
        "fin_suite": end,
        "ecart_min_usd": f"{worst[0]:.6f}",
        "date_min_usd": worst[2],
        "ecart_min_pct": f"{lowest[1]:.6f}",
        "date_min_pct": lowest[2],
    }


def check_fft(x, y, block, low, high, lost):
    """Autre chemin de calcul, FFT de la loi d'un bloc, puissance et inversion.

    La FFT est un contrôle des poids et des moments. Les bornes publiées sont
    celles de la récurrence entière, dont le déficit de masse est majoré.
    """
    n = len(x) - 1
    require(len(y) == n + 1 and block > 0 and n % block == 0, "Bloc incomplet")
    excess = np.diff(np.log(np.array(x, float)) - np.log(np.array(y, float)))
    rings = np.concatenate((excess, excess[: block - 1]))
    sums = np.convolve(rings, np.ones(block), mode="valid") / float(STEP)
    target = 2 * math.log(float(x[-1] / y[-1]) * float(y[0] / x[0])) / float(STEP)
    # Une frontière de maille proche impose de rester en décimal.
    if min(abs(sums - np.rint(sums))) < 1e-7:
        raise ArithmeticError("Somme de bloc sur une frontière de maille")
    grid = np.floor(sums).astype(np.int64)
    repetitions = n // block
    start = int(grid.min())
    first = np.bincount(grid - start) / n
    width = (len(first) - 1) * repetitions + 1
    size = 1 << (width - 1).bit_length()
    density = np.fft.irfft(np.fft.rfft(first, n=size) ** repetitions, n=size)
    require(
        abs(density.sum() - 1) < 1e-10
        and np.abs(density[width:]).sum() < 1e-10
        and density.min() > -1e-12,
        "Loi FFT",
    )
    density = density[:width]
    positions = (np.arange(width) + start * repetitions) * float(STEP)
    mean = (density * positions).sum()
    variance = (density * (positions - mean) ** 2).sum()
    require(
        abs(mean - grid.mean() * float(STEP) * repetitions) < 1e-9
        and abs(variance - grid.var() * float(STEP) ** 2 * repetitions) < 1e-9,
        "Moments",
    )

    def tail(threshold):
        return density[max(0, threshold - start * repetitions) :].sum()

    guard = float(MARGIN / STEP)
    a = tail(math.ceil(target + guard))
    b = tail(math.ceil(target - guard) - repetitions)
    require(
        float(low) - 1e-10 <= a <= float(low + lost) + 1e-10
        and float(high - lost) - 1e-10 <= b <= float(high) + 1e-10,
        "Masse dans la queue de distribution",
    )


def linear(sample, pct):
    """Centile en arithmétique décimale, interpolation inclusive."""
    low, r = divmod((len(sample) - 1) * pct, 100)
    return (sample[low] * (100 - r) + sample[min(low + 1, len(sample) - 1)] * r) / 100


def control_summary(records, guide, base, index):
    output = []
    require(
        len(records) == 20000
        and len(guide) == 2
        and {r["case"] for r in guide} == {"draw", "activity"},
        "Groupes aléatoires",
    )
    for row in guide:
        kind = row["case"]
        sample = [r for r in records if r["case"] == kind]
        require(
            [int(r["path"]) for r in sample] == list(range(1, 10001)),
            "Numéros de parcours " + kind,
        )
        values = sorted(D(r["net"]) for r in sample)
        orders = sorted(D(r["orders"]) for r in sample)
        controls = {
            "n": len(sample),
            "low": linear(values, 5),
            "median": linear(values, 50),
            "high": linear(values, 95),
            "ahead_index": sum(t > index for t in values),
            "ahead_account": sum(t > base for t in values),
            "orders_median": linear(orders, 50),
        }
        for key, value in controls.items():
            require(D(row[key]) == value, "Témoins " + kind + " " + key)
        output.append(dict(cas=kind, **controls, egalite_compte=values.count(base)))
    return output


def compare():
    finals = {r["case"]: r for r in saved("retail", "accounts.csv")}
    days, levels, ends = calendar(
        read_gzip("daily.csv.gz"), saved("retail", "monthly.csv"), finals
    )
    with (AUDIT / "rotations/bornes.csv").open() as stream:
        baseline = {
            (r["periode"], int(r["bloc"])): r
            for r in csv.DictReader(stream)
            if r["id"] == "H51"
            and r["reference"] == "sp500"
            and r["periode"] in NAMES[:2]
        }
    records = []
    tests = []
    annual = []
    for case in NAMES[:2]:
        for ref in ("sp500", "spy"):
            x, y = levels[case], levels[ref]
            xm, ym = [x[i] for i in ends], [y[i] for i in ends]
            xa, ya = xm[::12], ym[::12]
            gaps = differentials(xm, ym)
            rate = 100 * sum(gaps) / 7
            require(
                abs(float(rate) - 100 * math.log(float(x[-1] / y[-1])) / 7) < 1e-11,
                "Écart annuel",
            )
            total = ahead(xa, ya)
            if ref == "sp500":
                require(
                    total == int(finals[case]["years_ahead"]), "Décompte annuel " + case
                )
            for i, yr in enumerate(range(2018, 2025)):
                s = xa[i + 1] / xa[i] - 1
                t = ya[i + 1] / ya[i] - 1
                annual.append(
                    {
                        "cas": case,
                        "reference": ref,
                        "an": yr,
                        "compte_pct": f"{100 * s:.9f}",
                        "temoin_pct": f"{100 * t:.9f}",
                        "avance_points": f"{100 * (s - t):.9f}",
                        "gagne": int(s > t),
                    }
                )
            records.append(
                dict(
                    cas=case,
                    reference=ref,
                    solde=x[-1],
                    temoin=y[-1],
                    avance=x[-1] - y[-1],
                    croissance_pct=f"{100 * ((float(x[-1]) / 10000) ** (1 / 7) - 1):.9f}",
                    croissance_temoin_pct=f"{100 * ((float(y[-1]) / 10000) ** (1 / 7) - 1):.9f}",
                    log_annuel_pct=f"{rate:.9f}",
                    annees=total,
                    mois=ahead(xm, ym),
                    **lag(days, x, y),
                )
            )
            for block in (6, 3, 12):
                low, high, lost = limits(gaps, block)
                check_fft(xm, ym, block, low, high, lost)
                if ref == "sp500":
                    old = baseline.pop((case, block))
                    require(
                        (low, high, lost)
                        == tuple(D(old[k]) for k in ("p_min", "p_max", "masse_perdue")),
                        "Écart au calcul antérieur",
                    )
                tests.append(
                    {
                        "cas": case,
                        "reference": ref,
                        "bloc_mois": block,
                        "p_min": low,
                        "p_max": high,
                        "masse_perdue": lost,
                    }
                )
    require(not baseline, "Bloc antérieur ignoré")
    controls = control_summary(
        read_gzip("random.csv.gz"),
        saved("retail", "controls.csv"),
        levels["base"][-1],
        levels["sp500"][-1],
    )
    return {
        "comptes": records,
        "blocs": tests,
        "annees": annual,
        "aleatoires": controls,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--publier",
        action="store_true",
        help="Produire les quatre tableaux de contrôle uniquement s’ils sont absents.",
    )
    options = parser.parse_args()
    published = {}
    for name, rows in compare().items():
        text = io.StringIO()
        out = csv.DictWriter(text, fieldnames=rows[0].keys(), lineterminator="\n")
        out.writeheader()
        out.writerows(rows)
        published[DEST / (name + ".csv")] = text.getvalue()
    if options.publier:
        if any(f.exists() for f in published):
            raise FileExistsError("Tableaux déjà publiés")
        for path, value in published.items():
            with path.open("x") as stream:
                stream.write(value)
    for path, value in published.items():
        require(path.read_text() == value, "Relecture différente " + str(path))
    print(
        "H51 · 4 comparaisons, 28 années, 12 lois de blocs, 20 000 témoins rapprochés."
    )


if __name__ == "__main__":
    main()
