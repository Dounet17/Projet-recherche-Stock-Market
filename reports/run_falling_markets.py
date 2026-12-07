"""Étude rétrospective des baisses, à partir des trajectoires publiées du laboratoire.

Par défaut, reproduit les tableaux et la figure depuis les deux fichiers quotidiens joints.
--extract reconstruit ces fichiers depuis les caches du projet et rapproche les capitaux des rapports.
"""

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import lab
from falling_markets import describe_period, prior_below_average
from per_stock import Simulator, equal_weight_returns
from universe_data import load_universe

OUT = lab.LAB_DIR / "falling_markets"
SAMPLES = {"2018_2024": (lab.DEV_START, lab.DEV_END), "2025_2026": (lab.HOLDOUT_START, lab.HOLDOUT_END)}
# Identifiants dans les journaux d'origine, variante centrale à liquidités non rémunérées.
UNIVERSE = {
    "sma200": "step3_sma200_by_stock", "bollinger": "step4_bollinger_by_stock",
    "rsi2": "step4_rsi2_by_stock", "momentum": "test_a_momentum__lookback=252__top=50",
    "low_pe": "test_b_low_pe__liquid=1000__min_pe=3.0__top=50",
    "eps_growth": "pe_eps_growth_top100_quarterly", "eps_sector": "pe_eps_growth_sector_ep_top100_quarterly",
    "liquid500": "control_liquid_equal_weight__top=500", "ml_rank": "step5_ml_rank__top=50",
    "analysts": "analyst_upgrades_hold20",
}
LAB_RULES = {"rotation": "megacap_top3_mom", "filter_qqq": "TSLA__market_filter_qqq",
             "vol_target": "TSLA__vol_target_30", "megacap_equal": "megacap_equal"}
H03 = {"rotation": "megacap_equal", "filter_qqq": "TSLA", "vol_target": "TSLA", "news_exit": "TSLA"}
REFERENCES = {"sma200": "cohort_hold", "bollinger": "cohort_hold", "rsi2": "cohort_hold",
              "momentum": "liquid500", "low_pe": "liquid500", "eps_growth": "eligible_eps",
              "eps_sector": "eligible_sector", "ml_rank": "liquid500", "analysts": "SPY", **H03}
VALIDATION = {"rotation": "megacap_top3_mom", "filter_qqq": "tsla_filter_qqq_200",
              "vol_target": "tsla_vol_target_30", "news_exit": "news_finbert_exit_5"}


def check_capital(returns, expected):
    np.testing.assert_allclose(10_000 * (1 + returns).prod(skipna=False), expected, rtol=1e-8)


def trial(owner, name, ledger):
    path = lab.LAB_DIR / "trials" / owner / f"{name}.parquet"
    r = pd.read_parquet(path)["return"]
    check_capital(r, ledger.loc[name, "final_capital"])
    return r


def cohort_benchmarks():
    # Même cohorte pour les trois règles. Vérifier les identités avant de partager le témoin.
    ids = []
    for key in ("sma200", "bollinger", "rsi2"):
        path = ROOT / "data" / "per_stock" / f"{UNIVERSE[key]}.parquet"
        cohort = pd.read_parquet(path, columns=["security_id"], filters=[
            ("horizon", "=", -1), ("start", "=", pd.Timestamp(lab.DEV_START))])
        ids.append(sorted(cohort.security_id))
    if not ids[0] == ids[1] == ids[2]:
        raise ValueError("Les cohortes diffèrent entre règles techniques")
    sec = pd.read_parquet(ROOT / "data/universe_clean/securities_dev.parquet").set_index("security_id")
    market = load_universe(symbols=sec.loc[ids[0], "symbol"].unique())
    dates = market.data.dates
    start, end = dates.get_loc(lab.DEV_START), dates.get_loc(lab.DEV_END)
    sim = Simulator(pd.DataFrame(1.0, index=dates, columns=market.data.close.columns), market)
    cols = sim.columns.get_indexer(ids[0])
    if (cols < 0).any():
        raise ValueError("Titre de la cohorte absent")
    wealth, _, _ = sim.paths(start, end, cols, always_invested=True)
    r = equal_weight_returns(wealth, dates[start:end])
    published = json.loads((lab.LAB_DIR / "per_stock/step3_sma200_by_stock_january2018.json").read_text())
    check_capital(r, published["all"]["buy_hold"]["final_capital"])
    series = {"cohort_hold": r}
    for ticker in ("SPY", "QQQ"):
        weights = lab.buy_hold_weights(market.benchmarks, ticker)
        series[ticker] = lab.backtest(weights, market.benchmarks, exits=pd.Series(dtype=float)).returns
    check_capital(series["SPY"], published["all"]["spy"]["final_capital"])
    return series


def earnings_controls():
    import run_pe_eps_study as pe

    market, original = pe.study_market()
    del original
    funcs = pe.strategies(pe.load_sectors())
    published = json.loads((pe.OUT / "summary.json").read_text())["portfolios"]
    out = {}
    for key, name in (("eligible_eps", "control_E1"), ("eligible_sector", "control_E2")):
        weights = funcs[name](market.data)
        r = lab.backtest(weights, market.data, cost_bps=market.data.cost_bps, exits=market.exits["base"]).returns
        check_capital(r, published[name]["final_capital"])
        out[key] = r
    return out


def development_returns():
    series = {}
    for owner, names in (("universe", UNIVERSE), ("claude", LAB_RULES),
                         ("codex", {"news_exit": "news_finbert_exit_5__5bps__zero"})):
        ledger = pd.read_csv(lab.LAB_DIR / f"ledger_{owner}.csv").set_index("name")
        for key, name in names.items():
            series[key] = trial(owner, name, ledger)
    series.update(cohort_benchmarks())
    series.update(earnings_controls())
    panel = lab.load_panel(symbols=["TSLA"])
    series["TSLA"] = lab.backtest(lab.buy_hold_weights(panel, "TSLA"), panel).returns
    return pd.DataFrame(series)


def validation_returns():
    folder = lab.LAB_DIR / "validation"
    df = pd.read_csv(folder / "daily_returns.csv", index_col="date", parse_dates=True)
    published = json.loads((folder / "validation_results.json").read_text())
    for col in df:
        if col.startswith("bh_"):
            expected = published["references"][col[3:]]["5"]
        else:
            expected = published["strategies"][col]["costs"]["5"]
        check_capital(df[col], expected["final_capital"])
    return df.rename(columns={v: k for k, v in VALIDATION.items()}).rename(columns=lambda c: c.removeprefix("bh_"))


def extract():
    quotes = pd.read_parquet(lab.DATA_FILE, columns=["date", "open", "close"], filters=[
        ("symbol", "=", "SPY"), ("date", "<=", pd.Timestamp(lab.HOLDOUT_END))]).set_index("date").sort_index()
    weak = prior_below_average(quotes.close)
    for sample, (start, end) in SAMPLES.items():
        returns = development_returns() if sample == "2018_2024" else validation_returns()
        prices = quotes.open.loc[start:end]
        if not returns.index.equals(prices.index[:-1]) or returns.isna().any().any():
            raise ValueError(f"{sample} : rendements incomplets ou dates décalées")
        daily = returns.assign(end_date=prices.index[1:], spy_open=prices.iloc[:-1].to_numpy(),
                               spy_next_open=prices.iloc[1:].to_numpy(), below_ma200=weak.loc[returns.index])
        daily.to_csv(OUT / f"daily_{sample}.csv.gz", index_label="date", compression={"method": "gzip", "mtime": 0})


def plot_episodes(rows):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import PercentFormatter

    episodes = rows[rows.window.str.startswith("episode_") & (rows["sample"] == "2018_2024")]
    sma = episodes[episodes.strategy == "sma200"]
    if sma.empty:
        raise ValueError("Aucun épisode avec la moyenne mobile pour la figure")
    fig, ax = plt.subplots(figsize=(8.5, 4), layout="constrained")
    x = np.arange(len(sma))
    for offset, column, color, label in [(-0.25, "spy_return", "#49596a", "SPY"),
                                          (0, "reference_return", "#ba7945", "Mêmes actions conservées"),
                                          (0.25, "net_return", "#187469", "Moyenne mobile 200 séances")]:
        ax.bar(x + offset, sma[column], 0.24, label=label, color=color)
    labels = [f"{p:%d/%m/%y}\n→ {t:%d/%m/%y}" for p, t in zip(sma.peak, sma.trough)]
    ax.set_xticks(x, labels)
    ax.axhline(0, color="#333333", lw=0.8)
    ax.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    ax.set_ylabel("Rendement net sur la baisse")
    ax.set_title("Du sommet au creux de SPY, 2018–2024", loc="left")
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, -0.37), ncol=3, frameon=False, fontsize=9)
    ax.spines[["top", "right"]].set_visible(False)
    fig.savefig(OUT / "declines.png", dpi=155)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--extract", action="store_true")
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    if args.extract:
        extract()
    tables = []
    for sample in SAMPLES:
        daily = pd.read_csv(OUT / f"daily_{sample}.csv.gz", index_col="date", parse_dates=["date", "end_date"])
        refs = REFERENCES if sample == "2018_2024" else H03
        tables.append(describe_period(daily, refs, sample))
    rows = pd.concat(tables, ignore_index=True)
    rows.to_csv(OUT / "results.csv", index=False, float_format="%.10g")
    plot_episodes(rows)


if __name__ == "__main__":
    main()
