"""Contrôle après lancement. Relire les transactions réellement archivées, sans recalcul des cibles."""

from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "reports/lab_2026-11/rotation_publique"
OUT = LAB / "results"


def prices_for(names, days, sector):
    if sector:
        fields = {}
        for name in names:
            df = pd.read_parquet(
                ROOT / f"data/rotation_publique/{name}.parquet"
            ).reindex(days)
            fields[name] = (df.Close + df.Dividends) / df.Close.shift()
        return pd.DataFrame(fields).iloc[1:].fillna(1)
    raw = pd.read_parquet(
        ROOT / "data/dated_members/prices.parquet",
        filters=[
            ("ticker", "in", names),
            ("date", ">=", days[0]),
            ("date", "<=", days[-1]),
        ],
        columns=["ticker", "date", "adj_close", "source"],
    )
    df = raw[raw.source != "carried-patch"].pivot(
        index="date", columns="ticker", values="adj_close"
    )
    px = df.reindex(index=days, columns=names).ffill()
    return (px / px.shift()).iloc[1:].fillna(1)


def inspect(code, period, daily, orders):
    days = pd.DatetimeIndex(daily.date)
    names = sorted(orders.asset.unique())
    keys = {v: i for i, v in enumerate(names)}
    factors = prices_for(names, days, code == "H49").reindex(columns=names).to_numpy()
    by_date = defaultdict(list)
    for row in orders.itertuples(index=False):
        by_date[row.date].append(row)
    holding = np.zeros(len(names))
    contribution = np.zeros_like(holding)
    fees = np.zeros_like(holding)
    exposure = np.zeros_like(holding)
    cash = 10_000
    nav = [cash]
    funds = [cash]
    for j, day in enumerate(days[1:]):
        exposure += holding > 1e-5
        contribution += holding * (factors[j] - 1)
        holding *= factors[j]
        for trade in by_date[day]:
            k = keys[trade.asset]
            if trade.side in ("final", "exit"):
                if not np.isclose(
                    holding[k], trade.haircut - trade.amount, atol=0.00002, rtol=0
                ):
                    raise AssertionError(
                        (
                            code,
                            period,
                            day,
                            trade.asset,
                            "sortie",
                            holding[k],
                            trade.amount,
                        )
                    )
                holding[k] = 0
            else:
                holding[k] += trade.amount
                if abs(holding[k]) < 1e-7:
                    holding[k] = 0
            bp = 25 if day.year < 2001 else 10 if day.year < 2011 else 5
            if abs(abs(trade.amount) * bp / 10000 - trade.fees) > 1e-7:
                raise AssertionError((day, trade.asset, "coût"))
            contribution[k] -= trade.haircut
            fees[k] += trade.fees
            cash -= trade.amount + trade.fees
        if cash < -1e-5 or (holding < -1e-5).any():
            raise AssertionError((day, "solde négatif"))
        nav.append(cash + holding.sum())
        funds.append(cash)
    error = float(np.max(np.abs(daily.net.to_numpy() - nav)))
    cash_error = float(np.max(np.abs(daily.cash.to_numpy() - funds)))
    attribution_error = abs(
        float(daily.net.iloc[-1] - 10000 - (contribution - fees).sum())
    )
    if max(error, cash_error, attribution_error) > 0.0001 or np.any(holding):
        raise AssertionError((code, period, error, cash_error, attribution_error))
    contribution = pd.DataFrame(
        {
            "code": code,
            "period": period,
            "asset": names,
            "gross_pnl": contribution,
            "fees": fees,
            "net_pnl": contribution - fees,
            "days": exposure.astype(int),
        }
    )
    return {
        "code": code,
        "period": period,
        "days": len(nav),
        "net_error": error,
        "cash_error": cash_error,
        "attribution_error": attribution_error,
    }, contribution


def control():
    if not (OUT / "manifest.json").exists():
        raise FileNotFoundError("Compte de résultat absent")
    daily = pd.read_csv(OUT / "daily.csv.gz", parse_dates=["date"])
    orders = pd.read_csv(
        OUT / "trades.csv.gz", parse_dates=["date"], keep_default_na=False
    )
    checks = []
    parts = []
    for (code, period), timeline in daily.groupby(["code", "period"]):
        tape = orders[(orders.code == code) & (orders.period == period)]
        check, part = inspect(code, period, timeline, tape)
        checks.append(check)
        parts.append(part)
    all_checks = pd.DataFrame(checks)
    tables = {
        "reconciliation.csv": all_checks,
        "contribution.csv": pd.concat(parts, ignore_index=True),
    }
    for dest, table in tables.items():
        path = LAB / dest
        if path.exists():
            pd.testing.assert_frame_equal(
                pd.read_csv(path, keep_default_na=False), table
            )
        else:
            table.to_csv(path, index=False, float_format="%.14g")
    print(
        len(checks),
        "comptes,",
        all_checks.days.sum(),
        "soldes rapprochés. Erreur maximale USD",
        all_checks.net_error.max(),
    )


if __name__ == "__main__":
    control()
