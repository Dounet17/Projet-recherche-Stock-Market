"""Reproduire la figure principale et les trois baisses déjà datées à partir des comptes publiés."""

from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter, MultipleLocator

LAB = Path(__file__).resolve().parent / "lab_2026-11"
RESULTS = LAB / "literature_portfolios"
PANELS = (
    ("H27", "Rééquilibrages de fin de mois", "calendar_only", None),
    ("H28", "Actions périphériques du réseau", "sharpe_ten", "initial_50"),
    ("H29", "Faible croissance des actifs", "fresh_filings", "initial_500"),
)
LABELS = {
    "H27": "H27",
    "H28": "H28",
    "H29": "H29",
    "SPY": "SPY conservé",
    "calendar_only": "Calendrier seul",
    "sharpe_ten": "10 meilleurs Sharpe passés",
    "fresh_filings": "Tous les dépôts récents¹",
    "initial_50": "50 titres conservés",
    "initial_500": "500 titres conservés",
}


def chart(daily):
    p = daily[daily.period.eq("primary")]
    balances = p.pivot(index="realization", columns="portfolio", values="equity").sort_index()
    initial = pd.DataFrame(10_000.0, columns=balances.columns, index=[p.entry.min()])
    balances = pd.concat([initial, balances])
    fig, axes = plt.subplots(3, 1, figsize=(9.0, 9.3), sharex=True, sharey=True)
    colors = ("#007668", "#232937", "#a24b16", "#536889")
    styles = ("-", "--", "-.", ":")
    for ax, (model, name, signal_control, basket) in zip(axes, PANELS, strict=True):
        ax.set_title(f"{model} · {name}", loc="left", fontsize=12, weight="bold", pad=6)
        series = [model, "SPY", signal_control] + ([basket] if basket else [])
        for i, key in enumerate(series):
            ax.plot(
                balances.index,
                balances[key],
                label=LABELS[key],
                color=colors[i],
                linestyle=styles[i],
                linewidth=1.6 if i == 0 else 1.15,
                zorder=5 - i,
            )
        ax.grid(axis="y", alpha=0.25)
        ax.spines[["top", "right"]].set_visible(False)
        ax.yaxis.set_major_locator(MultipleLocator(2500))
        ax.yaxis.set_major_formatter(FuncFormatter(lambda x, _: f"{x:,.0f}".replace(",", " ")))
        ax.legend(loc="upper left", frameon=False, ncol=2, fontsize=8.5, handlelength=2.7)
        ax.margins(x=0)
    axes[-1].xaxis.set_major_locator(mdates.MonthLocator(bymonth=[1, 4, 7, 10]))
    axes[-1].xaxis.set_major_formatter(mdates.DateFormatter("%m/%Y"))
    fig.suptitle(
        "Que deviennent 10 000 dollars après les frais de négociation ?",
        x=0.09,
        ha="left",
        fontsize=16,
        weight="bold",
        y=0.975,
    )
    fig.text(
        0.09, 0.944, "Du 3 avril 2023 au 31 décembre 2024 · capital aux ouvertures, en dollars", fontsize=10
    )
    fig.text(
        0.09, 0.025, "¹ Même part investie en actions individuelles que H29 à chaque décision.", fontsize=9
    )
    fig.subplots_adjust(left=0.09, right=0.982, bottom=0.085, top=0.886, hspace=0.37)
    fig.savefig(RESULTS / "capital_net.png", dpi=150, facecolor="white")
    plt.close(fig)


def declines(daily):
    previous = pd.read_csv(LAB / "falling_markets/results.csv", parse_dates=["peak", "trough"])
    episodes = previous[previous["sample"].eq("2018_2024") & previous.window.str.startswith("episode_")]
    episodes = episodes[["peak", "trough", "intervals"]].drop_duplicates().sort_values("peak")
    p = daily[daily.period.eq("historical")]
    rows = []
    for episode in episodes.itertuples(index=False):
        subset = p[p.entry.ge(episode.peak) & p.entry.lt(episode.trough)]
        for model, days in subset.groupby("portfolio"):
            if len(days) != episode.intervals or days.realization.max() != episode.trough:
                raise ValueError(f"Fenêtre de baisse incomplète pour {model}")
            net = np.expm1(np.log1p(days.ret).sum())
            rows.append((episode.peak, episode.trough, len(days), model, net))
    pd.DataFrame(rows, columns=["peak", "trough", "intervals", "portfolio", "net_return"]).to_csv(
        RESULTS / "declines.csv", index=False
    )


if __name__ == "__main__":
    data = pd.read_csv(
        RESULTS / "daily.csv.gz",
        usecols=["period", "spec", "portfolio", "entry", "realization", "equity", "ret"],
        parse_dates=["entry", "realization"],
        float_precision="round_trip",
    )
    central = data[data.spec.eq("central")]
    chart(central)
    declines(central)
