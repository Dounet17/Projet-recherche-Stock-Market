"""Vérification hors ligne des étalons de H47–H55. Ni simulateur ni écriture disque.

Les contrôles courants emploient les sorties versionnées et les relevés publics.
--archives confronte aussi les deux extraits historiques locaux non versionnés.
--table NOM produit un CSV sur la sortie standard au lieu de contrôler sa copie.
"""

import argparse
import csv
import hashlib
import io
import json
import sys
from decimal import ROUND_HALF_UP
from decimal import Decimal as D
from functools import lru_cache
from math import prod
from pathlib import Path
from typing import NamedTuple

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "reports/lab_2026-11"
DIR = LAB / "controle_2026-12-21/indice"
LONG = LAB / "long_rotation/results"
EARLY = LAB / "early_rotation/results"
PUBLIC = LAB / "rotation_publique/results"
RETAIL = LAB / "retail/results"
TR = ROOT / "data/rotation_publique/SP500TR.parquet"
HIST = ROOT / "data/historical_members/benchmark.csv"
CAPITAL = D(10000)
HALF_CENT = D("0.005")
YEARS = range(1972, 2025)
END_OLD = 1996
TABLES = ("annuel", "periodes", "comparaisons", "cumuls", "spy")


def check(condition, *details):
    if not condition:
        raise ValueError("Écart " + " ".join(map(str, details)))


def check_array(observed, expected, *context):
    actual = np.asarray(observed, dtype=float)
    target = np.asarray(expected, dtype=float)
    check(actual.shape == target.shape, *context, actual.shape, target.shape)
    diff = np.abs(actual - target)
    check(np.all(diff < 1e-7), *context, "écart maximal en USD", diff.max())


class Bounds(NamedTuple):
    low: D
    value: D
    high: D


def band(value, half=HALF_CENT):
    """Unité de la publication, point de pourcentage ou point d'indice."""
    x = D(str(value))
    check(x.is_finite() and half >= 0, "borne", value)
    return Bounds(x - half, x, x + half)


def product(rates):
    """Équivalent sur base 10 000 de taux totaux publiés, en pourcentage."""
    rates = list(rates)
    check(rates and all(-100 < r.low <= r.value <= r.high for r in rates), "taux")
    return Bounds(*(CAPITAL * prod(1 + r[i] / 100 for r in rates) for i in range(3)))


def scaled_ratio(start, end):
    check(start.low > 0 and end.low > 0, "niveau positif")
    return Bounds(
        CAPITAL * end.low / start.high,
        CAPITAL * end.value / start.value,
        CAPITAL * end.high / start.low,
    )


def overlaps(a, b):
    return a.low <= b.high and b.low <= a.high


def pct(start, end):
    return (D(str(end)) / D(str(start)) - 1) * 100


def break_even_at_start(terminal, rest):
    """Taux de l'année manquante pour atteindre le solde avec le cumul restant."""
    check(
        terminal > 0 and rest.high >= rest.value >= rest.low > 0,
        "points de comparaison",
    )
    return Bounds(*(pct(base, terminal) for base in reversed(rest)))


def wins(amounts, rates):
    """Compter les années strictement devant sur les soldes déjà publiés."""
    check(
        len(amounts) == len(rates) + 1
        and amounts[0] == CAPITAL
        and all(n.is_finite() and n > 0 for n in amounts),
        "soldes annuels",
    )
    # Comparaison par produit croisé pour ne pas arrondir un rendement du compte.
    return tuple(
        sum(
            end * 100 > start * (100 + r[i])
            for start, end, r in zip(amounts, amounts[1:], rates)
        )
        for i in (2, 1, 0)
    )


def read_csv(name):
    with (DIR / (name + ".csv")).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def yearly(name, expected):
    records = read_csv(name)
    check([int(r["year"]) for r in records] == list(expected), name, "années")
    return {int(r["year"]): r for r in records}


def evidence():
    docs = read_csv("sources")
    ids = {x["id"] for x in docs}
    check(
        len(docs) == len(ids) and all(x["url"].startswith("https://") for x in docs),
        "sources",
    )
    a = yearly("publications", YEARS)
    p = yearly("niveaux", range(1988, 2025))
    check({"FTS", "FTM", "BRK", "WIL", "SPYC"} <= ids, "références historiques")
    for r in (
        *a.values(),
        *p.values(),
        *read_csv("distributions"),
        *read_csv("taux_composes"),
    ):
        for k, v in r.items():
            if v and (k.endswith("source") or k == "second_check"):
                check(v in ids, "référence", v)
    series = {}
    for code, col, start, end, digits in (
        ("SD", "sp_dji_pct", 1973, 2024, 2),
        ("BRK", "berkshire_pct", 1972, 2024, 1),
        ("FTM", "first_trust_monthly_pct", 1972, 1996, 2),
        ("FTS", "first_trust_semiannual_pct", 1972, 1996, 2),
        ("WIL", "wiley_pct", 1972, 1996, 2),
        ("SEC", "funds_pct", 1997, 2024, 2),
        ("SPYC", "spy_chart_pct", 2015, 2024, 2),
        ("SPY", "spy_prospectus_pct", 2018, 2024, 2),
    ):
        data = {
            y: band(r[col], D(5).scaleb(-1 - digits)) for y, r in a.items() if r[col]
        }
        check(list(data) == list(range(start, end + 1)), col, "couverture")
        for y, r in data.items():
            check(r.value.as_tuple().exponent == -digits, col, y, "décimales")
        series[code] = data
    for y, rate in series["SEC"].items():
        check(rate == series["SD"][y] and a[y]["funds_source"], y, "S&P DJI / fonds")
    for y, rate in series["SPY"].items():
        check(
            rate == series["SPYC"][y] and a[y]["spy_prospectus_source"] == f"SPY{y}",
            y,
            "SPY",
        )
    check(all(a[y]["sp_dji_source"] for y in series["SD"]), "source S&P")
    check(all(r["source"] for r in p.values()), "source niveaux")
    return series, {y: band(r["tr_level"]) for y, r in p.items()}


@lru_cache(maxsize=4)
def manifest(directory):
    return json.loads((directory / "manifest.json").read_text())


def verify_hash(path, digest):
    with path.open("rb") as stream:
        check(
            hashlib.file_digest(stream, "sha256").hexdigest() == digest, path, "SHA-256"
        )


@lru_cache(maxsize=20)
def archive(directory, name):
    verify_hash(directory / name, manifest(directory)["outputs"][name])
    return pd.read_csv(directory / name, float_precision="round_trip")


def period(frame, key):
    return frame.loc[frame["period"] == key]


def reference():
    daily = period(archive(LONG, "daily.csv.gz"), "post")
    ref = daily.set_index(pd.to_datetime(daily["date"]))["index"]
    check(
        len(ref) == 7047
        and ref.index[0] == pd.Timestamp("1996-12-31")
        and ref.index[-1] == pd.Timestamp("2024-12-31")
        and ref.index.is_unique
        and ref.index.is_monotonic_increasing
        and ref.iloc[0] == 10000
        and np.all(np.isfinite(ref) & (ref > 0)),
        "jours 1997–2024",
    )
    annual = period(archive(LONG, "annual.csv"), "full").set_index("year").sp500
    check(list(annual.index) == list(range(1971, 2025)), "années H55")
    observed = ref.groupby(ref.index.year).last()
    check_array(
        observed,
        annual.loc[END_OLD:] * 10000 / annual.loc[END_OLD],
        "raccord H55 et fins d'année",
    )
    # À deux décimales, les taux annuels archivés avant le raccord sont restitués
    # sans ouvrir les fichiers bruts. Le contrôle facultatif les lit séparément.
    original = {}
    for y in YEARS:
        v = pct(annual.loc[y - 1], annual.loc[y])
        if y <= END_OLD:
            rounded = v.quantize(D(".01"))
            check(abs(v - rounded) < D("1e-9"), y, "précision des taux anciens")
            original[y] = band(rounded, D(0))
        else:
            original[y] = band(v, D(0))
    return ref, original


def raw_check(ref, original, levels):
    for path, directories in ((TR, (PUBLIC, RETAIL, LONG)), (HIST, (EARLY, LONG))):
        hashes = {
            manifest(d)["inputs"][path.relative_to(ROOT).as_posix()]
            for d in directories
        }
        check(len(hashes) == 1, path, "versions")
        verify_hash(path, hashes.pop())
    with HIST.open(encoding="utf-8") as file:
        old = {
            int(r["year"]): D(r["sp500_percent"])
            for r in csv.DictReader(file)
            if 1972 <= int(r["year"]) <= END_OLD
        }
    check(old == {y: r.value for y, r in original.items() if y <= END_OLD}, "Damodaran")
    idx = pd.read_parquet(
        TR,
        columns=["Close"],
        engine="pyarrow",
        use_threads=False,
        filters=[
            ("Date", ">=", pd.Timestamp("1991-12-31")),
            ("Date", "<=", pd.Timestamp("2024-12-31")),
        ],
    )["Close"]
    match = idx.loc[ref.index[0] :]
    check(match.index.equals(ref.index), "séances locales")
    check_array(ref, 10000 * match / match.iloc[0], "niveaux journaliers locaux")
    end = idx.groupby(idx.index.year).last()
    check(list(end.index) == list(range(1991, 2025)), "dates de clôture")
    for year, value in end.items():
        expected = levels[year]
        check(expected.low <= D(str(value)) <= expected.high, year, "niveau local")
    return max(abs(D(str(v)) - levels[y].value) for y, v in end.items())


def verify_dates(ref):
    """Comparer toutes les colonnes d'indice des archives mensuelles et quotidiennes."""
    counts = {"date": 0, "month": 0}
    for folder, name, key, columns in (
        (PUBLIC, "daily.csv.gz", "index", ["code", "period"]),
        (PUBLIC, "monthly.csv.gz", "index", ["code", "period", "case"]),
        (RETAIL, "daily.csv.gz", "benchmark", ["case"]),
        (RETAIL, "monthly.csv", "benchmark", ["case"]),
        (EARLY, "post_daily.csv.gz", "benchmark", ["period"]),
        (EARLY, "post_monthly.csv.gz", "benchmark", ["period", "case"]),
        (LONG, "daily.csv.gz", "index", ["period"]),
    ):
        frame = archive(folder, name)
        if folder == LONG:
            check(
                period(frame, "full")[key].isna().all(),
                "pas d'indice journalier H55 avant le raccord",
            )
            frame = frame[frame.period != "full"]
        when = "month" if "monthly" in name else "date"
        calendar = (
            ref.groupby(ref.index.strftime("%Y-%m")).last()
            if when == "month"
            else ref.set_axis(ref.index.strftime("%Y-%m-%d"))
        )
        for label, group in frame.groupby(columns, sort=False, dropna=False):
            stamps = group[when].tolist()
            segment = calendar.loc[stamps[0] : stamps[-1]]
            check(list(segment.index) == stamps, name, label, "calendrier")
            check_array(group[key], 10000 * segment / segment.iloc[0], name, label)
            counts[when] += len(stamps)
    check(counts == {"date": 121068, "month": 35977}, counts)
    return counts


def totals(rates, start, end):
    return product(rates[y] for y in range(start, end + 1))


def formatted(x):
    return f"{x:.8f}"


def verify_accounts(original, series, levels):
    """Soldes des références dans chaque compte et chaque année de base disponible."""
    count = 0
    windows = {}
    for folder, name, col in (
        (PUBLIC, "accounts.csv", "index"),
        (RETAIL, "accounts.csv", "index"),
        (EARLY, "accounts.csv", "sp500"),
        (EARLY, "post_accounts.csv", "benchmark"),
        (LONG, "accounts.csv", "sp500"),
    ):
        frame = archive(folder, name)
        if folder == RETAIL:
            frame = frame.assign(start=2018, end=2024)
        for (start, end), sub in frame.groupby(["start", "end"]):
            expected = totals(original, start, end).value
            check_array(sub[col], [expected] * len(sub), folder, name, start, end)
            windows[(start, end)] = windows.get((start, end), 0) + len(sub)
            count += len(sub)
    years = 0
    for folder, keys in ((EARLY, ["code", "period"]), (LONG, ["period"])):
        for key, sub in archive(folder, "annual.csv").groupby(keys, sort=False):
            start = sub.year.iloc[0] + 1
            check(
                sub.year.tolist() == list(range(start - 1, sub.year.iloc[-1] + 1)),
                key,
                "années",
            )
            ref = [CAPITAL] + [
                totals(original, start, y).value for y in sub.year.iloc[1:]
            ]
            check_array(sub.sp500, ref, folder, key)
            years += len(sub)
    check((count, years) == (268, 362), "effectifs", count, years)
    period_rows = []
    for (start, end), n in sorted(windows.items()):
        archived = totals(original, start, end).value
        row = {
            "first": start,
            "last": end,
            "accounts": n,
            "archived_usd": formatted(archived),
        }
        if start > END_OLD:
            for label, value in (
                ("levels", scaled_ratio(levels[start - 1], levels[end])),
                ("sp_dji", totals(series["SD"], start, end)),
            ):
                check(value.low <= archived <= value.high, start, end, label)
                for k, v in value._asdict().items():
                    row[f"{label}_{k}_usd"] = formatted(v)
        period_rows.append(row)
    return period_rows


def annual_rows(original, series, levels):
    rows = []
    for y, r in original.items():
        row = {"year": y, "archived_pct": formatted(r.value)}
        for code in ("SD", "SEC", "BRK", "FTM", "FTS", "WIL"):
            if y in series[code]:
                released = series[code][y]
                row[f"gap_{code}_bp"] = formatted((r.value - released.value) * 100)
                if y > END_OLD:
                    check(overlaps(r, released), y, code, "publication annuelle")
        if y - 1 in levels:
            ratio = scaled_ratio(levels[y - 1], levels[y])
            rate = Bounds(*((q / CAPITAL - 1) * 100 for q in ratio))
            row.update(
                levels_pct=formatted(rate.value),
                levels_low_pct=formatted(rate.low),
                levels_high_pct=formatted(rate.high),
                levels_sd_overlap=overlaps(rate, series["SD"][y]),
            )
            if y >= 1990:
                check(row["levels_sd_overlap"], y, "niveaux et publication S&P DJI")
            if y > END_OLD:
                check(overlaps(rate, r), y, "niveaux et archive")
        rows.append(row)
    return rows


def alternatives(series, original):
    """Les publications complètes puis les quatre compléments pour 1972 absent de SD."""
    yield "archive", original
    for key in ("BRK", "FTM", "FTS", "WIL"):
        yield (
            key,
            {**original, **{y: v for y, v in series[key].items() if y <= END_OLD}},
        )
    for key in ("BRK", "FTM", "FTS", "WIL"):
        yield (
            f"{key}1972_SD",
            {
                **original,
                1972: series[key][1972],
                **{y: v for y, v in series["SD"].items() if y <= END_OLD},
            },
        )


def comparisons(series, original):
    """Les seuls soldes des comptes archivés sont confrontés aux différents étalons."""
    rows = []
    for folder, code in ((EARLY, "H53"), (LONG, "H55")):
        accounts = archive(folder, "accounts.csv")
        monthly = archive(folder, "monthly.csv.gz")
        if folder == EARLY:
            accounts = accounts[accounts.code == code]
            monthly = monthly[monthly.code == code]
        else:
            accounts = period(accounts, "full")
        for c in accounts[accounts["case"].isin(["base", "total_loss"])].itertuples():
            path = monthly[(monthly["case"] == c.case) & (monthly.period == c.period)]
            balances = path[path.month.str.endswith("-12")]
            dates = [f"{y}-12" for y in range(c.start - 1, c.end + 1)]
            check(balances.month.tolist() == dates, code, c.period, c.case)
            amounts = list(map(D, balances.net.astype(str)))
            check(abs(amounts[-1] - D(str(c.net))) < D("1e-7"), code, c.case)
            for key, rates in alternatives(series, original):
                bench = totals(rates, c.start, c.end)
                won = wins(amounts, [rates[y] for y in range(c.start, c.end + 1)])
                if key == "archive":
                    check(
                        won[1] == c.years_ahead,
                        code,
                        c.period,
                        c.case,
                        "années gagnées",
                        won[1],
                    )
                rows.append(
                    {
                        "code": code,
                        "case": c.case,
                        "period": c.period,
                        "first": c.start,
                        "last": c.end,
                        "source_before_1997": key,
                        "net_usd": formatted(amounts[-1]),
                        "benchmark_usd": formatted(bench.value),
                        "low_usd": formatted(bench.low),
                        "high_usd": formatted(bench.high),
                        "margin_usd": formatted(amounts[-1] - bench.value),
                        "wins_min": won[0],
                        "wins": won[1],
                        "wins_max": won[2],
                    }
                )
    return rows


def cumulative_rows(levels):
    """Isoler 1972–1996 par quotient des deux taux annualisés d'une même publication."""
    rows = []
    for y, row in yearly("taux_composes", range(2006, 2022, 5)).items():
        check(row["source"] == f"RW{y}", y, "édition")
        n = y - END_OLD
        whole = product([band(row["from_1972_pct_pa"])] * (25 + n))
        tail = product([band(row["from_1997_pct_pa"])] * n)
        independent = scaled_ratio(levels[END_OLD], levels[y])
        prefix = scaled_ratio(tail, whole)
        compatible = overlaps(tail, independent)
        rows.append(
            {
                "year": y,
                "source": row["source"],
                "years_total": 25 + n,
                "years_tail": n,
                "from_1997_levels_pct_pa": formatted(
                    100 * ((independent.value / CAPITAL) ** (D(1) / n) - 1)
                ),
                "tail_compatible": compatible,
                "implied_usd": formatted(prefix.value),
                "low_usd": formatted(prefix.low),
                "high_usd": formatted(prefix.high),
            }
        )
    # La valeur 2016 reste visible mais son dénominateur n'est pas réconcilié.
    check([r["year"] for r in rows if not r["tail_compatible"]] == [2016], "cumuls")
    return rows


def spy_rows(series):
    """Relire les flux du témoin en parts entières. Aucun achat simulé de dividende."""
    for years, spy_rate, index_rate in ((5, "14.38", "14.53"), (10, "12.96", "13.10")):
        for key, pct_rate in (("SPYC", spy_rate), ("SD", index_rate)):
            rates = totals(series[key], 2024 - years + 1, 2024)
            check(
                overlaps(rates, product([band(pct_rate)] * years)),
                key,
                years,
                "annualisation",
            )

    def spy(name):
        frame = archive(RETAIL, name)
        return frame[frame["case"] == "spy"]

    orders = spy("orders.csv")
    check(
        orders.side.tolist() == ["buy", "sale"]
        and (orders.symbol == "SPY").all()
        and (orders.outcome == "filled").all(),
        "deux opérations SPY",
    )
    opening, closing = orders.itertuples()
    check(opening.quantity == closing.quantity == 35, "parts")
    for sign, trade in ((-1, opening), (1, closing)):
        check(
            trade.price * trade.quantity % 100 == 0
            and trade.flow == sign * (trade.price * trade.quantity // 100) - trade.fee,
            "mouvement en cents",
            trade.date,
        )
    daily = spy("daily.csv.gz")
    check(
        daily.date.iloc[-1] == closing.date and opening.budget == 1000000, "borne SPY"
    )
    # Les montants comptables sont exprimés en cents et le prix unitaire en 1/10 000 USD.
    for col, initial, entry, exit_ in (
        ("cash", opening.budget, opening.flow, closing.flow),
        ("shares", 0, opening.quantity, -closing.quantity),
        ("fees", 0, opening.fee, closing.fee),
    ):
        check(
            (
                daily[col]
                == initial
                + entry * (daily.date >= opening.date)
                + exit_ * (daily.date >= closing.date)
            ).all(),
            "SPY",
            col,
        )
    check((daily.income == daily.distribution.cumsum()).all(), "revenus SPY")
    check(
        (
            daily.net
            == daily.cash + daily.income + (daily.shares * daily.mark + 50) // 100
        ).all(),
        "valeur quotidienne SPY",
    )
    check_array(
        spy("monthly.csv").net,
        daily.groupby(daily.date.str[:7]).net.last() / 100,
        "SPY mensuel",
    )
    acc = spy("accounts.csv").iloc[0]
    check(
        acc.net * 100 == daily.net.iloc[-1]
        and acc.income * 100 == daily.income.iloc[-1]
        and acc.fees * 100 == daily.fees.iloc[-1],
        "SPY clôture",
    )
    distributions = daily[daily.distribution != 0].copy()
    stamps = pd.to_datetime(distributions.date)
    check(
        len(stamps) == 28
        and (stamps.dt.month % 3 == 0).all()
        and stamps.dt.to_period("Q").is_unique
        and (stamps.dt.dayofweek == 4).all()
        and stamps.dt.day.between(15, 21).all(),
        "détachements SPY",
    )
    distributions["fiscal"] = stamps.dt.year + (stamps.dt.month == 12)
    material = RETAIL.parent / "spy_distributions.csv"
    verify_hash(
        material, manifest(RETAIL)["inputs"][material.relative_to(ROOT).as_posix()]
    )
    with material.open(encoding="utf-8") as file:
        rates = {
            r["ex_date"]: D(r["rate"])
            for r in csv.DictReader(file)
            if "2018-01-01" <= r["ex_date"] <= "2024-12-31"
        }
    check(list(rates) == distributions.date.tolist(), "dates du relevé SPY")
    for row in distributions.itertuples():
        cents = (rates[row.date] * row.shares * 100).quantize(
            D(1), rounding=ROUND_HALF_UP
        )
        check(cents == row.distribution, row.date, "arrondi du droit à dividende")
    fiscal = read_csv("distributions")
    check(
        [f["fy_end"] for f in fiscal] == [f"{y}-09-30" for y in range(2019, 2025)],
        "exercices complets",
    )
    rows = []
    for f in fiscal:
        group = distributions[distributions.fiscal == int(f["fy_end"][:4])]
        actual = D(int(group.distribution.sum())) / (100 * opening.quantity)
        declared = sum(rates[day] for day in group.date)
        published = band(f["distribution_per_unit_usd"])
        check(
            len(group) == 4
            and published.low <= actual <= published.high
            and published.low <= declared <= published.high,
            "distribution",
            f,
        )
        rows.append(
            dict(
                **f,
                first_ex=group.date.iloc[0],
                last_ex=group.date.iloc[-1],
                archived_cents=int(group.distribution.sum()),
                sum_rates_usd=formatted(declared),
                archived_per_unit=formatted(actual),
            )
        )
    return rows


def csv_text(rows):
    columns = list(dict.fromkeys(k for row in rows for k in row))
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=columns, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return out.getvalue()


def audit(archives=False):
    series, levels = evidence()
    ref, original = reference()
    counts = verify_dates(ref)
    tables = {
        "annuel": annual_rows(original, series, levels),
        "periodes": verify_accounts(original, series, levels),
        "comparaisons": comparisons(series, original),
        "cumuls": cumulative_rows(levels),
        "spy": spy_rows(series),
    }
    counts["spy"] = totals(series["SPYC"], 2018, 2024)
    check(
        counts["spy"] == product(series["SPY"].values()), "équivalent des sept taux SPY"
    )
    accounts = period(archive(EARLY, "accounts.csv"), "historical")
    terminal = accounts.loc[
        (accounts.code == "H53") & (accounts["case"] == "total_loss"), "net"
    ]
    counts["threshold"] = break_even_at_start(
        D(str(terminal.item())), totals(series["SD"], 1973, END_OLD)
    )
    if archives:
        counts["max_local_gap"] = raw_check(ref, original, levels)
    return {k: csv_text(records) for k, records in tables.items()}, counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--archives",
        action="store_true",
        help="Vérifier aussi les deux extraits historiques locaux",
    )
    parser.add_argument(
        "--table", choices=TABLES, help="Émettre le CSV demandé sur la sortie standard"
    )
    args = parser.parse_args()
    files, counts = audit(args.archives)
    if args.table:
        sys.stdout.write(files[args.table])
        return
    for name, content in files.items():
        check(
            (DIR / (name + ".csv")).read_text(encoding="utf-8") == content,
            name,
            "copie des contrôles",
        )
    print(
        f"268 comptes, 362 lignes annuelles, {counts['month']} lignes mensuelles et "
        f"{counts['date']} lignes journalières d’indice vérifiés."
    )
    spy, threshold = counts["spy"], counts["threshold"]
    print(
        f"SPY publié 2018–2024 sur base 10 000 USD, {spy.value:.2f} USD "
        f"[{spy.low:.2f}, {spy.high:.2f}]."
    )
    print(
        f"Seuil de 1972 pour H53 perte intégrale, {threshold.value:.4f} % "
        f"[{threshold.low:.4f}, {threshold.high:.4f}]."
    )
    if args.archives:
        print(
            f"34 clôtures locales vérifiées. Écart absolu maximal de {counts['max_local_gap']} point."
        )


if __name__ == "__main__":
    main()
