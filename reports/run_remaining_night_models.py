"""H24/H25. Modèles gelés fin 2021, paniers quotidiens à délai d'une séance."""

from pathlib import Path
import hashlib
import io
import json
import sys

import joblib
import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from sklearn.ensemble import HistGradientBoostingRegressor

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import night_data as nd
import night_study as ns
from run_night_study import PRICES, SECURITIES, AUCTIONS, DIVIDENDS, ACTIONS, session_closes

CACHE = ROOT / "data/remaining/night_models"
OUT = ROOT / "reports/lab_2026-11/remaining"
START, END = "2022-01-03", "2024-12-31"
BASE = ["night_1", "night_5", "night_20", "day_1", "day_5", "day_20", "vol_20", "log_liquidity"]
SOCIAL = ["news_count", "tone", "musk_count"]


def panel_and_liquidity():
    # Superset exact de la population admissible, pour limiter la mémoire.
    names = set()
    for part in pq.ParquetFile(PRICES).iter_batches(batch_size=400000, columns=["security_id", "close", "volume"]):
        values = part.to_pandas()
        names.update(values.loc[values.close * values.volume >= 100e6, "security_id"].unique())
    sec = pd.read_parquet(SECURITIES)
    chosen = sec[sec.security_id.isin(names) & sec.security_type.isin(["common", "adr"]) & ~sec.too_short]
    cols = ["security_id", "ts_utc", "open", "close", "volume", "adj_close", "ret_adj", "traded", "suspect_print"]
    slim = pd.read_parquet(PRICES, filters=[("security_id", "in", chosen.security_id.tolist())], columns=cols)
    path = CACHE / "prices.parquet"
    slim.to_parquet(path, index=False)
    slim["date"] = slim.ts_utc.dt.tz_convert("America/New_York").dt.tz_localize(None).dt.normalize()
    slim["usd"] = (slim.close * slim.volume).where(slim.traded, 0)
    liq = slim.pivot(index="date", columns="security_id", values="usd").rolling(20, min_periods=10).median()
    del slim
    panel = nd.load_panel(
        path,
        SECURITIES,
        AUCTIONS,
        symbols=chosen.symbol.unique(),
        end=END,
        dividends_path=DIVIDENDS,
        actions_path=ACTIONS,
    )
    return panel, liq.reindex_like(panel.close)


def social(dates, columns):
    links = pd.read_parquet(ROOT / "data/news/news_links.parquet")
    articles = pd.read_parquet(ROOT / "data/news/news_articles.parquet", columns=["id", "available_at"])
    tones = pd.read_parquet(ROOT / "data/news/news_scored.parquet", columns=["id", "available_at", "score"])
    hours = session_closes(dates)
    count = ns.news_counts(articles, links, hours, dates, columns)
    table = tones.merge(links.loc[~links.conflict, ["id", "security_id"]].drop_duplicates(), on="id")
    where = hours.searchsorted(pd.DatetimeIndex(table.available_at))
    keep = (where < len(hours)) & table.security_id.isin(columns)
    part = table.loc[keep, ["security_id", "score"]].copy()
    local = hours.tz_convert("America/New_York").tz_localize(None).normalize()
    part["date"] = local[where[keep]]
    tone = part.groupby(["date", "security_id"]).score.mean().unstack().reindex(index=dates, columns=columns)
    posts = pd.read_parquet(ROOT / "data/musk_posts.parquet", columns=["ts_utc"])
    # Les posts antérieurs à la première séance couverte ne s'agglutinent pas ce jour-là.
    times = pd.DatetimeIndex(posts.ts_utc)
    times = times[times >= local.min().tz_localize("America/New_York").tz_convert("UTC")]
    where = hours.searchsorted(times)
    total = pd.Series(np.bincount(where[where < len(hours)], minlength=len(hours)), index=local)
    musk = pd.DataFrame(np.nan, index=dates, columns=columns, dtype="float32")
    tsla = columns[columns.str.split("#").str[0] == "TSLA"]
    for column in tsla:
        musk.loc[local, column] = total
    return (np.log1p(count), tone, musk)


def main():
    from remaining_protocol import check_registered

    check_registered("H24", "H25")
    CACHE.mkdir(parents=True, exist_ok=True)
    panel, liq = panel_and_liquidity()
    dates, cols = panel.close.index, panel.close.columns
    night, day = ns.night_day(panel.open, panel.close, panel.factor_jump, panel.cash)
    # Le résultat de la nuit étiquetée t est acquis le matin t+1.
    target = night.shift(-1)
    eligible = panel.eligible.shift(1, fill_value=False)
    rows, cs = np.where(eligible.to_numpy())
    target = target.where(eligible).rank(axis=1, pct=True).to_numpy()[rows, cs]
    # Les historiques de développement comprennent les préchauffages avant la première année d'étude.
    train = (
        (rows + 1 < len(dates))
        & (dates.take(np.minimum(rows + 1, len(dates) - 1)).year <= 2021)
        & np.isfinite(target)
    )
    # Première décision la dernière séance 2021, puis jusqu'à l'avant-dernière séance 2024.
    test = (dates.take(rows + 0) >= dates[dates.searchsorted(START) - 1]) & (rows + 1 < len(dates))
    features = []

    def add(frame):
        features.append(frame.shift(1).to_numpy()[rows, cs].astype("float32"))

    for frame in (night, day):
        lg = np.log1p(frame)
        add(lg)
        for window in (5, 20):
            add(lg.rolling(window, min_periods=window).sum())
    add(np.log1p(night).rolling(20, min_periods=10).std())
    add(np.log1p(liq))
    for f in social(dates, cols):
        add(f)
    features = np.stack(features, axis=1)
    print("Nuages", int(train.sum()), int(test.sum()), flush=True)
    members = {}
    dev = pd.read_csv(ROOT / "reports/lab_2026-11/night/baskets_top10_dividendes.csv")
    selected = dev[dev.hypothese == "H23"]
    baseline = pd.DataFrame(False, index=dates, columns=cols)
    for month, g in selected.groupby("mois"):
        baseline.loc[dates.to_period("M") == pd.Period(month), g.security_id] = True
    members["H23"] = baseline
    for name, names in (("H24", BASE), ("H25", BASE + SOCIAL)):
        model = HistGradientBoostingRegressor(
            max_iter=100, max_leaf_nodes=15, learning_rate=0.05, random_state=42, early_stopping=False
        )
        model.fit(features[train, : len(names)], target[train])
        model_path = CACHE / (name + ".joblib")
        out = OUT / name
        out.mkdir(exist_ok=True, parents=True)
        encoded = io.BytesIO()
        joblib.dump({"model": model, "features": names}, encoded)
        artifact = encoded.getvalue()
        digest = hashlib.sha256(artifact).hexdigest()
        receipt = out / "training.json"
        pred = model.predict(features[test, : len(names)])
        expected_digest = json.loads(receipt.read_text())["sha256"] if receipt.exists() else digest
        if digest != expected_digest:
            if not model_path.exists() or hashlib.sha256(model_path.read_bytes()).hexdigest() != expected_digest:
                raise ValueError(f"Le fichier figé de {name} est nécessaire pour comparer cette reproduction.")
            frozen = joblib.load(model_path)
            assert frozen["features"] == names
            np.testing.assert_allclose(
                pred, frozen["model"].predict(features[test, : len(names)]), rtol=1e-12, atol=1e-12
            )
            digest = expected_digest
        elif not model_path.exists() or hashlib.sha256(model_path.read_bytes()).hexdigest() != digest:
            tmp = model_path.with_suffix(".tmp")
            tmp.write_bytes(artifact)
            tmp.replace(model_path)
        scores = pd.DataFrame({"date": dates.take(rows[test]), "security_id": cols.take(cs[test]), "score": pred})
        scores = (
            scores.sort_values(["date", "score", "security_id"], ascending=[True, False, True])
            .groupby("date", sort=False)
            .head(10)
        )
        scores.to_csv(out / "selections.csv.gz", index=False, compression={"method": "gzip", "mtime": 0})
        m = scores.assign(chosen=True).pivot(index="date", columns="security_id", values="chosen")
        members[name] = m.reindex(index=dates, columns=cols).eq(True)
        receipt.write_text(
            json.dumps(
                {
                    "sha256": digest,
                    "training_stock_days": int(train.sum()),
                    "scored_stock_days": int(test.sum()),
                    "last_target": str(dates.take(rows[train] + 1).max().date()),
                    "features": names,
                    "decision_cutoff": "previous session close",
                },
                indent=2,
            )
        )
    ret = {}
    coverage = {}
    for name, all_members in members.items():
        subset = all_members.columns[all_members.any()]
        # Capital neuf pour les trois comptes, veille de la première ouverture mesurée.
        sl = slice(dates[dates.searchsorted(START) - 1], END)
        m = all_members.loc[sl, subset]
        args = [
            panel.open.loc[sl, subset],
            panel.close.loc[sl, subset],
            m,
            panel.exits.base,
            panel.alert.loc[sl, subset],
            panel.undetermined.loc[sl, subset],
            10,
        ]
        for cost in (1, 2):
            book = ns.night_account(
                *args, cost / 1e4, cost / 1e4, panel.cash.loc[sl, subset], panel.factor_jump.loc[sl, subset]
            )
            ret[name + "_" + str(cost)] = book.returns.loc[START:END]
        lots = m.shift(1, fill_value=False)
        both = panel.auction_close.loc[sl, subset].shift(1, fill_value=False) & panel.auction_open.loc[sl, subset]
        coverage[name] = float((lots & both).sum().sum() / lots.sum().sum())
    df = pd.DataFrame(ret)
    capital = (df.add(1).prod() * 10000).to_dict()
    for name, other in (("H24", "H23"), ("H25", "H24")):
        out = OUT / name
        df[[name + "_1", other + "_1", name + "_2", other + "_2"]].to_csv(out / "daily.csv", index_label="date")
        stats = {
            "capital": {k: capital[k] for k in df if k.startswith((name, other))},
            "comparator": other,
            "mean_paired": ns.mean_test(df[name + "_1"] - df[other + "_1"]),
            "passed": capital[name + "_1"] > capital[other + "_1"],
            "sessions": len(df),
            "at_both_auctions": coverage[name],
        }
        (out / "summary.json").write_text(json.dumps(stats, indent=2))
        print(name, stats, flush=True)


if __name__ == "__main__":
    main()
