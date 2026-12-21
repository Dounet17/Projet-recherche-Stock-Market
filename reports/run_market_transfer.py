"""H43. Transfert de H42 sans modification du moteur de comptes."""

import argparse
import hashlib
import io
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import country_styles as cs
import registry

WORK = ROOT / "reports/lab_2026-11/market_transfer"
RESULTS = WORK / "results"
DATA = ROOT / "data/market_transfer/terciles.csv"
RF = ROOT / "data/global_factors/us_factors.csv"
ALL = pd.period_range("2004-01", "2024-12", freq="M", name="month")
DATES = ALL[12:]
CORE = (
    "bra",
    "chn",
    "idn",
    "ind",
    "isr",
    "kor",
    "kwt",
    "mex",
    "mys",
    "pol",
    "qat",
    "sau",
    "tha",
    "tur",
    "twn",
    "zaf",
)
PRIOR = tuple(sorted((set(CORE) - {"bra", "qat"}) | {"rus"}))
RUSSIA = DATES[:211]
ID_LIST = sorted(set(CORE) | set(PRIOR))
NAMES = ["H43", "market", "neutral", "hold"]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def prepare(data, rf, codes):
    if set(codes) & set(cs.CORE + cs.OTHERS) or set(data.location) != set(codes):
        raise ValueError("Groupe non conforme ou commun avec H42")
    if (
        len(codes) != len(set(codes))
        or not rf.index.equals(DATES)
        or not np.isfinite(rf).all()
    ):
        raise ValueError("Codes répétés ou taux absents")
    data = data.copy()
    data["month"] = pd.PeriodIndex(data.month, freq="M")
    data["basket"] = data.name + "_" + data.pf.astype(str)
    if (
        not data.month.isin(ALL).all()
        or set(data.basket) != set(cs.BASKETS)
        or not data.n.gt(0).all()
        or not np.isfinite(data.ret).all()
    ):
        raise ValueError("Séries, dates ou contenus inattendus")
    panels, coverage = {}, []
    for code, sub in data.groupby("location"):
        df = sub.pivot(index="month", columns="basket", values="ret").reindex(
            index=ALL, columns=cs.BASKETS
        )
        complete = df.notna().all(axis=1)
        prior = int(complete.iloc[:12].sum())
        kept = df.loc[DATES].dropna()
        coverage.append(
            {
                "country": code,
                "n2004": prior,
                "n2005_2024": len(kept),
                "primary": len(kept) == 240,
                "prior": prior == 12,
            }
        )
        if code in ID_LIST:
            if not kept.index.equals(RUSSIA if code == "rus" else DATES):
                raise ValueError(f"{code} : calendrier")
            panels[code] = kept.add(rf.loc[kept.index], axis=0)
    coverage = pd.DataFrame(coverage)
    if (
        tuple(coverage.loc[coverage.primary, "country"]) != CORE
        or tuple(coverage.loc[coverage.prior, "country"]) != PRIOR
    ):
        raise ValueError("Composition modifiée")
    return panels, coverage


def load():
    source = json.loads((WORK / "sources.json").read_text())

    def fetch(file, key):
        raw = file.read_bytes()
        if hashlib.sha256(raw).hexdigest() != source[key]:
            raise ValueError(f"Empreinte invalide {file.name}")
        return pd.read_csv(io.BytesIO(raw), float_precision="round_trip")

    rf = fetch(RF, "us_factors_sha256")
    rf.index = pd.PeriodIndex(rf.month.astype(str), freq="M")
    return prepare(fetch(DATA, "slice_sha256"), rf.RF.loc[DATES] / 100, source["codes"])


def prior_accounts(accounts):
    russia = accounts["rus"]
    if not russia.index.equals(RUSSIA) or not all(
        accounts[c].index.equals(DATES) for c in PRIOR if c != "rus"
    ):
        raise ValueError("Rupture inattendue de l'historique")
    rest = sum(accounts[c] for c in PRIOR if c != "rus")
    # La série de la Russie a été liquidée à son terme par simulate.
    # Annuler ces frais dans le scénario de perte sans vente anticipée.
    marked = russia.reindex(DATES, fill_value=0)
    marked.loc[RUSSIA[-1]] /= 1 - cs.BASE_COST
    return {
        "prior_loss": (rest + marked) / len(PRIOR),
        "prior_cash": (rest + russia.reindex(DATES, method="ffill")) / len(PRIOR),
    }


def decision(capital, tests):
    central = tests.query("block==12").set_index("ref").p
    if (
        len(central) != 2
        or set(central.index) != set(cs.REFS)
        or not central.between(0, 1).all()
    ):
        raise ValueError("Tests incomplets")
    joint = float(central.max())
    corrected = min(1.0, 13 * joint)
    margin = capital.H43 - capital[cs.REFS].max(axis=1)
    gap = capital.assign(gap=margin).set_index(["country", "window", "scale"]).gap
    economic = bool(gap.loc["group", "full", 1] > 0)
    wins = int(sum(gap.loc[c, "full", 1] > 0 for c in CORE))
    robust = all(
        gap.loc[key] > 0
        for key in [
            ("group", "full", 2),
            ("group", "first", 1),
            ("group", "second", 1),
            ("prior_cash", "full", 1),
            ("prior_loss", "full", 1),
        ]
    )
    passed = wins >= 11 and robust and corrected < 0.05
    status = ("reussie" if passed else "nulle") if economic else "echec"
    return pd.DataFrame(
        [
            {
                "economic": economic,
                "robust": robust,
                "wins": wins,
                "p_joint": joint,
                "bonferroni13": corrected,
                "status": status,
            }
        ]
    )


def study(panels, draws=49999):
    summaries, monthly, omissions = [], [], []
    windows = {
        "full": DATES,
        "first": DATES[:120],
        "second": DATES[120:],
        "recent": DATES[-96:],
    }

    def save(name, path, window, scale):
        nav = path.rename(columns={"H42": "H43"})
        summaries.append(
            {
                "country": name,
                "window": window,
                "scale": scale,
                "start": str(nav.index[0]),
                "end": str(nav.index[-1]),
                "months": len(nav),
                **nav.iloc[-1].to_dict(),
            }
        )
        if window == "full" and scale == 1:
            monthly.append(nav.assign(country=name).rename_axis("month").reset_index())

    for window, dates in windows.items():
        for scale in [1, 0, 2] if window == "full" else [1]:
            paths = {c: cs.simulate(panels[c].loc[dates], scale) for c in CORE}
            group = sum(paths.values()) / len(CORE)
            for code, path in paths.items():
                save(code, path, window, scale)
            save("group", group, window, scale)
            if window == "full" and scale == 1:
                averages = np.mean([cs.log_spreads(paths[c]) for c in CORE], axis=0)
                spread = pd.DataFrame(
                    averages, index=dates, columns=pd.Index(cs.REFS, name="ref")
                )
                tests = pd.concat(
                    [
                        cs.paired_blocks(
                            spread, length=i, draws=draws, seed=4343
                        ).reset_index()
                        for i in (6, 12, 24)
                    ],
                    ignore_index=True,
                )
                for c, path in paths.items():
                    remaining = (group.iloc[-1] * len(CORE) - path.iloc[-1]) / (
                        len(CORE) - 1
                    )
                    omissions.append(
                        {
                            "omitted": c,
                            **remaining.rename(index={"H42": "H43"}).to_dict(),
                        }
                    )
                paths["rus"] = cs.simulate(panels["rus"], scale)
                save("rus", paths["rus"], window, scale)
                for name, trajectory in prior_accounts(paths).items():
                    save(name, trajectory, window, scale)
    results = pd.DataFrame(summaries)
    return {
        "capital": results,
        "monthly": pd.concat(monthly, ignore_index=True),
        "leave_one_out": pd.DataFrame(omissions),
        "tests": tests,
        "decision": decision(results, tests),
    }


def fingerprints():
    paths = [
        *RESULTS.glob("*.csv"),
        DATA,
        RF,
        WORK / "sources.json",
        WORK / "PROTOCOLE.md",
        Path(__file__).resolve(),
    ]
    paths.extend(
        ROOT / "src" / file
        for file in (
            "country_styles.py",
            "global_factors.py",
            "global_factors_inference.py",
        )
    )
    return {str(p.relative_to(ROOT)): sha(p) for p in paths}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    checks = RESULTS / "sha256.json"
    if args.verify:
        if fingerprints() != json.loads(checks.read_text()):
            raise ValueError("Empreintes divergentes")
        print("H43 : programme, entrées et sorties intacts.")
        return
    row = registry.require("H43")
    if ROOT / row["protocole"] != WORK / "PROTOCOLE.md":
        raise ValueError("Protocole incorrect")
    RESULTS.mkdir(exist_ok=False)
    panels, coverage = load()
    out = study(panels)
    out["coverage"] = coverage
    for name, table in out.items():
        table.to_csv(RESULTS / (name + ".csv"), index=False, float_format="%.15g")
    checks.write_text(json.dumps(fingerprints(), indent=2, sort_keys=True) + "\n")
    print(out["decision"].to_string(index=False))


if __name__ == "__main__":
    main()
