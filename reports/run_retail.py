"""H51. Une seule simulation ou vérification des comptes archivés sans nouvelle exécution."""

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
from retail import BASE, Costs, choose, random_choices, simulate
from retail_inputs import H47, HERE, SOURCES, market, name

OUTPUT = HERE / "results"
PROTOCOL = HERE / "PROTOCOLE.md"
TRACKED = (
    Path(__file__).resolve(),
    ROOT / "src/retail.py",
    ROOT / "src/retail_inputs.py",
    PROTOCOL,
)
COUNT = 10_000


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def decisions(tape, docs, archived):
    archive = archived.loc[
        (archived.code == "H47") & (archived.period == "design")
    ].set_index("decision")
    indices = sorted(docs)
    if [tape.date(i) for i in indices] != archive.index.tolist():
        raise ValueError("Décisions H47 manquantes ou désordonnées")
    picks, without, original, rows = [], [], [], []
    omit = {tape.names.index(s) for s in ("TSLA", "NVDA")}
    for i in indices:
        top, symbols = docs[i]
        from_h47 = archive.loc[tape.date(i)]
        if (
            from_h47.accession != top.accession
            or tuple(map(name, from_h47.candidates.split("|"))) != symbols
        ):
            raise ValueError("Univers différent de H47")
        j = tuple(tape.names.index(s) for s in symbols)
        pick = choose(tape, i, j)
        picks.append(pick)
        without.append(choose(tape, i, j, omit).choice)
        winner = tape.names.index(name(from_h47.selected))
        if winner not in (*j, tape.flat):
            raise ValueError("Cible H47 inattendue")
        original.append(winner)

        def label(keys, i=i):
            return "|".join(tape.symbol(k, i) for k in keys)

        rows.append(
            {
                "decision": tape.date(i),
                "as_of": top.as_of.date().isoformat(),
                "filed": top.filed.date().isoformat(),
                "accession": top.accession,
                "candidates": label(j),
                "eligible": label(pick.eligible),
                "scores": "|".join(f"{r:.10f}" for r in pick.scores),
                "above": "|".join(str(int(b)) for b in pick.above),
                "passes": label(pick.passes),
                "choice": tape.symbol(pick.choice, i),
                "h47": tape.symbol(winner, i),
                "without": tape.symbol(without[-1], i),
            }
        )
    return picks, without, original, pd.DataFrame(rows)


def write(frame, folder, file):
    frame.to_csv(
        folder / file,
        index=False,
        float_format="%.15g",
        compression={"method": "gzip", "mtime": 0} if file.endswith("gz") else None,
    )


def summarize(case, daily, log, index):
    levels = daily.net.to_numpy(dtype=float) / 100
    years = daily.date.str[:4]
    ends = np.flatnonzero(~years.duplicated(keep="last"))
    wins = levels[ends][1:] / levels[ends][:-1] > index[ends][1:] / index[ends][:-1]

    def risk(arr):
        return float((arr / np.maximum.accumulate(arr) - 1).min())

    return {
        "case": case,
        "net": levels[-1],
        "index": index[-1],
        "cagr": (levels[-1] / 10000) ** (1 / len(wins)) - 1,
        "drawdown": risk(levels),
        "index_drawdown": risk(index),
        "years_ahead": int(wins.sum()),
        "orders": int(log.orders[0]),
        "failed": int(log.failures[0]),
        "fees": log.fees[0] / 100,
        "income": daily.income.iloc[-1] / 100,
        "exposed": int(daily.shares.gt(0).sum()),
        "remaining": daily.shares.iloc[-1],
    }


def deterministic(folder, tape, idx, picks, without, original, index):
    start, end = idx[0] - 1, len(tape.days) - 1
    accounts, events, days = [], [], []
    choices = [p.choice for p in picks]
    for case, signals, targets, costs in (
        ("base", idx, choices, BASE),
        ("spy", idx[:1], [tape.names.index("SPY")], BASE),
        ("h47", idx, original, BASE),
        ("expensive", idx, choices, Costs(10, 500)),
        ("delay", idx, choices, Costs(delay=1)),
        ("without", idx, without, BASE),
    ):
        result = simulate(tape, signals, np.array([targets]), start, end, costs, True)
        daily = pd.DataFrame(result.daily).assign(case=case, benchmark=index)
        accounts.append(summarize(case, daily, result, index))
        events.append(pd.DataFrame(result.events).assign(case=case))
        days.append(daily)
        if case == "base":
            # Aucune distribution ne sert aux ordres. Le journal des ordres est commun.
            net = daily.net - daily.income
            nodiv = daily.assign(case="no_income", net=net, income=0, distribution=0)
            accounts.append(summarize("no_income", nodiv, result, index))
            days.append(nodiv)
    write(pd.DataFrame(accounts), folder, "accounts.csv")
    write(pd.concat(events, ignore_index=True), folder, "orders.csv")
    paths = pd.concat(days, ignore_index=True)
    write(paths, folder, "daily.csv.gz")
    months = paths.assign(month=paths.date.str[:7]).drop_duplicates(
        ["case", "month"], keep="last"
    )
    write(
        months.assign(net=months.net / 100)[["case", "month", "net", "benchmark"]],
        folder,
        "monthly.csv",
    )
    return accounts[0]["net"]


def describe(kind, data, bench, base):
    net = data.net.to_numpy()
    lo, mid, hi = np.percentile(net, [5, 50, 95])
    return {
        "case": kind,
        "n": len(net),
        "low": lo,
        "median": mid,
        "high": hi,
        "ahead_index": int((net > bench).sum()),
        "ahead_account": int((net > base).sum()),
        "orders_median": float(data.orders.median()),
    }


def controls(folder, tape, idx, picks, bench, base, count=COUNT):
    rng = np.random.Generator(np.random.PCG64(5101))
    records, stats = [], []
    for same, kind in [(False, "draw"), (True, "activity")]:
        targets = random_choices(picks, tape.flat, rng, count, same)
        result = simulate(tape, idx, targets, idx[0] - 1, len(tape.days) - 1)
        data = pd.DataFrame(
            {
                "case": kind,
                "path": np.arange(1, count + 1),
                "net": result.net / 100,
                "orders": result.orders,
                "failed": result.failures,
                "fees": result.fees / 100,
                "income": result.income / 100,
            }
        )
        records.append(data)
        stats.append(describe(kind, data, bench, base))
    write(pd.concat(records), folder, "random.csv.gz")
    write(pd.DataFrame(stats), folder, "controls.csv")


def measure(folder):
    tape, docs, sp, quality = market()
    if quality["exits"] or quality["no_mark"]:
        raise ValueError("Contrôler la disponibilité des titres")
    idx = sorted(docs)
    index = 10_000 * (sp[idx[0] - 1 :] / sp[idx[0] - 1])
    picks, without, original, log = decisions(
        tape, docs, pd.read_csv(H47, keep_default_na=False)
    )
    write(log, folder, "decisions.csv")
    (folder / "coverage.json").write_text(json.dumps(quality, indent=2) + "\n")
    base = deterministic(folder, tape, idx, picks, without, original, index)
    controls(folder, tape, idx, picks, index[-1], base, count=COUNT)


def verify(folder):
    data = json.loads((folder / "manifest.json").read_text())
    for file, expected in data["outputs"].items():
        if digest(folder / file) != expected:
            raise ValueError("Archive modifiée " + file)
    accounts = pd.read_csv(folder / "accounts.csv").set_index("case")
    dates = pd.read_csv(folder / "decisions.csv", keep_default_na=False)
    days = pd.read_csv(folder / "daily.csv.gz", keep_default_na=False)
    orders = pd.read_csv(folder / "orders.csv", keep_default_na=False)
    monthly = pd.read_csv(folder / "monthly.csv")
    assert set(accounts.index) == {
        "base",
        "no_income",
        "spy",
        "h47",
        "expensive",
        "delay",
        "without",
    }
    assert len(dates) == 84 and (dates.filed < dates.decision.str[:7] + "-01").all()
    assert (dates.as_of < dates.filed).all() and (orders.prepared < orders.date).all()
    for case, account in accounts.iterrows():
        d = days[days.case == case].reset_index(drop=True)
        assert len(d) == 1762 and d.date.is_unique and d.date.is_monotonic_increasing
        assert d.date.iloc[0] == "2017-12-29" and d.date.iloc[-1] == "2024-12-31"
        assert (
            (d.cash >= 0).all()
            and (d.shares >= 0).all()
            and ((d.shares == 0) == (d.symbol == "")).all()
        )
        assert (d.net == d.cash + d.income + (d.shares * d.mark + 50) // 100).all()
        assert (d.income == d.distribution.cumsum()).all()
        o = orders.loc[orders.case == ("base" if case == "no_income" else case)].copy()
        assert o.date.is_unique and o.date.isin(d.date).all()
        assert (
            o.prepared.to_numpy() == d.date.shift().loc[d.date.isin(o.date)].to_numpy()
        ).all()
        assert (o.outcome != "filled").sum() == account.failed and (
            o.outcome == "filled"
        ).sum() == account.orders
        assert (o.loc[o.outcome != "filled", ["fee", "flow"]] == 0).all().all()
        pos = d.set_index("date").loc[o.date].reset_index()
        assert (o.budget.to_numpy() + o.flow.to_numpy() == pos.cash.to_numpy()).all()
        fees = o.fee.sum()
        assert fees == d.fees.iloc[-1] and np.isclose(fees / 100, account.fees)
        assert d.cash.iloc[-1] == 1_000_000 + o.flow.sum()
        assert np.isclose(d.net.iloc[-1] / 100, account.net) and np.isclose(
            d.benchmark.iloc[-1], account["index"]
        )
        month = monthly[monthly.case == case]
        assert len(month) == 85 and month.month.is_unique
        np.testing.assert_allclose(
            d.drop_duplicates(subset="date")
            .groupby(d.date.str[:7])
            .net.last()
            .to_numpy()
            / 100,
            month.net,
            rtol=0,
            atol=1e-8,
        )
    random = pd.read_csv(folder / "random.csv.gz")
    controls = pd.read_csv(folder / "controls.csv").set_index("case")
    for kind in ("draw", "activity"):
        rows = random[random.case == kind]
        assert len(rows) == COUNT and rows.path.is_unique
        expected = describe(
            kind, rows, accounts.loc["base", "index"], accounts.loc["base", "net"]
        )
        for key, val in expected.items():
            if key != "case":
                assert np.isclose(val, controls.loc[kind, key])
    return accounts


def run():
    if OUTPUT.exists():
        raise FileExistsError("Résultats déjà archivés")
    row = registry.require("H51")
    if row["protocole"] != str(PROTOCOL.relative_to(ROOT)):
        raise ValueError("Protocole H51 inattendu")
    manifest = {
        "inputs": {str(p.relative_to(ROOT)): digest(p) for p in SOURCES},
        "code": {str(p.relative_to(ROOT)): digest(p) for p in TRACKED},
        "numpy": np.__version__,
        "pandas": pd.__version__,
    }
    with tempfile.TemporaryDirectory(dir=HERE) as tmp:
        folder = Path(tmp) / "results"
        folder.mkdir()
        measure(folder)
        manifest["outputs"] = {p.name: digest(p) for p in sorted(folder.iterdir())}
        (folder / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
        folder.rename(OUTPUT)
    return verify(OUTPUT)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--verify", action="store_true")
    args = cli.parse_args()
    print((verify(OUTPUT) if args.verify else run()).round(5).to_string())
