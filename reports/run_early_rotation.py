"""Étude H52–H54 avant 1997 et relecture de ses seules archives."""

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

import registry
from early_rotation import (
    CODES,
    SCENARIOS,
    WINDOWS,
    combine,
    evaluate,
    rotation,
    snapshots,
    year_levels,
)
from public_account import account
from public_rules import Market, plan, targets

HERE = ROOT / "reports/lab_2026-11/early_rotation"
ARCHIVE = ROOT / "reports/lab_2026-11/rotation_publique/results"
HISTORY = ROOT / "data/historical_members"
CAPS = ROOT / "data/dated_caps"
FACTORS = ROOT / "data/french/factors_data.parquet"
OUTPUT = HERE / "results"
PROTOCOL = HERE / "PROTOCOLE.md"
SOURCES = (
    HISTORY / "membership.parquet",
    HISTORY / "prices.parquet",
    HISTORY / "benchmark.csv",
    CAPS / "caps.parquet",
    CAPS / "gspc.parquet",
    FACTORS,
    *(
        ARCHIVE / f
        for f in ("daily.csv.gz", "monthly.csv.gz", "accounts.csv", "manifest.json")
    ),
)
TRACKED = (
    Path(__file__).resolve(),
    PROTOCOL,
    *(
        ROOT / "src" / n
        for n in (
            "early_rotation.py",
            "public_rules.py",
            "public_account.py",
            "public_statistics.py",
        )
    ),
)


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def write(folder, name, table):
    table.to_csv(
        folder / name,
        index=False,
        float_format="%.15g",
        compression={"method": "gzip", "mtime": 0} if name.endswith(".gz") else None,
    )


def source():
    factors = pd.read_parquet(FACTORS, columns=["Mkt-RF", "RF"]).loc["1970":"1996"]
    days = factors.index.as_unit("us")
    sp = pd.read_parquet(CAPS / "gspc.parquet").set_index("date").close
    bench = (
        pd.read_csv(HISTORY / "benchmark.csv", index_col="year").sp500_percent.loc[
            1972:1996
        ]
        / 100
    )
    if (
        not sp.index.equals(days)
        or len(days) != 6825
        or len(bench) != 25
        or not np.isfinite(bench).all()
    ):
        raise ValueError("Calendrier ou référence incomplets")
    history = pd.read_parquet(
        HISTORY / "membership.parquet", filters=[("start", "<=", days[-1])]
    )
    names = tuple(sorted(history.ticker.unique()))
    keys = {n: i for i, n in enumerate(names)}
    members = np.zeros((len(days), len(names)), dtype=bool)
    for row in history.itertuples(index=False):
        stop = len(days) if pd.isna(row.end) else days.searchsorted(row.end)
        members[days.searchsorted(row.start) : stop, keys[row.ticker]] = True
    bars = pd.read_parquet(
        HISTORY / "prices.parquet",
        columns=["ticker", "date", "source", "adj_close"],
        filters=[("date", ">=", days[0]), ("date", "<=", days[-1])],
    )
    usable = (
        bars.ticker.isin(keys) & bars.source.ne("carried-patch") & bars.adj_close.gt(0)
    )
    prices = (
        bars[usable]
        .pivot(index="date", columns="ticker", values="adj_close")
        .reindex(index=days, columns=names)
        .to_numpy()
    )
    base = Market(days, names, prices, members, sp.to_numpy())
    french = (1 + factors["Mkt-RF"] + factors.RF).cumprod().to_numpy()
    proxy = Market(days, names, prices, members, french)
    caps = pd.read_parquet(CAPS / "caps.parquet")
    if len(caps) != 26000 or len(names) != 1037 or caps.date.nunique() != 52:
        raise ValueError("Appartenance ou arrêtés inattendus")
    return base, proxy, caps, bench


def choices_record(market, candidates, code, period, variant):
    out = []
    for choice in candidates:
        snap = choice.filing
        i = choice.decision

        def labels(indices):
            return "|".join(market.names[j] for j in indices)

        out.append(
            {
                "code": code,
                "period": period,
                "case": variant,
                "decision": market.days[i].date().isoformat(),
                "execution": market.days[i + 1].date().isoformat(),
                "as_of": "" if snap is None else snap.as_of.date().isoformat(),
                "admissible_from": ""
                if snap is None
                else snap.start.date().isoformat(),
                "candidates": "" if snap is None else labels(snap.keys),
                "admissible": len(choice.eligible),
                "ranked": labels(choice.ranked[:40]),
                "scores": "|".join(f"{r:.10f}" for r in choice.scores[:40]),
                "selected": labels(choice.active),
            }
        )
    return out


def measure_early(folder, market, proxy, caps, bench):
    if not market.days.equals(proxy.days):
        raise ValueError("Références incompatibles")
    reference = snapshots(market, caps)
    old = snapshots(market, caps, 12)
    rows, years, months, days, movements, decisions = [], [], [], [], [], []
    cache = {}
    for period, (start, end) in WINDOWS.items():
        first, last = market.interval(start, end)
        dates = market.days[first : last + 1]
        french = 10_000 * (proxy.sp[first : last + 1] / proxy.sp[first])
        sp = 10_000 * np.r_[1, (1 + bench.loc[start:end]).cumprod().to_numpy()]
        active = rotation(market, reference, start, end)
        group = plan("H50", market, start, end, rank_cache=cache)
        decisions.extend(choices_record(market, active, "H52", period, "base"))
        decisions.extend(choices_record(market, group, "H53", period, "base"))
        scenarios = {"base": (SCENARIOS["base"], active, group, "strategy")}
        if period == "historical":
            for k, sc in SCENARIOS.items():
                scenarios[k] = (sc, active, group, "strategy")
            for k in ("initial", "renewed"):
                scenarios[k] = (SCENARIOS["base"], active, group, k)
            delayed = rotation(market, old, start, end)
            adjusted = plan("H50", proxy, start, end, rank_cache={})
            decisions.extend(choices_record(market, delayed, "H52", period, "data"))
            decisions.extend(choices_record(market, adjusted, "H53", period, "data"))
            scenarios["data"] = (SCENARIOS["base"], delayed, adjusted, "strategy")
        for case, (sc, a, b, control) in scenarios.items():
            save = case == "base"
            left = account(
                market, targets("H47", a, control), start, end, sc, record=save
            )
            right = account(
                market, targets("H50", b, control), start, end, sc, record=save
            )
            joined = combine(left, right)
            for code, acc in zip(CODES, (left, right, joined), strict=True):
                key = {"code": code, "period": period, "case": case}
                basic = acc.stats()
                if code == "H54" and basic["net"] > 0:
                    basic["final_share_left"] = left.equity[-1] / 2 / basic["net"]
                y = year_levels(dates, acc.equity).to_frame("net")
                y["sp500"] = sp
                y["french"] = year_levels(dates, french)
                y["wins"] = y.net.pct_change() > y.sp500.pct_change()
                rows.append(
                    {
                        **key,
                        "start": start,
                        "end": end,
                        **basic,
                        "sp500": sp[-1],
                        "french": french[-1],
                        "years_ahead": int(y.wins.sum()),
                    }
                )
                monthly = acc.monthly()
                months.append(
                    pd.DataFrame(
                        {
                            "month": monthly.index.astype(str),
                            "net": monthly.to_numpy(),
                            **key,
                        }
                    )
                )
                if save:
                    years.append(y.reset_index().assign(**key))
                    days.append(
                        pd.DataFrame(
                            {"date": dates, "net": acc.equity, "cash": acc.funds, **key}
                        )
                    )
                    for day, symbol, kind, amount, fees, loss in acc.journal:
                        movements.append(
                            {
                                **key,
                                "date": day,
                                "id": symbol,
                                "side": kind,
                                "amount": amount,
                                "fees": fees,
                                "loss": loss,
                            }
                        )
    accounts, annual = pd.DataFrame(rows), pd.concat(years, ignore_index=True)
    stats, verdicts = evaluate(accounts, annual)
    for file, frame in {
        "accounts.csv": accounts,
        "annual.csv": annual,
        "monthly.csv.gz": pd.concat(months),
        "daily.csv.gz": pd.concat(days),
        "trades.csv.gz": pd.DataFrame(movements),
        "decisions.csv.gz": pd.DataFrame(decisions),
        "inference.csv": stats,
        "verdicts.csv": verdicts,
    }.items():
        write(folder, file, frame)


def descriptive(folder, archive=ARCHIVE):
    """Combinaison sans transfert à partir des comptes connus H47 et H50 uniquement."""
    fingerprints = json.loads((archive / "manifest.json").read_text())["outputs"]
    for file in ("monthly.csv.gz", "daily.csv.gz", "accounts.csv"):
        if digest(archive / file) != fingerprints[file]:
            raise ValueError("Les comptes déjà connus ont changé")
    monthly = pd.read_csv(archive / "monthly.csv.gz")
    daily = pd.read_csv(archive / "daily.csv.gz")
    accounts = pd.read_csv(archive / "accounts.csv")

    def common(frame, keys):
        a, b = [
            frame.loc[frame.code == code].set_index(keys) for code in ("H47", "H50")
        ]
        matched = a.join(
            b, lsuffix="_a", rsuffix="_b", how="inner", validate="one_to_one"
        )
        np.testing.assert_allclose(matched.index_a, matched.index_b)
        return matched.assign(
            net=(matched.net_a + matched.net_b) / 2, benchmark=matched.index_a
        ).reset_index()

    m = common(monthly, ["period", "case", "month"])
    d = common(daily, ["period", "date"])
    s = common(accounts, ["period", "case"])
    s["cagr"] = (s.net / 10_000) ** (1 / (s.end_a - s.start_a + 1)) - 1
    s["fees"] = (s.fees_a + s.fees_b) / 2
    s["orders"] = s.orders_a + s.orders_b
    s["final_share_left"] = s.net_a / 2 / s.net
    s["drawdown"] = np.nan
    s["years_ahead"] = np.nan
    for i, r in s.iterrows():
        ts = m[(m.period == r.period) & (m.case == r["case"])]
        np.testing.assert_allclose(
            [ts.net.iloc[0], ts.net.iloc[-1]], [10_000, r.net], rtol=1e-10
        )
        yr = ts[ts.month.str.endswith("-12")]
        s.loc[i, "years_ahead"] = (
            yr.net.pct_change() > yr.benchmark.pct_change()
        ).sum()
        if r["case"] == "base":
            x = d[d.period == r.period]
            np.testing.assert_allclose(x.net.iloc[-1], r.net, rtol=1e-10)
            s.loc[i, "drawdown"] = (x.net / x.net.cummax() - 1).min()
    write(
        folder,
        "post_accounts.csv",
        s[
            [
                "period",
                "case",
                "start_a",
                "end_a",
                "net",
                "benchmark",
                "cagr",
                "fees",
                "orders",
                "drawdown",
                "final_share_left",
                "years_ahead",
            ]
        ].rename(columns={"start_a": "start", "end_a": "end"}),
    )
    write(
        folder,
        "post_monthly.csv.gz",
        m[["period", "case", "month", "net", "benchmark"]],
    )
    write(folder, "post_daily.csv.gz", d[["period", "date", "net", "benchmark"]])


def verify(folder):
    expected = json.loads((folder / "manifest.json").read_text())
    for name, value in expected["outputs"].items():
        if digest(folder / name) != value:
            raise ValueError(f"Archive modifiée {name}")
    accounts = pd.read_csv(folder / "accounts.csv")
    annual = pd.read_csv(folder / "annual.csv")
    monthly = pd.read_csv(folder / "monthly.csv.gz")
    daily = pd.read_csv(folder / "daily.csv.gz")
    orders = pd.read_csv(folder / "trades.csv.gz")
    signals = pd.read_csv(folder / "decisions.csv.gz", keep_default_na=False)
    assert (signals.decision < signals.execution).all()
    active = signals[signals.code == "H52"]
    assert (active.admissible_from <= active.decision).all() and (
        active.as_of < active.admissible_from
    ).all()
    assert active.candidates.str.split("|", regex=False).map(len).eq(7).all()
    assert (
        len(accounts) == 51
        and not accounts.duplicated(["code", "period", "case"]).any()
    )
    for (period, case), g in accounts.groupby(["period", "case"]):
        s = g.set_index("code")
        a, b, c = (s.loc[k] for k in CODES)
        assert (
            np.isclose(c.net, (a.net + b.net) / 2) and c.orders == a.orders + b.orders
        )
        group = monthly[(monthly.period == period) & (monthly.case == case)].pivot(
            index="month", columns="code", values="net"
        )
        np.testing.assert_allclose(group.H54, (group.H52 + group.H53) / 2, rtol=1e-10)
        np.testing.assert_allclose(group.iloc[0], 10_000)
        np.testing.assert_allclose(
            group.iloc[-1], s.loc[list(CODES), "net"], rtol=1e-10
        )
        assert len(group) == 1 + 12 * (a.end - a.start + 1)
        if case != "base":
            continue
        tape = daily[daily.period == period].pivot(
            index="date", columns="code", values="net"
        )
        assert (tape >= 0).all().all()
        np.testing.assert_allclose(tape.H54, (tape.H52 + tape.H53) / 2, rtol=1e-10)
        np.testing.assert_allclose(
            tape.groupby(tape.index.str[:7]).last(), group, rtol=1e-10
        )
        for code, line in zip(CODES[:2], (a, b), strict=True):
            log = orders[(orders.code == code) & (orders.period == period)]
            assert len(log) - sum(log.side == "blocked") == line.orders
            np.testing.assert_allclose(
                10_000 - log.amount.sum() - log.fees.sum(), line.net, atol=1e-5
            )
            np.testing.assert_allclose(log.fees.sum(), line.fees, atol=1e-5)
            times = signals[
                (signals.period == period)
                & (signals.code == code)
                & (signals.case == "base")
            ]
            assert len(times) == (12 if code == "H52" else 4) * (
                line.end - line.start + 1
            )
    data, verdicts = evaluate(accounts, annual)
    for file, frame in [("inference.csv", data), ("verdicts.csv", verdicts)]:
        pd.testing.assert_frame_equal(
            pd.read_csv(folder / file),
            frame,
            check_dtype=False,
            check_exact=False,
            rtol=1e-8,
            atol=1e-9,
        )
    post = pd.read_csv(folder / "post_accounts.csv")
    later = pd.read_csv(folder / "post_daily.csv.gz")
    assert post.period.nunique() == 5 and len(post) == 33
    for r in post[post.case == "base"].itertuples():
        path = later[later.period == r.period]
        np.testing.assert_allclose(
            [r.net, r.benchmark], [path.net.iloc[-1], path.benchmark.iloc[-1]]
        )
    return verdicts


def run():
    if OUTPUT.exists():
        raise FileExistsError("Résultats déjà archivés")
    for code in CODES:
        if registry.require(code)["protocole"] != str(PROTOCOL.relative_to(ROOT)):
            raise ValueError("Protocole incorrect")
    manifest = {
        "inputs": {str(p.relative_to(ROOT)): digest(p) for p in SOURCES},
        "code": {str(p.relative_to(ROOT)): digest(p) for p in TRACKED},
        "numpy": np.__version__,
        "pandas": pd.__version__,
    }
    with tempfile.TemporaryDirectory(dir=HERE) as temp:
        folder = Path(temp) / "results"
        folder.mkdir()
        measure_early(folder, *source())
        descriptive(folder)
        manifest["outputs"] = {p.name: digest(p) for p in sorted(folder.iterdir())}
        (folder / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
        folder.rename(OUTPUT)
    return verify(OUTPUT)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--verify", action="store_true")
    args = cli.parse_args()
    print((verify(OUTPUT) if args.verify else run()).to_string(index=False))
