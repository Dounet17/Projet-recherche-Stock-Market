"""Sensibilité H28 et témoins aux ordres en actions entières, sur le développement.

Les poids et les dates sont ceux des ordres archivés. Le rendement total s'accumule
entre les ordres (dividendes réinvestis synthétiquement et fractionnements inclus).
Les quantités de titres détenues suivent les fractionnements archivés. À chaque
ordre, y compris à la liquidation, les fractions restantes du réinvestissement sont
vendues en espèces au cours brut, avec frais. Un petit écart négatif de la série
ajustée est comptabilisé en espèces sans créer une vente artificielle d'un titre.
Le compte vise ensuite le nombre entier
inférieur à son budget fractionnaire après frais, sans réaffecter la monnaie.
Le dimensionnement suppose l'ouverture brute observable lors de l'exécution.
"""

import argparse
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from literature_account import AccountPrices, transact

DATA = ROOT / "data"
OUT = ROOT / "reports/lab_2026-11/literature_portfolios"
NY = "America/New_York"
FIRST_DECISION = pd.Timestamp("2023-03-31")
START = pd.Timestamp("2023-04-03")
END = pd.Timestamp("2024-12-31")
PORTFOLIOS = ("H28", "SPY", "QQQ", "initial_50", "sharpe_ten", "monthly_50")


def archived_orders():
    monthly = pd.read_csv(OUT / "decisions.csv.gz", parse_dates=["decision"], float_precision="round_trip")
    monthly = monthly[monthly.portfolio.isin(["H28", "sharpe_ten", "monthly_50"])]
    initial = pd.read_csv(
        OUT / "initial_baskets.csv.gz",
        parse_dates=["decision"],
        float_precision="round_trip",
    )
    initial = initial[(initial.period == "primary") & (initial.portfolio == "initial_50")]
    etfs = pd.DataFrame(
        [(name, FIRST_DECISION, f"{name}#0", 1.0) for name in ("SPY", "QQQ")],
        columns=monthly.columns,
    )
    orders = pd.concat([monthly, initial[monthly.columns], etfs])
    orders = orders[(orders.decision >= FIRST_DECISION) & (orders.decision < END)]
    if orders.duplicated(["portfolio", "decision", "security_id"]).any():
        raise ValueError("Ordre archivé en double")
    return orders.sort_values(["portfolio", "decision", "security_id"])


def load_prices(names):
    calendar = pd.DatetimeIndex(pd.read_parquet(DATA / "calendar.parquet", columns=["date"]).date)
    days = calendar[(calendar >= "2023-01-01") & (calendar <= END)].as_unit("ns")
    path = DATA / "universe_clean/prices_dev.parquet"
    bars = pd.read_parquet(
        path,
        columns=[
            "security_id",
            "ts_utc",
            "open",
            "close",
            "adj_close",
            "volume",
            "traded",
        ],
        filters=[
            ("security_id", "in", list(names)),
            ("ts_utc", ">=", days[0].tz_localize(NY)),
            ("ts_utc", "<", (END + pd.Timedelta(days=1)).tz_localize(NY)),
        ],
    )
    bars = bars[bars.traded & bars.volume.gt(0) & bars.close.gt(0)].copy()
    bars["day"] = pd.DatetimeIndex(bars.ts_utc).tz_convert(NY).tz_localize(None).normalize()
    bars["raw_open"] = bars.open.where(bars.open.gt(0))
    bars["adj_close"] = bars.adj_close.where(bars.adj_close.gt(0))
    bars["adj_open"] = bars.raw_open / bars.close * bars.adj_close
    bars["dollar_volume"] = bars.close * bars.volume

    def wide(variable):
        return bars.pivot(index="day", columns="security_id", values=variable).reindex(
            index=days, columns=names
        )

    securities = pd.read_parquet(
        DATA / "universe_clean/securities_dev.parquet",
        columns=["security_id", "symbol", "alive_at_end", "exit_return_base"],
        filters=[("security_id", "in", list(names))],
    ).set_index("security_id")
    exits = securities[["exit_return_base"]].rename(columns={"exit_return_base": "base"})
    exits.loc[securities.alive_at_end, "base"] = np.nan
    market = AccountPrices(
        wide("adj_open"),
        wide("adj_close"),
        wide("dollar_volume").rolling(20, min_periods=20).median(),
        exits,
    )
    if securities.symbol.duplicated().any():
        raise ValueError("Plusieurs lignes du même symbole dans les ordres")
    events = pd.read_parquet(
        DATA / "universe/corporate_actions_dev.parquet",
        columns=["kind", "symbol", "ex_date", "new_rate", "old_rate"],
        filters=[
            ("kind", "in", ["forward_splits", "reverse_splits", "stock_dividends"]),
            ("symbol", "in", list(securities.symbol)),
            ("ex_date", ">=", START.date().isoformat()),
            ("ex_date", "<=", END.date().isoformat()),
        ],
    )
    if events.duplicated(["ex_date", "symbol"]).any() or (events.kind == "stock_dividends").any():
        raise ValueError("Traitement des quantités à préciser pour cette opération sur titres")
    splits = np.ones(market.open.shape)
    by_symbol = securities.reset_index().set_index("symbol").security_id
    for event in events.itertuples():
        ex = days.get_loc(pd.Timestamp(event.ex_date))
        col = names.get_loc(by_symbol.at[event.symbol])
        if not (event.new_rate > 0 and event.old_rate > 0):
            raise ValueError("Ratio de fractionnement absent")
        splits[ex, col] = event.new_rate / event.old_rate
    return market, wide("raw_open").to_numpy(), splits


@dataclass
class Fill:
    positions: np.ndarray
    cash: float
    fee: float
    target_budget: np.ndarray
    prior_value: np.ndarray
    units: np.ndarray
    residual_sales: float
    residual_fee: float
    adjustment_debit: float
    blocked: int


def order(positions, cash, weights, can_trade, rates, raw, regular_units, whole):
    """Les ventes de reliquats et les ordres entiers paient chacun le tarif de la ligne."""
    before = cash + positions.sum()
    base = positions.copy()
    residual_sales = residual_fee = adjustment_debit = 0.0
    units_after = regular_units.copy()
    if whole:
        # Le nombre de titres achetés évolue aux ex-dates de fractionnement.
        # Si la série ajustée indique 1,99999 titres pour deux titres réels,
        # régler cet écart minime au lieu de vendre puis racheter un titre entier.
        principal = np.floor(regular_units[can_trade] + 1e-10)
        additional = positions[can_trade] / raw[can_trade] - principal
        capitalized = np.floor(np.maximum(0.0, additional) + 1e-10)
        base[can_trade] = (principal + capitalized) * raw[can_trade]
        residual = positions - base
        residual_sales = float(residual.clip(0).sum())
        residual_fee = float(rates @ residual.clip(0))
        adjustment_debit = float((-residual).clip(0).sum())
        if np.any(-residual > 0.01 * positions + 1e-8):
            raise ValueError("Écart de valorisation supérieur à 1 % des titres détenus")
        cash += residual.sum() - residual_fee

    wanted, cash_after, fee, _, _ = transact(base, cash, weights, can_trade, rates)
    filled = wanted.copy()
    if whole:
        units_after[can_trade] = np.floor(wanted[can_trade] / raw[can_trade])
        filled[can_trade] = units_after[can_trade] * raw[can_trade]
        fee = float(rates @ np.abs(filled - base))
        cash_after = cash + (base - filled).sum() - fee
    fee += residual_fee
    if cash_after < -1e-7 or abs(before - filled.sum() - cash_after - fee) > 1e-7:
        raise ValueError("Ordre non financé ou bilan incohérent")
    if whole and can_trade.any():
        traded_units = (filled[can_trade] - base[can_trade]) / raw[can_trade]
        if np.max(np.abs(traded_units - np.rint(traded_units))) > 1e-9:
            raise ValueError("Quantité discrétionnaire fractionnaire")
    blocked = int((~can_trade & (abs(weights - positions / before) > 1e-10)).sum())
    return Fill(
        filled,
        max(0.0, cash_after),
        fee,
        wanted,
        base,
        units_after,
        residual_sales,
        residual_fee,
        adjustment_debit,
        blocked,
    )


def simulate(orders, market, raw, splits, whole):
    a, b = market.dates.get_indexer([START, END])
    schedule = {}
    for day, group in orders.groupby("decision"):
        k = market.dates.get_loc(day) + 1
        weights = group.set_index("security_id").weight.reindex(market.names, fill_value=0.0)
        schedule[k] = (day, weights.to_numpy())
    if a not in schedule or max(schedule) >= b:
        raise ValueError("Les ordres ne couvrent pas la fenêtre principale")
    positions = np.zeros(len(market.names))
    regular_units = np.zeros(len(market.names))
    cash = 10_000.0
    exits = market.exits.base.to_numpy(dtype=float)
    exit_factor = market.settlement_scale * (1 + exits)
    daily, lines = [], []
    for k in range(a, b):
        before = cash + positions.sum()
        fee = residual = residual_fee = adjustment_debit = 0.0
        blocked = 0
        regular_units *= splits[k]
        if k in schedule:
            decision, weights = schedule[k]
            fill = order(
                positions,
                cash,
                weights,
                market.executable[k],
                market.costs[k],
                raw[k],
                regular_units,
                whole,
            )
            positions, cash, regular_units = fill.positions, fill.cash, fill.units
            fee, blocked = fill.fee, fill.blocked
            residual, residual_fee, adjustment_debit = (
                fill.residual_sales,
                fill.residual_fee,
                fill.adjustment_debit,
            )
            for col in np.flatnonzero(weights):
                lines.append(
                    (
                        decision,
                        market.dates[k],
                        market.names[col],
                        weights[col],
                        raw[k, col],
                        before,
                        fill.target_budget[col],
                        fill.prior_value[col],
                        positions[col],
                    )
                )
        invested = positions.sum()
        cash_weight = cash / (cash + invested)
        retire = (market.last == k) & np.isfinite(exits) & (positions > 0)
        if retire.any():
            if not np.isfinite(exit_factor[retire]).all():
                raise ValueError("Règlement sans valeur")
            cash += positions[retire] @ exit_factor[retire]
            positions[retire] = 0.0
            regular_units[retire] = 0.0
        positions *= market.factors[k]
        if k == b - 1:
            fill = order(
                positions,
                cash,
                np.zeros(len(positions)),
                market.executable[b],
                market.costs[b],
                raw[b],
                regular_units * splits[b],
                whole,
            )
            positions, cash = fill.positions, fill.cash
            fee += fill.fee
            residual += fill.residual_sales
            residual_fee += fill.residual_fee
            adjustment_debit += fill.adjustment_debit
            blocked += fill.blocked
        daily.append(
            (
                market.dates[k],
                cash + positions.sum(),
                fee,
                cash_weight,
                residual,
                residual_fee,
                adjustment_debit,
                blocked,
                retire.sum(),
            )
        )
    if np.any(positions != 0.0):
        raise ValueError("Liquidation finale incomplète")
    return pd.DataFrame(
        daily,
        columns=[
            "entry",
            "equity",
            "fees",
            "cash_weight",
            "residual_sales",
            "residual_fees",
            "adjustment_debit",
            "blocked",
            "delisted",
        ],
    ).set_index("entry"), pd.DataFrame(
        lines,
        columns=[
            "decision",
            "execution",
            "security_id",
            "target_weight",
            "raw_open",
            "account_before",
            "target_budget",
            "prior_value",
            "filled_value",
        ],
    ).set_index(["decision", "execution", "security_id", "target_weight", "raw_open"])


def main():
    orders = archived_orders()
    market, raw, splits = load_prices(pd.Index(sorted(orders.security_id.unique())))
    archive = pd.read_csv(
        OUT / "daily.csv.gz",
        parse_dates=["entry"],
        float_precision="round_trip",
        usecols=[
            "period",
            "spec",
            "portfolio",
            "entry",
            "equity",
            "fees",
            "exposure",
            "blocked",
            "delisted",
        ],
    )
    archive = archive[(archive.period == "primary") & (archive.spec == "central")]
    summaries, details = [], []
    for name in PORTFOLIOS:
        chosen = orders[orders.portfolio == name]
        fractional, frac_orders = simulate(chosen, market, raw, splits, False)
        whole, whole_orders = simulate(chosen, market, raw, splits, True)
        official = archive[archive.portfolio == name].set_index("entry").reindex(fractional.index)
        np.testing.assert_allclose(fractional.equity, official.equity, atol=1e-7, rtol=0)
        np.testing.assert_allclose(fractional.fees, official.fees, atol=1e-8, rtol=0)
        np.testing.assert_allclose(1 - fractional.cash_weight, official.exposure, atol=1e-10, rtol=0)
        np.testing.assert_array_equal(fractional[["blocked", "delisted"]], official[["blocked", "delisted"]])
        lines = (
            frac_orders.add_prefix("fractional_")
            .join(whole_orders.add_prefix("whole_"), validate="1:1")
            .reset_index()
        )
        if lines.isna().any().any():
            raise ValueError("Ouverture brute ou budget absent pour une ligne souhaitée")
        lines["fractional_below_one"] = lines.raw_open > lines.fractional_target_budget
        lines["fractional_buy_below_one"] = lines.fractional_below_one & (
            lines.fractional_target_budget > lines.fractional_prior_value + 1e-8
        )
        lines["whole_below_one"] = lines.raw_open > lines.whole_target_budget
        lines["whole_target_units"] = np.rint(lines.whole_filled_value / lines.raw_open).astype(int)
        if not (lines.whole_target_units == 0).equals(lines.whole_below_one):
            raise ValueError("Le contrôle de faisabilité des lots diverge des exécutions")
        details.append(lines.assign(portfolio=name))
        summaries.append(
            {
                "portfolio": name,
                "intervals": len(whole),
                "order_dates": lines.decision.nunique(),
                "target_lines": len(lines),
                "fractional_below_one": lines.fractional_below_one.sum(),
                "fractional_buy_below_one": lines.fractional_buy_below_one.sum(),
                "whole_below_one": lines.whole_below_one.sum(),
                "unaffordable_names_whole": lines.loc[lines.whole_below_one, "security_id"].nunique(),
                "fractional_final_usd": fractional.equity.iloc[-1],
                "whole_final_usd": whole.equity.iloc[-1],
                "whole_minus_fractional_usd": whole.equity.iloc[-1] - fractional.equity.iloc[-1],
                "fractional_fees_usd": fractional.fees.sum(),
                "whole_fees_usd": whole.fees.sum(),
                "whole_mean_cash_weight": whole.cash_weight.mean(),
                "whole_max_cash_weight": whole.cash_weight.max(),
                "drip_residual_sales_usd": whole.residual_sales.sum(),
                "drip_residual_fees_usd": whole.residual_fees.sum(),
                "adjustment_debits_usd": whole.adjustment_debit.sum(),
                "whole_blocked": whole.blocked.sum(),
                "whole_delisted": whole.delisted.sum(),
                "max_fractional_equity_error_usd": (fractional.equity - official.equity).abs().max(),
                "max_fractional_daily_fee_error_usd": (fractional.fees - official.fees).abs().max(),
            }
        )
    pd.DataFrame(summaries).to_csv(OUT / "whole_shares_accounts.csv", index=False)
    pd.concat(details, ignore_index=True).to_csv(OUT / "whole_shares_orders.csv", index=False)
    print(pd.DataFrame(summaries).to_string(index=False))


def check_berkshire_class():
    """Rejouer les cibles figées en lots entiers quand BRK.B sert à exécuter une ligne BRK.A."""
    orders = archived_orders()
    class_a, class_b = "BRK.A#0", "BRK.B#0"
    if class_b in set(orders.security_id):
        raise ValueError("Le rejeu suppose une seule classe de Berkshire dans les cibles initiales")
    names = pd.Index(sorted(set(orders.security_id) | {class_b}))
    market, raw, splits = load_prices(names)
    original = pd.read_csv(OUT / "whole_shares_accounts.csv").set_index("portfolio")
    rows = []
    for name in PORTFOLIOS:
        chosen = orders[orders.portfolio.eq(name)]
        substitutions = chosen.security_id.eq(class_a)
        published, _ = simulate(chosen, market, raw, splits, True)
        start_value = published.equity.iloc[-1]
        np.testing.assert_allclose(start_value, original.at[name, "whole_final_usd"], rtol=0, atol=1e-7)
        substitute = chosen.assign(security_id=chosen.security_id.replace({class_a: class_b}))
        replay, lines = simulate(substitute, market, raw, splits, True)
        lines_b = lines.xs(class_b, level="security_id") if substitutions.any() else lines.iloc[:0]
        if len(lines_b) != substitutions.sum() or replay[["blocked", "delisted"]].to_numpy().any():
            raise ValueError(f"Vérifier le remplacement de classe pour {name}")
        rows.append(
            {
                "portfolio": name,
                "substituted_targets": len(lines_b),
                "funded_substitutions": int(lines_b.filled_value.gt(0).sum()),
                "original_whole_usd": start_value,
                "class_b_whole_usd": replay.equity.iloc[-1],
                "difference_usd": replay.equity.iloc[-1] - start_value,
                "class_b_fees_usd": replay.fees.sum(),
            }
        )
    table = pd.DataFrame(rows)
    table.to_csv(OUT / "whole_shares_berkshire.csv", index=False, float_format="%.8f")
    print(table.to_string(index=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--berkshire-b", action="store_true", help=check_berkshire_class.__doc__)
    if parser.parse_args().berkshire_b:
        check_berkshire_class()
    else:
        main()
