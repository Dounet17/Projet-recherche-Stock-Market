"""H19. Réseau de motifs intraday, un apprentissage puis une lecture chronologique."""

import sys
import warnings
import json

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.exceptions import ConvergenceWarning
from sklearn.neural_network import MLPClassifier
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

from prepare_remaining_data import CACHE, ROOT, json_dump
from run_index_shocks import BARS, EXPECTED, sessions

sys.path.insert(0, str(ROOT / "src"))
import index_shocks as ix
import minute_study as ms
from remaining_protocol import check_registered

OUT = ROOT / "reports/lab_2026-11/remaining/H19"
FEATURES = ["o", "h", "l", "c", "v"]


def examples(bars):
    """Barres déjà alignées au calendrier ; décision t avant la barre t, achat en t+1."""
    o, high, low, c, volume = bars.T
    previous = np.r_[o[0], c[:-1]]
    values = np.column_stack([np.log(c / o), np.log(high / low), np.log(c / previous), np.log1p(volume)])
    rows = []
    for t in range(30, len(c) - 15, 15):
        x = values[t - 30 : t].copy()
        if not np.isfinite(x).all() or not np.isfinite(o[t + 1]) or not np.isfinite(c[t + 15]):
            continue
        x[:, 3] -= x[:, 3].mean()
        rows.append((t, x.flatten(), o[t + 1], c[t + 15]))
    return rows


def sample(calendar):
    inputs, rows = [], []
    for session in calendar.itertuples(index=False):
        frame = pd.read_csv(
            BARS / f"bars_{session.date:%Y-%m-%d}.csv.gz",
            usecols=["requested", "returned", "mode", "t", *FEATURES],
        )
        ts = pd.to_datetime(frame.t, utc=True).dt.as_unit("ns").astype("int64")
        inside = (ts >= session.open_ns) & (ts < session.close_ns) & frame["mode"].eq("self")
        frame = frame.loc[inside].copy()
        frame["minute"] = ((ts[inside] - session.open_ns) // ms.MINUTE).to_numpy()
        if frame.duplicated(["requested", "minute"]).any() or (frame.requested != frame.returned).any():
            raise ValueError("Barre ambiguë")
        length = (session.close_ns - session.open_ns) // ms.MINUTE
        for symbol, part in frame.groupby("requested"):
            if symbol not in ix.SYMBOLS:
                continue
            bars = part.set_index("minute")[FEATURES].reindex(range(length)).to_numpy()
            for t, x, entry, leave in examples(bars):
                inputs.append(x)
                rows.append((session.date, symbol, t, ix.net_return(entry, leave, 1, ix.FEE_BPS[symbol])))
    return np.array(inputs, dtype=np.float32), pd.DataFrame(rows, columns=["date", "symbol", "minute", "net"])


def main(verify=False):
    check_registered("H19")
    if not verify and OUT.exists():
        raise FileExistsError(f"Résultats déjà archivés dans {OUT}. Utiliser --verify pour les reproduire.")
    ms.check_hashes(EXPECTED, ROOT)
    cal = sessions()
    train_x, train = sample(cal[cal.date < "2022"])
    scale = StandardScaler().fit(train_x)
    clf = MLPClassifier(
        hidden_layer_sizes=(64, 32), max_iter=8, random_state=42, batch_size=256, n_iter_no_change=9
    )
    with threadpool_limits(limits=3), warnings.catch_warnings():
        warnings.simplefilter("ignore", ConvergenceWarning)
        clf.fit(scale.transform(train_x), train.net.gt(0))
    import joblib

    CACHE.mkdir(parents=True, exist_ok=True)
    if not verify:
        joblib.dump((scale, clf), CACHE / "h19.joblib")
    test = cal[cal.date >= "2022"]
    x, opportunities = sample(test)
    with threadpool_limits(limits=3):
        opportunities["probability"] = clf.predict_proba(scale.transform(x))[:, 1]
    trades = opportunities[opportunities.probability > 0.5]
    dates = pd.DatetimeIndex(test.date)
    wealth = ix.portfolio(trades, dates)
    rng = np.random.default_rng(42)
    # Additionner les gains de tirages de mêmes effectifs, sans remise dans chaque strate.
    totals = np.zeros(1000)
    for _, part in opportunities.groupby(["symbol", opportunities.date.dt.year, "minute"]):
        n = int((part.probability > 0.5).sum())
        if n:
            pool = part.net.to_numpy()
            totals += [rng.choice(pool, n, replace=False).sum() for _ in range(1000)]
    random_mean = totals / max(len(trades), 1) * 1e4
    observed = trades.net.mean() * 1e4 if len(trades) else 0.0
    by_day = trades.groupby("date").net.mean()
    summary = dict(
        training_windows=len(train),
        test_windows=len(opportunities),
        trades=len(trades),
        active_days=len(by_day),
        final_usd=float(wealth.total.iloc[-1]),
        mean_trade_bp=float(observed),
        accuracy=float(((opportunities.probability > 0.5) == (opportunities.net > 0)).mean()),
        class_positive_share=float((opportunities.net > 0).mean()),
        train_epochs=clf.n_iter_,
        random_mean_bp=float(random_mean.mean()),
        random_95_bp=np.quantile(random_mean, [0.025, 0.975]).tolist(),
        p_session=float(stats.ttest_1samp(by_day, 0).pvalue) if len(by_day) > 1 else None,
    )
    summary["passes"] = bool(len(trades) and summary["final_usd"] > 10000 and observed > random_mean.mean())
    if verify:
        expected = json.loads((OUT / "summary.json").read_text())
        assert summary.keys() == expected.keys()
        for key, value in summary.items():
            np.testing.assert_allclose(value, expected[key], rtol=1e-8, atol=1e-10)
        history = pd.read_csv(OUT / "equity.csv", index_col="date")
        np.testing.assert_array_equal(history.index, wealth.index.strftime("%Y-%m-%d"))
        np.testing.assert_allclose(history[wealth.columns], wealth, rtol=1e-8, atol=1e-10)
        print("H19 reproduite sur toutes les séances.")
        return
    OUT.mkdir()
    opportunities.to_csv(OUT / "windows.csv.gz", index=False, compression={"method": "gzip", "mtime": 0})
    wealth.to_csv(OUT / "equity.csv", index_label="date")
    json_dump(OUT / "summary.json", summary)
    print(summary, flush=True)


if __name__ == "__main__":
    main(verify="--verify" in sys.argv)
