"""Reproduit la figure H32/H33 à partir du compte quotidien publié, sans nouvel essai."""

import hashlib
import json
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter, MaxNLocator

LAB = Path(__file__).resolve().parent / "lab_2026-11/liquid_fusion"
COLORS = {
    "H32": "#006D70",
    "H33": "#AF4318",
    "initial_50": "#5264A9",
    "SPY": "#242F38",
    "trend": "#8C5087",
}
LABELS = {
    "H32": "H32 · Régularité et sommet",
    "H33": "H33 · Annonces",
    "initial_50": "50 titres conservés",
    "SPY": "SPY conservé",
    "trend": "T · Tendance seule",
}
LINES = {"H32": "-", "H33": "-", "initial_50": (0, (5, 2)), "SPY": (0, (2, 1)), "trend": (0, (6, 2, 1, 2))}


def amount(value):
    return f"{value:,.0f}".replace(",", " ")


def draw(daily, destination):
    central = daily.loc[
        daily.period.eq("primary") & daily.spec.eq("central") & daily.portfolio.isin(LABELS)
    ]
    paths = central.pivot(index="realization", columns="portfolio", values="equity").sort_index()
    paths.loc[central.entry.min()] = 10_000.0
    paths = paths.sort_index()
    if paths.isna().any().any():
        raise ValueError("Séries désalignées")
    fig, axes = plt.subplots(2, 1, figsize=(11, 6.7), height_ratios=(2.25, 1), sharex=True)
    fig.subplots_adjust(left=0.087, right=0.83, top=0.81, bottom=0.08, hspace=0.26)
    fig.text(
        0.087,
        0.94,
        "La tendance seule finit devant les deux stratégies combinées",
        fontsize=16,
        color="#1F3039",
        weight="bold",
    )
    fig.text(
        0.087,
        0.894,
        "10 000 USD placés le 2 janvier 2018  ·  Dix actions choisies chaque mois  ·  Frais déduits  ·  Développement",
        fontsize=10.4,
        color="#425863",
    )
    amount_ax, fall_ax = axes
    for axis in axes:
        axis.spines[:].set_visible(False)
        axis.grid(axis="y", color="#DDDDE2", linewidth=0.7)
        axis.set_axisbelow(True)
        axis.tick_params(length=0, pad=6, labelsize=9.5, colors="#384D5A")
        axis.margins(x=0)
        axis.xaxis.set_major_locator(mdates.YearLocator())
        axis.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
        axis.set_xlim(pd.Timestamp("2018-01-01"), pd.Timestamp("2024-12-31"))
    amount_ax.yaxis.set_major_formatter(FuncFormatter(lambda x, _: amount(x)))
    amount_ax.yaxis.set_major_locator(MaxNLocator(6))
    fall_ax.yaxis.set_major_formatter(FuncFormatter(lambda x, _: f"{x:.0f} %"))
    fall_ax.yaxis.set_major_locator(MaxNLocator(4))
    fall_ax.set_title(
        "Perte depuis le dernier sommet", fontsize=11, loc="left", weight="bold", color="#233440"
    )
    for idx, (name, label) in enumerate(LABELS.items()):
        width = 1.65 if idx < 2 else 1.35
        line = {"lw": width, "color": COLORS[name], "ls": LINES[name], "zorder": 10 - idx}
        amount_ax.plot(paths.index, paths[name], label=label, **line)
        loss = 100 * (paths[name] / paths[name].cummax() - 1)
        fall_ax.plot(paths.index, loss, **{**line, "lw": width * 0.72})
    legend = fig.legend(
        *amount_ax.get_legend_handles_labels(),
        loc="upper left",
        bbox_to_anchor=(0.083, 0.875),
        frameon=False,
        ncol=5,
        fontsize=9.4,
        borderaxespad=0,
        handlelength=2.1,
        columnspacing=1.2,
    )
    for line in legend.get_lines():
        line.set_linewidth(2.5)
    final = paths.iloc[-1].sort_values()
    low, high = amount_ax.get_ylim()
    room = (high - low) * 0.088
    marks = np.maximum.accumulate(final.to_numpy() - room * np.arange(len(final))) + room * np.arange(
        len(final)
    )
    marks -= max(0, marks[-1] - high + room * 0.15)
    for (name, value), mark in zip(final.items(), marks, strict=True):
        short = {"initial_50": "50 titres", "trend": "T"}.get(name, name)
        amount_ax.annotate(
            f"{short}   {amount(value)}",
            (paths.index[-1], value),
            xytext=(1.03, mark),
            textcoords=amount_ax.get_yaxis_transform(),
            va="center",
            color=COLORS[name],
            fontsize=10,
            fontweight="bold",
            arrowprops={"arrowstyle": "-", "lw": 0.9, "color": COLORS[name]},
            annotation_clip=False,
        )
    fig.savefig(destination, dpi=155, facecolor="white")
    plt.close(fig)


def main():
    source = LAB / "results/daily.csv.gz"
    manifest = json.loads((LAB / "results/manifest.json").read_text())
    if hashlib.sha256(source.read_bytes()).hexdigest() != manifest["outputs"][source.name]:
        raise ValueError("Trajectoires différentes des résultats publiés")
    data = pd.read_csv(
        source,
        usecols=["period", "spec", "portfolio", "entry", "realization", "equity"],
        parse_dates=["entry", "realization"],
        float_precision="round_trip",
    )
    draw(data, LAB / "capital_net.png")


if __name__ == "__main__":
    main()
