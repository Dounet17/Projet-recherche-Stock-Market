"""H56. Un seul lancement de la mesure. Par défaut, vérifier les empreintes des journaux."""

import argparse
import gzip
import hashlib
import json
import platform
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import sklearn

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "reports")]

import extend_h51 as extension
import h51_extension_inputs

import hold_switch as hs
import hold_switch_history as old
import registry
import retail_inputs
from hold_switch import check

HERE = ROOT / "reports/lab_2026-11/rotation_apprise"
OUT = HERE / "results"
LOCK = HERE / "sources.json"
ARCH = HERE.parent / "retail/results"
HISTORY = "2007-2017"
DESIGN = "2018-2024"
RECENT = "2025-01_2026-11"
WINDOWS = {
    HISTORY: ("2006-12-29", "2017-12-29", 132),
    DESIGN: ("2017-12-29", "2024-12-31", 84),
    RECENT: ("2024-12-31", "2026-11-30", 23),
}
JOURNALS = (
    "models.json",
    "training.csv.gz",
    "accounts.csv",
    "decisions.csv",
    "universes.csv",
    "orders.csv",
    "daily.csv.gz",
    "monthly.csv",
)


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def write(path, content):
    with path.open("xb") as f:
        f.write(content)


def read(path):
    return json.loads(path.read_text())


def as_json(obj):
    return (
        json.dumps(obj, indent=2, ensure_ascii=False, sort_keys=True, allow_nan=False) + "\n"
    ).encode()


def save(name, frame):
    content = frame.to_csv(index=False, float_format="%.17g", lineterminator="\n").encode()
    write(OUT / name, gzip.compress(content, mtime=0) if name.endswith(".gz") else content)


def verify_inputs():
    manifest = read(ARCH / "manifest.json")
    for group, root in (("code", ROOT), ("inputs", ROOT), ("outputs", ARCH)):
        for path, digest in manifest[group].items():
            check(sha(root / path) == digest, str(path))
    extension.verify()
    for path, digest in read(old.AUX / "sources.json")["files"].items():
        check(sha(old.AUX / path) == digest, path)
    check(
        sha(old.HIST / "prices.parquet")
        == read(old.HIST / "sources.json")["saved"]["prices.parquet"],
        "Anciennes clôtures modifiées",
    )


def source_list():
    files = [
        *old.HISTORICAL,
        old.HIST / "sources.json",
        ARCH / "manifest.json",
        extension.OUT / "manifest.json",
        extension.LOCK,
        HERE / "PROTOCOLE.md",
        HERE / "AUDIT.md",
        ROOT / "reports/prepare_h56.py",
        Path(__file__).resolve(),
        ROOT / "src/hold_switch.py",
        ROOT / "src/hold_switch_history.py",
        ROOT / "src/registry.py",
        ROOT / "src/public_inputs.py",
        ROOT / "tests/test_hold_switch.py",
    ]
    return {str(p.relative_to(ROOT)): sha(p) for p in files}


def original(window, filename):
    folder = ARCH if window == DESIGN else extension.OUT
    frame = pd.read_csv(folder / filename, keep_default_na=False, float_precision="round_trip")
    if "window" in frame:
        frame = frame.loc[frame.window == "2025-01_2026-11"].drop(columns="window")
    return frame.reset_index(drop=True)


def check_journals(window, case, daily, orders):
    for name, new in (("daily.csv.gz", daily), ("orders.csv", orders)):
        ref = original(window, name)
        ref = ref[ref.case == case].reset_index(drop=True)
        if "benchmark" in ref:
            np.testing.assert_allclose(new.benchmark, ref.benchmark, rtol=0, atol=1e-8)
            ref = ref.drop(columns="benchmark")
        pd.testing.assert_frame_equal(new[ref.columns], ref, check_dtype=False, check_exact=True)


def check_picks(window, tape, docs):
    _, frame = extension.select(tape, docs)
    ref = original(window, "decisions.csv")
    pd.testing.assert_frame_equal(frame, ref[frame.columns], check_dtype=False, check_exact=True)


def market(window):
    if window == DESIGN:
        tape, docs, index, _ = retail_inputs.market()
    elif window == RECENT:
        tape, docs, index, _, _ = h51_extension_inputs.market()
    else:
        raise ValueError(window)
    check_picks(window, tape, docs)
    return tape, docs, index, hs.schedule(tape, docs)


def account(tape, signals, case, index, beta=None):
    start = signals[0].pick.day - 1
    bench = 10_000 * (index[start:] / index[start])
    check(np.isfinite(bench).all() and (bench > 0).all(), "S&P 500 Total Return")
    log, choices = hs.simulate(tape, signals, case, beta)
    daily = pd.DataFrame(log.daily).assign(case=case, benchmark=bench)
    orders = pd.DataFrame(log.events).assign(case=case)
    return daily, orders, choices.assign(case=case)


def preflight():
    """Contrôles avant toute mesure H56. Aucun apprentissage ou parcours du nouveau compte."""
    verify_inputs()
    details = {"history": old.history()[-1]}
    for window in (DESIGN, RECENT):
        tape, _, index, signals = market(window)
        info = {"months": len(signals)}
        for rule in ("base", "spy"):
            daily, orders, _ = account(tape, signals, rule, index)
            check_journals(window, rule, daily, orders)
            info[rule] = {"days": len(daily), "instructions": len(orders)}
        details[window] = info
    return details


def seal():
    check(not LOCK.exists() and not OUT.exists(), "Expérience déjà figée")
    check(registry.require("H56")["variantes_max"] == "1", "Budget")
    lock = {
        "preflight": preflight(),
        "files": source_list(),
        "environment": {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "pandas": pd.__version__,
            "sklearn": sklearn.__version__,
        },
    }
    write(LOCK, as_json(lock))
    print("Sources scellées", sha(LOCK))


def estimate(tape, signals, terms, cutoff):
    frame = hs.examples(tape, signals, terms, cutoff)
    check(frame.end.max() < cutoff and frame.decision.min() >= "1997-01-01", "Borne des étiquettes")
    coef = hs.fit(frame)
    return {
        "before": cutoff,
        "weights": dict(zip(hs.FEATURES, coef.tolist(), strict=True)),
        "last_label": frame.end.max(),
        "pairs": len(frame),
        "months": frame.decision.nunique(),
    }, frame


def roster(tape, docs, signals):
    rows = []
    for s in signals:
        i = s.pick.day
        filing, names = docs[i]
        p = s.pick
        rows.append(
            {
                "date": tape.date(i),
                "as_of": str(filing.as_of.date()),
                "filed": str(filing.filed.date()),
                "accession": filing.accession,
                "candidates": "|".join(names),
                "passes": "|".join(tape.names[k] for k in p.passes),
                "leader": tape.names[p.choice],
                "eligible": "|".join(tape.names[k] for k in p.eligible),
                "scores": "|".join(f"{e:.10f}" for e in p.scores),
            }
        )
    return pd.DataFrame(rows)


def run():
    check(not OUT.exists(), "Résultats déjà réservés")
    registry.require("H56")
    verify_inputs()
    lock = read(LOCK)
    check(source_list() == lock["files"], "Révision différente du protocole scellé")
    signal, docs, terms, trading, sp, meta = old.history()
    check(meta == lock["preflight"]["history"], "Métadonnées historiques")
    OUT.mkdir()
    schedule = hs.schedule(signal, docs)
    first, train = estimate(signal, schedule[:120], terms, "2007-01-01")
    final, full = estimate(signal, schedule, terms, "2018-01-01")
    pd.testing.assert_frame_equal(train, full.loc[full.end < "2007-01-01"].reset_index(drop=True))
    write(OUT / "models.json", as_json({"development": first, "frozen": final}))
    save("training.csv.gz", full)
    accounts = []
    daily_logs, order_logs, decisions = [], [], []
    universes = [roster(signal, docs, schedule).assign(sample="1997-2017")]
    for window, (start, end, n) in WINDOWS.items():
        if window == HISTORY:
            tape, index, signals = trading, sp, schedule[120:]
        else:
            tape, publications, index, signals = market(window)
            universes.append(roster(tape, publications, signals).assign(sample=window))
        key = "development" if window == HISTORY else "frozen"
        model = read(OUT / "models.json")[key]
        beta = np.array([model["weights"][name] for name in hs.FEATURES])
        beta.flags.writeable = False
        check(
            len(signals) == n
            and tape.date(signals[0].pick.day - 1) == start
            and tape.date(-1) == end,
            "Fenêtre différente du protocole",
        )
        check(model["last_label"] <= start, "Chevauchement")
        for rule in ("base", "spy", "inertia", "ridge"):
            daily, orders, trace = account(tape, signals, rule, index, beta)
            if window != HISTORY and rule in ("base", "spy"):
                check_journals(window, rule, daily, orders)
            if rule in ("base", "inertia"):
                # Les deux valeurs limites sont des identités du simulateur, sans modèle ajusté.
                constant = np.array([0.0 if rule == "base" else -1.0, 0, 0, 0])
                dual, events, _ = account(tape, signals, "ridge", index, constant)
                pd.testing.assert_frame_equal(dual.assign(case=rule), daily, check_exact=True)
                pd.testing.assert_frame_equal(events.assign(case=rule), orders, check_exact=True)
            daily_logs.append(daily.assign(window=window))
            order_logs.append(orders.assign(window=window))
            decisions.append(trace.assign(window=window))
            wealth = daily.net.to_numpy(dtype=float) / 100
            accounts.append(
                {
                    "window": window,
                    "case": rule,
                    "start": start,
                    "end": end,
                    "net": wealth[-1],
                    "benchmark": daily.benchmark.iloc[-1],
                    "drawdown": (wealth / np.maximum.accumulate(wealth) - 1).min(),
                    "index_drawdown": (daily.benchmark / daily.benchmark.cummax() - 1).min(),
                    "fees": daily.fees.iloc[-1] / 100,
                    "distributions": daily.income.iloc[-1] / 100,
                    "orders": orders.outcome.eq("filled").sum(),
                    "rejected": orders.outcome.ne("filled").sum(),
                    "opportunities": trace.can_keep.sum(),
                    "differs": trace.differs.sum(),
                }
            )
    save("universes.csv", pd.concat(universes, ignore_index=True))
    save("decisions.csv", pd.concat(decisions, ignore_index=True))
    save("orders.csv", pd.concat(order_logs, ignore_index=True))
    daily = pd.concat(daily_logs, ignore_index=True)
    save("daily.csv.gz", daily)
    months = daily.assign(month=daily.date.str[:7], net=daily.net / 100).drop_duplicates(
        ["window", "case", "month"], keep="last"
    )
    save("monthly.csv", months[["window", "case", "month", "date", "net", "benchmark"]])
    save("accounts.csv", pd.DataFrame(accounts))
    write(
        OUT / "manifest.json",
        as_json({"sources": sha(LOCK), "outputs": {f: sha(OUT / f) for f in JOURNALS}}),
    )
    verify()
    print(pd.DataFrame(accounts).to_string(index=False))


def verify():
    verify_inputs()
    check(source_list() == read(LOCK)["files"], "Empreintes des sources différentes")
    archive = {"sources": sha(LOCK), "outputs": {f: sha(OUT / f) for f in JOURNALS}}
    check(read(OUT / "manifest.json") == archive, "Empreintes des sorties différentes")
    print("Concordance des empreintes H56", sha(OUT / "manifest.json"))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    args = p.add_mutually_exclusive_group()
    args.add_argument("--preflight", action="store_true")
    args.add_argument("--seal", action="store_true")
    args.add_argument("--run", action="store_true")
    a = p.parse_args()
    if a.preflight:
        print(as_json(preflight()).decode())
    elif a.seal:
        seal()
    elif a.run:
        run()
    else:
        verify()
