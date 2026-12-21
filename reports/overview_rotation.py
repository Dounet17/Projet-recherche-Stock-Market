"""Calendrier H03 de l'essai exploratoire megacap_top1_mom, de 2018 à 2024.

À la clôture de la première séance du mois, classer les sept titres selon
la progression de leur clôture ajustée sur 126 séances. Le premier reçoit
100 % si sa progression est positive et son cours dépasse sa moyenne mobile
sur 200 séances. Sinon le compte reste en espèces. Les ex aequo suivent
l'ordre de price_lab.MEGACAPS. L'ordre prend effet à l'ouverture suivante.

Le compte de 10 000 USD reprend le choix de décembre 2017 le 2 janvier 2018.
Les 84 soldes proviennent des rendements nets archivés, à 5 pb par côté et
liquidation comprise le 31 décembre 2024. Le choix attaché au mois peut donc
différer de l'action détenue au début de celui-ci. Les deux colonnes de
variation du leader sont en fractions, avec 0,10 pour 10 %.

Depuis la racine, lancer « venv/bin/python -IB reports/overview_rotation.py »
pour produire le CSV ou ajouter --verify pour le contrôler sans l'écrire.
"""

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
import lab
import price_lab

NAME = "megacap_top1_mom"
LAB = HERE / "lab_2026-11"
ARCHIVE = LAB / "trials" / "claude" / f"{NAME}.parquet"
DEST = LAB / "price/megacap_top1_positions.csv"
START, END = "2018-01-02", "2024-12-31"


def _symbols(weights):
    """Un symbole unique, y compris pour les mois où aucun titre ne passe les filtres."""
    values = weights.to_numpy()
    if not np.isin(values, [0.0, 1.0]).all() or (values.sum(axis=1) > 1).any():
        raise ValueError("Le portefeuille doit détenir une action ou rester en espèces")
    return weights.idxmax(axis=1).where(weights.sum(axis=1).eq(1), "CASH")


def calendar() -> pd.DataFrame:
    archived = pd.read_parquet(ARCHIVE, columns=["return"])["return"]
    panel = lab.load_panel(symbols=list(price_lab.MEGACAPS), end=END)
    dates = panel.dates
    sessions = dates[dates >= START]
    if (
        len(sessions) != 1761
        or sessions[0] != pd.Timestamp(START)
        or sessions[-1] != pd.Timestamp(END)
    ):
        raise ValueError("Calendrier de développement inattendu")
    if not archived.index.equals(sessions[:-1]) or not np.isfinite(archived).all():
        raise ValueError(
            "Les 1 760 intervalles ne correspondent pas aux séances archivées"
        )

    # Une seule réplique de la règle d'origine, pour identifier et vérifier les positions.
    target = price_lab.ROTATIONS[NAME](panel)
    result = lab.backtest(target, panel, start=START, end=END, cost_bps=5.0)
    pd.testing.assert_series_equal(
        archived, result.returns, check_exact=False, rtol=0, atol=1e-14
    )
    applied = target.ffill().shift(1).loc[archived.index]
    np.testing.assert_allclose(result.weights, applied, rtol=0, atol=1e-14)
    held = _symbols(applied)

    # Reporter le rendement de l'ouverture t à sa réalisation à l'ouverture t+1.
    wealth = 10_000 * (1 + archived).cumprod()
    wealth.index = sessions[1:]
    ledger = pd.read_csv(LAB / "ledger_claude.csv", index_col="name")
    np.testing.assert_allclose(
        wealth.iloc[-1], ledger.at[NAME, "final_capital"], rtol=0, atol=1e-6
    )
    month_ends = sessions[~sessions.to_period("M").duplicated(keep="last")]

    # Inclure le signal antérieur pour contrôler le titre détenu avant chaque ordre.
    history = dates[dates >= "2017-12-01"]
    first_days = history[~history.to_period("M").duplicated()]
    orders = target.loc[history].dropna(how="all")
    if (
        len(first_days) != 85
        or not orders.index.equals(first_days)
        or len(month_ends) != 84
    ):
        raise ValueError(
            "Une décision est absente ou hors de la première séance du mois"
        )
    previous, signals = first_days[:-1], first_days[1:]
    executions = dates[dates.get_indexer(signals) + 1]
    choices = _symbols(orders)
    np.testing.assert_array_equal(held.loc[signals], choices.loc[previous])
    np.testing.assert_array_equal(held.loc[executions], choices.loc[signals])

    # Documenter le premier du classement, y compris lorsque le filtre le rejette.
    close = panel.close.loc[:, list(price_lab.MEGACAPS)]
    score = (close / close.shift(126) - 1).loc[signals]
    gap = (close / close.rolling(200).mean() - 1).loc[signals]
    if not np.isfinite(score).all().all() or not np.isfinite(gap).all().all():
        raise ValueError("Historique incomplet pour départager les sept sociétés")
    leader = score.idxmax(axis=1)
    momentum = score.max(axis=1)
    distance = pd.Series(
        [gap.at[day, symbol] for day, symbol in leader.items()], index=signals
    )
    filtered = leader.where((momentum > 0) & (distance > 0), "CASH")
    np.testing.assert_array_equal(filtered, choices.loc[signals])
    return pd.DataFrame(
        {
            "month": signals.strftime("%Y-%m"),
            "signal": signals,
            "execution": executions,
            "symbol": choices.loc[signals].to_numpy(),
            "capital": wealth.loc[month_ends].map("{:.2f}".format).to_numpy(),
            "opening_symbol": held.loc[signals].to_numpy(),
            "prior_signal": previous,
            "leader": leader.to_numpy(),
            "momentum_126": momentum.to_numpy(),
            "gap_sma200": distance.to_numpy(),
            "realized_at": month_ends,
        }
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--verify",
        action="store_true",
        help="Contrôler le CSV existant sans le modifier",
    )
    args = parser.parse_args()
    frame = calendar()
    content = frame.to_csv(
        index=False, date_format="%Y-%m-%d", float_format="%.10f"
    ).encode("utf-8")
    if args.verify:
        if DEST.read_bytes() != content:
            raise ValueError(f"{DEST.name} ne correspond pas à la rotation archivée")
    else:
        DEST.write_bytes(content)
    print(
        f"1 760 rendements vérifiés, {len(frame)} décisions, solde final de {frame.capital.iloc[-1]} USD"
    )


if __name__ == "__main__":
    main()
