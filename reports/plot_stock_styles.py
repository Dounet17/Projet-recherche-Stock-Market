"""Représenter les comptes H44 déjà publiés, sans appel au moteur."""

import hashlib
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import FuncFormatter, MaxNLocator

LAB = Path(__file__).resolve().parent / "lab_2026-11/stock_styles"
OUT = LAB / "results"
NAMES = {
    "H44": "H44 · Trois styles",
    "initial": "Panier de départ",
    "SPY": "SPY",
    "QQQ": "QQQ",
    "winners_held": "Gagnants initiaux",
    "mix_held": "H44 initial conservé",
    "monthly": "Panier mensuel",
}
COLORS = {"H44": "#006B63", "initial": "#765098", "SPY": "#344952", "QQQ": "#B8532B"}
TINT = "#C5D0D6"
INK = "#243B48"


def archived(file, **kwargs):
    digest = json.loads((OUT / "manifest.json").read_text())["outputs"][file]
    if hashlib.sha256((OUT / file).read_bytes()).hexdigest() != digest:
        raise ValueError(f"{file} ne correspond plus au manifeste")
    return pd.read_csv(OUT / file, float_precision="round_trip", **kwargs)


def usd(x):
    return f"{x:,.0f}".replace(",", " ")


def draw(paths, result):
    fig, axes = plt.subplots(1, 2, figsize=(13.2, 5.9), gridspec_kw={"width_ratios": [1.52, 1]})
    fig.subplots_adjust(left=0.077, right=0.965, top=0.755, bottom=0.17, wspace=0.50)
    fig.text(
        0.077, 0.91, "Trois styles sur les actions américaines liquides", size=17, weight="bold", color=INK
    )
    fig.text(
        0.077,
        0.855,
        "10 000 USD placés le 2 janvier 2018  ·  Dividendes réinvestis  ·  Frais déduits  ·  Développement",
        size=11,
        color="#425863",
    )
    capital, comparison = axes
    for axis in axes:
        axis.spines[:].set_visible(False)
        axis.set_axisbelow(True)
        axis.tick_params(length=0, pad=6, colors=INK, labelsize=9.5)
        axis.grid(axis="y", color="#E1E5E8", lw=0.8)
    capital.margins(x=0)
    capital.set_title(
        "Capital avec fractions d’action", loc="left", pad=12, color=INK, weight="bold", fontsize=11.5
    )
    capital.yaxis.set_major_locator(MaxNLocator(6))
    capital.yaxis.set_major_formatter(FuncFormatter(lambda x, pos: usd(x)))
    capital.xaxis.set_major_locator(mdates.YearLocator())
    capital.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    capital.set_xlim(pd.Timestamp("2018-01-01"), pd.Timestamp("2024-12-31"))
    for i, (name, color) in enumerate(COLORS.items()):
        capital.plot(
            paths.index,
            paths[name],
            label=NAMES[name],
            lw=1.8 if not i else 1.15,
            color=color,
            zorder=10 - i,
        )
    handles, _ = capital.get_legend_handles_labels()
    leg = capital.legend(
        handles=handles,
        ncol=2,
        loc="upper left",
        frameon=True,
        labelcolor=INK,
        fontsize=9.4,
        framealpha=1,
        edgecolor="none",
        facecolor="white",
    )
    for line in leg.get_lines():
        line.set_linewidth(2.4)

    comparison.set_title(
        "Capital final au 31 décembre 2024", loc="left", pad=12, color=INK, weight="bold", fontsize=11.5
    )
    comparison.grid(False)
    comparison.set_xticks([])
    comparison.set_xlim(0, result.max().max() * 1.25)
    comparison.set_yticks(np.arange(len(NAMES)), list(NAMES.values()))
    comparison.set_ylim(len(NAMES) - 0.49, -0.55)
    for y, name in enumerate(NAMES):
        color = COLORS.get(name, "#526B7C")
        for spec, fill, delta in [("central", color, -0.17), ("whole_targets", TINT, 0.17)]:
            v = result.loc[name, spec]
            comparison.barh(y + delta, v, height=0.26, color=fill)
            comparison.text(
                v + result.max().max() * 0.024,
                y + delta,
                usd(v),
                va="center",
                color=color if delta < 0 else "#425863",
                fontsize=9,
                fontweight="bold" if delta < 0 else "normal",
            )
        label = comparison.get_yticklabels()[y]
        label.set_color(color)
        label.set_weight("bold" if name == "H44" else "normal")
    fig.text(
        0.077,
        0.055,
        "Les références SPY, QQQ et le panier de départ sont conservés sans rééquilibrage.",
        fontsize=9.2,
        color=INK,
    )
    from matplotlib.patches import Patch

    comparison.legend(
        handles=[
            Patch(color="#526B7C", label="Avec fractions"),
            Patch(color=TINT, label="Cibles entières"),
        ],
        loc="upper center",
        bbox_to_anchor=(0.40, -0.075),
        frameon=False,
        ncol=2,
        fontsize=9,
        labelcolor=INK,
    )
    fig.savefig(LAB / "capital_net.png", dpi=155, facecolor="white")
    plt.close(fig)


def main():
    daily = archived(
        "daily.csv.gz",
        usecols=["entry", "realization", "period", "spec", "portfolio", "equity"],
        parse_dates=["entry", "realization"],
    )
    accounts = archived("accounts.csv")
    primary = daily[daily.period.eq("primary") & daily.spec.eq("central")]
    paths = primary.pivot(index="realization", columns="portfolio", values="equity").sort_index()
    paths.loc[primary.entry.min()] = 10_000.0
    paths = paths.sort_index()
    result = accounts[accounts.period.eq("primary")].pivot(
        index="portfolio", columns="spec", values="final_usd"
    )
    result = result.loc[list(NAMES), ["central", "whole_targets"]]
    np.testing.assert_allclose(paths.iloc[-1].reindex(result.index), result.central, rtol=1e-12)
    draw(paths, result)


if __name__ == "__main__":
    main()
