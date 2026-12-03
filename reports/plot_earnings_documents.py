"""Reproduire la figure de H26 à partir des deux petites tables de résultats."""

from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

RESULTS = Path(__file__).resolve().parent / "lab_2026-11" / "earnings_documents"
BLUE = "#185671"
ORANGE = "#ad4e20"


def french(value, decimals=1):
    return f"{value:.{decimals}f}".replace(".", ",")


def main():
    differences = pd.read_csv(RESULTS / "comparisons.csv").set_index("control")
    metrics = (
        pd.read_csv(RESULTS / "metrics.csv")
        .query("model == 'document'")
        .set_index("scope")
    )
    fig, (left, right) = plt.subplots(1, 2, figsize=(11, 3.8), layout="constrained")
    fig.get_layout_engine().set(w_pad=0.16, h_pad=0.15, wspace=0.10)
    for ax in (left, right):
        ax.spines[["top", "right", "left"]].set_visible(False)
        ax.tick_params(axis="y", length=0, pad=6)
        ax.grid(axis="x", color="#e2e8eb", linewidth=0.8)
        ax.set_axisbelow(True)
    order = ["prior", "numbers", "headline"]
    intervals = differences.loc[order]
    gain = -1000 * intervals.delta_brier.to_numpy()
    low, high = -1000 * intervals.high95.to_numpy(), -1000 * intervals.low95.to_numpy()
    y = np.arange(len(order))[::-1]
    left.axvline(0, color="#65777e", lw=1.1)
    left.errorbar(
        gain, y, xerr=[gain - low, high - gain], fmt="o", color=BLUE, lw=2, capsize=4
    )
    left.set(
        yticks=y,
        yticklabels=["Fréquence\nhistorique", "Chiffres", "Titre et chiffres"],
        ylim=(-0.7, 2.7),
    )
    left.set_xlabel(
        "Brier du témoin moins Brier du communiqué\n(millièmes de point, IC à 95 %)"
    )
    left.set_title("Gain du communiqué face aux témoins", fontsize=12, loc="left")
    groups = [
        "all",
        "spy_below_prior_sma200",
        "spy_falls_over_horizon",
        "spy_flat_or_rises_over_horizon",
    ]
    subset = metrics.loc[groups]
    labels = [
        "Toutes les annonces",
        "SPY sous sa moyenne\nà l’entrée",
        "SPY baisse ensuite",
        "SPY stable ou monte\nensuite",
    ]
    y = np.arange(len(groups))[::-1]
    predicted = subset.mean_probability.to_numpy() * 100
    actual = subset.drop_rate.to_numpy() * 100
    right.hlines(
        y,
        np.minimum(predicted, actual),
        np.maximum(predicted, actual),
        color="#b4c3c6",
        lw=2,
    )
    right.scatter(predicted, y, s=48, marker="o", color=BLUE, label="Prévue", zorder=3)
    right.scatter(actual, y, s=52, marker="D", color=ORANGE, label="Observée", zorder=3)
    right.set(
        yticks=y,
        yticklabels=labels,
        xlim=(23, 66),
        ylim=(-0.6, 3.7),
        xticks=[25, 35, 45, 55, 65],
    )
    right.xaxis.set_major_formatter(FuncFormatter(lambda x, _: f"{x:.0f} %"))
    right.set_xlabel("Proportion d’actions en baisse sur cinq séances")
    right.set_title("Baisses prévues et observées", fontsize=12, loc="left")
    right.legend(
        loc="upper left",
        bbox_to_anchor=(0, 1.0),
        frameon=False,
        ncol=2,
        fontsize=9,
        borderpad=0,
    )
    left.xaxis.set_major_formatter(FuncFormatter(lambda x, _: french(x)))
    fig.savefig(RESULTS / "comparaison_h26.png", dpi=180, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    main()
