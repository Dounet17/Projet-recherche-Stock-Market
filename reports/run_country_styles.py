"""Lancement unique H42, contrôle ultérieur des empreintes avec --verify."""

import argparse
import hashlib
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import country_styles as cs
import registry

WORK = ROOT / "reports/lab_2026-11/country_styles"
RESULTS = WORK / "results"
WINDOWS = {
    "full": ("1991-01", "2024-12"),
    "first": ("1991-01", "2007-12"),
    "second": ("2008-01", "2024-12"),
    "recent": ("2017-01", "2024-12"),
}


def study(panels, draws=49999):
    summaries, paths, omissions = [], [], []

    def record(code, path, window, scale):
        summaries.append(
            {
                "country": code,
                "window": window,
                "scale": scale,
                "start": str(path.index[0]),
                "end": str(path.index[-1]),
                "months": len(path),
                **path.iloc[-1].to_dict(),
            }
        )
        if window == "full" and scale == 1:
            paths.append(path.assign(country=code).rename_axis("month").reset_index())

    for window, (start, end) in WINDOWS.items():
        for scale in [1, 0, 2] if window == "full" else [1]:
            group = {}
            for code in cs.CORE + cs.OTHERS:
                if code not in cs.CORE and (window != "full" or scale != 1):
                    continue
                path = cs.simulate(panels[code].loc[start:end], scale)
                record(code, path, window, scale)
                if code in cs.CORE:
                    group[code] = path
            portfolio = sum(group.values()) / len(cs.CORE)
            record("group", portfolio, window, scale)
            if window == "full" and scale == 1:
                tests = cs.tests(group, draws)
                for code, path in group.items():
                    remaining = (portfolio.iloc[-1] * len(group) - path.iloc[-1]) / (
                        len(group) - 1
                    )
                    omissions.append({"omitted": code, **remaining.to_dict()})
    results = pd.DataFrame(summaries)
    return {
        "capital": results,
        "monthly": pd.concat(paths, ignore_index=True),
        "leave_one_out": pd.DataFrame(omissions),
        "tests": tests,
        "decision": cs.decision(results, tests),
    }


def digest(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def fingerprints():
    files = [
        *RESULTS.glob("*.csv"),
        WORK / "PROTOCOLE.md",
        WORK / "sources.json",
        ROOT / "data/country_styles/terciles.csv",
        ROOT / "data/global_factors/us_factors.csv",
        Path(__file__).resolve(),
    ]
    files.extend(
        ROOT / "src" / file
        for file in (
            "country_styles.py",
            "global_factors.py",
            "global_factors_inference.py",
        )
    )
    return {str(f.relative_to(ROOT)): digest(f) for f in files}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    checks = RESULTS / "sha256.json"
    if args.verify:
        if fingerprints() != json.loads(checks.read_text()):
            raise ValueError("Empreintes divergentes")
        print("H42 : programme, entrées et sorties intacts.")
        return
    row = registry.require("H42")
    if ROOT / row["protocole"] != WORK / "PROTOCOLE.md":
        raise ValueError("Protocole incorrect")
    RESULTS.mkdir(exist_ok=False)
    out = study(cs.load(ROOT / "data", WORK / "sources.json"))
    for name, table in out.items():
        table.to_csv(RESULTS / (name + ".csv"), index=False, float_format="%.15g")
    checks.write_text(json.dumps(fingerprints(), indent=2, sort_keys=True) + "\n")
    print(out["decision"].to_string(index=False))


if __name__ == "__main__":
    main()
