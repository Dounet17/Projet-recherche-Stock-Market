"""Contrôles H44 après publication. Récapituler les ordres et chiffrer deux anomalies locales."""

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_liquid_fusion import diagnostics
from plot_stock_styles import LAB, archived


def check_exchanges(orders, attribution):
    # Pas de nouveau choix de titres. Cours constatés aux deux mêmes fixings du journal.
    prices = (
        pd.read_parquet(
            LAB.parents[2] / "data/night/auction_prices.parquet",
            columns=["symbol", "date", "open_price"],
            filters=[
                ("symbol", "in", ["ARNC", "HWM"]),
                ("date", "in", [pd.Timestamp("2020-04-01"), pd.Timestamp("2020-05-01")]),
            ],
        )
        .pivot(index="date", columns="symbol", values="open_price")
        .sort_index()
    )
    if len(prices) != 2 or not prices.gt(0).all().all():
        raise ValueError("Enchères ARNC/HWM incomplètes")
    enter, leave = prices.iloc[0], prices.iloc[1]
    central = orders.query("period=='primary' and spec=='central'")
    for name in ("H44", "monthly"):
        line = central[
            (central.security_id == "ARNC#0")
            & (central.portfolio == name)
            & (central.execution == "2020-04-01")
        ].iloc[0]
        if line.raw_open != enter.ARNC:
            raise ValueError("Prix ARNC incohérent")
        omitted = 4 * line.prior_usd / enter.ARNC * enter.HWM
        on_equal_notional = line.filled_usd * (leave.HWM / enter.HWM - leave.ARNC / enter.ARNC)
        print(
            name,
            "Droits HWM omis, puis écart sur le même montant en avril",
            round(omitted, 2),
            round(on_equal_notional, 2),
        )
    for name in ("initial", "mix_held"):
        exposure = central[(central.security_id == "WLL#0") & (central.portfolio == name)].filled_usd.item()
        contribution = attribution[
            (attribution.security_id == "WLL#0")
            & (attribution.portfolio == name)
            & attribution.period.eq("primary")
        ].contribution_usd.item()
        print(name, "Règlement final imputé à WLL", round(exposure + contribution, 2))


def main():
    orders = archived("executions.csv.gz")
    attribution = archived("attribution.csv")
    report = diagnostics(orders, attribution)
    report.to_csv(LAB / "ordres.csv", index=False, float_format="%.12g")
    check_exchanges(orders, attribution)


if __name__ == "__main__":
    main()
