"""Lancement unique H46. --verify contrôle les comptes archivés sans nouvelle simulation."""

import argparse
import hashlib
import json
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import lab
import registry
import rotation_control as rc
import rotation_lists as lists
from universe_data import load_universe

LAB = ROOT / "reports/lab_2026-11"
HERE = LAB / "rotation_univers"
OUTPUT = HERE / "results"
PATHS = {
    "prices": ROOT / "data/universe_clean/prices_dev.parquet",
    "securities": ROOT / "data/universe_clean/securities_dev.parquet",
    "liquid": LAB / "liquid_fusion/results/scores.csv.gz",
    "sec": LAB / "stock_styles/results/scores.csv.gz",
    "index": LAB / "passive_indices/monthly.csv",
    "record": LAB / "price/results.csv",
    "protocol": HERE / "PROTOCOLE.md",
    "loader": ROOT / "src/universe_data.py",
    "model": ROOT / "src/lab.py",
    "selection": ROOT / "src/rotation_lists.py",
    "engine": ROOT / "src/rotation_control.py",
    "runner": Path(__file__),
}


def references():
    sp = pd.read_csv(PATHS["index"], index_col="month").query("study=='H42'").SP500TR
    expected = pd.period_range("2017-12", "2024-12", freq="M").astype(str)
    if (
        not sp.index.is_unique
        or not sp.loc["2017-12":].index.equals(expected)
        or not np.isfinite(sp).all()
        or sp.min() <= 0
    ):
        raise ValueError("S&P 500 Total Return incomplet")
    history = pd.read_csv(PATHS["record"], index_col="name")
    if not history.index.is_unique:
        raise ValueError("Résultats H03 en double")
    profile = history.loc["megacap_top1_mom"]
    checks = np.array([profile.benchmark_final, profile.final_capital], dtype=float)
    if profile.benchmark != "SPY" or not np.isfinite(checks).all() or min(checks) <= 0:
        raise ValueError("Références H03 incorrectes")
    return (
        float(10000 * sp.iloc[-1] / sp.loc["2017-12"]),
        float(profile.benchmark_final),
        float(profile.final_capital),
    )


def daily(market, dates, bids, case):
    """Recalcul individuel par lab.backtest, indépendant des facteurs groupés."""
    scenario, scale, _ = rc.CASES[case]
    columns = market.data.close.columns
    names = columns[np.unique(np.concatenate([g for g in bids if len(g)]))]
    panel = lab.Panel(
        *(
            getattr(market.data, k)[names]
            for k in ("open", "high", "low", "close", "volume")
        )
    )
    target = pd.DataFrame(np.nan, index=panel.dates, columns=names)
    target.loc[dates] = 0.0
    for day, ids in zip(dates, bids, strict=True):
        if len(ids):
            target.loc[day, columns[ids]] = 1 / len(ids)
    truth = lab.backtest(
        target,
        panel,
        cost_bps=market.data.cost_bps[names] * scale,
        exits=market.exits.loc[names, scenario],
    )
    track = rc.CASH * (1 + truth.returns).cumprod()
    track.index = panel.dates[panel.dates.get_indexer(track.index) + 1]
    return track.groupby(track.index.to_period("M")).last().to_numpy()


def audit(market, selection, book, ids, target, case, active, held):
    bids = [[int(x)] if x != book.cash else [] for x in target]
    if case == "cash_first":
        bids[0] = []
    if any(bids):
        compare = daily(market, selection["dates"], bids, case)
    else:
        compare = np.full(84, rc.CASH)
    passive = daily(market, selection["dates"][:1], [ids], case)
    for checked, expected in [(active, compare), (held, passive)]:
        np.testing.assert_allclose(checked, expected, rtol=1e-10, atol=1e-6)
    return float(max(np.abs(active - compare).max(), np.abs(held - passive).max()))


def draw_results(market, selection, book, benchmarks, tracks, checks):
    results, draws, universes, detail = [], [], [], []
    symbols = book.names.to_numpy()
    special = book.names.get_indexer(["TSLA#0", "NVDA#0"])
    for pool, seed in rc.SEEDS.items():
        initial = selection["pools"][pool]
        departed = market.exits.base.iloc[initial].notna()
        universes.extend(
            {"pool": pool, "security": k, "exited": v} for k, v in departed.items()
        )
        groups = rc.sample(initial, seed)
        targets = rc.choices(selection["score"], selection["ok"], groups)
        sample = pd.DataFrame(
            {
                "pool": pool,
                "draw": np.arange(rc.DRAWS),
                "names": ["|".join(s) for s in symbols[groups]],
                "contains_exit": market.exits.base.notna()
                .to_numpy()[groups]
                .any(axis=1),
            }
        )
        tsla, nvda = [(groups == k).any(axis=1) for k in special]
        subsets = {
            "neither": ~(tsla | nvda),
            "both": tsla & nvda,
            "only_TSLA": tsla & ~nvda,
            "only_NVDA": nvda & ~tsla,
        }
        for case in rc.CASES:
            central = case == "base"
            active, paths, retired, blocked = book.rotate(targets, case, paths=central)
            held, passive = book.hold(groups, case, paths=central)
            results.append(
                {
                    "pool": pool,
                    "case": case,
                    **rc.summarize(active, held, *benchmarks),
                    "n_exited": int((retired > 0).sum()),
                    "n_blocked": int((blocked > 0).sum()),
                }
            )
            sample["active_" + case] = active
            sample["held_" + case] = held
            if not central:
                continue
            sample["exits"] = retired
            sample["blocked"] = blocked
            for label, mask in subsets.items():
                if mask.any():
                    detail.append(
                        {
                            "pool": pool,
                            "subset": label,
                            **rc.summarize(active[mask], held[mask], *benchmarks),
                        }
                    )
            for suffix, path in [("active", paths), ("held", passive)]:
                for prob in [0.1, 0.5, 0.9]:
                    tracks[f"{pool}_{suffix}_p{int(prob * 100)}"] = np.quantile(
                        path, prob, axis=1
                    )
            # Inclure un cas de disparition ou de blocage lorsqu'il existe.
            pick = [0, 1, 2]
            for flag in [retired > 0, blocked > 0, sample.contains_exit.to_numpy()]:
                if flag.any():
                    pick.append(int(np.argmax(flag)))
            for j in sorted(set(pick)):
                error = audit(
                    market,
                    selection,
                    book,
                    groups[j],
                    targets[:, j],
                    case,
                    paths[:, j],
                    passive[:, j],
                )
                checks.append(
                    {"list": pool, "draw": j, "case": case, "max_error": error}
                )
        draws.append(sample)
        print(pool, "contrôle croisé terminé", flush=True)
    return {
        "draws": pd.concat(draws, ignore_index=True),
        "pools": pd.DataFrame(universes),
        "summary": pd.DataFrame(results),
        "conditional": pd.DataFrame(detail),
    }


def named_results(market, selection, book, benchmarks, tracks, checks, h32, h44):
    stats, orders = [], []
    decisions = selection["dates"]
    prior = book.days[book.start[1:] - 2]
    calendar = prior.insert(0, prior[0])
    symbols = book.names.to_numpy()
    aliases = (
        pd.concat([h32, h44])
        .drop_duplicates(["decision", "security_id"])
        .set_index(["decision", "security_id"])
        .symbol
    )
    for label, seq in selection["lists"].items():
        for renew in [False] if label == "original" else [False, True]:
            group = seq if renew else np.broadcast_to(seq[0], seq.shape)
            key = label + ("_rolling" if renew else "_fixed")
            target = rc.choices(selection["score"], selection["ok"], group[:, None, :])
            direct = lists.winner(selection["score"], selection["ok"], group)
            np.testing.assert_array_equal(
                target[:, 0], np.where(direct < 0, book.cash, direct)
            )
            for i, ids in enumerate(group):
                date = calendar[i] if renew else calendar[0]
                ids = symbols[ids]
                orders.append(
                    {
                        "portfolio": key,
                        "list_date": date.date(),
                        "decision": decisions[i].date(),
                        "score_date": decisions[i].date() if i else "2017-12-01",
                        "trade": book.days[book.start[i]].date(),
                        "ids": "|".join(ids),
                        "symbols": "|".join(
                            aliases.get((date, sid), sid.split("#")[0]) for sid in ids
                        ),
                        "order": "CASH" if direct[i] < 0 else symbols[direct[i]],
                    }
                )
            for case in rc.CASES:
                active, paths, retired, blocked = book.rotate(target, case, paths=True)
                held, passive = book.hold(group[:1], case, paths=True)
                # Ordres mensuels de la règle et achat unique des témoins vérifiés par un deuxième calcul.
                error = audit(
                    market,
                    selection,
                    book,
                    group[0],
                    target[:, 0],
                    case,
                    paths[:, 0],
                    passive[:, 0],
                )
                checks.append(
                    {"list": key, "draw": -1, "case": case, "max_error": error}
                )
                neutral = daily(market, decisions, group, case) if renew else None
                if case == "base":
                    tracks[key] = paths[:, 0]
                    if renew:
                        tracks[label + "_equal"] = neutral
                    else:
                        tracks[label + "_hold"] = passive[:, 0]
                stats.append(
                    {
                        "portfolio": key,
                        "case": case,
                        "active": active[0],
                        "held": held[0],
                        "renewed_equal": neutral[-1] if renew else None,
                        "exited": retired[0],
                        "blocked": blocked[0],
                        "ahead_both": active[0] > max(held[0], benchmarks[0]),
                    }
                )
    return {"accounts": pd.DataFrame(stats), "orders": pd.DataFrame(orders)}


def checksum(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def verify(where=OUTPUT):
    manifest = json.loads((where / "manifest.json").read_text())
    for name, value in manifest["outputs"].items():
        if checksum(where / name) != value:
            raise ValueError(f"{name} modifié")
    sp, spy, record = references()
    np.testing.assert_allclose(manifest["references"], [sp, spy, record], rtol=1e-12)
    summary = pd.read_csv(where / "summary.csv").set_index(["pool", "case"])
    frames = pd.read_csv(where / "monthly.csv", index_col="month")
    assert list(frames.index) == list(
        pd.period_range("2018-01", "2024-12", freq="M").astype(str)
    )
    draws = pd.read_csv(where / "draws.csv.gz")
    universe = pd.read_csv(where / "pools.csv")
    assert len(draws) == 3 * rc.DRAWS and len(summary) == 3 * len(rc.CASES)
    for pool, seed in rc.SEEDS.items():
        subset = draws.loc[draws.pool == pool].sort_values("draw")
        names = universe.loc[universe.pool == pool].security.to_numpy()
        chosen = rc.sample(np.arange(len(names)), seed)
        assert subset.names.tolist() == ["|".join(x) for x in names[chosen]]
        for case in rc.CASES:
            expected = rc.summarize(
                subset["active_" + case].to_numpy(),
                subset["held_" + case].to_numpy(),
                sp,
                spy,
                record,
            )
            for k, value in expected.items():
                np.testing.assert_allclose(
                    value, summary.loc[(pool, case), k], rtol=1e-9, atol=1e-5
                )
        for label in ["active", "held"]:
            np.testing.assert_allclose(
                frames.iloc[-1][pool + "_" + label + "_p50"],
                subset[label + "_base"].median(),
                rtol=1e-9,
            )
    accounts = pd.read_csv(where / "accounts.csv").query("case=='base'")
    assert len(accounts) == 7
    for r in accounts.itertuples():
        np.testing.assert_allclose(r.active, frames.iloc[-1][r.portfolio])
        np.testing.assert_allclose(
            r.held, frames.iloc[-1][r.portfolio.split("_")[0] + "_hold"]
        )
    assert pd.read_csv(where / "checks.csv").max_error.max() < 1e-5
    status = (
        "echec"
        if 2 * summary.loc[("liquid50", "base"), "wins_both"] <= rc.DRAWS
        else "nulle"
    )
    print("H46", status, "· résultats vérifiés", flush=True)


def run():
    registry.require("H46")
    if OUTPUT.exists():
        raise FileExistsError("Sorties H46 déjà présentes. Utiliser --verify.")
    print("Chargement 2016–2024", flush=True)
    market = load_universe(benchmarks=())
    data = market.data
    h32, h44 = [
        pd.read_csv(PATHS[k], parse_dates=["decision"]) for k in ("liquid", "sec")
    ]
    assert data.dates[-1] == pd.Timestamp("2024-12-31")
    selection = lists.prepare(data, h32, h44)
    book = rc.Book(
        data.open,
        data.close,
        data.cost_bps,
        market.exits,
        selection["dates"],
        lab.DEV_END,
    )
    assert book.days[book.start[0]] == pd.Timestamp(lab.DEV_START)
    bench = references()
    checks = []
    tracks = {"month": book.days[book.month_ends].strftime("%Y-%m")}
    print("Signaux et univers prêts", flush=True)
    tables = draw_results(market, selection, book, bench, tracks, checks)
    tables.update(
        named_results(market, selection, book, bench, tracks, checks, h32, h44)
    )
    tables["monthly"] = pd.DataFrame(tracks)
    tables["checks"] = pd.DataFrame(checks)
    with tempfile.TemporaryDirectory(dir=HERE) as tmp:
        dest = Path(tmp) / "results"
        dest.mkdir()
        for k, frame in tables.items():
            name = k + (".csv.gz" if k == "draws" else ".csv")
            frame.to_csv(
                dest / name,
                index=False,
                float_format="%.14g",
                compression={"method": "gzip", "mtime": 0} if k == "draws" else None,
            )
        manifest = {
            "references": bench,
            "seeds": rc.SEEDS,
            "draws": rc.DRAWS,
            "inputs": {str(p.relative_to(ROOT)): checksum(p) for p in PATHS.values()},
            "outputs": {p.name: checksum(p) for p in sorted(dest.iterdir())},
        }
        (dest / "manifest.json").write_text(
            json.dumps(manifest, indent=2, ensure_ascii=False) + "\n"
        )
        verify(dest)
        dest.rename(OUTPUT)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true")
    if parser.parse_args().verify:
        verify()
    else:
        run()
