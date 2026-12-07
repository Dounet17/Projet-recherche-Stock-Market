"""H17/H18. Préparation point-in-time, ajustement unique puis comptes aux ouvertures."""

from argparse import ArgumentParser
from pathlib import Path
import gc
import hashlib
import json
import sys

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import lab
import ml_rank
import pe_eps_study as pe
from run_pe_eps_study import share_actions
from universe_data import DATA_PATH, load_universe

CACHE = ROOT / "data/remaining/monthly"
OUT = lab.LAB_DIR / "remaining"
NEWS = ROOT / "data/news"


def tokens(data, row, indices):
    """Douze blocs contigus de cinq séances, dans l'ordre chronologique."""
    sl = slice(row - 59, row + 1)

    def weeks(name):
        return getattr(data, name).iloc[sl, indices].to_numpy().T.reshape(-1, 12, 5)

    op, hi, lo, cl, volume = (weeks(n) for n in ("open", "high", "low", "close", "volume"))
    turnover = volume * weeks("raw_close")
    mean_dollars = turnover.mean(axis=2)
    return np.stack(
        (
            np.log(cl[:, :, -1] / op[:, :, 0]),
            np.log(hi.max(2) / op[:, :, 0]),
            np.log(lo.min(2) / op[:, :, 0]),
            np.log(cl / op).mean(2),
            np.log(hi / lo).mean(2),
            np.log1p(mean_dollars),
        ),
        axis=-1,
    ).astype("float32")


def event_means(table, times, columns, value):
    """Associe une arrivée à la première clôture mensuelle qui la connaît, sur une fenêtre d'un mois."""
    available = pd.DatetimeIndex(table.available_at).as_unit("ns")
    bucket = times.as_unit("ns").searchsorted(available)
    ok = (bucket < len(times)) & (available >= times[0] - pd.DateOffset(months=1))
    part = table.loc[ok, ["security_id", value]].copy()
    part["decision"] = bucket[ok]
    means = part.groupby(["decision", "security_id"], observed=True)[value].mean().unstack()
    return means.reindex(index=range(len(times)), columns=columns).to_numpy()


def information(dates, columns):
    cal = pd.read_parquet(ROOT / "data/calendar.parquet").set_index("date")
    # Les archives rédactionnelles commencent en janvier 2018. La première
    # clôture retenue utilise elle aussi les véritables horaires de séance.
    covered = dates[dates.isin(cal.index)]
    hours = pd.DatetimeIndex(cal.loc[covered, "close"]).tz_localize("America/New_York").tz_convert("UTC")
    scored = pd.read_parquet(
        NEWS / "news_scored.parquet",
        columns=[
            "id",
            "available_at",
            "score",
            "eps",
            "eps_estimate",
            "eps_ok",
            "eps_conflict",
            "period",
            "correction",
            "late_relay",
            "n_stocks",
        ],
    )
    links = pd.read_parquet(NEWS / "news_links.parquet")
    links = links.loc[~links.conflict, ["id", "security_id"]].drop_duplicates()
    scored = links.merge(scored, on="id", validate="many_to_one")
    surprises = scored[
        scored.eps_ok
        & ~scored.eps_conflict
        & ~scored.correction
        & ~scored.late_relay
        & (scored.period == "quarter")
        & (scored.n_stocks == 1)
    ].copy()
    surprises["direction"] = np.sign(surprises.eps - surprises.eps_estimate)
    ratings = pd.read_parquet(
        ROOT / "data/events/analyst_study/events.parquet",
        columns=["available_at", "security_id", "positive", "family"],
    )
    ratings = ratings[ratings.family.notna()].copy()
    ratings["direction"] = ratings.positive.astype(float) * 2 - 1
    result = {}
    for name, table, value in (
        ("tone", scored, "score"),
        ("earnings", surprises, "direction"),
        ("rating", ratings, "direction"),
    ):
        arr = np.full((len(dates), len(columns)), np.nan, dtype="float32")
        arr[dates.isin(covered)] = event_means(table, hours, columns, value)
        result[name] = arr
    return result


def prepare():
    from remaining_protocol import check_registered

    check_registered("H17", "H18")
    CACHE.mkdir(exist_ok=True, parents=True)
    market = load_universe()
    data = market.data
    dates, columns = data.dates, data.close.columns
    rows, ends, future = ml_rank.forward_multiples(
        data, market.exits.base, data.close.apply(pd.Series.last_valid_index)
    )
    split = np.where(
        ends < np.datetime64("2022-01-01"), "train", np.where(dates[rows].year >= 2023, "test", "skip")
    )
    entries, weeks, labels = [], [], []
    for month, row in enumerate(rows):
        if row < 59 or split[month] == "skip":
            continue
        block = data.close.iloc[row - 59 : row + 1]
        keep = data.tradable.iloc[row].to_numpy() & np.isfinite(block).all(axis=0).to_numpy()
        indices = np.flatnonzero(keep)
        seq = tokens(data, row, indices)
        complete = np.isfinite(seq).all(axis=(1, 2))
        indices, seq = indices[complete], seq[complete]
        eligible = np.zeros(len(columns), dtype=bool)
        eligible[indices] = True
        label = ml_rank.percentile_ranks(future[month], eligible)[indices]
        if split[month] == "train":
            finite = np.isfinite(label)
            indices, seq, label = indices[finite], seq[finite], label[finite]
        entries.append(
            pd.DataFrame(
                {
                    "month": month,
                    "row": row,
                    "col": indices,
                    "date": dates[row],
                    "security_id": columns[indices],
                    "split": split[month],
                }
            )
        )
        weeks.append(seq)
        labels.append(label.astype("float32"))
    samples = pd.concat(entries, ignore_index=True)
    samples.to_parquet(CACHE / "samples.parquet", index=False)
    np.save(CACHE / "tokens.npy", np.concatenate(weeks))
    np.save(CACHE / "target.npy", np.concatenate(labels))
    print("Séquences prêtes", samples.groupby("split").size().to_dict(), flush=True)
    del weeks, labels, future
    gc.collect()
    # Restreindre les prix aux bornes nécessaires au compte, après construction des cibles.
    begin = dates.searchsorted("2023-01-01")
    for name in ("open", "close", "cost_bps"):
        getattr(data, name).iloc[begin:].to_parquet(CACHE / (name + ".parquet"))
    market.exits.to_parquet(CACHE / "exits.parquet")
    market.benchmarks.open.iloc[begin:].to_parquet(CACHE / "bench.parquet")
    actions = share_actions(dates, columns, market.securities)
    q = pd.read_parquet(
        DATA_PATH / "fundamentals_quarterly_dev.parquet",
        columns=["cik", "period_end", "filed", "eps", "eps_suspect"],
    )
    eps = pe.causal_eps_matrix(q, market.securities.cik.reindex(columns), dates, actions.to_numpy())
    scale = pe.share_multiplier(actions.to_numpy())
    del actions
    extra = information(dates[rows], columns)
    features = []
    names = ["return_21", "return_59", "volatility_20", "distance_sma_50", "log_liquidity", "ep", "growth", *extra]
    for month, bunch in samples.groupby("month", sort=False):
        row = rows[month]
        # Le rang des entrées utilise aussi les éligibles dont la cible d'apprentissage manque.
        keep = data.tradable.iloc[row].to_numpy() & data.close.iloc[row - 59 : row + 1].notna().all().to_numpy()
        cl = data.close.iloc[row - 59 : row + 1].to_numpy()
        prior = (
            eps.iloc[row - 252].to_numpy() * scale[row - 252] / scale[row]
            if row >= 252
            else np.full(len(columns), np.nan)
        )
        with np.errstate(divide="ignore", invalid="ignore"):
            vals = [
                cl[-1] / cl[-22] - 1,
                cl[-1] / cl[0] - 1,
                np.log(cl[-20:] / cl[-21:-1]).std(0),
                cl[-1] / cl[-50:].mean(0) - 1,
                np.log(data.dollar_volume.iloc[row].to_numpy()),
                eps.iloc[row].to_numpy() / data.raw_close.iloc[row].to_numpy(),
                (eps.iloc[row].to_numpy() - prior) / np.abs(prior),
                *(v[month] for v in extra.values()),
            ]
        columns_in_month = bunch.col.to_numpy()
        features.append(np.stack([ml_rank.percentile_ranks(v, keep)[columns_in_month] for v in vals], axis=1))
    np.save(CACHE / "features.npy", np.concatenate(features).astype("float32"))
    (CACHE / "features.json").write_text(json.dumps(names))
    print("Variables H17 prêtes", flush=True)


def fit_h17():
    from remaining_protocol import check_registered

    check_registered("H17")
    s = pd.read_parquet(CACHE / "samples.parquet")
    train = s.split.eq("train").to_numpy()
    X, y = np.load(CACHE / "features.npy"), np.load(CACHE / "target.npy")
    model = HistGradientBoostingRegressor(**ml_rank.MODEL_PARAMS).fit(X[train], y[train])
    joblib.dump(model, CACHE / "H17.joblib")
    pred = s.loc[~train, ["date", "security_id"]].copy()
    pred["score"] = model.predict(X[~train])
    pred.to_parquet(CACHE / "H17_scores.parquet", index=False)
    training_receipt(s)


def training_receipt(samples):
    dest = OUT / "H17"
    dest.mkdir(exist_ok=True, parents=True)
    train = samples.split.eq("train")
    receipt = {
        "model_sha256": hashlib.sha256((CACHE / "H17.joblib").read_bytes()).hexdigest(),
        "train_samples": int(train.sum()),
        "test_predictions": int((~train).sum()),
        "features": json.loads((CACHE / "features.json").read_text()),
        "parameters": ml_rank.MODEL_PARAMS,
    }
    (dest / "training.json").write_text(json.dumps(receipt, indent=2))


def evaluate(hyp):
    from night_study import mean_test
    from remaining_protocol import check_registered

    check_registered(hyp)
    out = OUT / hyp
    out.mkdir(parents=True, exist_ok=True)
    scores = pd.read_parquet(CACHE / (hyp + "_scores.parquet")).pivot(
        index="date", columns="security_id", values="score"
    )
    op, cl, costs = [pd.read_parquet(CACHE / (n + ".parquet")) for n in ("open", "close", "cost_bps")]
    panel = lab.Panel(op, None, None, cl, None)
    exits = pd.read_parquet(CACHE / "exits.parquet")
    scores = scores.reindex(columns=op.columns)
    ranks = scores.rank(axis=1, ascending=False, method="first")
    chosen = ranks.le(50)
    chosen.where(chosen).stack().dropna().reset_index().iloc[:, :2].to_csv(out / "selections.csv", index=False)
    strategies = {"model": chosen, "buy_hold": scores.iloc[:1].notna(), "monthly_all": scores.notna()}
    returns = {}
    for name, mask in strategies.items():
        w = mask.div(mask.sum(axis=1), axis=0).reindex(op.index)
        for scenario in ("base", "optimistic", "pessimistic") if name == "model" else ("base",):
            result = lab.backtest(
                w, panel, start=op.index[0], end=op.index[-1], cost_bps=costs, exits=exits[scenario]
            )
            returns[name if scenario == "base" else name + "_" + scenario] = result.returns
    bsp = pd.read_parquet(CACHE / "bench.parquet")[["SPY"]]
    bp = lab.Panel(bsp, None, None, bsp, None)
    bw = pd.DataFrame(np.nan, index=bsp.index, columns=bsp.columns)
    bw.iloc[0] = 1.0
    returns["SPY"] = lab.backtest(
        bw, bp, start=op.index[0], end=op.index[-1], cost_bps=5, exits=pd.Series(dtype=float)
    ).returns
    df = pd.DataFrame(returns)
    assert df.notna().all().all() and len(scores) == 24 and chosen.sum(axis=1).eq(50).all()
    df.to_csv(out / "daily.csv", index_label="date")
    capital = ((1 + df).prod() * 10000).to_dict()
    stats = {
        "capital": capital,
        "mean_paired": mean_test(df.model - df.buy_hold),
        "passed": capital["model"] > capital["buy_hold"],
        "first_decision": str(scores.index.min().date()),
        "liquidation": str(op.index[-1].date()),
        "months": len(scores),
        "initial_universe": int(strategies["buy_hold"].sum(axis=1).iloc[0]),
    }
    print(hyp, json.dumps(stats, default=str), flush=True)
    (out / "summary.json").write_text(json.dumps(stats, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    arg = ArgumentParser()
    arg.add_argument("steps", nargs="+", choices=["prepare", "fit", "H17", "H18"])
    for step in arg.parse_args().steps:
        if step == "prepare":
            prepare()
        elif step == "fit":
            fit_h17()
        else:
            evaluate(step)
