"""H56. Réconcilier et analyser les journaux figés sans relancer de politique."""

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "reports"))
from attribute_retail import parts

HERE = ROOT / "reports/lab_2026-11/rotation_apprise"
OUT = HERE / "results"
ANALYSIS = HERE / "analysis"
METHODS = ["ridge", "base", "inertia", "spy", "sp500"]


def check(ok, label):
    if not ok:
        raise ValueError(label)


def load():
    with (OUT / "manifest.json").open() as f:
        manifest = json.load(f)
    for name, value in manifest["outputs"].items():
        check(hashlib.sha256((OUT / name).read_bytes()).hexdigest() == value, name)
    return {
        f: pd.read_csv(OUT / f, keep_default_na=False, float_precision="round_trip")
        for f in manifest["outputs"]
        if ".csv" in f
    }


def verify_inputs(frames, models):
    training = frames["training.csv.gz"]
    keys = ["constant", "momentum126", "volatility63", "momentum21"]
    np.testing.assert_allclose(
        np.log(training.change_factor / training.keep_factor) + np.log(0.9995 / 1.0005),
        training.y,
        rtol=0,
        atol=1e-14,
    )
    for model in models.values():
        sub = training[training.end.lt(model["before"])]
        check(
            len(sub) == model["pairs"]
            and sub.decision.nunique() == model["months"]
            and sub.end.max() == model["last_label"],
            "Étiquettes hors dates",
        )
        check(
            ((sub.decision < sub.sale) & (sub.sale < sub.buy) & (sub.buy < sub.end)).all(),
            "Ordre des séances",
        )
        np.testing.assert_allclose(sub.groupby("decision").weight.sum(), 1, rtol=0, atol=1e-14)
        # Résidu des équations du premier ordre avec la constante pénalisée.
        coef = np.array([model["weights"][k] for k in keys])
        x = sub[keys].to_numpy(float)
        np.testing.assert_allclose(
            x.T @ (sub.weight.to_numpy() * (x @ coef - sub.y.to_numpy())) + 12 * coef,
            0,
            atol=1e-12,
            rtol=0,
        )
    all_signals = frames["universes.csv"].set_index("date")
    check(
        all_signals.index.is_unique
        and len(all_signals) == 359
        and (all_signals.filed < all_signals.index.str[:7] + "-01").all(),
        "Dépôts",
    )
    ridge = frames["decisions.csv"].query("case=='ridge'")
    for _, r in ridge.iterrows():
        model = models["development" if r.date < "2018" else "frozen"]
        check(model["last_label"] < r.date, "Coefficient futur")
        doc = all_signals.loc[r.date]
        sym = lambda s: "META" if s == "FB" else s
        leader = doc.leader
        active = bool(
            leader and r.held and sym(r.held) != leader and sym(r.held) in doc.passes.split("|")
        )
        check(sym(r.base) == leader and active == r.can_keep, "Mauvaise option")
        score = 0.0
        if active:
            score = sum(model["weights"][k] * float(r[k]) for k in keys)
            check(abs(score - float(r.forecast)) < 1e-14, "Score")
        else:
            check(r.forecast == "", "Intervention forcée")
        check(sym(r.target) == (sym(r.held) if score < 0 else leader), "Choix")


def wealth_series(frame):
    levels = frame.pivot(index="month", columns="case", values="net").sort_index()
    levels["sp500"] = frame.loc[frame.case == "base"].set_index("month").benchmark
    check((levels.iloc[0] == 10000).all() and (levels > 0).all().all(), "Capitaux")
    check(
        levels.index.to_list()
        == pd.period_range(levels.index[0], levels.index[-1], freq="M").astype(str).to_list(),
        "Mois absent",
    )
    return levels[METHODS]


def read_account(window, case, daily, orders, signals, levels, summary):
    day = daily.loc[daily.case == case].set_index("date")
    operations = orders.loc[orders.case == case].set_index("date")
    decisions = signals.loc[signals.case == case].set_index("date")
    check(
        day.index.is_unique and day.index.is_monotonic_increasing and operations.index.is_unique,
        "Ordre des comptes",
    )
    np.testing.assert_array_equal(day.symbol.loc[decisions.index], decisions.held)
    np.testing.assert_array_equal(
        1_000_000 + operations.flow.reindex(day.index, fill_value=0).cumsum(), day.cash
    )
    np.testing.assert_array_equal(
        operations.fee.reindex(day.index, fill_value=0).cumsum(), day.fees
    )
    np.testing.assert_array_equal(day.distribution.cumsum(), day.income)
    check(
        int(summary.orders) == operations.outcome.eq("filled").sum()
        and int(summary.rejected) == operations.outcome.ne("filled").sum(),
        "Ordres",
    )
    for d, r in operations.iterrows():
        check(r.prepared == day.index[day.index.get_loc(d) - 1], "Préparation")
        if r.signal:
            check(r.signal <= r.prepared and r.signal in decisions.index, "Date de décision")
            if r.side == "buy":
                check(decisions.at[r.signal, "target"] == r.symbol, "Cible achetée")
        cash = day.at[r.prepared, "cash"]
        check(cash == r.budget, "Liquidités")
        if r.side == "buy":
            check(
                r.limit == r["last"] * 105 // 10_000
                and r.quantity == cash * 10_000 // (r.limit * 10_005),
                "Budget de l'ordre",
            )
        if r.outcome == "filled":
            check(r.side == "sale" or r.price < 100 * r.limit, "Limite")
            amount = (r.quantity * r.price + 50) // 100
            check(
                r.fee == (amount + 1999) // 2000
                and r.flow + r.fee == (amount if r.side == "sale" else -amount),
                "Frais et montant",
            )
    path = day.net / 100
    np.testing.assert_allclose(
        path.groupby(day.index.str[:7]).last(), levels[case], rtol=0, atol=1e-9
    )
    np.testing.assert_allclose(
        day.benchmark.groupby(day.index.str[:7]).last(), levels.sp500, rtol=0, atol=1e-9
    )
    np.testing.assert_allclose(
        [
            path.iloc[-1],
            (path / path.cummax() - 1).min(),
            day.fees.iloc[-1] / 100,
            day.income.iloc[-1] / 100,
        ],
        [summary.net, summary.drawdown, summary.fees, summary.distributions],
        rtol=0,
        atol=1e-9,
    )
    contrib, symbol = parts(day)
    stock = contrib.titres.groupby(symbol).sum().drop(index="")
    values = pd.concat([stock, contrib.drop(columns="titres").sum()])
    np.testing.assert_allclose(values.sum(), summary.net - summary.benchmark, rtol=0, atol=1e-8)
    return values, contrib.sum(axis=1).iloc[1:].groupby(day.index[1:].str[:4]).sum()


def stats(window, levels):
    logreturns = np.log(levels).diff().iloc[1:]
    diffs = logreturns.rsub(logreturns.ridge, axis="index").drop(columns="ridge")
    # Même matrice de tirages pour chaque témoin, longueur tronquée au nombre initial de mois.
    n = len(diffs)
    rng = np.random.Generator(np.random.PCG64(5601))
    idx = (rng.integers(0, n, (20000, (n + 5) // 6, 1)) + np.arange(6)) % n
    idx = idx.reshape(20000, -1)[:, :n]
    intervals = []
    for case in diffs.columns:
        v = diffs[case].to_numpy() * 1200
        low, high = np.quantile(v[idx].mean(axis=1), [0.025, 0.975])
        intervals.append(
            {
                "window": window,
                "reference": case,
                "months": n,
                "gap_usd": levels.ridge.iloc[-1] - levels[case].iloc[-1],
                "annual_log_gap_percent": v.mean(),
                "low": low,
                "high": high,
            }
        )
    change = levels.pct_change().iloc[1:] * 100
    regimes = []
    masks = {"up": change.sp500 > 0, "down": change.sp500 < 0, "flat": change.sp500 == 0}
    for label, mask in masks.items():
        if mask.any():
            sub = change.loc[mask]
            regimes.append(
                {
                    "window": window,
                    "regime": label,
                    "months": len(sub),
                    **sub.mean().to_dict(),
                    "ahead_base": int((sub.ridge > sub.base).sum()),
                    "ahead_sp500": int((sub.ridge > sub.sp500).sum()),
                }
            )
    return intervals, regimes


def analysis():
    frames = load()
    models = json.loads((OUT / "models.json").read_text())
    verify_inputs(frames, models)
    accounts = frames["accounts.csv"]
    intervals, regimes, attributions, years = [], [], [], []
    for w in accounts.window.unique():

        def table(name, window=w):
            f = frames[name]
            return f[f.window == window]

        levels = wealth_series(table("monthly.csv"))
        m = table("accounts.csv").set_index("case")
        day = table("daily.csv.gz")
        data = {}
        yr = {}
        for case in METHODS[:-1]:
            data[case], yr[case] = read_account(
                w, case, day, table("orders.csv"), table("decisions.csv"), levels, m.loc[case]
            )
        for case in ("base", "inertia"):
            if levels.ridge.equals(levels[case]):
                for source in ("daily.csv.gz", "orders.csv"):
                    df = table(source)
                    pd.testing.assert_frame_equal(
                        df[df.case == "ridge"].drop(columns="case").reset_index(drop=True),
                        df[df.case == case].drop(columns="case").reset_index(drop=True),
                        check_exact=True,
                    )
        contributions = pd.DataFrame(data).fillna(0.0)
        contributions["ridge_minus_base"] = contributions.ridge - contributions.base
        attributions.append(contributions.rename_axis("source").reset_index().assign(window=w))
        y = levels.iloc[1:].groupby(levels.index[1:].str[:4]).last()
        change = y.div(y.shift(1, fill_value=10000)) - 1
        years.append(
            pd.concat([y, change.mul(100).add_suffix("_percent")], axis=1)
            .assign(
                window=w,
                contribution_vs_base=yr["ridge"] - yr["base"],
                contribution_vs_sp500=yr["ridge"],
            )
            .rename_axis("year")
            .reset_index()
        )
        scores, groups = stats(w, levels)
        intervals.extend(scores)
        regimes.extend(groups)
    return {
        "gaps": pd.DataFrame(intervals),
        "regimes": pd.DataFrame(regimes),
        "contributions": pd.concat(attributions),
        "annual": pd.concat(years),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--save", action="store_true")
    args = parser.parse_args()
    outputs = analysis()
    if args.save:
        ANALYSIS.mkdir(exist_ok=True)
    for name, df in outputs.items():
        content = df.to_csv(index=False, float_format="%.12g", lineterminator="\n").encode()
        target = ANALYSIS / (name + ".csv")
        if target.exists():
            check(content == target.read_bytes(), "Tableau différent " + name)
        elif args.save:
            target.write_bytes(content)
    print(outputs["gaps"].round(3).to_string(index=False))
    print(outputs["regimes"].round(3).to_string(index=False))


if __name__ == "__main__":
    main()
