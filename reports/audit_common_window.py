"""Diagnostic de sélection sur des soldes déjà publiés de 2018–2024. Aucun moteur de stratégie."""

import argparse
import csv
import hashlib
import io
import json
import math
import sqlite3
from contextlib import closing
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DATABASE = ROOT / "web/hypotheses.sqlite"
DEST = ROOT / "reports/lab_2026-11/controle_2026-12-21/selection"
PLAN = DEST.parent / "METHODE.md"
DRAWS = 49_999
SEED = 20_261_221
BLOCKS = (6, 3, 12)
CALENDAR = [
    "2017-12",
    *(f"{y}-{m:02}" for y in range(2018, 2025) for m in range(1, 13)),
]
PAIR = "h51-delay-sur-base"


def inputs(path=DATABASE):
    """Sélection stricte des fenêtres de la base, sans tronquer de courbe ni interpoler."""
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        accounts = db.execute("""
            SELECT compte_id,hypothese_id,serie,nom,final,sp500
            FROM comparaison
            WHERE type='courbe' AND debut='2018-01' AND fin='2024-12'
            ORDER BY serie
        """).fetchall()
        market = db.execute("""
            SELECT mois,niveau FROM indice WHERE nom='monthly'
            AND mois BETWEEN '2017-12' AND '2024-12' ORDER BY mois
        """).fetchall()

        def curve(rows):
            dates, values = zip(*rows, strict=True)
            data = np.array(values, dtype=float)
            if (
                list(dates) != CALENDAR
                or not np.isfinite(data).all()
                or data.min() <= 0
            ):
                raise ValueError(
                    "Mois absent ou valeur impropre au calcul logarithmique"
                )
            return data

        sp = curve(market)
        returns = []
        info = []
        for cid, study, key, label, final, reference in accounts:
            obs = curve(
                db.execute(
                    "SELECT mois,capital FROM solde WHERE compte_id=? ORDER BY mois",
                    (cid,),
                ).fetchall()
            )
            if (
                obs[0] != 10000
                or obs[-1] != final
                or not math.isclose(10000 * sp[-1] / sp[0], reference, abs_tol=1e-6)
            ):
                raise ValueError(f"{key} bornes ou référence non conformes")
            log_gap = np.diff(np.log(obs)) - np.diff(np.log(sp))
            if not math.isclose(
                log_gap.sum(), math.log(final / reference), rel_tol=0, abs_tol=1e-12
            ):
                raise ValueError("Écart cumulé incohérent " + key)
            returns.append(log_gap)
            info.append((study, key, label, final, reference))
    if len(info) != 528 or len({r[0] for r in info}) != 33:
        raise ValueError("Champ de l’audit modifié")
    keys = [row[1] for row in info]
    left, right = keys.index("h51-delay"), keys.index("h51-base")
    info.append(
        (
            "H51",
            PAIR,
            "Retard comparé à la règle centrale",
            info[left][3],
            info[right][3],
        )
    )
    returns.append(returns[left] - returns[right])
    return info, np.array(returns).T


def blocks(values, length):
    """Moyenne des blocs en partant de chaque mois, y compris au raccord décembre → janvier."""
    if (
        values.ndim != 2
        or not (1 <= length <= len(values))
        or len(values) % length
        or not np.isfinite(values).all()
    ):
        raise ValueError("Blocs incompatibles")
    return sum(np.roll(values, -j, axis=0) for j in range(length)) / length


def diagnostic(values, length, *, family, draws=DRAWS, seed=SEED, batch=1024):
    """Les colonnes après family sont des comparaisons appariées, hors du maximum."""
    if not 0 < family <= values.shape[1] or draws < 1 or batch < 1:
        raise ValueError("Ensemble ou taille non valide")
    means = values.mean(axis=0)
    pool = blocks(values, length)
    np.testing.assert_allclose(pool.mean(axis=0), means, rtol=0, atol=1e-14)
    per_trial = len(values) // length
    se = pool.std(axis=0, ddof=0) / math.sqrt(per_trial)
    active = se > 1e-13
    if not active[:family].any():
        raise ValueError("Aucune série variable dans le groupe")
    sampler = np.random.Generator(np.random.PCG64(seed + length))
    selection = sampler.integers(len(values), size=(draws, per_trial))
    scores = np.divide(means, se, out=np.full_like(se, np.nan), where=active)
    # Les égalités mathématiques comptent dans la queue, même si les deux
    # méthodes de sommation d’un bloc diffèrent de quelques unités d’arrondi.
    threshold = scores - 1e-12
    observed = np.zeros(len(means), dtype=int)
    maxes = np.empty(draws)
    samples = np.empty((draws, len(means)))
    for i in range(0, draws, batch):
        ids = selection[i : i + batch]
        current = samples[i : i + batch]
        current.fill(0)
        for starts in ids.T:
            current += pool[starts]
        current /= per_trial
        centered = np.divide(
            current - means, se, out=np.full_like(current, -np.inf), where=active
        )
        observed += np.count_nonzero(centered >= threshold, axis=0)
        maxes[i : i + len(ids)] = centered[:, :family].max(axis=1)
    pointwise = (observed + 1) / (draws + 1)
    adjusted = (1 + np.sum(maxes[:, None] >= threshold[None, :], axis=0)) / (1 + draws)
    pointwise[~active] = np.nan
    adjusted[family:] = np.nan
    adjusted[~active] = np.nan
    if np.any(adjusted < pointwise):
        raise ValueError("Le maximum donne un seuil trop bas")
    lower, upper = np.quantile(samples, [0.025, 0.975], axis=0)
    return {
        "moyenne_log_annuelle_pct": 1200 * means,
        "borne_basse_pct": 1200 * lower,
        "borne_haute_pct": 1200 * upper,
        "erreur_type_pct": 1200 * se,
        "score": scores,
        "p_seule": pointwise,
        "p_maximum": adjusted,
    }


def render(info, values):
    output = io.StringIO()
    header = ["id", "serie", "nom", "capital", "reference", "bloc_mois"]
    w = csv.writer(output, lineterminator="\n")
    summary = {
        "semence": SEED,
        "tirages": DRAWS,
        "points": len(values),
        "comptes": len(info) - 1,
        "etudes": len({row[0] for row in info[:-1]}),
        "empreinte_ecarts": hashlib.sha256(values.astype("<f8").tobytes()).hexdigest(),
        "methode": hashlib.sha256(PLAN.read_bytes()).hexdigest(),
        "blocs": {},
    }
    n = len(info) - 1
    for b in BLOCKS:
        diag = diagnostic(values, b, family=n)
        if b == BLOCKS[0]:
            w.writerow([*header, *diag])
        summary["blocs"][b] = {
            "comptes_variable_nulle": [
                info[i][1] for i in np.flatnonzero(np.isnan(diag["score"][:n]))
            ],
            "p_seule_sous_005": int((diag["p_seule"][:n] < 0.05).sum()),
            "p_maximum_sous_005": int((diag["p_maximum"][:n] < 0.05).sum()),
        }

        def number(x):
            return f"{x:.8f}" if np.isfinite(x) else ""

        for meta, stats in zip(info, zip(*diag.values(), strict=True), strict=True):
            row = [*meta[:3], number(meta[3]), number(meta[4]), b, *map(number, stats)]
            w.writerow(row)
            if meta[1] in ("h51-base", "h51-delay", "h51-spy", PAIR):
                print(" ".join(str(item) for item in (meta[1], b, *row[6:])))
    print(json.dumps(summary["blocs"], ensure_ascii=False))
    return {
        "blocs.csv": output.getvalue(),
        "controle.json": json.dumps(
            summary, ensure_ascii=False, indent=2, allow_nan=False
        )
        + "\n",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--publier",
        action="store_true",
        help="Écrire une fois les seuls résultats du contrôle",
    )
    args = parser.parse_args()
    outputs = render(*inputs())
    if args.publier:
        DEST.mkdir(exist_ok=True)
        if any((DEST / name).exists() for name in outputs):
            raise FileExistsError("Contrôle déjà publié")
        for name, value in outputs.items():
            (DEST / name).write_text(value)
    else:
        for name, value in outputs.items():
            if (DEST / name).read_text() != value:
                raise ValueError(f"Nouvel écart {name}")
        print("Relecture des blocs confirmée")


if __name__ == "__main__":
    main()
