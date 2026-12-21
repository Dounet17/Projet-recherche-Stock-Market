"""Comparaison des écarts de croissance annualisée publiés par pays."""

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D

sys.path.insert(0, str(Path(__file__).resolve().parent))
from style_countries import COUNTRIES

WORK = Path(__file__).resolve().parent / "lab_2026-11/style_checks"
INK = "#152f3b"
MUTED = "#506770"
GREEN = "#00695e"
GOLD = "#b0491b"


def main():
    df = pd.read_csv(WORK / "country.csv")
    if set(df.country) != set(COUNTRIES):
        raise ValueError("Échantillon modifié")
    fig, axes = plt.subplots(1, 2, figsize=(14, 9), dpi=140)
    fig.subplots_adjust(left=0.149, right=0.964, top=0.75, bottom=0.13, wspace=0.55)
    fig.text(
        0.034,
        0.931,
        "La sélection bat le marché dans 34 pays sur la durée totale",
        color=INK,
        fontsize=23,
        weight="bold",
    )
    fig.text(
        0.035,
        0.882,
        "En repartant de 10 000 USD en 2017, elle garde l’avantage dans 25 pays. Les 9 autres figurent à gauche du zéro en orange.",
        color=MUTED,
        fontsize=13.1,
    )
    fig.legend(
        handles=[
            Line2D(
                [],
                [],
                marker="o",
                color=GREEN,
                linewidth=0,
                label="Période totale de chaque étude",
                markersize=9,
            ),
            Line2D(
                [],
                [],
                marker="D",
                color=GOLD,
                linewidth=0,
                label="2017–2024",
                markersize=7,
            ),
        ],
        loc="center left",
        bbox_to_anchor=(0.025, 0.83),
        ncol=2,
        frameon=False,
        fontsize=12,
        labelcolor=INK,
    )
    for ax, db, title in zip(
        axes,
        ("country_styles", "market_transfer"),
        ("18 marchés  ·  1991–2024", "16 autres marchés  ·  2005–2024"),
        strict=True,
    ):
        data = (
            df[df.study == db]
            .pivot(index="country", columns="window", values="delta_cagr_market")
            .sort_values("recent")
            * 100
        )
        y = np.arange(len(data))
        ax.set_title(
            title, loc="left", pad=16, color=INK, fontweight="bold", fontsize=14
        )
        ax.set_xlim(-3.3, 6.32)
        ax.set_xticks(
            np.arange(-3, 7),
            [str(n).replace("-", "−") if n <= 0 else f"+{n}" for n in range(-3, 7)],
        )
        ax.set_ylim(-0.6, len(data) - 0.4)
        ax.set_yticks(y, [COUNTRIES[c] for c in data.index], color=INK)
        ax.tick_params(axis="both", length=0, labelsize=11, pad=7)
        ax.tick_params(axis="x", labelcolor=MUTED)
        ax.set_axisbelow(True)
        ax.grid(axis="x", color="#dce4e5", linewidth=0.75)
        ax.axvspan(-3.3, 0, color="#fff4ec", zorder=-5)
        ax.axvline(0, color="#6b8189", linewidth=1.25, zorder=1)
        ax.hlines(y, data.full, data.recent, color="#b4c6c9", linewidth=2, zorder=2)
        ax.scatter(
            data.full, y, c=GREEN, s=64, edgecolors="white", linewidth=0.7, zorder=3
        )
        ax.scatter(
            data.recent,
            y,
            c=GOLD,
            s=43,
            marker="D",
            edgecolors="white",
            linewidth=0.65,
            zorder=4,
        )
        for spine in ax.spines.values():
            spine.set_visible(False)
    fig.text(
        0.035,
        0.054,
        "Écart au marché local en points de croissance annuelle composée, coûts modélisés déduits. Chaque période repart du capital initial.",
        fontsize=11.2,
        color=INK,
    )
    fig.text(
        0.035,
        0.023,
        "Source, Jensen, Kelly et Pedersen, Global Factor Data (CC BY-NC 4.0). Portefeuilles théoriques. Calculs H42 et H43 du laboratoire.",
        fontsize=10,
        color=MUTED,
    )
    fig.savefig(WORK / "pays.png", facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    main()
