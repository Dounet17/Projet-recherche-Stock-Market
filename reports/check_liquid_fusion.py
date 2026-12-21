"""Contrôles descriptifs après gel. Les ordres et les tests de H32 et H33 restent intacts."""

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa

pa.set_cpu_count(2)
pa.set_io_thread_count(2)
ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "reports/lab_2026-11/liquid_fusion"
DATA = ROOT / "data"
CHECKS = LAB / "checks"
STARTS = {"primary": "2018-01-02", "recent": "2023-01-03"}
END = "2024-12-31"
# Ratios et sources dans RESULTATS.md. Sensibilité aux ouvertures brutes des barres.
SPINS = [
    ("2019-02-25", "GE", {"WAB": 0.005371}),
    ("2020-04-03", "RTX", {"CARR": 1, "OTIS": 0.5}),
    ("2020-11-17", "PFE", {"VTRS": 0.1240788849}),
    ("2021-11-04", "IBM", {"KD": 0.2}),
    ("2022-04-11", "T", {"WBD": 0.241917}),
    ("2023-01-04", "GE", {"GEHC": 1 / 3}),
    ("2024-04-02", "GE", {"GEV": 0.25}),
]
MERGERS = [
    ("2018-11-28", "AET", "CVS", 145.0, 0.8378),
    ("2019-08-08", "APC", "OXY", 59.0, 0.2934),
    ("2019-11-20", "CELG", "BMY", 50.0, 1.0),
]


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def read(name):
    path = LAB / "results" / name
    manifest = json.loads((LAB / "results/manifest.json").read_text())
    if digest(path) != manifest["outputs"][name]:
        raise ValueError(f"Résultats altérés dans {path}")
    return pd.read_csv(path, float_precision="round_trip", keep_default_na=False, na_values=[""])


def diagnostics(orders, attribution):
    rows = []
    for (period, name), all_orders in orders.groupby(["period", "portfolio"]):
        trades = all_orders[all_orders.spec.eq("central") & all_orders.amount_usd.gt(0)]
        lots = all_orders[all_orders.spec.eq("whole_targets") & all_orders.target_weight.gt(0)]
        used = attribution[attribution.period.eq(period) & attribution.portfolio.eq(name)]
        top = used[used.intervals.gt(0)].nlargest(3, "excess_vs_spy_usd")
        rows.append(
            {
                "period": period,
                "portfolio": name,
                "orders": len(trades),
                "buys": (trades.filled_usd > trades.prior_usd).sum(),
                "sells": (trades.filled_usd < trades.prior_usd).sum(),
                "amount_usd": trades.amount_usd.sum(),
                "bar_orders": (~trades.auction).sum(),
                "bar_amount_usd": trades.loc[~trades.auction, "amount_usd"].sum(),
                "symbol_changes": trades.symbol_changed.sum(),
                "max_abs_gap_bps": trades.bar_gap_bps.abs().max(),
                "gap_over_100bps": trades.bar_gap_bps.abs().gt(100).sum(),
                "whole_missed": lots.filled_usd.eq(0).sum(),
                "targets": len(lots),
                "unique_held": used.intervals.gt(0).sum(),
                "alert_intervals": used.alert_intervals.sum(),
                "dividend_intervals": used.dividend_intervals.sum(),
                "other_jumps": used.unresolved_intervals.sum(),
                "held_symbol_changes": used.symbol_change_intervals.sum(),
                "leaders": "|".join(top.security_id),
                "leaders_excess_usd": top.excess_vs_spy_usd.sum(),
                "excess_usd": used.excess_vs_spy_usd.sum(),
            }
        )
    return pd.DataFrame(rows)


def concentration(attribution, final):
    """Les termes d'attribution ont la même unité de report au terme, à savoir SPY."""
    records = []
    for period, group in attribution.groupby("period"):
        table = group.pivot(index="security_id", columns="portfolio", values="excess_vs_spy_usd").fillna(0)
        for name in ("H32", "H33", "trend"):
            for other in ("SPY", "initial_50"):
                delta = table[name] - table[other]
                advantage = final.loc[period, name] - final.loc[period, other]
                np.testing.assert_allclose(delta.sum(), advantage, rtol=0, atol=1e-6)
                top = delta.drop(["_fees", "_cash"]).nlargest(3)
                records.append(
                    {
                        "period": period,
                        "portfolio": name,
                        "reference": other,
                        "excess_usd": advantage,
                        "top3_usd": top.sum(),
                        "share_if_positive": top.sum() / advantage if advantage > 0 else np.nan,
                        **{f"symbol_{i}": sid for i, sid in enumerate(top.index, 1)},
                        **{f"usd_{i}": x for i, x in enumerate(top, 1)},
                    }
                )
    return pd.DataFrame(records)


def passive_etfs(accounts):
    """Dividendes de l'étude H36 aux mêmes enchères d'ouverture, frais de 5 pb par côté."""
    rows = []
    for symbol in ["SPY", "QQQ"]:
        path = DATA / f"index_rotation/{symbol}.parquet"
        dist = pd.read_parquet(path, columns=["Dividends"]).Dividends.loc["2018":END].copy()
        if symbol == "QQQ":
            dist.loc["2020-09-21"] = 0.38824  # H36, src/index_rotation.py
        auctions = (
            pd.read_parquet(
                DATA / "night/auction_prices.parquet",
                columns=["date", "symbol", "open_price", "open_size"],
                filters=[
                    ("security_id", "=", symbol + "#0"),
                    ("date", ">=", pd.Timestamp("2018-01-02")),
                    ("date", "<=", pd.Timestamp(END)),
                ],
            )
            .set_index("date")
            .sort_index()
        )
        p = auctions.open_price
        if not (
            p.index.is_unique
            and p.index.as_unit("ns").equals(dist.index.as_unit("ns"))
            and p.gt(0).all()
            and auctions.symbol.eq(symbol).all()
            and auctions.open_size.gt(0).all()
            and dist.ge(0).all()
        ):
            raise ValueError("Enchères ou versements des ETF à contrôler")
        for period, start in STARTS.items():
            prices = p.loc[start:]
            growth = prices.iloc[-1] / prices.iloc[0] * (1 + dist.loc[start:] / prices).iloc[1:].prod()
            alternative = 10_000 * growth * (1 - 0.0005) / (1 + 0.0005)
            archived = accounts.loc[period, symbol]
            rows.append((period, symbol, archived, alternative, alternative - archived, digest(path)))
    return pd.DataFrame(
        rows, columns=["period", "symbol", "archived_usd", "h36_usd", "delta_usd", "sha256"]
    )


def spy_window(scores, bars):
    """Repérer les fenêtres contenant le dividende SPY manquant, sans relancer les sélections."""
    records = pd.read_parquet(
        DATA / "sec/dev_filings.parquet",
        columns=["accession", "filing_date"],
        filters=[("filing_date", ">=", "2018-06-14"), ("filing_date", "<=", "2018-06-18")],
    )
    hit = scores.accessions.fillna("").str.split("|").explode()
    impacted = scores.loc[hit.index[hit.isin(records.accession)].unique()]
    spy = bars.loc["SPY"].loc["2018-06-15"]
    opening = pd.read_parquet(
        DATA / "night/auction_prices.parquet",
        columns=["open_price"],
        filters=[("security_id", "=", "SPY#0"), ("date", "=", pd.Timestamp("2018-06-15"))],
    ).open_price.item()
    adjustment = np.log((1 + 1.24557 / opening) / spy.step)
    rows = []
    for row in impacted.itertuples():
        pool = scores.loc[scores.decision.eq(row.decision)]
        # Les autres points restent fixes si seul un titre est touché à cette date.
        if (impacted.decision == row.decision).sum() != 1 or adjustment <= 0:
            raise ValueError("Vérification manuelle des rangs requise")
        nearby = pool.loc[
            pool.reaction.between(row.reaction - adjustment, row.reaction, inclusive="neither")
        ]
        if pool.reaction.isin([row.reaction, row.reaction - adjustment]).sum() != 1:
            raise ValueError("Ex æquo à examiner")
        unit = 0.5 * (len(pool) - 1) / (pool.reaction.count() - 1)
        lowest_pick = pool.loc[pool.pick_H33, "H33"].min()
        highest_rest = pool.loc[~pool.pick_H33, "H33"].max()
        delta = -unit * len(nearby)
        # Contrôle des marges du seuil sans réordonner les 50 lignes.
        if len(nearby):
            if row.pick_H33:
                assert row.H33 + delta > highest_rest
                assert not (~nearby.pick_H33).any()
            else:
                assert (nearby.loc[~nearby.pick_H33, "H33"] + unit < lowest_pick).all()
        rows.append(
            (
                row.decision,
                row.symbol,
                row.pick_H33,
                adjustment,
                "|".join(nearby.symbol),
                row.H33,
                delta,
                lowest_pick,
                highest_rest,
            )
        )
    return pd.DataFrame(
        rows,
        columns=[
            "decision",
            "symbol",
            "held",
            "log_shift_spy",
            "crossed",
            "H33",
            "score_delta",
            "lowest_selected",
            "highest_excluded",
        ],
    )


def event_prices():
    symbols = {"SPY"}
    for _, parent, rights in SPINS:
        symbols.update([parent, *rights])
    for _, parent, child, _, _ in MERGERS:
        symbols.update([parent, child])
    bars = pd.read_parquet(
        DATA / "universe_clean/prices_dev.parquet",
        columns=["ts_utc", "security_id", "open", "close", "adj_close"],
        filters=[("security_id", "in", [s + "#0" for s in sorted(symbols)]), ("traded", "=", True)],
    )
    bars["symbol"] = bars.security_id.str.removesuffix("#0")
    bars["date"] = bars.ts_utc.dt.tz_convert("America/New_York").dt.strftime("%Y-%m-%d")
    bars = bars.set_index(["symbol", "date"]).sort_index()
    bars["step"] = 1 + (bars.adj_close / bars.close).groupby(level="symbol").pct_change(fill_method=None)
    if bars.index.get_level_values("date").max() > END or not bars.index.is_unique:
        raise ValueError("Barres hors calendrier ou en double")
    return bars


def rights(bars, orders):
    """Écart en dollars au prochain ordre, à positions et décisions archivées inchangées."""
    rows = []
    for date, parent, children in SPINS:
        raw = bars.loc[(parent, date)]
        value = sum(weight * bars.loc[(child, date), "open"] for child, weight in children.items())
        implied = 1 + value / raw.open
        for (period, name), trades in orders[orders.security_id.eq(parent + "#0")].groupby(
            ["period", "portfolio"]
        ):
            past = trades[trades.execution.lt(date)].sort_values("execution")
            if past.empty or past.iloc[-1].filled_usd == 0:
                continue
            following = trades[trades.execution.ge(date)].sort_values("execution").iloc[0]
            impact = following.prior_usd * (implied / raw.step - 1)
            rows.append(
                (
                    period,
                    name,
                    date,
                    parent,
                    "|".join(children),
                    raw.open,
                    value,
                    raw.step,
                    implied,
                    following.execution,
                    impact,
                )
            )
    return pd.DataFrame(
        rows,
        columns=[
            "period",
            "portfolio",
            "event",
            "symbol",
            "rights",
            "raw_open",
            "rights_usd",
            "vendor_step",
            "implied_step",
            "next_order",
            "delta_before_costs_usd",
        ],
    )


def cash_exchanges(bars):
    """Valeur indicatrice au dernier cours du repreneur le même jour. Droit conditionnel CELG isolé."""
    rows = []
    for date, symbol, buyer, cash, shares in MERGERS:
        price = bars.loc[(symbol, date), "close"]
        value = cash + shares * bars.loc[(buyer, date), "close"]
        rows.append((date, symbol, buyer, price, value, value / price - 1))
    return pd.DataFrame(
        rows,
        columns=["date", "symbol", "buyer", "last_close", "offer_without_cvr", "return_without_cvr"],
    )


def main():
    orders = read("executions.csv.gz")
    attribution = read("attribution.csv")
    accounts = read("accounts.csv").query('spec=="central"').set_index(["period", "portfolio"])
    bars = event_prices()
    outputs = {
        "execution_summary": diagnostics(orders, attribution),
        "concentration": concentration(attribution, accounts.final_usd),
        "etfs": passive_etfs(accounts.final_usd),
        "spy_window": spy_window(read("scores.csv.gz"), bars),
        "distributions": rights(bars, orders[orders.spec.eq("central")]),
        "exchanges": cash_exchanges(bars),
    }
    CHECKS.mkdir(exist_ok=True)
    for name, result in outputs.items():
        result.to_csv(CHECKS / f"{name}.csv", index=False, float_format="%.12g")
        print(name, len(result))


if __name__ == "__main__":
    main()
