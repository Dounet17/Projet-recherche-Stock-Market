"""Traduction des seuls soldes publiés de 2018–2024 pour un départ de 10 000 EUR."""

import csv
from decimal import Decimal
from itertools import combinations
from pathlib import Path

LAB = Path(__file__).resolve().parent / "lab_2026-11"
WORK = LAB / "change_eur"
START, END = "2018-01-02", "2024-12-31"
BASE = Decimal(10000)
FEES = (0, 10, 50)


def records(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def rates(path):
    rows = records(path)
    if [r["TIME_PERIOD"] for r in rows] != [START, END] or any(
        r["KEY"] != "EXR.D.USD.EUR.SP00.A" for r in rows
    ):
        raise ValueError("Dates ou série BCE incompatibles")
    values = tuple(Decimal(r["OBS_VALUE"]) for r in rows)
    if any(not x.is_finite() or x <= 0 for x in values):
        raise ValueError("Taux BCE invalide")
    return values


def accounts(path, name, balance, names, **filters):
    """Un solde publié pour chacun des comptes attendus, sans recomposer les rendements."""
    selected = {}
    for row in records(LAB / path):
        key = row[name]
        if key not in names or any(row[field] != target for field, target in filters.items()):
            continue
        value = Decimal(row[balance])
        if key in selected or not value.is_finite() or value <= 0:
            raise ValueError(f"{path} – solde ambigu ou invalide pour {key}")
        selected[key] = value
    if selected.keys() != set(names):
        raise ValueError(f"{path} – compte manquant")
    return selected


def groups():
    yield "H32-H33", "us", accounts(
        "liquid_fusion/results/accounts.csv", "portfolio", "final_usd",
        ("H32", "H33", "trend", "initial_50", "SPY", "QQQ"), period="primary", spec="central", n="1760",
    )
    for zone in ("us", "ex_us", "em"):
        yield "H34-H35", zone, accounts(
            "global_factors/results/performance.csv", "account", "final",
            ("H34", "H35", "passive", "market"), region=zone, window="project",
            start="2018-01", end="2024-12", months="84", scenario="central",
        )
    yield "H36-H37", "us", accounts(
        "index_rotation/results/metrics.csv", "rule", "final",
        ("H36", "H37", "DIA", "QQQ", "SPY", "half"), period="lab", case="base", start=START, end=END,
    )
    for zone, targets in (("us", ("ITOT", "SPY")), ("ex_us", ("IDEV", "IEFA"))):
        yield "H38", zone, accounts(
            "factor_etfs/results/performance.csv", "account", "final", ("H38", "hold", *targets),
            region=zone, scenario="central",
        )

    yield "H44", "us", accounts(
        "stock_styles/results/accounts.csv", "portfolio", "final_usd",
        ("H44", "initial", "mix_held", "winners_held", "monthly", "SPY", "QQQ"),
        period="primary", spec="central", n="1760",
    )


def convert(usd, entry, exit_rate, fee_bp):
    if not 0 <= fee_bp < 10000:
        raise ValueError("Frais de change hors plage")
    retained = 1 - Decimal(fee_bp) / 10000
    dollars = BASE * entry * retained
    return dollars * (usd / BASE) / exit_rate * retained


def translated(study, region, balances, entry, exit_rate):
    amounts = {
        bp: {key: convert(x, entry, exit_rate, bp) for key, x in balances.items()}
        for bp in FEES
    }
    for a, b in combinations(balances, 2):
        if any(col[a].compare(col[b]) != balances[a].compare(balances[b]) for col in amounts.values()):
            raise ArithmeticError(f"Classement modifié entre {a} et {b}")
    for key in sorted(balances, key=balances.get, reverse=True):
        usd = balances[key]
        yield {
            "study": study, "region": region, "account": key,
            "rank": 1 + sum(x > usd for x in balances.values()),
            "usd_10000": usd, "eur_0bp": f"{amounts[0][key]:.6f}",
            "fx_effect_eur": f"{amounts[0][key] - usd:.6f}",
            "eur_10bp": f"{amounts[10][key]:.6f}", "eur_50bp": f"{amounts[50][key]:.6f}",
        }


def main():
    entry, exit_rate = rates(WORK / "ecb.csv")
    output = [row for group in groups() for row in translated(*group, entry, exit_rate)]
    with (WORK / "capitaux.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=output[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(output)
    print(f"{len(output)} comptes, classement conservé pour chaque niveau de frais")


if __name__ == "__main__":
    main()
