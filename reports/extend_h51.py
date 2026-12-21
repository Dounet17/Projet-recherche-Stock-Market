"""Appliquer le moteur H51 gelé aux deux fenêtres fixées au 21 décembre 2026.

--check-legacy relit uniquement les comptes 2018–2024. --seal prépare les pièces
sans lancer la mesure. --run constitue une archive unique, jamais remplacée.
Sans option, vérifier les empreintes des fichiers sans rejouer la mesure.
"""

import argparse
import json
import platform
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import collect_h51_extension as c
import h51_extension_inputs as inputs
from collect_h51_extension import check

import retail
import retail_inputs as inp

SOURCES = c.DEST / "sources"
OUT = c.DEST / "results"
LOCK = SOURCES / "manifest.json"
WINDOWS = {"2025-01_2026-11": (23, "2024-12-31", 479), "2026-11": (1, "2026-10-30", 20)}
JOURNALS = (
    "decisions.csv",
    "daily.csv.gz",
    "orders.csv",
    "accounts.csv",
    "monthly.csv",
)
REFERENCE = c.LEGACY.parent


def select(tape, docs):
    """Enregistrer la trace de chaque choix unique. Novembre est commun aux deux fenêtres."""
    targets, rows = [], []
    for i in sorted(docs):
        state, symbols = docs[i]
        pick = retail.choose(tape, i, tuple(tape.names.index(s) for s in symbols))

        def labels(positions, day=i):
            return "|".join(tape.symbol(j, day) for j in positions)

        targets.append(pick.choice)
        rows.append(
            {
                "decision": tape.date(i),
                "as_of": state.as_of.date().isoformat(),
                "filed": state.filed.date().isoformat(),
                "accession": state.accession,
                "candidates": "|".join(
                    tape.symbol(tape.names.index(s), i) for s in symbols
                ),
                "eligible": labels(pick.eligible),
                "scores": "|".join(f"{r:.10f}" for r in pick.scores),
                "above": "|".join(str(int(b)) for b in pick.above),
                "passes": labels(pick.passes),
                "choice": tape.symbol(pick.choice, i),
            }
        )
    return targets, pd.DataFrame(rows)


def ledgers(tape, idx, targets, sp):
    start, end = idx[0] - 1, len(tape.days) - 1
    index = 10_000 * (sp[start:] / sp[start])
    check(
        np.isfinite(index).all() and (index > 0).all(), "Indice de comparaison absent"
    )
    for case, signals, goals in (
        ("base", idx, targets),
        ("spy", idx[:1], [tape.names.index("SPY")]),
    ):
        result = retail.simulate(
            tape, signals, np.array([goals]), start, end, retail.BASE, True
        )
        path = pd.DataFrame(result.daily).assign(case=case, benchmark=index)
        events = pd.DataFrame(result.events).assign(case=case)
        yield case, result, path, events


def risk(levels):
    return float((levels / np.maximum.accumulate(levels) - 1).min())


def measures(window, case, log, path):
    levels = path.net.to_numpy(dtype=float) / 100
    benchmark = path.benchmark.to_numpy()
    return {
        "window": window,
        "case": case,
        "baseline": path.date.iloc[0],
        "end": path.date.iloc[-1],
        "days": len(path) - 1,
        "net": levels[-1],
        "profit": levels[-1] - 10000,
        "return": levels[-1] / 10000 - 1,
        "index": benchmark[-1],
        "index_return": benchmark[-1] / 10000 - 1,
        "excess": levels[-1] - benchmark[-1],
        "drawdown": risk(levels),
        "index_drawdown": risk(benchmark),
        "orders": int(log.orders[0]),
        "failed": int(log.failures[0]),
        "fees": int(log.fees[0]) / 100,
        "income": int(log.income[0]) / 100,
        "exposed": int(path.shares.gt(0).sum()),
        "remaining": int(path.shares.iloc[-1]),
    }


def monthly(paths):
    rows = []
    for (window, case), frame in paths.groupby(["window", "case"], sort=False):
        ends = frame.assign(month=frame.date.str[:7]).drop_duplicates(
            "month", keep="last"
        )
        levels = ends.net.to_numpy() / 100
        index = ends.benchmark.to_numpy()
        for k in range(1, len(ends)):
            rows.append(
                {
                    "window": window,
                    "case": case,
                    "month": ends.month.iloc[k],
                    "net": levels[k],
                    "benchmark": index[k],
                    "change": levels[k] - levels[k - 1],
                    "index_change": index[k] - index[k - 1],
                    "return": levels[k] / levels[k - 1] - 1,
                    "index_return": index[k] / index[k - 1] - 1,
                }
            )
    return pd.DataFrame(rows)


def compute(tape, docs, sp):
    targets, decisions = select(tape, docs)
    accounts, events, paths = [], [], []
    for window, (months, base, n) in WINDOWS.items():
        idx = sorted(docs)[-months:]
        check(
            len(idx) == months
            and tape.date(idx[0] - 1) == base
            and len(tape.days) - idx[0] == n
            and tape.date(-1) == c.END,
            "Dates du protocole",
        )
        for case, log, path, orders in ledgers(tape, idx, targets[-months:], sp):
            accounts.append(measures(window, case, log, path))
            paths.append(path.assign(window=window))
            events.append(orders.assign(window=window))
    paths = pd.concat(paths, ignore_index=True)
    return {
        "decisions.csv": decisions,
        "daily.csv.gz": paths,
        "orders.csv": pd.concat(events, ignore_index=True),
        "accounts.csv": pd.DataFrame(accounts),
        "monthly.csv": monthly(paths),
    }


def legacy():
    """Relire les deux seuls comptes comparables, avant toute nouvelle mesure."""
    inputs.frozen()
    meta = json.loads(c.LEGACY.read_text())
    for name, digest in meta["inputs"].items():
        check(c.sha(c.ROOT / name) == digest, name)

    def archived(name):
        check(c.sha(REFERENCE / name) == meta["outputs"][name], name)
        return pd.read_csv(
            REFERENCE / name, keep_default_na=False, float_precision="round_trip"
        )

    tape, docs, sp, _ = inp.market()
    targets, decisions = select(tape, docs)
    pd.testing.assert_frame_equal(
        decisions, archived("decisions.csv")[decisions.columns], check_exact=True
    )
    cashbook, orders = archived("daily.csv.gz"), archived("orders.csv")
    checks = {}
    for case, _, daily, events in ledgers(tape, sorted(docs), targets, sp):
        actual = cashbook.loc[cashbook.case == case].reset_index(drop=True)
        reference = orders.loc[orders.case == case].reset_index(drop=True)
        pd.testing.assert_frame_equal(
            daily.drop(columns="benchmark"),
            actual.drop(columns="benchmark"),
            check_exact=True,
        )
        np.testing.assert_allclose(daily.benchmark, actual.benchmark, rtol=0, atol=1e-9)
        pd.testing.assert_frame_equal(events, reference, check_exact=True)
        checks[case] = {
            "days_including_baseline": len(daily),
            "instructions": len(events),
            "net_cents": int(daily.net.iloc[-1]),
        }
    return {"choices": len(decisions), "accounts": checks}


def csv_bytes(frame, name):
    text = frame.to_csv(
        index=False, float_format="%.15g", date_format="%Y-%m-%d", lineterminator="\n"
    ).encode()
    if name.endswith(".gz"):
        import gzip

        return gzip.compress(text, mtime=0)
    return text


def json_bytes(data):
    return (
        json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False)
        + "\n"
    ).encode()


def programs():
    files = [
        c.LEGACY,
        REFERENCE / "decisions.csv",
        c.DEST / "PROTOCOLE.md",
        c.ROOT / "tests/test_h51_extension.py",
        *(
            c.ROOT / "src" / name
            for name in ("auction.py", "collect.py", "timeutils.py")
        ),
        *(
            c.REPORTS / name
            for name in (
                "collect_dated_members.py",
                "collect_dated_spy.py",
                "verify_retail_actions.py",
                "collect_h51_extension.py",
                "h51_extension_inputs.py",
                "extend_h51.py",
            )
        ),
    ]
    return {**inputs.frozen(), **{str(f.relative_to(c.ROOT)): c.sha(f) for f in files}}


def descriptions(quality, tables):
    return {
        "quality.json": json_bytes(quality),
        **{name + ".csv": csv_bytes(df, name) for name, df in tables.items()},
    }


def overlap(tape, sp):
    previous = inp.market()[0]
    cutoff = tape.days.get_loc(pd.Timestamp(c.BASELINE)) + 1
    positions = previous.days.get_indexer(tape.days[:cutoff])
    check(cutoff == 252 and (positions >= 0).all(), "Calendrier commun")
    common = sorted(set(previous.names).intersection(tape.names) - {""})
    for key in common:
        i, j = previous.names.index(key), tape.names.index(key)
        for k in ("marks", "auction", "sizes", "splits", "members"):
            check(
                np.array_equal(
                    getattr(tape, k)[:cutoff, j], getattr(previous, k)[positions, i]
                ),
                f"Raccord {key} {k}",
            )
    check(
        sp[cutoff - 1]
        == pd.read_parquet(inp.BENCH, columns=["Close"]).Close.loc[c.BASELINE],
        "Indice à la jonction",
    )
    return {
        "days": cutoff,
        "symbols": common,
        "sessions_times_symbols": cutoff * len(common),
    }


def seal():
    check(not SOURCES.exists() and not OUT.exists(), "Sources déjà figées")
    old = legacy()
    hashes = c.pieces()
    tape, _, sp, quality, tables = inputs.market()
    metadata = {
        "protocol_commit": "ac5e5e2",
        "code": programs(),
        "inputs": hashes,
        "legacy": old,
        "overlap_2024": overlap(tape, sp),
        "python": platform.python_version(),
        "numpy": np.__version__,
        "pandas": pd.__version__,
        "windows": WINDOWS,
    }
    with tempfile.TemporaryDirectory(dir=c.DEST) as tmp:
        folder = Path(tmp) / "sources"
        folder.mkdir()
        for name, value in descriptions(quality, tables).items():
            c.store(folder / name, value)
        metadata["tables"] = {f.name: c.sha(f) for f in folder.iterdir()}
        c.store(folder / LOCK.name, json_bytes(metadata))
        folder.rename(SOURCES)
    print("Pièces figées", c.sha(LOCK))


def verify_lock():
    manifest = json.loads(LOCK.read_text())
    check(
        manifest["inputs"] == c.pieces() and manifest["code"] == programs(),
        "Sources ou code modifiés",
    )
    check(json_bytes(manifest["windows"]) == json_bytes(WINDOWS), "Dates modifiées")
    for f, digest in manifest["tables"].items():
        check(c.sha(SOURCES / f) == digest, f)
    return manifest


def run():
    check(not OUT.exists(), "Résultats déjà archivés")
    lock = verify_lock()
    tape, docs, sp, quality, tables = inputs.market()
    files = descriptions(quality, tables)
    check(
        set(files) == set(lock["tables"])
        and all((SOURCES / name).read_bytes() == v for name, v in files.items()),
        "Lecture différente des sources",
    )
    # Le répertoire est réservé avant la mesure. Même une archive incomplète
    # exige un examen manuel. Aucun remplacement silencieux d'un premier calcul.
    OUT.mkdir()
    journals = compute(tape, docs, sp)
    check(tuple(journals) == JOURNALS, "Journaux attendus")
    for name, frame in journals.items():
        c.store(OUT / name, csv_bytes(frame, name))
    metadata = {
        "sources": c.sha(LOCK),
        "outputs": {f: c.sha(OUT / f) for f in JOURNALS},
    }
    c.store(OUT / "manifest.json", json_bytes(metadata))
    verify()
    print(journals["accounts.csv"].to_string(index=False))


def verify():
    verify_lock()
    manifest = json.loads((OUT / "manifest.json").read_text())
    check(
        manifest["sources"] == c.sha(LOCK)
        and manifest["outputs"] == {f: c.sha(OUT / f) for f in JOURNALS},
        "Archive modifiée",
    )
    print("Empreintes des sources, du code et des journaux conformes.")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    modes = cli.add_mutually_exclusive_group()
    for flag in ("check-legacy", "seal", "run", "verify"):
        modes.add_argument("--" + flag, action="store_true")
    args = cli.parse_args()
    if args.check_legacy:
        print(legacy())
    elif args.seal:
        seal()
    elif args.run:
        run()
    else:
        verify()
