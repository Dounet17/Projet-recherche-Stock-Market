"""H51 décalée, lecture complémentaire après publication des résultats centraux.

--legacy vérifie 2018–2024. --run crée une seule archive sur les deux fenêtres.
Sans option, contrôler uniquement l'intégrité des fichiers locaux.
"""

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import extend_h51 as central
from collect_h51_extension import DEST, LEGACY, check, sha, store

import retail_inputs
from retail import Costs, simulate

HERE = DEST / "decalage"
OUT = HERE / "results"
FILES = ("accounts.csv", "orders.csv", "daily.csv.gz", "monthly.csv")


def read(path):
    return pd.read_csv(path, keep_default_na=False, float_precision="round_trip")


def plan(tape, docs, path):
    targets, decisions = central.select(tape, docs)
    logged = read(path)
    pd.testing.assert_frame_equal(
        decisions, logged[decisions.columns], check_exact=True
    )
    return sorted(docs), targets


def account(tape, idx, targets, sp):
    start = idx[0] - 1
    log = simulate(
        tape, idx, np.array([targets]), start, len(tape.days) - 1, Costs(delay=1), True
    )
    daily = pd.DataFrame(log.daily).assign(
        case="delay", benchmark=10_000 * (sp[start:] / sp[start])
    )
    events = pd.DataFrame(log.events).assign(case="delay")
    return log, daily, events


def legacy():
    central.inputs.frozen()
    meta = json.loads(LEGACY.read_text())
    for name in ("decisions.csv", "daily.csv.gz", "orders.csv", "accounts.csv"):
        check(sha(LEGACY.parent / name) == meta["outputs"][name], name)
    for path in retail_inputs.SOURCES:
        check(
            sha(path) == meta["inputs"][str(path.relative_to(central.c.ROOT))],
            path.name,
        )
    tape, docs, sp, _ = retail_inputs.market()
    idx, targets = plan(tape, docs, LEGACY.parent / "decisions.csv")
    _, path, events = account(tape, idx, targets, sp)
    for name, frame in [("daily.csv.gz", path), ("orders.csv", events)]:
        stored = read(LEGACY.parent / name)
        old = stored.loc[stored.case == "delay"].reset_index(drop=True)
        if name == "daily.csv.gz":
            np.testing.assert_allclose(
                frame.benchmark, old.benchmark, rtol=0, atol=1e-9
            )
            frame, old = [table.drop(columns="benchmark") for table in (frame, old)]
        pd.testing.assert_frame_equal(frame, old, check_exact=True)
    check(int(path.net.iloc[-1]) == 4_640_891, "Compte historique")
    return {
        "signals": len(idx),
        "daily_rows": len(path),
        "orders": len(events),
        "net_cents": int(path.net.iloc[-1]),
    }


def metadata():
    return {
        "source_manifest": sha(central.LOCK),
        "central_manifest": sha(central.OUT / "manifest.json"),
        "historical_manifest": sha(LEGACY),
        "protocol": sha(HERE / "PROTOCOLE.md"),
        "program": sha(Path(__file__)),
        "delay": 1,
        "after_central": True,
    }


def verify():
    central.verify()
    saved = json.loads((OUT / "manifest.json").read_text())
    check(
        saved["inputs"] == metadata()
        and saved["outputs"] == {k: sha(OUT / k) for k in FILES},
        "Archive de la variante décalée modifiée",
    )
    print("Archive du décalage conforme aux empreintes.")


def run():
    check(not OUT.exists(), "Les résultats décalés existent déjà")
    central.verify()
    manifest = {"inputs": metadata(), "historical": legacy()}
    tape, docs, sp, quality, tables = central.inputs.market()
    for name, content in central.descriptions(quality, tables).items():
        check(content == (central.SOURCES / name).read_bytes(), name)
    signals, targets = plan(tape, docs, central.OUT / "decisions.csv")
    baseline = read(central.OUT / "daily.csv.gz")
    check(tape.date(-1) == central.c.END and len(signals) == 23, "Bornes de la série")
    OUT.mkdir()
    accounts, events, paths = [], [], []
    for window, (months, start, sessions) in central.WINDOWS.items():
        idx = signals[-months:]
        check(
            tape.date(idx[0] - 1) == start and len(tape.days) - idx[0] == sessions,
            "Dates du test",
        )
        log, path, orders = account(tape, idx, targets[-months:], sp)
        previous = baseline[(baseline.window == window) & (baseline.case == "base")]
        check(path.date.tolist() == previous.date.tolist(), "Calendrier des comptes")
        np.testing.assert_allclose(
            path.benchmark, previous.benchmark, atol=1e-9, rtol=0
        )
        accounts.append(central.measures(window, "delay", log, path))
        paths.append(path.assign(window=window))
        events.append(orders.assign(window=window))
    paths = pd.concat(paths, ignore_index=True)
    results = [
        pd.DataFrame(accounts),
        pd.concat(events, ignore_index=True),
        paths,
        central.monthly(paths),
    ]
    for name, frame in zip(FILES, results, strict=True):
        store(OUT / name, central.csv_bytes(frame, name))
    manifest["outputs"] = {k: sha(OUT / k) for k in FILES}
    store(OUT / "manifest.json", central.json_bytes(manifest))
    verify()
    print(results[0].to_string(index=False))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    mode = cli.add_mutually_exclusive_group()
    mode.add_argument("--legacy", action="store_true")
    mode.add_argument("--run", action="store_true")
    args = cli.parse_args()
    if args.legacy:
        print(legacy())
    elif args.run:
        run()
    else:
        verify()
