"""Lecture unique de H27–H29. --verify relit les trajectoires archivées, sans nouvel essai."""

import argparse
import hashlib
import json
import platform
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd
import scipy
from literature_market import load_market
from prepare_literature_assets import CACHE, DATA, LAB, OUTPUT, ROOT

sys.path.insert(0, str(ROOT / "src"))
from events import holm
from falling_markets import prior_below_average
from literature_account import AccountPrices
from literature_portfolios import (
    END,
    ETF,
    MODELS,
    STARTS,
    allocated,
    asset_choices,
    bond_signals,
    calendar_flags,
    issuer_map,
    latest_assets,
    liquid_companies,
    network_choices,
    prepare_annual,
)
from registry import require

SPECS = (
    ("central", "base", 1),
    ("double_cost", "base", 2),
    ("optimistic_exit", "optimistic", 1),
    ("pessimistic_exit", "pessimistic", 1),
    ("deferred_exit", "base", 1),
)


def history_of_decisions(market, annual):
    dates = market.opens.index
    flags = calendar_flags(dates)
    switching = bond_signals(market.closes[[ETF["SPY"], ETF["IEF"]]], flags)
    formation = dates[dates.get_loc(STARTS["historical"]) - 1]
    orders = {
        name: {}
        for name in ("H27", "H28", "H29", "calendar_only", "sharpe_ten", "monthly_50", "fresh_filings")
    }
    for name in ("H27", "calendar_only"):
        previous = None
        for day, defensive in switching.loc[formation:, name].items():
            if defensive != previous:
                orders[name][day] = {ETF["IEF"] if defensive else ETF["SPY"]: 1.0}
            previous = defensive
    fifty, five_hundred, trace, counts = {}, {}, [], []
    for day in dates[(dates >= formation) & (flags.last_month | flags.last_week)]:
        k = dates.get_loc(day)
        issuers = issuer_map(market.proofs, market.explicit_symbols, day)
        eligible = liquid_companies(market.raw.iloc[k], market.liquidity.iloc[k], market.symbol_keys, issuers)
        if flags.at[day, "last_month"]:
            names, peripheral, sharp = network_choices(
                market.closes.iloc[k - 125 : k + 1], eligible.index.tolist(), eligible.cik
            )
            fifty[day] = allocated(names)
            orders["H28"][day] = allocated(peripheral)
            orders["sharpe_ten"][day] = allocated(sharp)
            orders["monthly_50"][day] = fifty[day]
        if flags.at[day, "last_week"]:
            eligible = eligible.drop_duplicates("cik")
            current = latest_assets(annual, day)
            pool, selected, fresh = asset_choices(eligible, current, dates, k)
            if len(pool) < 500:
                raise ValueError(f"Moins de 500 titres admissibles en {day}")
            sleeve = min(len(selected) * 0.1, 1)
            five_hundred[day] = allocated(pool)
            orders["H29"][day] = allocated(selected.index, sleeve, ETF["SPY"])
            orders["fresh_filings"][day] = allocated(fresh.index, sleeve, ETF["SPY"])
            for name, row in fresh.iterrows():
                trace.append(
                    (
                        day,
                        name,
                        int(row.cik),
                        row.accession,
                        row.available,
                        row.growth,
                        name in selected.index,
                    )
                )
            counts.append(
                (
                    day,
                    len(eligible),
                    int(eligible.iloc[:500].cik.isin(current.index).sum()),
                    len(fresh),
                    len(selected),
                    sleeve,
                )
            )
    return (
        orders,
        fifty,
        five_hundred,
        pd.DataFrame(
            trace,
            columns=[
                "decision",
                "security_id",
                "cik",
                "accession",
                "filing_available",
                "asset_growth",
                "selected",
            ],
        ),
        pd.DataFrame(
            counts,
            columns=["decision", "eligible", "annual_available_top500", "fresh", "selected", "stock_sleeve"],
        ),
    )


def simulation(market, orders, fifty, five_hundred):
    returns, exceptions, snapshots = [], [], []
    dates = market.opens.index
    weak = prior_below_average(market.closes[ETF["SPY"]])
    for period, start in STARTS.items():
        prior = dates[dates.get_loc(start) - 1]
        decisions = {
            **orders,
            "SPY": {prior: {ETF["SPY"]: 1.0}},
            "QQQ": {prior: {ETF["QQQ"]: 1.0}},
            "initial_60_40": {prior: {ETF["SPY"]: 0.6, ETF["IEF"]: 0.4}},
            "initial_50": {prior: fifty[prior]},
            "initial_500": {prior: five_hundred[prior]},
        }
        for name, targets in decisions.items():
            first = max(d for d in targets if d <= prior)
            used = {day: w for day, w in targets.items() if first <= day < pd.Timestamp(END)}
            names = sorted({key for weights in used.values() for key in weights})
            if name in ("initial_50", "initial_500"):
                snapshots.extend(
                    (period, name, first, symbol, weight) for symbol, weight in used[first].items()
                )
            panel = AccountPrices(
                market.opens[names], market.closes[names], market.liquidity[names], market.settlements
            )
            for spec, exit_case, scale in SPECS:
                daily, rare = panel.simulate(
                    used, start, END, scenario=exit_case, cost_factor=scale, defer=spec == "deferred_exit"
                )
                daily["prior_weak_spy"] = daily.entry.map(weak)
                if daily.prior_weak_spy.isna().any():
                    raise ValueError("Régime de SPY indéfini")
                returns.append(daily.assign(period=period, portfolio=name, spec=spec))
                if spec == "central":
                    exceptions.extend((period, name, *e) for e in rare)
    return (
        pd.concat(returns, ignore_index=True),
        pd.DataFrame(
            exceptions, columns=["period", "portfolio", "entry", "security_id", "factor", "prior_weight"]
        ),
        pd.DataFrame(snapshots, columns=["period", "portfolio", "decision", "security_id", "weight"]),
    )


def account_summary(daily):
    rows = []
    for (period, name, spec), group in daily.groupby(["period", "portfolio", "spec"], sort=False):
        equity = np.r_[10000.0, group.equity]
        values = group.ret.to_numpy()
        if not np.allclose(10000 * np.cumprod(1 + values), equity[1:], rtol=2e-12):
            raise ValueError("Capital incohérent")
        rows.append(
            {
                "period": period,
                "portfolio": name,
                "spec": spec,
                "n": len(values),
                "final_usd": equity[-1],
                "cagr": (equity[-1] / 10000) ** (252 / len(values)) - 1,
                "max_drawdown": (equity / np.maximum.accumulate(equity) - 1).min(),
                "fees_usd": group.fees.sum(),
                "turnover_per_year": group.turnover.sum() * 252 / len(values),
                "exposure": group.exposure.mean(),
                "blocked": group.blocked.sum(),
                "delisted": group.delisted.sum(),
                "terminal_mark": group.terminal_mark.sum(),
                "delisted_weight_sum": group.delisted_weight.sum(),
                "receivable_end": group.receivable.iloc[-1],
                "ief_intervals": int(group.ief_weight.gt(1e-10).sum()),
            }
        )
    return pd.DataFrame(rows)


def block_test(series, draws=9999):
    delta = series.to_numpy(dtype=float)
    n = len(delta)
    if not np.isfinite(delta).all():
        return {
            "n_months": n,
            "monthly_log_bps": np.nan,
            "low95_bps": np.nan,
            "high95_bps": np.nan,
            "p_one_sided": 1.0,
        }
    starts = np.random.default_rng(272829).integers(n, size=(draws, (n + 2) // 3))
    blocks = ((starts[:, :, None] + np.arange(3)) % n).reshape(draws, -1)[:, :n]
    samples = delta[blocks].mean(axis=1)
    observed = delta.mean()
    p = 1.0 if np.max(np.abs(delta)) < 1e-14 else (1 + ((samples - observed) >= observed).sum()) / (1 + draws)
    low, high = np.quantile(samples, [0.025, 0.975])
    return {
        "n_months": n,
        "monthly_log_bps": observed * 10000,
        "low95_bps": low * 10000,
        "high95_bps": high * 10000,
        "p_one_sided": p,
    }


def inference(daily, stats):
    primary = daily[(daily.period == "primary") & (daily.spec == "central")]
    panel = primary.pivot(index="realization", columns="portfolio", values="ret").sort_index()
    if panel.isna().any().any():
        raise ValueError("Témoins désalignés")
    monthly = np.log1p(panel).groupby(pd.to_datetime(panel.index).to_period("M")).sum()
    tests = []
    for name, controls in MODELS.items():
        for other in controls:
            tests.append({"hypothesis": name, "control": other, **block_test(monthly[name] - monthly[other])})
    tests = pd.DataFrame(tests)
    joint = tests.groupby("hypothesis").p_one_sided.max()
    adjusted = dict(zip(joint.index, holm(joint).to_numpy(), strict=True))
    capital = stats.set_index(["period", "spec", "portfolio"]).final_usd
    verdict = []

    def wins(name, period, spec, comparison):
        return all(capital.loc[period, spec, name] > capital.loc[period, spec, c] for c in comparison)

    for name, controls in MODELS.items():
        holdings = [c for c in controls if c == "SPY" or c.startswith("initial_")]
        passed = (
            adjusted[name] < 0.05
            and wins(name, "historical", "central", controls)
            and all(
                wins(name, "primary", s, controls)
                for s in ("central", "double_cost", "pessimistic_exit", "deferred_exit")
            )
        )
        status = "lancee" if passed else ("nulle" if wins(name, "primary", "central", holdings) else "echec")
        verdict.append(
            {"hypothesis": name, "p_joint": joint[name], "p_holm": adjusted[name], "status": status}
        )
    return tests, pd.DataFrame(verdict)


def weak_summary(daily):
    subset = daily[(daily.period == "historical") & (daily.spec == "central")]
    out = []
    for (name, weak), g in subset.groupby(["portfolio", "prior_weak_spy"]):
        out.append(
            {
                "portfolio": name,
                "prior_weak_spy": weak,
                "intervals": len(g),
                "mean_net_bps_per_session": g.ret.mean() * 10000,
                "negative_fraction": g.ret.lt(0).mean(),
            }
        )
    return pd.DataFrame(out)


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def verify():
    manifest = json.loads((OUTPUT / "manifest.json").read_text())
    for name, expected in manifest["outputs"].items():
        if sha(OUTPUT / name) != expected:
            raise ValueError(f"Empreinte invalide {name}")
    daily = pd.read_csv(
        OUTPUT / "daily.csv.gz", parse_dates=["entry", "realization"], float_precision="round_trip"
    )
    summary = account_summary(daily)
    tests, verdict = inference(daily, summary)
    for result, name in (
        (summary, "accounts"),
        (tests, "comparisons"),
        (verdict, "verdicts"),
        (weak_summary(daily), "market_regimes"),
    ):
        pd.testing.assert_frame_equal(
            result,
            pd.read_csv(OUTPUT / f"{name}.csv"),
            check_exact=False,
            atol=1e-9,
            rtol=1e-9,
            check_dtype=False,
        )
    print(f"{len(daily)} marques de portefeuille et {len(tests)} comparaisons vérifiées.", flush=True)


def main():
    for name in MODELS:
        require(name)
    if OUTPUT.exists():
        raise FileExistsError("Résultats déjà publiés. Utiliser --verify.")
    annual_raw = pd.read_parquet(CACHE / "annual.parquet")
    annual = prepare_annual(annual_raw)
    market = load_market()
    print("Formation des signaux aux clôtures.", flush=True)
    orders, fifty, five_hundred, trace, counts = history_of_decisions(market, annual)
    print("Simulation des comptes et des témoins figés.", flush=True)
    daily, rare, initial = simulation(market, orders, fifty, five_hundred)
    stats = account_summary(daily)
    tests, verdict = inference(daily, stats)
    decisions = pd.DataFrame(
        [
            (name, day, s, w)
            for name, targets in orders.items()
            for day, weights in targets.items()
            for s, w in weights.items()
        ],
        columns=["portfolio", "decision", "security_id", "weight"],
    )
    with tempfile.TemporaryDirectory(dir=LAB) as tmp:
        folder = Path(tmp) / OUTPUT.name
        folder.mkdir()
        for result, name in (
            (stats, "accounts"),
            (tests, "comparisons"),
            (verdict, "verdicts"),
            (weak_summary(daily), "market_regimes"),
            (rare, "price_jumps"),
            (counts, "coverage"),
        ):
            result.to_csv(folder / f"{name}.csv", index=False)
        for result, name in (
            (daily, "daily"),
            (decisions, "decisions"),
            (trace, "filings"),
            (initial, "initial_baskets"),
        ):
            result.to_csv(folder / f"{name}.csv.gz", index=False, compression={"method": "gzip", "mtime": 0})
        source_paths = [
            "calendar.parquet",
            "sec/raw/companyfacts.zip",
            "sec/dev_instances.parquet",
            "universe_clean/prices_dev.parquet",
            "universe_clean/securities_dev.parquet",
            "literature_portfolios/annual.parquet",
            "literature_portfolios/explicit_symbols.parquet",
            "literature_portfolios/insider_sources.json",
        ]
        metadata = {
            "freeze": "e1d8091",
            "code": subprocess.check_output(["git", "-C", str(ROOT), "rev-parse", "HEAD"], text=True).strip(),
            "python": platform.python_version(),
            "numpy": np.__version__,
            "pandas": pd.__version__,
            "scipy": scipy.__version__,
            "input_hashes": {s: sha(DATA / s) for s in source_paths},
            "annual_filing_counts": annual_raw.status.value_counts().to_dict(),
            "usable_fiscal_years": len(annual),
            "outputs": {p.name: sha(p) for p in sorted(folder.iterdir())},
        }
        (folder / "manifest.json").write_text(json.dumps(metadata, indent=2, ensure_ascii=False) + "\n")
        folder.rename(OUTPUT)
    verify()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true")
    options = parser.parse_args()
    verify() if options.verify else main()
