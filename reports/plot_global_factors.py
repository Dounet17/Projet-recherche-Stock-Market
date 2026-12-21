"""Figure des H34 et H35 à partir des trajectoires archivées, sans reprise de la simulation."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.ticker import FuncFormatter

WORK = Path(__file__).resolve().parent / "lab_2026-11/global_factors"
INK, MUTED = "#12273c", "#40566c"
GREEN, BLUE, GREY, RED = "#007360", "#6654b7", "#62768a", "#b4412f"


def main():
    monthly = pd.read_csv(WORK / "results/monthly.csv", parse_dates=["month"])
    rolling = pd.read_csv(WORK / "results/rolling_5y.csv", parse_dates=["end_month"])
    fig, grid = plt.subplots(2, 2, figsize=(13.5, 9.0), dpi=150)
    fig.subplots_adjust(left=0.075, right=0.975, top=0.78, bottom=0.12, wspace=0.21, hspace=0.68)
    fig.text(0.035, 0.944, "Une avance à long terme peut cacher des années de retard",
             color=INK, fontsize=22, weight="bold")
    fig.text(0.035, 0.903, "Portefeuilles théoriques de French   /   Janvier 1991 – décembre 2024   /   Frais centraux inclus",
             color=MUTED, fontsize=12)
    fig.text(0.035, 0.856, "Capital accumulé depuis 1991, en écart relatif au marché local",
             color=INK, fontsize=13, weight="bold")
    series = (("H34", "H34 fixe", GREEN, "-"), ("H35", "H35 adaptative", BLUE, "-"),
              ("passive", "Panier passif", GREY, "--"))
    fig.legend(handles=[Line2D([], [], lw=2.2, color=color, ls=style, label=label)
                        for _, label, color, style in series], loc="center right",
               bbox_to_anchor=(0.983, 0.861), ncol=3, handlelength=2.1, columnspacing=1.5,
               frameon=False, labelcolor=INK, fontsize=10)
    fig.text(0.035, 0.451, "Sur cinq ans, H34 a-t-elle dépassé les deux placements passifs ?",
             color=INK, fontsize=13, weight="bold")
    fig.text(0.035, 0.422, "Écart au meilleur des deux témoins sur chaque fenêtre. En rouge, H34 est derrière au moins un témoin.",
             color=MUTED, fontsize=10.5)
    for col, (region, name) in enumerate((("us", "États-Unis"), ("ex_us", "Pays développés hors États-Unis"))):
        a, b = grid[:, col]
        m = monthly[monthly.region == region]
        w = rolling[rolling.region == region]
        for key, _, color, style in series:
            a.plot(m.month, m[key] / m.market - 1, color=color, ls=style, lw=1.65 if key == "H34" else 1.3)
        a.set_title(name, loc="left", fontsize=12, weight="bold", color=INK, pad=10)
        a.set_yticks([0, 0.5, 1, 1.5, 2, 2.5])
        a.set_ylim(-0.2, 2.56)
        gap = (w.H34 / w[["market", "passive"]].max(axis=1) - 1).to_numpy()
        positive = gap > 0
        b.fill_between(w.end_month, 0, np.maximum(gap, 0), color=GREEN, alpha=0.22, linewidth=0)
        b.fill_between(w.end_month, 0, np.minimum(gap, 0), color=RED, alpha=0.24, linewidth=0)
        b.plot(w.end_month, np.maximum(gap, 0), color=GREEN, lw=1.4)
        b.plot(w.end_month, np.minimum(gap, 0), color=RED, lw=1.4)
        b.set_title(f"{name}   ·   {positive.sum()} / {len(w)}   ({100 * positive.mean():.0f} %)",
                    loc="left", fontsize=11, weight="bold", color=INK, pad=10)
        b.set_yticks([-0.4, -0.2, 0, 0.2, 0.4])
        b.set_ylim(-0.42, 0.45)
        for ax, start in ((a, "1991-01-01"), (b, "1995-12-01")):
            ax.set_xlim(pd.Timestamp(start), pd.Timestamp("2024-12-31"))
            ax.set_xticks(pd.to_datetime([f"{y}-01-01" for y in range(1992 if ax is a else 1996, 2025, 4)]))
            ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
            ax.yaxis.set_major_formatter(FuncFormatter(lambda value, _: f"{value * 100:.0f} %"))
            ax.grid(axis="y", color="#dce4ec", linewidth=0.8)
            ax.axhline(0, color=MUTED, linewidth=0.85)
            ax.set_axisbelow(True)
            ax.spines[:].set_visible(False)
            ax.tick_params(length=0, pad=6, labelsize=9.5, colors=MUTED)
    fig.text(0.035, 0.049, "Lecture   +100 % signifie deux fois le capital du témoin. Les fenêtres de cinq ans sont datées de leur fin et se chevauchent.",
             color=MUTED, fontsize=10.5)
    fig.savefig(WORK / "performance.png", facecolor="white", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    main()
