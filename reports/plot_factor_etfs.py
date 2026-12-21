"""Figure H38 à partir des seuls capitaux mensuels archivés."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import FuncFormatter

WORK = Path(__file__).resolve().parent / "lab_2026-11/factor_etfs"
INK, MUTED = "#12273c", "#40566c"
GREEN, BLUE, GREY, RED = "#007360", "#6654b7", "#62768a", "#b4412f"


def dollars(value, _=None):
    return f"{value:+,.0f}".replace(",", " ").replace("-", "−") if value else "0"


def main():
    monthly = pd.read_csv(WORK / "results/monthly.csv")
    fig, grid = plt.subplots(2, 2, figsize=(13.5, 9.0), dpi=150)
    fig.subplots_adjust(left=0.082, right=0.975, top=0.785, bottom=0.125, wspace=0.23, hspace=0.74)
    fig.text(0.035, 0.943, "Le choix des ETF pèse davantage que le rééquilibrage",
             fontsize=22, weight="bold", color=INK)
    fig.text(0.035, 0.901, "Écart en USD entre H38 et chaque témoin  /  10 000 USD début 2018  /  Frais centraux inclus",
             fontsize=12, color=MUTED)
    fig.text(0.035, 0.849, "Face aux indices larges, un retard aux États-Unis et une avance ailleurs",
             fontsize=13.5, weight="bold", color=INK)
    fig.text(0.035, 0.441, "Face aux mêmes ETF conservés, l’écart reste faible",
             fontsize=13.5, weight="bold", color=INK)
    fig.text(0.035, 0.413, "L’échelle verticale est agrandie pour montrer l’effet du rééquilibrage et du réinvestissement des revenus.",
             color=MUTED, fontsize=10.5)
    for col, (region, name, first, second) in enumerate((
        ("us", "États-Unis", "ITOT", "SPY"),
        ("ex_us", "Pays développés hors États-Unis", "IDEV", "IEFA"),
    )):
        upper, lower = grid[:, col]
        sub = monthly[monthly.region == region].reset_index(drop=True)
        dates = pd.PeriodIndex(sub.month, freq="M").to_timestamp("M")
        for ticker, color, style in ((first, BLUE, "-"), (second, GREY, "--")):
            gap = sub.H38 - sub[ticker]
            upper.plot(dates, gap, color=color, ls=style, lw=2,
                       label=f"{ticker}   {dollars(gap.iloc[-1])} USD")
        upper.set_title(name, loc="left", fontsize=11.5, color=INK, weight="bold", pad=10)
        upper.legend(loc="lower left" if col == 0 else "lower right",
                     frameon=True, framealpha=1, facecolor="white", edgecolor="none",
                     fontsize=10, labelcolor=INK, handlelength=2.4)
        upper.set_ylim(-4180, 1590)
        upper.set_yticks(range(-4000, 1001, 1000))
        gap = (sub.H38 - sub.hold).to_numpy()
        for values, color in ((np.maximum(gap, 0), GREEN), (np.minimum(gap, 0), RED)):
            lower.fill_between(dates, 0, values, color=color, alpha=0.2, linewidth=0)
            lower.plot(dates, values, color=color, lw=1.5)
        lower.set_title(f"{name}   ·   {dollars(gap[-1])} USD", loc="left", fontsize=11.5,
                        color=INK, weight="bold", pad=10)
        lower.set_ylim(-191, 139)
        lower.set_yticks(range(-150, 101, 50))
        for ax in (upper, lower):
            ax.set_xlim(pd.Timestamp("2018-01-01"), pd.Timestamp("2024-12-31"))
            ax.set_xticks(pd.to_datetime([f"{y}-07-01" for y in range(2018, 2025)]))
            ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
            ax.yaxis.set_major_formatter(FuncFormatter(dollars))
            ax.grid(axis="y", color="#dce4ec", linewidth=0.8)
            ax.axhline(0, color=MUTED, linewidth=0.85)
            ax.set_axisbelow(True)
            ax.spines[:].set_visible(False)
            ax.tick_params(length=0, pad=6, labelsize=9.5, colors=MUTED)
    fig.text(0.035, 0.047,
             "Au-dessus de zéro, H38 devance son témoin. Les montants sont ceux du 31 décembre 2024, après liquidation.",
             color=MUTED, fontsize=10.5)
    fig.savefig(WORK / "performance.png", facecolor="white", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    main()
