"""Calcul unique H47–H50. --verify contrôle les journaux archivés sans nouvelle simulation."""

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
import public_inputs as data
import registry
from public_account import BASE, Scenario, account
from public_rules import contemporaneous_symbol, plan, targets
from public_statistics import bootstrap, holm

HERE = data.LAB / "rotation_publique"
OUT = HERE / "results"
CODES = ("H47", "H48", "H49", "H50")
SCENARIOS = {
    "base": BASE,
    "fees_x2": Scenario(cost=2),
    "free": Scenario(cost=0),
    "delay": Scenario(delay=2),
    "separate": Scenario(separate=True),
    "no_haircut": Scenario(haircut=0),
    "total_loss": Scenario(haircut=1),
}
TRACKED = [
    *(
        ROOT / ("src/" + name + ".py")
        for name in (
            "public_account",
            "public_inputs",
            "public_rules",
            "public_statistics",
        )
    ),
    Path(__file__).resolve(),
    HERE / "PROTOCOLE.md",
]
TERMS = ("historical", "design", "full", "first", "second")


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def pack(path, rows):
    df = rows if isinstance(rows, pd.DataFrame) else pd.DataFrame(rows)
    compression = {"method": "gzip", "mtime": 0} if path.suffix == ".gz" else None
    df.to_csv(path, index=False, float_format="%.15g", compression=compression)


def windows(code):
    first = 2000 if code == "H49" else 1997
    return {
        "historical": (first, 2017),
        "design": (2018, 2024),
        "full": (first, 2024),
        "first": (first, 2006),
        "second": (2007, 2017),
    }


def log_decisions(study, market, choices):
    for item in choices:
        day = market.days[item.decision]
        published = item.filing

        def name(k, day=day, published=published):
            key = market.names[k]
            return contemporaneous_symbol(key, day) if published else key

        original = (
            published.keys[: 7 if study == "H47" else 10]
            if published
            else item.eligible
        )
        yield {
            "decision": day.date().isoformat(),
            "execution": market.days[item.decision + 1].date().isoformat(),
            "accession": published.accession if published else "",
            "as_of": published.as_of.date().isoformat() if published else "",
            "filed": published.filed.date().isoformat() if published else "",
            "source": published.source if published else "",
            "universe": len(original),
            "candidates": "|".join(name(k) for k in original)
            if published or study == "H49"
            else "",
            "ranked": "|".join(name(k) for k in item.ranked[:40]),
            "scores": "|".join(f"{z:.10f}" for z in item.scores[:40]),
            "filter": "|".join(str(int(v)) for v in item.above),
            "selected": "|".join(name(k) for k in item.active),
            "asset_ids": "|".join(market.names[k] for k in item.active),
            "slots": item.slots,
        }


def measure(folder):
    stock = data.stocks()
    docs, ids = data.read_filings(stock)
    sectors = data.sectors()
    alternate = data.sectors(adjusted=True)
    pack(folder / "links.csv", ids)
    stats = []
    series = []
    days = []
    actions = []
    transactions = []
    resamples = []
    ranks = {}
    sensitivity = []
    windows5 = []
    for code in CODES:
        market = sectors if code == "H49" else stock
        print("Calcul du protocole", code, flush=True)
        for period, (start, end) in windows(code).items():
            chosen = plan(code, market, start, end, docs, rank_cache=ranks)
            actions.extend(
                {"code": code, "period": period, **row}
                for row in log_decisions(code, market, chosen)
            )
            a, b = market.interval(start, end)
            idx = market.days[a : b + 1]
            sp = 10_000 * market.sp[a : b + 1] / market.sp[a]
            ref = pd.Series(sp, index=idx.to_period("M")).groupby(level=0).last()

            def collect(
                key,
                acct,
                *,
                code=code,
                period=period,
                start=start,
                end=end,
                sp=sp,
                idx=idx,
                ref=ref,
            ):
                level = acct.monthly()
                if not level.index.equals(ref.index) or level.iloc[0] != 10_000:
                    raise RuntimeError("Base ou alignement incorrect")
                years = level.loc[level.index.month == 12]
                annual = years.pct_change(fill_method=None)
                annual_ref = ref.loc[years.index].pct_change(fill_method=None)
                stats.append(
                    {
                        "code": code,
                        "period": period,
                        "start": start,
                        "end": end,
                        "case": key,
                        "index": sp[-1],
                        "index_drawdown": (sp / np.maximum.accumulate(sp) - 1).min(),
                        "index_cagr": (sp[-1] / 10_000) ** (1 / (end - start + 1)) - 1,
                        "years_ahead": int((annual > annual_ref).sum()),
                        **acct.stats(),
                    }
                )
                series.append(
                    pd.DataFrame(
                        {
                            "code": code,
                            "period": period,
                            "case": key,
                            "month": level.index.astype(str),
                            "net": level.to_numpy(),
                            "index": ref.to_numpy(),
                        }
                    )
                )
                if key == "base":
                    days.append(
                        pd.DataFrame(
                            {
                                "code": code,
                                "period": period,
                                "date": idx,
                                "net": acct.equity,
                                "cash": acct.funds,
                                "index": sp,
                            }
                        )
                    )
                    transactions.extend([(code, period, *row) for row in acct.journal])
                    if period == "historical":
                        for block in (12, 3, 24):
                            if level.min() <= 0:
                                # Une ruine est un échec. La moyenne logarithmique n'est plus finie.
                                result = {
                                    "n": len(level) - 1,
                                    "block": block,
                                    "log_gap": None,
                                    "lower": None,
                                    "upper": None,
                                    "p": 1.0,
                                }
                            else:
                                delta = np.diff(
                                    np.log(level.to_numpy() / ref.to_numpy())
                                )
                                result = bootstrap(delta, block)
                            resamples.append({"code": code, **result})

            weights = targets(code, chosen)
            extensive = period in ("historical", "design", "full")
            for key, scenario in SCENARIOS.items():
                if key == "base" or extensive:
                    collect(
                        key,
                        account(
                            market, weights, start, end, scenario, record=key == "base"
                        ),
                    )
            for key in ("initial", "renewed"):
                collect(key, account(market, targets(code, chosen, key), start, end))
            if not extensive:
                continue
            if code in ("H47", "H48"):
                older = plan(code, market, start, end, docs, lag=1)
                collect(
                    "late_filing", account(market, targets(code, older), start, end)
                )
                keys = {
                    k
                    for row in chosen
                    if row.filing
                    for k in row.filing.keys[: 7 if code == "H47" else 10]
                }
                sets = [(k,) for k in sorted(keys)]
                sets.append((stock.names.index("TSLA"), stock.names.index("NVDA")))
                for omit in sets:
                    without = plan(
                        code, market, start, end, docs, exclude=frozenset(omit)
                    )
                    chk = account(market, targets(code, without), start, end)
                    sensitivity.append(
                        {
                            "code": code,
                            "period": period,
                            "removed": "|".join(stock.names[j] for j in omit),
                            "net": chk.equity[-1],
                            "index": sp[-1],
                            "drawdown": chk.stats()["drawdown"],
                        }
                    )
            elif code == "H49":
                adj = plan(code, alternate, start, end)
                collect("adjusted", account(alternate, targets(code, adj), start, end))
        lo, hi = windows(code)["full"]
        for year in range(lo, hi - 3):
            signals = plan(code, market, year, year + 4, docs, rank_cache=ranks)
            acct = account(market, targets(code, signals), year, year + 4)
            a, b = market.interval(year, year + 4)
            windows5.append(
                {
                    "code": code,
                    "start": year,
                    "end": year + 4,
                    "net": acct.equity[-1],
                    "index": 10_000 * market.sp[b] / market.sp[a],
                }
            )
    summary = pd.DataFrame(stats)
    evidence = pd.DataFrame(resamples)
    evidence["holm4"] = evidence.groupby("block").p.transform(holm)
    verdicts = classify(summary, evidence)
    pack(folder / "accounts.csv", summary)
    pack(folder / "monthly.csv.gz", pd.concat(series, ignore_index=True))
    pack(folder / "daily.csv.gz", pd.concat(days, ignore_index=True))
    pack(folder / "decisions.csv.gz", actions)
    pack(
        folder / "trades.csv.gz",
        pd.DataFrame(
            transactions,
            columns=[
                "code",
                "period",
                "date",
                "asset",
                "side",
                "amount",
                "fees",
                "haircut",
            ],
        ),
    )
    pack(folder / "inference.csv", evidence)
    pack(folder / "without.csv", sensitivity)
    pack(folder / "five_years.csv", windows5)
    pack(folder / "verdicts.csv", verdicts)


def classify(summary, evidence):
    out = []
    for code in CODES:
        frame = summary.loc[summary.code == code].set_index(["period", "case"])
        test = evidence.loc[(evidence.code == code) & (evidence.block == 12)].iloc[0]

        def beats(period, key="base", frame=frame):
            row = frame.loc[(period, key)]
            return bool(row.net > row["index"])

        success = all(beats(p) for p in TERMS) and all(
            beats("historical", k) for k in ("delay", "separate", "fees_x2")
        )
        status = (
            "echec"
            if not beats("historical")
            else "reussie"
            if success and test.holm4 < 0.05
            else "nulle"
        )
        out.append(
            {
                "code": code,
                "economic": success,
                "p": test.p,
                "holm4": test.holm4,
                "status": status,
            }
        )
    return pd.DataFrame(out)


def verify(folder):
    content = json.loads((folder / "manifest.json").read_text())
    for name, value in content["outputs"].items():
        if sha(folder / name) != value:
            raise ValueError("Sortie modifiée " + name)
    accounts = pd.read_csv(folder / "accounts.csv")
    evidence = pd.read_csv(folder / "inference.csv")
    # Un vecteur de probabilités toutes égales à 1 est lu comme entier par défaut.
    verdicts = pd.read_csv(folder / "verdicts.csv", dtype={"p": float, "holm4": float})
    evidence = evidence.astype({"p": float, "holm4": float})
    pd.testing.assert_frame_equal(verdicts, classify(accounts, evidence))
    monthly = pd.read_csv(folder / "monthly.csv.gz")
    daily = pd.read_csv(folder / "daily.csv.gz")
    actions = pd.read_csv(folder / "decisions.csv.gz", keep_default_na=False)
    trades = pd.read_csv(folder / "trades.csv.gz")
    for row in accounts.itertuples(index=False, name=None):
        code, period, start, end, key = row[:5]
        part = monthly[
            (monthly.code == code) & (monthly.period == period) & (monthly.case == key)
        ]
        n = 12 * (end - start + 1) + 1
        assert len(part) == n and part.net.iloc[0] == 10_000
        agg = accounts[
            (accounts.code == code)
            & (accounts.period == period)
            & (accounts.case == key)
        ].iloc[0]
        np.testing.assert_allclose(
            part.iloc[-1][["net", "index"]].to_numpy(dtype=float),
            [agg.net, agg["index"]],
            rtol=1e-10,
        )
        if key != "base":
            continue
        tape = daily[(daily.code == code) & (daily.period == period)]
        ledger = trades[(trades.code == code) & (trades.period == period)]
        assert ledger.date.is_monotonic_increasing and tape.date.is_monotonic_increasing
        assert (tape.cash >= 0).all() and (tape.net >= tape.cash - 1e-7).all()
        group = tape.groupby(tape.date.str[:7]).last()
        np.testing.assert_allclose(group.net, part.net, rtol=1e-10)
        np.testing.assert_allclose(ledger.fees.sum(), agg.fees, rtol=1e-10)
        np.testing.assert_allclose(
            10_000 - ledger.amount.sum() - ledger.fees.sum(), agg.net, atol=0.00001
        )
        act = actions[(actions.code == code) & (actions.period == period)]
        assert len(act) == (4 if code == "H50" else 12) * (end - start + 1)
        assert (act.execution > act.decision).all()
        if code in ("H47", "H48"):
            unavailable = act.filed.eq("")
            assert (
                act.loc[~unavailable, "filed"]
                < act.loc[~unavailable, "decision"].str[:7] + "-01"
            ).all()
            assert (
                act.loc[unavailable, "universe"].eq(0).all()
                and act.loc[unavailable, "asset_ids"].eq("").all()
            )
    return verdicts


def run():
    if OUT.exists():
        raise FileExistsError("Résultats déjà archivés")
    for code in CODES:
        if (
            registry.require(code)["protocole"]
            != "reports/lab_2026-11/rotation_publique/PROTOCOLE.md"
        ):
            raise ValueError(code)
    manifest = {
        "inputs": {str(p.relative_to(ROOT)): sha(p) for p in data.SOURCES},
        "code": {str(p.relative_to(ROOT)): sha(p) for p in TRACKED},
        "numpy": np.__version__,
        "pandas": pd.__version__,
    }
    with tempfile.TemporaryDirectory(dir=HERE) as tmp:
        folder = Path(tmp) / "results"
        folder.mkdir()
        measure(folder)
        manifest["outputs"] = {p.name: sha(p) for p in sorted(folder.iterdir())}
        (folder / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
        folder.rename(OUT)
    return verify(OUT)


if __name__ == "__main__":
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument("--verify", action="store_true")
    args = arg.parse_args()
    print((verify(OUT) if args.verify else run()).to_string(index=False))
