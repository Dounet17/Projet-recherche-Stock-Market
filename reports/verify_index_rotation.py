"""Relecture après lancement de H36 et H37, sans appel au moteur original ni nouvelle règle.

    venv/bin/python -I reports/verify_index_rotation.py

Lire les séries figées et les lots bruts d'enchères. Calculer les signaux avec des
parts de fonds et les comptes avec un livre de titres. Contrôler les archives sans
les réécrire. La décomposition des années utilise exclusivement le compte complet.
"""

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
OUT = ROOT / "reports/lab_2026-11/index_rotation/results"
FUNDS = ("QQQ", "DIA", "SPY", "XLP", "XLU", "XLV")
# Montants du protocole, en dollars, indépendamment du module de simulation.
DISTRIBUTIONS = {
    ("QQQ", "2010-06-25"): 0,
    ("QQQ", "2020-09-21"): 0.38824,
    ("DIA", "2000-12-15"): 0.24599,
    ("DIA", "2001-01-19"): 0,
    ("DIA", "2007-07-20"): 0.28515,
    ("DIA", "2014-10-17"): 0.14254,
}
COST = 0.0005
INITIAL = 10_000.0
CASH = -1


def close_enough(actual, expected, atol=1e-9):
    np.testing.assert_allclose(actual, expected, rtol=2e-11, atol=atol)


def sources():
    for name, expected in json.loads((OUT / "manifest.json").read_text()).items():
        with (ROOT / name).open("rb") as f:
            if hashlib.file_digest(f, "sha256").hexdigest() != expected:
                raise ValueError(f"Archive modifiée {name}")
    funds = {s: pd.read_parquet(DATA / f"index_rotation/{s}.parquet") for s in FUNDS}
    for (s, day), value in DISTRIBUTIONS.items():
        funds[s].at[pd.Timestamp(day), "Dividends"] = value
    dates = funds["QQQ"].index
    if str(dates[-1].date()) != "2024-12-31" or not dates.is_unique:
        raise ValueError("Calendrier incompatible")
    for s, frame in funds.items():
        expected = dates[dates.year >= 2016] if s == "SPY" else dates
        if not frame.index.equals(expected):
            raise ValueError(f"Dates décalées sur {s}")
    marks = pd.DataFrame({s: funds[s].Open for s in FUNDS[:3]}, index=dates)
    filt = [("symbol", "in", list(FUNDS[:3])), ("date", "<=", dates[-1])]
    raw = pd.read_parquet(DATA / "night/auctions_raw", filters=filt)
    tape = raw.set_index(["date", "symbol"]).open_price.unstack()
    kept = tape.reindex(index=dates[dates.year >= 2016], columns=marks.columns)
    if kept.size != 6792 or not (kept > 0).all().all():
        raise ValueError("Couverture des enchères incorrecte")
    stored = pd.read_parquet(DATA / "night/auction_prices.parquet", filters=filt)
    mapped = stored.set_index(["date", "symbol"]).open_price.unstack()
    np.testing.assert_array_equal(kept, mapped.loc[kept.index, kept.columns])
    print(
        "Enchères identiques",
        kept.size,
        "Dates hors calendrier",
        tape.index.difference(kept.index).tolist(),
    )
    marks.loc[kept.index] = kept
    dividends = pd.DataFrame({s: f.Dividends for s, f in funds.items()}, index=dates)
    close = pd.DataFrame({s: f.Close for s, f in funds.items()}, index=dates)
    rates = pd.read_parquet(
        DATA / "french/factors_data.parquet", columns=["RF"]
    ).RF.loc[dates]
    return (
        dates,
        close.to_numpy(),
        marks.to_numpy(),
        dividends.to_numpy(),
        rates.to_numpy(),
    )


def calendar_orders(dates, close, dividends):
    """Décider avant la première clôture du nouveau mois, puis seulement enregistrer cette clôture."""
    targets = {s: np.full(len(dates), k) for k, s in enumerate(FUNDS[:3])}
    for name in ("H36", "H36_DIA", "H36_SPY", "trend", "winner", "H37"):
        targets[name] = np.full(len(dates), -2)
    shares = np.ones(len(FUNDS))
    ends = []
    for i, day in enumerate(dates):
        if i and day.month != dates[i - 1].month:
            ends.append(close[i - 1] * shares)
            if len(ends) >= 10:
                ratio = ends[-1] / ends[-7]
                down = ends[-1] < sum(ends[-10:]) / 10
                for j, name in enumerate(("H36", "H36_DIA", "H36_SPY")):
                    if np.isfinite(ends[-10][j]):
                        weak = np.median(ratio[3:]) > ratio[j]
                        targets[name][i] = CASH if down[j] and weak else j
                winner = 0 if ratio[0] > ratio[1] else 1
                targets["trend"][i] = CASH if down[0] else 0
                targets["winner"][i] = winner
                targets["H37"][i] = CASH if down[0] and down[1] else winner
        elif i:
            for a in targets.values():
                a[i] = a[i - 1]
        valid = np.isfinite(close[i])
        shares[valid] += shares[valid] * dividends[i, valid] / close[i, valid]
    return targets


def ledger(target, prices, dividends):
    """Tenir le solde de parts et les espèces. Réinvestir avant les ordres à l'ouverture."""
    cash, shares, held = INITIAL, 0.0, CASH
    amounts = np.empty(len(target))
    fees = np.zeros(len(target))
    for k, new in enumerate(target):
        if held != CASH:
            price = prices[k, held]
            shares += shares * dividends[k, held] / price
            if new != held:
                gross = price * shares
                fees[k] += COST * gross
                cash, shares = gross - fees[k], 0.0
        if new != held and new != CASH:
            market_value = cash / (1 + COST)
            shares = market_value / prices[k, new]
            fees[k] += market_value * COST
            cash = 0.0
        held = new
        amounts[k] = cash if held == CASH else shares * prices[k, held]
    return amounts, fees


def books(dates, orders, prices, dividends, selection):
    values, fees, held = {}, {}, {}
    idx = dates[selection]
    px, div = prices[selection], dividends[selection]
    for name, codes in orders.items():
        pos = codes[selection].copy()
        if pos[0] == -2 or (name == "SPY" and idx[0].year < 2016):
            continue
        pos[-1] = CASH
        values[name], fees[name] = ledger(pos, px, div)
        held[name] = pos
    for table in (values, fees):
        table["half"] = 0.5 * (table["QQQ"] + table["DIA"])
    # La poche passive est investie en continu, sans changement avant liquidation.
    held["half"] = np.full(len(idx), len(FUNDS))
    held["half"][-1] = CASH
    return pd.DataFrame(values, index=idx), fees, held


def audit_metrics(row, values, rate, fees, pos):
    amounts = values[row.rule].to_numpy()
    idx = values.index
    if (str(idx[0].date()), str(idx[-1].date())) != (row.start, row.end):
        raise ValueError("Dates du compte incohérentes")
    years = (idx[-1] - idx[0]).days / 365.25
    returns = np.diff(np.r_[INITIAL, amounts]) / np.r_[INITIAL, amounts[:-1]]
    excess = returns - rate
    b = values[row.vs].to_numpy()
    bench = np.diff(np.r_[INITIAL, b]) / np.r_[INITIAL, b[:-1]] - rate
    design = np.column_stack((bench, np.ones(len(bench))))
    beta, alpha = np.linalg.lstsq(design, excess, rcond=None)[0]
    peak = np.maximum.accumulate(np.r_[INITIAL, amounts])[1:]
    checked = {
        "final": amounts[-1],
        "cagr": (amounts[-1] / INITIAL) ** (1 / years) - 1,
        "max_drawdown": np.min((amounts - peak) / peak),
        "alpha": 252 * alpha,
        "beta": beta,
        "volatility": returns.std(ddof=1) * np.sqrt(252),
        "sharpe": excess.mean() * np.sqrt(252) / excess.std(ddof=1),
        "exposure": np.count_nonzero(pos[:-1] != CASH) / (len(pos) - 1),
        "switches": np.count_nonzero(np.diff(pos[:-1])),
        "fees": sum(fees),
    }
    for key, value in checked.items():
        close_enough(value, getattr(row, key), 1e-8)


def check_full(values, fees, held):
    saved = pd.read_csv(OUT / "daily.csv", index_col=0, parse_dates=True)
    np.testing.assert_array_equal(values.index, saved.index)
    daily_error = abs(values - saved).max().max()
    close_enough(values[saved.columns], saved, 1e-7)
    print("Erreur absolue maximale sur les soldes quotidiens", daily_error)
    for name in ("H36", "H37"):
        actual = pd.read_csv(OUT / f"{name}_orders.csv", index_col=0, parse_dates=True)
        pos = held[name]
        mask = np.diff(np.r_[-2, pos]) != 0
        np.testing.assert_array_equal(actual.index, values.index[mask])
        np.testing.assert_array_equal(
            actual.holding, [FUNDS[i] if i >= 0 else "cash" for i in pos[mask]]
        )
        close_enough(actual.net_value, values.loc[mask, name])
        close_enough(actual.fees, fees[name][mask])
        print(name, "entrées dans le journal", len(actual))
    annual = pd.read_csv(OUT / "annual.csv", index_col=0)
    yearly = values.groupby(values.index.year).last()
    close_enough(
        yearly[annual.columns] / yearly[annual.columns].shift(fill_value=INITIAL) - 1,
        annual,
    )
    prefix = yearly.loc[2002]
    suffix = INITIAL * yearly.iloc[-1] / prefix
    print(
        pd.DataFrame(
            {
                "fin_2002": prefix,
                "suite_base_10000": suffix,
                "fin_2024": yearly.iloc[-1],
            }
        ).to_string()
    )
    for name, base in (("H36", "QQQ"), ("H37", "half")):
        print(
            name,
            "écarts logarithmiques sur les deux segments",
            np.log(prefix[name] / prefix[base]),
            np.log(suffix[name] / suffix[base]),
        )


def paired_stats(monthly):
    """Recomposer les tirages par les sommes des blocs et du dernier bloc éventuellement tronqué."""
    table = pd.read_csv(OUT / "paired.csv")
    if len(table) != 21 or table.duplicated(["rule", "benchmark", "block"]).any():
        raise ValueError("Comparaisons manquantes ou dupliquées")
    p = {}
    for row in table.itertuples():
        x = (monthly[row.rule] - monthly[row.benchmark]).to_numpy()
        length = row.block
        n = len(x)
        complete, remaining = divmod(n, length)
        idx = np.random.default_rng(3637).integers(
            n, size=(19999, complete + int(remaining > 0))
        )
        sums = np.r_[0, np.cumsum(np.tile(x, 2))]
        starts = idx[:, :complete]
        totals = (sums[starts + length] - sums[starts]).sum(axis=1)
        if remaining:
            totals += sums[idx[:, -1] + remaining] - sums[idx[:, -1]]
        distribution = totals / n
        lo, hi = np.percentile(distribution, [2.5, 97.5])
        prob = (1 + np.count_nonzero(distribution >= 2 * x.mean())) / 20000
        close_enough(
            [row.excess_log, row.low, row.high, row.p],
            [12 * x.mean(), 12 * lo, 12 * hi, prob],
        )
        if length == 12:
            p[row.rule, row.benchmark] = prob
    joint = [p["H36", "QQQ"], max(p["H37", k] for k in ("QQQ", "DIA", "half"))]
    adjusted = [max(joint[k], min(1, 2 * min(joint))) for k in range(2)]
    decisions = pd.read_csv(OUT / "decisions.csv", index_col=0).loc[["H36", "H37"]]
    close_enough(decisions.joint, joint)
    close_enough(decisions.holm2, adjusted)
    print(
        "Comparaisons statistiques",
        len(table),
        "p conjointes",
        joint,
        "Holm local",
        adjusted,
    )


def main():
    dates, close, prices, dividends, rates = sources()
    orders = calendar_orders(dates, close, dividends)
    saved = pd.read_csv(OUT / "metrics.csv").query('case=="base"')
    for period, lo, hi in (
        ("full", 2000, 2024),
        ("early", 2000, 2015),
        ("recent", 2016, 2024),
        ("lab", 2018, 2024),
    ):
        mask = (dates.year >= lo) & (dates.year <= hi)
        values, fees, held = books(dates, orders, prices, dividends, mask)
        rate = rates[mask].copy()
        rate[0] = 0
        expected = saved.loc[saved.period.eq(period)]
        if set(expected.rule) != set(values):
            raise ValueError("Liste de comptes différente")
        for row in expected.itertuples():
            audit_metrics(row, values, rate, fees[row.rule], held[row.rule])
        monthly = values.groupby(values.index.to_period("M")).last()
        monthly = np.log(monthly / monthly.shift(fill_value=INITIAL))
        archived = pd.read_csv(OUT / f"months_{period}.csv", index_col=0)
        np.testing.assert_array_equal(monthly.index.astype(str), archived.index)
        close_enough(monthly[archived.columns], archived)
        if period == "full":
            check_full(values, fees, held)
            paired_stats(monthly)
    windows = pd.read_csv(OUT / "five_years.csv", index_col=0)
    np.testing.assert_array_equal(
        windows.index, pd.period_range("2000-01", "2020-01", freq="M").astype(str)
    )
    months = dates.to_period("M")
    for start, expected in windows.iterrows():
        first = pd.Period(start, freq="M")
        mask = (months >= first) & (months < first + 60)
        values, _, _ = books(dates, orders, prices, dividends, mask)
        close_enough(values.iloc[-1].reindex(expected.index), expected)
    print(len(saved), "séries centrales et", len(windows), "fenêtres conformes")
    print(
        "Succès sur cinq ans",
        (windows.H36 > windows.QQQ).sum(),
        (windows.H37 > windows[["DIA", "QQQ", "half"]].max(axis=1)).sum(),
    )


if __name__ == "__main__":
    main()
