"""Reconstitue les droits ARNC et WLL des comptes scellés, sur les cours du développement.

Exécuter avec venv/bin/python reports/check_literature_corporate_actions.py.
Les ordres et les autres titres sont ceux du calcul central. Les CSV corporate_actions_*
constituent un supplément comptable. Les bons WLL sont valorisés séparément car le dépôt
ne contient pas leurs cours OTC.
"""

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
OUT = ROOT / "reports/lab_2026-11/literature_portfolios"
FINAL = pd.Timestamp("2024-12-31")
ARNC_REPORT = "https://www.sec.gov/Archives/edgar/data/4281/000000428120000109/arnc-20200331.htm"
ARNC_TRADING = (
    "https://www.howmet.com/wp-content/uploads/sites/3/2020/03/"
    "Arconic-Inc-Announces-Commencement-of-When-Issued-Trading-of-Arconic-Rolled-Products-Corporation-Common-Stock.pdf"
)
WLL_REPORT = "https://www.sec.gov/Archives/edgar/data/1255474/000125547421000009/wll-20201231x10k.htm"
WLL_RATES = "https://infomemo.theocc.com/infomemos?number=47540"
CHORD_REPORT = "https://www.sec.gov/Archives/edgar/data/1486159/000148615922000041/chrd-20220930.htm"
CLVS_REPORT = "https://www.sec.gov/Archives/edgar/data/1466301/000155837022017027/clvs-20220930x10q.htm"
AMC_REPORT = "https://www.sec.gov/Archives/edgar/data/1411579/000110465924081458/tm2419663d2_424b7.htm"
COMMON, WARRANT_A, WARRANT_B = 0.013355796, 0.0523756707, 0.0261878353


def sealed(filename, **kwargs):
    manifest = json.loads((OUT / "manifest.json").read_text())
    with (OUT / filename).open("rb") as source:
        if hashlib.file_digest(source, "sha256").hexdigest() != manifest["outputs"][filename]:
            raise ValueError(f"Empreinte invalide pour {filename}")
    return pd.read_csv(OUT / filename, float_precision="round_trip", **kwargs)


def bars_for_study():
    symbols = ["ARNC#0", "HWM#0", "WLL#0", "CHRD#0", "AMC#0", "CLVS#0"]
    data = pd.read_parquet(
        DATA / "universe_clean/prices_dev.parquet",
        columns=["security_id", "ts_utc", "open", "close", "adj_close", "volume", "traded"],
        filters=[("security_id", "in", symbols)],
    )
    data["day"] = data.ts_utc.dt.tz_convert("America/New_York").dt.tz_localize(None).dt.normalize()
    data = data[data.traded & data.volume.gt(0) & data.close.gt(0) & data.day.le(FINAL)].copy()
    data["adj_open"] = data.open / data.close * data.adj_close
    data["turnover"] = data.close * data.volume
    dates = pd.DatetimeIndex(pd.read_parquet(DATA / "calendar.parquet", columns=["date"]).date)
    bars = {}
    for symbol, group in data.groupby("security_id"):
        prices = group.set_index("day").reindex(dates)
        volume = prices.turnover.rolling(20, min_periods=20).median().shift()
        prices["cost"] = np.select(
            [volume >= 100e6, volume >= 10e6, volume >= 1e6], [0.0005, 0.0015, 0.0040], default=0.01
        )
        bars[symbol] = prices
    return bars


def account_before(row):
    return row.equity / (1 + row.ret)


def classify_events(jumps, daily, bars):
    notes = {
        "ARNC#0": ("spin_off_parent_leg_missing", ARNC_REPORT),
        "WLL#0": ("predecessor_common_cancelled", WLL_REPORT),
        "CLVS#0": ("observed_move_liquidity_warning", CLVS_REPORT),
        "AMC#0": ("observed_move_high_volume", AMC_REPORT),
    }
    rows = []
    for jump in jumps.itertuples(index=False):
        state = daily.loc[(jump.period, jump.portfolio, jump.entry)]
        prices = bars[jump.security_id]
        before, after = prices.loc[jump.entry], prices.loc[state.realization]
        if not np.isclose(after.adj_open / before.adj_open, jump.factor):
            raise ValueError(f"Cours incompatibles avec le saut scellé pour {jump.security_id}")
        position = account_before(state) * jump.prior_weight
        treatment, source = notes[jump.security_id]
        rows.append(
            {
                "period": jump.period,
                "portfolio": jump.portfolio,
                "security_id": jump.security_id,
                "begin": jump.entry,
                "end": state.realization,
                "prior_weight": jump.prior_weight,
                "prior_position_usd": position,
                "raw_shares_before": position / before.open,
                "before_raw_open": before.open,
                "after_raw_open": after.open,
                "sealed_factor": jump.factor,
                "sealed_move_usd": position * (jump.factor - 1),
                "treatment": treatment,
                "source": source,
            }
        )
    return pd.DataFrame(rows)


def arconic(event, daily, orders, bars):
    old, hwm = bars["ARNC#0"], bars["HWM#0"]
    pre, post = old.loc[event.begin], old.loc[event.end]
    legacy = event.raw_shares_before
    if not np.isclose(event.prior_position_usd * event.sealed_factor, legacy * 0.25 * post.open):
        raise ValueError("La série ARNC ne représente pas exactement le quart d'action enfant")
    total_factor = (0.25 * post.open + hwm.at[event.end, "open"]) / pre.open
    active = event.portfolio != "initial_500"
    if active:
        targets = orders[orders.portfolio.eq(event.portfolio) & orders.decision.gt(event.begin)]
        decision = targets.decision.min()
        target = targets[targets.decision.eq(decision)].set_index("security_id").weight.to_dict()
        if decision != pd.Timestamp("2020-04-03") or target != {"SPY#0": 1.0}:
            raise ValueError("La convergence des deux comptes vers SPY doit être revérifiée")
        sale = daily.loc[(event.period, event.portfolio, decision), "realization"]
    else:
        sale = FINAL
    # La nouvelle ligne HWM est créditée en titres bruts à la distribution.
    # La conversion en unités ajustées conserve les distributions jusqu'à la vente.
    units = legacy * hwm.at[event.end, "open"] / hwm.at[event.end, "adj_open"]
    proceeds = units * hwm.at[sale, "adj_open"] * (1 - hwm.at[sale, "cost"])
    account = daily.loc[(event.period, event.portfolio)]
    risk_measures = {}
    if active:
        order_interval = account.loc[sale]
        if order_interval.blocked or order_interval.delisted or not np.isclose(order_interval.exposure, 1):
            raise ValueError("La mise à l'échelle après le rééquilibrage n'est pas applicable")
        # Le compte et le supplément achètent SPY à l'ouverture du 6 avril.
        # Après ces frais leurs positions évoluent dans le même rapport, ordres ultérieurs inclus.
        sealed_spy_value = account_before(order_interval) - order_interval.fees
        scale = proceeds / 1.0005 / sealed_spy_value
        contribution = scale * account.equity.iloc[-1]
        # La valeur réalisée à l'ouverture du 6 avril précède l'ordre de cette ouverture.
        path = account.set_index("realization")
        corrected = path.equity.copy()
        held = corrected.index[(corrected.index >= event.end) & (corrected.index <= sale)]
        corrected.loc[held] += units * hwm.loc[held, "adj_open"]
        corrected.loc[corrected.index > sale] *= 1 + scale
        predecessor = corrected.shift(1)
        predecessor.iloc[0] = 10000.0
        returns = corrected / predecessor - 1
        for label, marks, changes in (
            ("sealed", path.equity, path.ret),
            ("supplemental", corrected, returns),
        ):
            peak = np.maximum.accumulate(np.r_[10000.0, marks])[1:]
            risk_measures[label + "_max_drawdown"] = (marks / peak - 1).min()
            risk_measures[label + "_prior_weak_mean_bps"] = changes[path.prior_weak_spy].mean() * 10000
    else:
        contribution = proceeds
    return {
        "portfolio": event.portfolio,
        "raw_parent_shares": legacy,
        "child_shares_already_credited": legacy / 4,
        "new_hwm_shares": legacy,
        "corrected_both_legs_open_factor": total_factor,
        "sale": sale,
        "hwm_sale_cost_bps": hwm.at[sale, "cost"] * 10000,
        "hwm_net_sale_usd": proceeds,
        "terminal_hwm_delta_usd": contribution,
        **risk_measures,
        "distribution_source": ARNC_REPORT,
        "regular_way_source": ARNC_TRADING,
    }


def whiting(event, bars):
    old, chord = bars["WLL#0"], bars["CHRD#0"]
    last_whiting = pd.Timestamp("2022-06-30")
    merger = pd.Timestamp("2022-07-01")
    metadata = pd.read_parquet(
        DATA / "universe_clean/securities_dev.parquet",
        columns=["security_id", "exit_return_base"],
        filters=[("security_id", "=", "WLL#0")],
    ).iloc[0]
    recorded = event.prior_position_usd / old.at[event.begin, "adj_open"]
    recorded *= old.at[last_whiting, "adj_close"] * (1 + metadata.exit_return_base)
    legacy = event.raw_shares_before
    new_common = legacy * COMMON
    # Les dividendes de WLL augmentent les actions ordinaires détenues jusqu'à la fusion, sans
    # créer de warrants supplémentaires. La jambe CHRD est conservée jusqu'à la fin du compte.
    new_units = new_common * old.at[event.end, "open"] / old.at[event.end, "adj_open"]
    shares_at_merger = new_units * old.at[last_whiting, "adj_close"] / old.at[last_whiting, "close"]
    if not np.isclose(chord.at[merger, "close"], 109.30):
        raise ValueError("Le prix du successeur diffère de la clôture du dépôt Chord")
    chord_units = shares_at_merger * 0.5774 * chord.at[merger, "close"] / chord.at[merger, "adj_close"]
    stock_cash = shares_at_merger * 6.25 + chord_units * chord.at[FINAL, "adj_open"] * (
        1 - chord.at[FINAL, "cost"]
    )
    # Les deux cours de clôture OTC proviennent du dépôt de Chord. Liquidation estimée à la fusion,
    # avec 100 pb de frais faute de médiane OTC, puis espèces. Les bons seraient convertibles au-delà.
    warrant_cash = legacy * (WARRANT_A * 11.25 + WARRANT_B * 10.50) * (1 - 0.01)
    if legacy * max(COMMON, WARRANT_A, WARRANT_B) >= 0.5:
        raise ValueError("L'hypothèse de droits tous arrondis à zéro doit être réexaminée")
    return {
        "portfolio": event.portfolio,
        "raw_predecessor_shares": legacy,
        "new_common_shares": new_common,
        "new_warrants_a": legacy * WARRANT_A,
        "new_warrants_b": legacy * WARRANT_B,
        "chord_shares_received": shares_at_merger * 0.5774,
        "merger_cash_received": shares_at_merger * 6.25,
        "sealed_wll_cash_at_exit_usd": recorded,
        "fractional_common_and_merger_cash_terminal_usd": stock_cash,
        "illustrative_warrant_net_cash_usd": warrant_cash,
        "whole_holder_terminal_usd": 0.0,
        "emergence_source": WLL_REPORT,
        "ratio_and_rounding_source": WLL_RATES,
        "merger_source": CHORD_REPORT,
    }


def main():
    daily = sealed("daily.csv.gz", parse_dates=["entry", "realization"])
    daily = daily[daily.spec.eq("central")].set_index(["period", "portfolio", "entry"]).sort_index()
    jumps = sealed("price_jumps.csv", parse_dates=["entry"])
    orders = sealed("decisions.csv.gz", parse_dates=["decision"])
    bars = bars_for_study()
    ledger = classify_events(jumps, daily, bars)
    arnc = pd.DataFrame(
        [arconic(e, daily, orders, bars) for e in ledger[ledger.security_id.eq("ARNC#0")].itertuples()]
    )
    wll_rows = ledger[ledger.security_id.eq("WLL#0")]
    if wll_rows.portfolio.tolist() != ["initial_500"] or wll_rows.period.tolist() != ["historical"]:
        raise ValueError("Le rapprochement WLL doit être adapté à ces portefeuilles")
    wll = whiting(next(wll_rows.itertuples()), bars)
    accounts = []
    for row in arnc.itertuples():
        base = daily.loc[("historical", row.portfolio)].equity.iloc[-1]
        cases = {"fractional_parent": 0.0}
        if row.portfolio == "initial_500":
            stock_cash = wll["fractional_common_and_merger_cash_terminal_usd"]
            original = wll["sealed_wll_cash_at_exit_usd"]
            cases = {
                "fractional_warrants_sold_at_merger": stock_cash
                + wll["illustrative_warrant_net_cash_usd"]
                - original,
                "fractional_no_warrant_value": stock_cash - original,
                "wll_rights_rounded_per_holder": -original,
            }
        for case, delta in cases.items():
            accounts.append(
                {
                    "period": "historical",
                    "portfolio": row.portfolio,
                    "scenario": case,
                    "sealed_final_usd": base,
                    "arnc_delta_usd": row.terminal_hwm_delta_usd,
                    "wll_delta_usd": delta,
                    "supplemental_final_usd": base + row.terminal_hwm_delta_usd + delta,
                }
            )
    for name, result in (
        ("events", ledger),
        ("arconic", arnc),
        ("whiting", pd.DataFrame([wll])),
        ("accounts", pd.DataFrame(accounts)),
    ):
        result.to_csv(OUT / f"corporate_actions_{name}.csv", index=False)
    print(pd.DataFrame(accounts).to_string(index=False))


if __name__ == "__main__":
    main()
