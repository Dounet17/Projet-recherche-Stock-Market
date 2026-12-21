"""H45. Un lancement sur les seules années 1951–1990. Contrôle ultérieur avec --verify."""

import argparse
import hashlib
import io
import json
import sys
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import country_styles as cs
import registry

WORK = ROOT / "reports/lab_2026-11/us_transfer"
RESULTS = WORK / "results"
CACHE = ROOT / "data/us_transfer"
INPUTS = ("terciles.csv", "rates.csv", "benchmark.csv")
MONTHS = pd.period_range("1951-01", "1990-12", freq="M", name="month")
YEARS = pd.Index(range(1951, 1991), name="year")
CASES = {
    ("full", 1): (1951, 1990),
    ("full", 2): (1951, 1990),
    ("first", 1): (1951, 1970),
    ("second", 1): (1971, 1990),
    ("since_1958", 1): (1958, 1990),
}
REFS = ("market", "neutral", "sp500")
ACCOUNTS = ("H45", "market", "neutral", "hold", "sp500")
SEED = 4545
DRAWS = 49_999


def prepare(terciles, rates, benchmark):
    """Vérifier le panel complet, puis restaurer les rendements totaux mensuels JKP."""
    data = terciles.copy()
    data["month"] = pd.PeriodIndex(data.month, freq="M")
    data["basket"] = data.name + "_" + data.pf.astype(str)
    if (
        set(data.location) != {"usa"}
        or set(data.basket) != set(cs.BASKETS)
        or not data.n.gt(0).all()
        or not np.isfinite(data.ret).all()
    ):
        raise ValueError("Séries JKP incorrectes")
    wide = data.pivot(index="month", columns="basket", values="ret")
    if not wide.index.equals(MONTHS) or wide.isna().any().any():
        raise ValueError("Calendrier JKP incomplet")
    rf = pd.Series(
        rates.RF_percent.to_numpy(dtype=float),
        index=pd.PeriodIndex(rates.month, freq="M"),
    )
    if (
        not rf.index.equals(MONTHS)
        or not np.isfinite(rf).all()
        or rf.isin([-99.99, -999]).any()
    ):
        raise ValueError("Calendrier ou taux RF incorrect")
    panel = wide[cs.BASKETS].add(rf / 100, axis=0)
    sp = benchmark.set_index("year").sp_percent / 100
    if (
        not sp.index.equals(YEARS)
        or not np.isfinite(sp).all()
        or not sp.gt(-1).all()
        or not panel.gt(-1).all().all()
    ):
        raise ValueError("Rendements invalides ou année manquante")
    return panel, sp


def load():
    frozen = json.loads((WORK / "sources.json").read_text())["saved"]
    tables = []
    for name in INPUTS:
        raw = (CACHE / name).read_bytes()
        if hashlib.sha256(raw).hexdigest() != frozen[name]:
            raise ValueError(f"{name} – empreinte différente de la photographie")
        tables.append(pd.read_csv(io.BytesIO(raw), float_precision="round_trip"))
    return prepare(*tables)


def annual_accounts(monthly, sp):
    """Le S&P entre au rythme annuel. Ne créer aucun rendement mensuel artificiel."""
    years = monthly.index.year
    if not monthly.index.equals(
        pd.period_range(f"{years[0]}-01", f"{years[-1]}-12", freq="M")
    ) or not pd.Index(years.unique()).equals(sp.index):
        raise ValueError("Années incomplètes ou décalées")
    annual = monthly.groupby(years).last().rename_axis("year")
    annual["sp500"] = cs.CASH * (1 + sp).cumprod()
    if not np.isfinite(annual).all().all() or not annual.gt(0).all().all():
        raise ValueError("Solde invalide")
    return annual


def paired_years(annual, length, draws=DRAWS):
    """Même tirage de blocs circulaires d'années pour les trois références."""
    if (
        not annual.index.equals(YEARS)
        or length not in (1, 2, 4)
        or draws < 1
        or not annual.gt(0).all().all()
        or not np.isfinite(annual).all().all()
    ):
        raise ValueError("Panel annuel ou tirages incorrects")
    logs = np.log(annual / annual.shift(fill_value=cs.CASH))
    gaps = logs.H45.to_numpy()[:, None] - logs[list(REFS)].to_numpy()
    observed = gaps.mean(axis=0)
    rng = np.random.default_rng(SEED)
    sample = np.empty((draws, len(REFS)))
    for start in range(0, draws, 512):
        batch = sample[start : start + 512]
        anchors = rng.integers(0, len(gaps), size=(len(batch), len(gaps) // length, 1))
        years = (anchors + np.arange(length)) % len(gaps)
        batch[:] = gaps[years].mean(axis=(1, 2))
    low, high = np.quantile(sample, [0.025, 0.975], axis=0)
    exceed = ((sample - observed) >= observed).sum(axis=0)
    return pd.DataFrame(
        {
            "ref": REFS,
            "block": length,
            "draws": draws,
            "seed": SEED,
            "log_gap_annual": observed,
            "low_95": low,
            "high_95": high,
            "exceedances": exceed,
            "p": (exceed + 1) / (draws + 1),
        }
    )


def decision(capital, tests):
    main = tests.loc[tests.block == 2].set_index("ref").p
    if len(main) != 3 or set(main.index) != set(REFS) or not main.between(0, 1).all():
        raise ValueError("Comparaisons primaires incorrectes")
    balances = capital.set_index(["window", "scale"])[list(ACCOUNTS)]
    if (
        not balances.index.is_unique
        or set(balances.index) != set(CASES)
        or not np.isfinite(balances).all().all()
        or not balances.gt(0).all().all()
    ):
        raise ValueError("Soldes de décision incomplets")
    ahead = balances.H45 > balances[list(REFS)].max(axis=1)
    economic = bool(ahead.loc["full", 1])
    robust = bool(ahead.drop(index=("full", 1)).all())
    joint = float(main.max())
    corrected = min(1.0, 14 * joint)
    status = "echec"
    if economic:
        status = "reussie" if robust and corrected < 0.05 else "nulle"
    return pd.DataFrame(
        [
            {
                "economic": economic,
                "robust": robust,
                "p_joint": joint,
                "bonferroni14": corrected,
                "status": status,
            }
        ]
    )


def study(panel, sp, draws=DRAWS):
    if not panel.index.equals(MONTHS) or not sp.index.equals(YEARS):
        raise ValueError("Hors période H45")
    summary, output = [], {}
    for (name, scale), (first, last) in CASES.items():
        net = cs.simulate(panel.loc[f"{first}-01" : f"{last}-12"], scale).rename(
            columns={"H42": "H45"}
        )
        annual = annual_accounts(net, sp.loc[first:last])
        summary.append(
            {
                "window": name,
                "scale": scale,
                "start": first,
                "end": last,
                "years": len(annual),
                **annual.iloc[-1].to_dict(),
            }
        )
        if (name, scale) == ("full", 1):
            output["monthly"] = net.rename_axis("month").reset_index()
            output["annual"] = annual.reset_index()
            output["tests"] = pd.concat(
                [paired_years(annual, length, draws) for length in (1, 2, 4)],
                ignore_index=True,
            )
    output["capital"] = pd.DataFrame(summary)
    output["decision"] = decision(output["capital"], output["tests"])
    return output


def fingerprints():
    files = [
        *RESULTS.glob("*.csv"),
        RESULTS / "launch.json",
        WORK / "PROTOCOLE.md",
        WORK / "sources.json",
        ROOT / "reports/download_us_transfer.py",
        ROOT / "tests/test_us_transfer.py",
        Path(__file__).resolve(),
        *(CACHE / name for name in INPUTS),
        *(
            ROOT / "src" / name
            for name in (
                "country_styles.py",
                "global_factors.py",
                "global_factors_inference.py",
            )
        ),
    ]
    return {
        str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in files
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    checks = RESULTS / "sha256.json"
    if args.verify:
        if fingerprints() != json.loads(checks.read_text()):
            raise ValueError("Empreintes divergentes")
        print("H45 – empreintes vérifiées")
        return
    row = registry.require("H45")
    if ROOT / row["protocole"] != WORK / "PROTOCOLE.md":
        raise ValueError("Protocole incorrect")
    RESULTS.mkdir(exist_ok=False)
    launch = {
        "launched_utc": datetime.now(UTC).isoformat(),
        "registry": row,
        "python": sys.version,
        "numpy": np.__version__,
        "pandas": pd.__version__,
    }
    (RESULTS / "launch.json").write_text(
        json.dumps(launch, ensure_ascii=False, indent=2) + "\n"
    )
    tables = study(*load())
    for name, frame in tables.items():
        frame.to_csv(RESULTS / f"{name}.csv", index=False, float_format="%.15g")
    checks.write_text(json.dumps(fingerprints(), indent=2, sort_keys=True) + "\n")
    print(tables["decision"].to_string(index=False))


if __name__ == "__main__":
    main()
