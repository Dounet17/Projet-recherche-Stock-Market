"""Attribuer l'écart H51 / S&P 500 TR sur les seuls journaux déjà publiés.

Toutes les composantes sont valorisées à l'échéance par la progression de
l'indice. La somme jusqu'à chaque date reconstitue exactement l'écart ce jour-là,
rapporté à une unité d'indice. Aucune opération n'est retirée ou ajoutée.
"""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

LAB = Path(__file__).resolve().parent / "lab_2026-11"
ARCH = LAB / "retail/results"
DEST = LAB / "controle_2026-12-21/rotations"
FILES = ("daily.csv.gz", "accounts.csv", "orders.csv")


def checked_inputs():
    manifest = json.loads((ARCH / "manifest.json").read_text())["outputs"]
    for name in FILES:
        if hashlib.sha256((ARCH / name).read_bytes()).hexdigest() != manifest[name]:
            raise ValueError(f"Archive modifiée {name}")
    daily, totals, trades = [
        pd.read_csv(ARCH / f, keep_default_na=False) for f in FILES
    ]
    if set(daily.case) != set(totals.case) or not totals.case.is_unique:
        raise ValueError("Cas dupliqué ou absent")
    for case in totals.case:
        day = daily.loc[daily.case.eq(case)].set_index("date")
        total = totals.loc[totals.case.eq(case)].iloc[0]
        orders = trades[
            trades.case.eq("base" if case == "no_income" else case)
        ].set_index("date")
        if (
            len(day) != 1762
            or day.index[0] != "2017-12-29"
            or day.index[-1] != "2024-12-31"
        ):
            raise ValueError("Période inattendue")
        np.testing.assert_array_equal(
            day.fees, orders.fee.reindex(day.index, fill_value=0).cumsum()
        )
        np.testing.assert_array_equal(
            day.cash, 1_000_000 + orders.flow.reindex(day.index, fill_value=0).cumsum()
        )
        np.testing.assert_array_equal(day.income, day.distribution.cumsum())
        np.testing.assert_allclose(
            [day.net.iloc[-1] / 100, day.benchmark.iloc[-1]],
            [total.net, total["index"]],
            rtol=0,
            atol=1.0e-9,
        )
        yield case, day


def parts(day):
    """Effet en USD de la dernière date. Les entrées monétaires sont en centimes."""
    if not day.index.is_unique or not day.index.is_monotonic_increasing:
        raise ValueError("Chronologie")
    price = day.benchmark.astype(float)
    if (
        not (np.isfinite(price) & (price > 0)).all()
        or day.net.iloc[0] != 100 * price.iloc[0]
    ):
        raise ValueError("Référence manquante ou mise différente")
    value = (day.shares * day.mark + 50) // 100
    np.testing.assert_array_equal(day.net, day.cash + day.income + value)
    np.testing.assert_array_equal(value.gt(0), day.symbol.ne(""))
    ret = price.pct_change().fillna(0)
    # Début d'intervalle. La vente à la clôture inclut le mouvement du jour.
    exposure = value.shift(1, fill_value=0) / 100
    liquid = day.cash.shift(1, fill_value=0) / 100
    dividends = day.income.shift(1, fill_value=0) / 100
    symbol = day.symbol.shift(1, fill_value="").replace({"FB": "META"})
    fee = day.fees.diff().fillna(0) / 100
    if fee.min() < 0:
        raise ValueError("Frais négatifs")
    pnl = day.net.diff().fillna(0) / 100 + fee
    # Une ouverture ou une sortie à la clôture ne crée aucun profit mécanique.
    if not pnl[exposure.eq(0)].eq(0).all():
        raise ValueError("Variation du compte entièrement en espèces")
    raw = pd.DataFrame(
        {
            "titres": pnl - exposure * ret,
            "en_attente": -(liquid.where(exposure.eq(0), 0) * ret),
            "reliquat": -(liquid.where(exposure.gt(0), 0) * ret),
            "distributions": -dividends * ret,
            "frais": -fee,
        }
    )
    scaled = raw.mul(price.iloc[-1] / price, axis=0)
    # Contrôle des écarts accumulés de chaque jour, par télescopage.
    gap = (day.net / 100 / price - 1) * price.iloc[-1]
    np.testing.assert_allclose(scaled.sum(axis=1).cumsum(), gap, atol=2e-8, rtol=0)
    return scaled, symbol


def tables():
    by_asset = []
    by_year = []
    for case, day in checked_inputs():
        data, names = parts(day)
        assets = data.titres.groupby(names).sum().drop(index="")
        fixed = data.drop(columns="titres").sum()
        joined = pd.concat([assets, fixed])
        expected = day.net.iloc[-1] / 100 - day.benchmark.iloc[-1]
        np.testing.assert_allclose(joined.sum(), expected, atol=2e-8, rtol=0)
        for label, contribution in joined.items():
            n = names.eq(label).sum() if label in assets else ""
            by_asset.append((case, label, n, contribution))
        yearly = data.iloc[1:].groupby(data.index[1:].str[:4]).sum()
        for year, row in yearly.iterrows():
            book = day.loc[: year + "-12-31"]
            end = book.iloc[-1]
            first = day[day.index < year].iloc[-1]
            own = end.net / first.net - 1
            index = end.benchmark / first.benchmark - 1
            # Recalcul de la contribution annuelle directement aux deux bornes.
            unit = (end.net / end.benchmark - first.net / first.benchmark) / 100
            np.testing.assert_allclose(
                row.sum(), unit * day.benchmark.iloc[-1], atol=2e-8, rtol=0
            )
            by_year.append(
                (case, year, own, index, end.net / 100, end.benchmark, row.sum())
            )
        if case in {"base", "delay", "spy"}:
            lag = day.net / 100 - day.benchmark
            relative = day.net / 100 / day.benchmark
            bottom = day.net / day.net.cummax() - 1
            trough = bottom.idxmin()
            peak = day.net.loc[:trough].idxmax()
            recovered = day.loc[trough:][day.net.loc[trough:] >= day.net.at[peak]]
            print(
                case,
                "Écart au terme",
                expected,
                "Derrière",
                lag.lt(0).sum(),
                "dernière",
                lag[lag.lt(0)].index[-1],
            )
            print(
                "Retard maximal",
                lag.min(),
                lag.idxmin(),
                "relatif",
                relative.min() - 1,
                relative.idxmin(),
            )
            print(
                "Baisse",
                bottom.min(),
                peak,
                trough,
                "rattrapée",
                recovered.index[0] if len(recovered) else "après la période ou jamais",
            )
            print(
                "Écart final / plus haut",
                day.net.iloc[-1] / day.net.max() - 1,
                day.net.idxmax(),
            )
            print(joined.sort_values(ascending=False).round(2).to_string())
            print(yearly.sum(axis=1).round(2).to_string())
    return {
        "attribution_h51.csv": pd.DataFrame(
            by_asset, columns=["cas", "poste", "intervalles", "contribution_usd"]
        ),
        "annees_h51.csv": pd.DataFrame(
            by_year,
            columns=[
                "cas",
                "annee",
                "taux_compte",
                "taux_indice",
                "capital",
                "indice",
                "contribution_usd",
            ],
        ),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--publier",
        action="store_true",
        help="Archiver les deux tables une seule fois.",
    )
    args = parser.parse_args()
    outputs = tables()
    if args.publier:
        DEST.mkdir(exist_ok=True, parents=True)
        if any((DEST / name).exists() for name in outputs):
            raise FileExistsError("Tables déjà publiées")
    for name, output in outputs.items():
        path = DEST / name
        if args.publier:
            output.to_csv(path, index=False, float_format="%.8f")
        else:
            saved = pd.read_csv(
                path, keep_default_na=False, dtype={"annee": str, "intervalles": str}
            )
            if "intervalles" in output:
                output["intervalles"] = output.intervalles.astype(str)
            pd.testing.assert_frame_equal(
                output, saved, rtol=0, atol=5.1e-9, check_dtype=False
            )


if __name__ == "__main__":
    main()
