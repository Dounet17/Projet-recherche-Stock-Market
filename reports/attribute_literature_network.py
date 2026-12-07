"""Attribuer le gain de H28 aux titres détenus sur les 439 intervalles du compte principal.

Dans network_attribution.csv, une ligne « holding » donne le nombre d'intervalles
détenus et la somme des gains bruts en dollars, q × (P_suivant − P), où q est
la position après l'ordre et P l'ouverture ajustée des dividendes et fractionnements.
Les colonnes actives comparent les dollars investis dans chaque titre au rendement
brut du témoin sur le même intervalle. Chaque écart est capitalisé au rendement
du témoin de l'ouverture suivante au terme. Les lignes « holdings_total », « fees »
et « net_change » donnent le total des contributions, l'effet signé des frais et
leur somme. Dans les colonnes actives, les frais supplémentaires sont eux aussi
exprimés en dollars de fin de période. Les lignes de titres portent sur H28.
"""

import sys
from dataclasses import dataclass

import numpy as np
import pandas as pd
from prepare_literature_assets import DATA, OUTPUT, ROOT
from scipy.optimize import brentq

sys.path.insert(0, str(ROOT / "src"))
from lab import DEFAULT_COST_BPS, INITIAL_CAPITAL
from literature_portfolios import END, ETF, STARTS
from universe_data import COST_BUCKETS

PORTFOLIOS = ("H28", "SPY", "initial_50")


@dataclass
class Account:
    holdings: np.ndarray
    gains: np.ndarray
    opening_fees: np.ndarray
    closing_fee: float
    equity: np.ndarray


def published_orders(first_decision):
    orders = pd.read_csv(OUTPUT / "decisions.csv.gz", parse_dates=["decision"], float_precision="round_trip")
    network = orders[
        (orders.portfolio == "H28") & orders.decision.between(first_decision, END, inclusive="left")
    ]
    baskets = pd.read_csv(
        OUTPUT / "initial_baskets.csv.gz", parse_dates=["decision"], float_precision="round_trip"
    )
    fifty = baskets[(baskets.period == "primary") & (baskets.portfolio == "initial_50")]
    spy = pd.DataFrame(
        [{"portfolio": "SPY", "decision": first_decision, "security_id": ETF["SPY"], "weight": 1.0}]
    )
    return pd.concat([network, fifty, spy], ignore_index=True)


def opening_prices_and_costs(calendar, names, start):
    warmup = calendar[calendar.get_loc(start) - 20 : calendar.get_loc(END) + 1]
    zone = "America/New_York"
    bars = pd.read_parquet(
        DATA / "universe_clean/prices_dev.parquet",
        columns=["security_id", "ts_utc", "open", "close", "adj_close", "volume", "traded"],
        filters=[
            ("security_id", "in", list(names)),
            ("ts_utc", ">=", warmup[0].tz_localize(zone)),
            ("ts_utc", "<", (warmup[-1] + pd.Timedelta(days=1)).tz_localize(zone)),
        ],
    )
    bars = bars[bars.traded & bars.volume.gt(0) & bars.close.gt(0)].copy()
    bars["day"] = bars.ts_utc.dt.tz_convert(zone).dt.tz_localize(None).dt.normalize()
    bars["adjusted_open"] = (bars.open * bars.adj_close / bars.close).where(
        bars.open.gt(0) & bars.adj_close.gt(0)
    )
    bars["dollars"] = bars.volume * bars.close
    prices = bars.pivot(index="day", columns="security_id", values="adjusted_open").reindex(
        index=warmup, columns=names
    )
    dollars = bars.pivot(index="day", columns="security_id", values="dollars").reindex(
        index=warmup, columns=names
    )
    previous_liquidity = dollars.rolling(20, min_periods=20).median().shift()
    costs = pd.DataFrame(100.0, index=warmup, columns=names)
    for threshold, bps in reversed(COST_BUCKETS):
        costs = costs.mask(previous_liquidity >= threshold, bps)
    costs[ETF["SPY"]] = DEFAULT_COST_BPS
    return prices.loc[start:], prices.ffill().fillna(0).loc[start:], costs.loc[start:] / 10_000


def reconstruct(orders, prices, marks, costs, official):
    """Rejouer les ordres publiés en parts et rapprocher capital et frais à chaque ouverture."""

    def balance(after, before, weights, positions, fee_rates):
        return after + fee_rates @ abs(after * weights - positions) - before

    dates, names = prices.index, prices.columns
    weights = (
        orders.pivot(index="decision", columns="security_id", values="weight")
        .reindex(columns=names)
        .fillna(0)
    )
    np.testing.assert_allclose(weights.sum(axis=1), 1, atol=1e-12, rtol=0)
    targets = dict(zip(dates.searchsorted(weights.index, side="right"), weights.to_numpy(), strict=True))
    if 0 not in targets or len(targets) != len(weights):
        raise ValueError("Ordre initial absent ou plusieurs cibles à la même ouverture")
    np.testing.assert_array_equal(official.entry, dates[:-1])
    np.testing.assert_array_equal(official.realization, dates[1:])
    if official[["blocked", "delisted", "terminal_mark", "receivable"]].to_numpy().any():
        raise ValueError("Ces comptes publiés comportent une opération nécessitant un règlement particulier")

    observed, marked, rates = prices.to_numpy(), marks.to_numpy(), costs.to_numpy()
    n = len(dates) - 1
    holdings = np.zeros((n, len(names)))
    gains = np.zeros_like(holdings)
    opening_fees, equity = np.zeros(n), np.zeros(n)
    shares = np.zeros(len(names))
    cash = INITIAL_CAPITAL
    for t in range(n):
        prior = shares * marked[t]
        if t in targets:
            target = targets[t]
            active = (shares > 0) | (target > 0)
            if not np.isfinite(observed[t, active]).all():
                raise ValueError(f"Ouverture d'exécution manquante le {dates[t].date()}")
            before = cash + prior.sum()

            after = brentq(
                balance, 0, before + 1e-8, args=(before, target, prior, rates[t]), xtol=1e-10, rtol=1e-14
            )
            opening_fees[t] = rates[t] @ abs(after * target - prior)
            shares = np.divide(after * target, marked[t], out=np.zeros_like(shares), where=target > 0)
            cash = before - opening_fees[t] - after
        holdings[t] = shares * marked[t]
        gains[t] = shares * (marked[t + 1] - marked[t])
        equity[t] = cash + holdings[t].sum() + gains[t].sum()
    if not np.isfinite(observed[-1, shares > 0]).all():
        raise ValueError("Ouverture de liquidation manquante")
    closing_fee = rates[-1] @ (shares * marked[-1])
    equity[-1] -= closing_fee
    fees = opening_fees.copy()
    fees[-1] += closing_fee
    np.testing.assert_allclose(equity, official.equity, atol=1e-6, rtol=0)
    np.testing.assert_allclose(fees, official.fees, atol=1e-6, rtol=0)
    return Account(holdings, gains, opening_fees, closing_fee, equity)


def attribution(accounts, names):
    network = accounts["H28"]
    intervals = (network.holdings > 0).sum(axis=0)
    lines = pd.DataFrame({"sessions_held": intervals, "gain_usd": network.gains.sum(axis=0)}, index=names)
    fees = {"gain_usd": -(network.opening_fees.sum() + network.closing_fee)}
    expected = {"gain_usd": network.equity[-1] - INITIAL_CAPITAL}
    for name in ("SPY", "initial_50"):
        benchmark = accounts[name]
        benchmark_return = benchmark.gains.sum(axis=1) / benchmark.holdings.sum(axis=1)
        # Le gain arrive à l'ouverture suivante. Les frais sur l'ordre sont payés à l'ouverture courante.
        from_open = np.cumprod((1 + benchmark_return)[::-1])[::-1]
        from_next_open = np.r_[from_open[1:], 1.0]
        excess = network.gains - network.holdings * benchmark_return[:, None]
        column = f"active_vs_{name.lower()}_usd"
        lines[column] = from_next_open @ excess
        fees[column] = -(
            from_open @ (network.opening_fees - benchmark.opening_fees)
            + network.closing_fee
            - benchmark.closing_fee
        )
        expected[column] = network.equity[-1] - benchmark.equity[-1]
    lines = lines.loc[lines.sessions_held > 0].sort_values("gain_usd", ascending=False)
    lines.index.name = "security_id"
    lines = lines.reset_index()
    lines.insert(0, "component", "holding")
    money = list(expected)
    total = lines[money].sum()
    net = total + pd.Series(fees)
    np.testing.assert_allclose(net[money], pd.Series(expected)[money], atol=1e-6, rtol=0)
    summary = pd.DataFrame([total, pd.Series(fees), net], index=["holdings_total", "fees", "net_change"])
    result = pd.concat([lines, summary.rename_axis("component").reset_index()], ignore_index=True)
    result["sessions_held"] = result.sessions_held.astype("Int64")
    return result


def main():
    calendar = pd.DatetimeIndex(
        pd.to_datetime(pd.read_parquet(DATA / "calendar.parquet", columns=["date"]).date)
    )
    start = pd.Timestamp(STARTS["primary"])
    orders = published_orders(calendar[calendar.get_loc(start) - 1])
    names = pd.Index(sorted(orders.security_id.unique()), name="security_id")
    prices, marks, costs = opening_prices_and_costs(calendar, names, start)
    daily = pd.read_csv(
        OUTPUT / "daily.csv.gz", parse_dates=["entry", "realization"], float_precision="round_trip"
    )
    official = daily[(daily.period == "primary") & (daily.spec == "central")]
    accounts = {
        name: reconstruct(
            orders[orders.portfolio == name],
            prices,
            marks,
            costs,
            official[official.portfolio == name].sort_values("entry"),
        )
        for name in PORTFOLIOS
    }
    result = attribution(accounts, names)
    path = OUTPUT / "network_attribution.csv"
    result.to_csv(path, index=False, float_format="%.10f")
    print(
        f"{len(prices) - 1} intervalles rapprochés pour {len(accounts)} portefeuilles, "
        f"{result.component.eq('holding').sum()} titres dans {path.name}."
    )


if __name__ == "__main__":
    main()
