"""Baisses historiques et méthodes de nuit ou à la minute, sur les périodes déjà calculées.

--extract reconstitue les trajectoires centrales de nuit depuis les paniers publiés avec dividendes.
Sans cet argument, seuls les fichiers de résultats publiés dans le dépôt sont lus.
"""

import argparse
import json

import pandas as pd

from run_falling_markets import OUT, check_capital, lab
from falling_markets import peak_to_trough, performance
from index_shocks import portfolio

NIGHT_FILE = OUT / "daily_night_2018_2024.csv.gz"
NIGHT_RULES = ("H21", "H22a", "H22b", "H23")


def extract_night():
    import run_night_study as study

    published = json.loads((study.OUT / "summary_dividendes.json").read_text())
    listing = pd.read_csv(study.OUT / "baskets_top10_dividendes.csv")
    symbols = sorted(set(listing.symbol) | {"TSLA"})
    panel = study.nd.load_panel(
        study.PRICES,
        study.SECURITIES,
        study.AUCTIONS,
        symbols=symbols,
        end=study.END,
        dividends_path=study.DIVIDENDS,
        actions_path=study.ACTIONS,
    )
    dates = panel.close.index
    series = {}
    for key in NIGHT_RULES:
        if key == "H21":
            tsla = panel.securities.index[panel.securities.symbol == "TSLA"]
            if len(tsla) != 1:
                raise ValueError("Identité TSLA ambiguë")
            members = pd.DataFrame(True, index=dates, columns=tsla)
            slots = 1
            published_book = published["titres_seuls"]["TSLA"]["portefeuille"]
        else:
            basket = listing.loc[listing.hypothese == key]
            # Les paniers contiennent les identités historiques exactes de chaque mois d'achat.
            monthly = basket.pivot(index="mois", columns="security_id", values="symbol").notna()
            members = monthly.reindex(dates.strftime("%Y-%m"), fill_value=False).set_axis(dates)
            slots = study.ns.TOP_N
            published_book = published["hypotheses"][key]["portefeuille_top10"]
        cols = members.columns
        cash = panel.cash[cols]
        fees = study.COSTS["central"]
        night = study.ns.night_account(
            panel.open[cols],
            panel.close[cols],
            members,
            panel.exits.base,
            slots=slots,
            buy_cost=fees[0],
            sell_cost=fees[1],
            cash=cash,
        ).returns
        held = study.ns.basket_account(panel.close[cols], members, panel.exits.base, slots, fees[0], cash)
        series[key] = night.loc[study.START : study.END]
        series[f"{key}_basket"] = held.loc[study.START : study.END]
        check_capital(series[key], published_book["nuit_seule"]["central"]["capital_final"])
        check_capital(series[f"{key}_basket"], published_book["panier_conserve"]["capital_final"])
    daily = pd.DataFrame(series)
    spy = pd.read_parquet(
        lab.DATA_FILE,
        columns=["date", "close"],
        filters=[
            ("symbol", "=", "SPY"),
            ("date", ">=", pd.Timestamp(study.START)),
            ("date", "<=", pd.Timestamp(study.END)),
        ],
    )
    daily["spy_close"] = spy.set_index("date").loc[daily.index, "close"]
    daily.to_csv(NIGHT_FILE, index_label="date", compression={"method": "gzip", "mtime": 0})


def night_windows():
    daily = pd.read_csv(NIGHT_FILE, index_col="date", parse_dates=True)
    rows = []
    for peak, trough, _, loss in peak_to_trough(daily.spy_close):
        # Ici la ligne datée t est le rendement ACQUIS à t, et non le rendement jusqu'à t+1.
        part = daily.loc[(daily.index > peak) & (daily.index <= trough)]
        for key in NIGHT_RULES:
            r, dd = performance(part[key])
            ref, _ = performance(part[f"{key}_basket"])
            rows.append(
                dict(
                    peak=peak,
                    trough=trough,
                    intervals=len(part),
                    strategy=key,
                    net_return=r,
                    reference_return=ref,
                    difference_pp=100 * (r - ref),
                    max_drawdown=dd,
                    spy_price_change=loss,
                )
            )
    pd.DataFrame(rows).to_csv(OUT / "night_episodes.csv", index=False, float_format="%.10g")


def shock_windows():
    folder = lab.LAB_DIR / "index_shocks"
    selected = json.loads((folder / "design/selection.json").read_text())
    daily = pd.read_csv(OUT / "daily_2018_2024.csv.gz", index_col="date", parse_dates=["date", "end_date"])
    opens = pd.concat([daily.spy_open, pd.Series([daily.spy_next_open.iloc[-1]], index=[daily.end_date.iloc[-1]])])
    periods = peak_to_trough(opens)
    rows = []
    for phase, first, last in [("design", "2018-01-01", "2021-12-31"), ("validation", "2022-01-01", lab.DEV_END)]:
        keys = [key for key, rule in selected.items() if phase == "design" or rule["passes"]]
        if not keys:
            continue
        dates = opens.loc[first:last].index
        records = pd.read_csv(folder / phase / "trades.csv.gz", parse_dates=["date"])
        for key in keys:
            k, h = selected[key]["k"], selected[key]["h"]
            trades = records[
                (records.hypothesis == key) & (records.k == k) & (records.h == h) & (records.version == "long")
            ]
            equity = portfolio(trades, dates).total
            returns = equity / equity.shift(1, fill_value=10_000) - 1
            for peak, trough, _, loss in periods:
                if peak < dates[0] or trough > dates[-1]:
                    continue
                inside = (trades.date >= peak) & (trades.date < trough)
                r, _ = performance(returns[(dates >= peak) & (dates < trough)])
                rows.append(
                    dict(
                        phase=phase,
                        strategy=key,
                        k=k,
                        h=h,
                        peak=peak,
                        trough=trough,
                        trades=int(inside.sum()),
                        active_days=trades.loc[inside, "date"].nunique(),
                        net_return=r,
                        mean_trade_bp=trades.loc[inside, "net"].mean() * 1e4,
                        spy_price_change=loss,
                    )
                )
    pd.DataFrame(rows).to_csv(OUT / "shock_episodes.csv", index=False, float_format="%.10g")


def remaining_windows():
    """Appliquer les frontières de l'étude de Marc aux journaux déjà calculés des huit hypothèses."""
    root = lab.LAB_DIR / "remaining"
    episodes = []
    events = []
    for sample, start, end in (
        ("development", lab.DEV_START, lab.DEV_END),
        ("validation", lab.HOLDOUT_START, lab.HOLDOUT_END),
    ):
        spy = (
            pd.read_parquet(
                lab.DATA_FILE,
                columns=["date", "open", "close"],
                filters=[
                    ("symbol", "=", "SPY"),
                    ("date", ">=", pd.Timestamp(start)),
                    ("date", "<=", pd.Timestamp(end)),
                ],
            )
            .set_index("date")
            .sort_index()
        )
        books = {}
        for name in ("H17", "H18") if sample == "development" else ("H17",):
            file = "daily.csv" if sample == "development" else "holdout_daily.csv"
            frame = pd.read_csv(root / name / file, index_col="date", parse_dates=True)
            books[name] = ("open", frame.model, frame.buy_hold)
        if sample == "development":
            eq = pd.read_csv(root / "H19/equity.csv", index_col="date", parse_dates=True).total
            intraday = eq / eq.shift(1, fill_value=10000) - 1
            books["H19"] = ("intraday", intraday, intraday * 0)
            for name, other in (("H24", "H23"), ("H25", "H24")):
                frame = pd.read_csv(root / name / "daily.csv", index_col="date", parse_dates=True)
                books[name] = ("close", frame[name + "_1"], frame[other + "_1"])
        else:
            frame = pd.read_csv(root / "H23/daily.csv", index_col="date", parse_dates=True)
            books["H23"] = ("close", frame.night_1, frame.held)
        for name, (clock, strategy, ref) in books.items():
            quotes = spy.close if clock == "close" else spy.open
            for peak, trough, _, loss in peak_to_trough(quotes):
                dates = (
                    quotes.index[(quotes.index > peak) & (quotes.index <= trough)]
                    if clock == "close"
                    else quotes.index[(quotes.index >= peak) & (quotes.index < trough)]
                )
                if not dates.isin(strategy.index).all():
                    continue
                own, _ = performance(strategy.loc[dates])
                other, _ = performance(ref.loc[dates])
                episodes.append(
                    dict(
                        sample=sample,
                        strategy=name,
                        clock=clock,
                        peak=peak,
                        trough=trough,
                        intervals=len(dates),
                        spy_price_change=loss,
                        net_return=own,
                        reference_return=other,
                        difference_pp=100 * (own - other),
                    )
                )
        for name in ("H14", "H20"):
            trades = pd.read_csv(root / name / (sample + "_events.csv.gz"))
            entry = pd.to_datetime(trades.entry_utc, utc=True)
            finish = pd.to_datetime(trades.exit_bar_utc, utc=True) + pd.Timedelta(minutes=1)
            for peak, trough, _, loss in peak_to_trough(spy.open):
                morning = lambda d: d.tz_localize("America/New_York") + pd.Timedelta(hours=9, minutes=30)
                window = trades[trades.priced & entry.ge(morning(peak)) & finish.le(morning(trough))]
                by_day = window.groupby("session").net_difference.mean()
                events.append(
                    dict(
                        sample=sample,
                        strategy=name,
                        peak=peak,
                        trough=trough,
                        spy_price_change=loss,
                        priced_events=len(window),
                        active_sessions=len(by_day),
                        mean_session_pct=100 * by_day.mean(),
                    )
                )
    portfolios = pd.DataFrame(episodes)
    portfolios.to_csv(OUT / "remaining_portfolios.csv", index=False, float_format="%.10g")
    pd.DataFrame(events).to_csv(OUT / "remaining_events.csv", index=False, float_format="%.10g")
    plot_h23(root / "H23", portfolios[portfolios.strategy == "H23"])


def plot_h23(folder, episodes):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.dates as mdates
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FuncFormatter

    daily = pd.read_csv(folder / "daily.csv", index_col="date", parse_dates=True)
    indices = pd.read_csv(folder / "index_daily.csv", index_col="date", parse_dates=True)
    returns = daily[["night_1", "held"]].join(indices["SPY_held"])
    levels = (1 + returns).cumprod() * 10000
    levels.loc[pd.Timestamp("2024-12-31")] = 10000
    levels = levels.sort_index()
    fig, ax = plt.subplots(figsize=(8.5, 4.5), layout="constrained")
    for window in episodes.itertuples():
        ax.axvspan(window.peak, window.trough, color="#eae1d5", label="Baisse de SPY au printemps 2025")
    for column, label, color in (
        ("night_1", "H23, nuit seule", "#176d76"),
        ("held", "Mêmes titres conservés", "#96462e"),
        ("SPY_held", "SPY conservé", "#465369"),
    ):
        ax.plot(levels.index, levels[column], label=label, color=color, lw=1.6)
    ax.set(
        title="Capital pendant la validation de H23",
        ylabel="Capital en USD",
        xlim=(levels.index[0], levels.index[-1]),
    )
    ax.yaxis.set_major_formatter(FuncFormatter(lambda value, _: f"{value:,.0f}".replace(",", " ")))
    ax.xaxis.set_major_locator(mdates.MonthLocator(interval=3))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%m/%Y"))
    ax.grid(axis="y", alpha=0.2)
    ax.spines[["top", "right"]].set_visible(False)
    handles, labels = ax.get_legend_handles_labels()
    ax.legend(
        handles[1:] + handles[:1], labels[1:] + labels[:1], ncols=2, loc="upper left", frameon=False, fontsize=9
    )
    fig.savefig(OUT / "h23_validation.png", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--extract", action="store_true")
    parser.add_argument(
        "--remaining", action="store_true", help="Inclure les journaux des huit hypothèses restantes."
    )
    args = parser.parse_args()
    if args.extract:
        extract_night()
    night_windows()
    shock_windows()
    if args.remaining:
        remaining_windows()
