"""Contrôles des seules données et trajectoires déjà publiées de H42 et H43.

La commande par défaut fonctionne hors réseau dès que le contrôle fournisseur est
archivé. --download demande les fichiers publics de rapprochement à JKP.
"""

import argparse
import hashlib
import io
import json
from pathlib import Path

import numpy as np
import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "reports/lab_2026-11"
SOURCE = ROOT / "data/style_checks"
DEST = LAB / "style_checks"
STUDIES = {"H42": "country_styles", "H43": "market_transfer"}
SIGNALS = ("ret_12_1", "ope_be", "be_me")
ADDITIONAL = {
    "usa",
    "grc",
    "irl",
    "nzl",
    "prt",
    "group",
    "rus",
    "prior_loss",
    "prior_cash",
}


def as_csv(df):
    return df.to_csv(index=False, float_format="%.17g", lineterminator="\n").encode()


def fetch():
    if SOURCE.exists():
        raise FileExistsError(SOURCE)
    frames, meta = [], []
    for name in SIGNALS:
        url = f"https://data.jkpfactors.com/public/%5Ball_countries%5D_%5B{name}%5D_%5Bmonthly%5D_%5Bvw_cap%5D.parquet"
        response = requests.get(url, timeout=60)
        response.raise_for_status()
        filters = [
            ("date", "<=", pd.Timestamp("2024-12-31").date()),
            ("date", ">=", pd.Timestamp("1991-01-01").date()),
        ]
        values = pd.read_parquet(io.BytesIO(response.content), filters=filters)
        if (
            set(values.name) != {name}
            or set(values.direction) != {1}
            or set(values.weighting) != {"vw_cap"}
            or set(values.freq) != {"monthly"}
        ):
            raise ValueError(f"{name} : définition")
        values["month"] = pd.to_datetime(values.date).dt.to_period("M").astype(str)
        frames.append(values[["location", "month", "name", "ret"]])
        meta.append(
            {
                "signal": name,
                "url": url,
                "full_archive_sha256": hashlib.sha256(response.content).hexdigest(),
            }
        )
    df = pd.concat(frames, ignore_index=True)
    if df.duplicated(["location", "month", "name"]).any() or df.location.nunique() < 34:
        raise ValueError("Agrégation géographique incorrecte")
    payload = as_csv(df.sort_values(["location", "month", "name"]))
    manifest = {
        "provider": "Jensen, Kelly et Pedersen, Global Factor Data, https://jkpfactors.com/data",
        "licence": "https://creativecommons.org/licenses/by-nc/4.0/",
        "period": "1991-01 to 2024-12",
        "files": meta,
        "slice_sha256": hashlib.sha256(payload).hexdigest(),
    }
    if (DEST / "sources.json").exists() and json.loads(
        (DEST / "sources.json").read_text()
    )["slice_sha256"] != manifest["slice_sha256"]:
        raise ValueError("Données de contrôle différentes de la première collecte")
    SOURCE.mkdir(parents=True)
    (SOURCE / "factors.csv").write_bytes(payload)
    (SOURCE / "sources.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
    )


def match(db, source, codes, first, last):
    snapshot = (ROOT / "data" / db / "terciles.csv").read_bytes()
    if (
        hashlib.sha256(snapshot).hexdigest()
        != json.loads((LAB / db / "sources.json").read_text())["slice_sha256"]
    ):
        raise ValueError(f"{db} : données initiales modifiées")
    df = pd.read_csv(io.BytesIO(snapshot), float_precision="round_trip")
    df = df.loc[
        df.location.isin(codes) & df.month.between(first, last) & df.name.isin(SIGNALS)
    ]
    table = df.pivot(index=["location", "month", "name"], columns="pf", values="ret")
    delta = (table[3] - table[1] - source.reindex(table.index)).abs()
    if delta.isna().any() or len(delta) != len(codes) * len(
        pd.period_range(first, last, freq="M")
    ) * len(SIGNALS):
        raise ValueError("Lignes de contrôle absentes")
    output = delta.groupby(level="name").agg(["count", "max", "mean"]).reset_index()
    return output.assign(study=db)


def summary(nav, signal, db):
    # Aucun arbitrage simulé. Inclure le capital initial pour le premier rendement et le sommet.
    combined = pd.concat(
        [pd.DataFrame(10000.0, columns=nav.columns, index=["initial"]), nav]
    )
    drawdown = combined / combined.cummax() - 1
    ret = combined.pct_change().iloc[1:]
    return pd.DataFrame(
        {
            "study": db,
            "rule": nav.columns,
            "years": len(nav) / 12,
            "final": nav.iloc[-1],
            "cagr": (nav.iloc[-1] / 10000) ** (12 / len(nav)) - 1,
            "max_drawdown": drawdown.min(),
            "trough": drawdown.idxmin(),
            "annual_volatility": ret.std() * np.sqrt(12),
            "relative_to_market": nav.iloc[-1] / nav.market.iloc[-1] - 1,
            "annual_cost_to_tie": 1
            - (nav.iloc[-1] / nav[signal].iloc[-1]) ** (12 / len(nav)),
        }
    ).reset_index(drop=True)


def sign_test(x, months):
    """Sensibilité non préspécifiée. Inversions de signes des blocs non chevauchants.

    L'énumération par deux demi-listes compte les sommes en O(2**(n/2)).
    Pour un effet positif, un tirage est aussi haut que l'observation si la somme
    des blocs inversés est négative ou nulle.
    """
    series = np.asarray(x, dtype=float)
    if len(series) % months or not np.isfinite(series).all():
        raise ValueError("Blocs incomplets")
    blocks = series.reshape(-1, months).sum(axis=1)
    if not 1 <= len(blocks) <= 40:
        raise ValueError("Nombre de blocs non prévu")
    halves = []
    for group in np.array_split(blocks, 2):
        part = np.zeros(1)
        for v in group:
            part = np.r_[part, part + v]
        halves.append(part)
    first, second = halves
    count = np.searchsorted(np.sort(second), -first, side="right").sum()
    return int(count) / 2 ** len(blocks)


def analyze(signal, db):
    base = LAB / db / "results"
    capital = pd.read_csv(base / "capital.csv")
    full = capital.query("window=='full'")
    selected = full.query("scale==1 and country not in @ADDITIONAL").set_index(
        "country"
    )
    if len(selected) != {"H42": 18, "H43": 16}[signal]:
        raise ValueError("Groupe principal incorrect")
    path = pd.read_csv(base / "monthly.csv")
    ids = selected.index.tolist()
    nav = path.query("country=='group'").set_index("month").drop(columns="country")
    by_country = path[path.country.isin(ids)].pivot(
        index="month", columns="country", values=nav.columns
    )
    np.testing.assert_allclose(
        nav, by_country.T.groupby(level=0).mean().T[nav.columns], rtol=1e-10
    )
    dates = (nav.index[0], nav.index[-1])
    country_stats = []
    for period in capital.window.unique():
        current = capital.loc[
            (capital.window == period)
            & (capital.scale == 1)
            & capital.country.isin(ids)
        ].set_index("country")
        years = current.months / 12
        if not current.index.equals(selected.index):
            raise ValueError("Ordre incohérent")
        details = pd.DataFrame(
            {
                "study": db,
                "window": period,
                "country": ids,
                "years": years,
                "final": current[signal],
                "cagr": (current[signal] / 10000) ** (1 / years) - 1,
            }
        )
        for ref in ["market", "neutral", "hold"]:
            details[f"final_{ref}"] = current[ref]
            details[f"delta_cagr_{ref}"] = details.cagr - (
                (current[ref] / 10000) ** (1 / years) - 1
            )
        details["both"] = details.final > current[["market", "neutral"]].max(axis=1)
        country_stats.append(details.reset_index(drop=True))
    scenarios = []
    for cost in [1, 2]:
        active = full[(full.scale == cost) & full.country.isin(ids)].set_index(
            "country"
        )[signal]
        for benchmark in [0, cost]:
            passive = full[
                (full.scale == benchmark) & full.country.isin(ids)
            ].set_index("country")
            scenarios.append(
                {
                    "study": db,
                    "active_cost": cost,
                    "reference_cost": benchmark,
                    "mean_final": active.mean(),
                    "mean_market": passive.market.mean(),
                    "mean_neutral": passive.neutral.mean(),
                    "mean_hold": passive.hold.mean(),
                    "beats_market": int((active > passive.market).sum()),
                    "beats_neutral": int((active > passive.neutral).sum()),
                    "beats_both": int(
                        (active > passive[["market", "neutral"]].max(axis=1)).sum()
                    ),
                    "beats_hold": int((active > passive.hold).sum()),
                }
            )
    statistics = []
    for ref in ("market", "neutral", "hold"):
        spread = np.log(by_country[signal] / by_country[ref])
        monthly = spread.diff()
        monthly.iloc[0] = spread.iloc[0]
        avg = monthly.mean(axis=1)
        if ref != "hold":
            paired = pd.read_csv(base / "tests.csv")
            original = paired.loc[
                (paired.ref == ref) & (paired.block == 12), "log_gap_annual"
            ].item()
            np.testing.assert_allclose(12 * avg.mean(), original, rtol=1e-10)
        for length in (12, 24):
            p = sign_test(avg, length)
            statistics.append(
                {
                    "study": db,
                    "ref": ref,
                    "block_months": length,
                    "blocks": len(avg) // length,
                    "positive_blocks": int(
                        (avg.to_numpy().reshape(-1, length).sum(axis=1) > 0).sum()
                    ),
                    "annual_log_gap": 12 * avg.mean(),
                    "one_sided_sign_flip_p": p,
                    "bonferroni_12_checks": min(1, 12 * p),
                }
            )
    return (
        {
            "risk": summary(nav, signal, db),
            "country": pd.concat(country_stats, ignore_index=True),
            "costs": pd.DataFrame(scenarios),
            "signs": pd.DataFrame(statistics),
        },
        ids,
        dates,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--download", action="store_true")
    args = parser.parse_args()
    if args.download:
        fetch()
    DEST.mkdir(exist_ok=True)
    meta = SOURCE / "sources.json"
    if not (DEST / "sources.json").exists():
        (DEST / "sources.json").write_bytes(meta.read_bytes())
    original = json.loads((DEST / "sources.json").read_text())
    payload = (SOURCE / "factors.csv").read_bytes()
    if hashlib.sha256(payload).hexdigest() != original["slice_sha256"]:
        raise ValueError("Archive de contrôle modifiée")
    ref = (
        pd.read_csv(io.BytesIO(payload), float_precision="round_trip")
        .set_index(["location", "month", "name"])
        .ret
    )
    data = []
    for signal, db in STUDIES.items():
        tables, codes, dates = analyze(signal, db)
        tables["matched"] = match(db, ref, codes, *dates)
        data.append(tables)
    for name in data[0]:
        table = pd.concat([item[name] for item in data], ignore_index=True)
        table.to_csv(DEST / f"{name}.csv", index=False, float_format="%.13g")
        if name == "matched":
            print(table.to_string(index=False))


if __name__ == "__main__":
    main()
