"""Contrôle du périmètre des comptes de 2018 sur les 49 999 tirages déjà utilisés."""

import argparse
import csv
import io
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_common_window as previous

EXPOSED = {"r293", "r294", "r309", "r310", "r318", "r319"}
NIGHT = EXPOSED | {"r300", "r301"}
TABLE = previous.OUT / "perimetre.csv"


def families(keys, ids):
    if len(set(keys)) != len(keys) or len(keys) != len(ids):
        raise ValueError("Correspondance des séries ambiguë")
    if (
        len(set(ids)) != 33
        or {k for k, h in zip(keys, ids, strict=True) if h in {"H21", "H22", "H23"}}
        != NIGHT
    ):
        raise ValueError("Identité des séries de nuit")
    yield "aucun", set()
    yield "positions", EXPOSED
    yield "nuit", NIGHT
    for study in sorted(set(ids)):
        yield study, {k for k, h in zip(keys, ids, strict=True) if h == study}


def adjusted(maxima, stats):
    if not len(maxima):
        raise ValueError("Pas de tirage")
    return (
        len(maxima) + 1 - np.searchsorted(np.sort(maxima), stats - 1e-12, side="left")
    ) / (len(maxima) + 1)


def compare(keys, ids, z, sim, unadjusted, original):
    if sim.shape[1] != len(z) or len(z) != len(keys) or not np.isfinite(sim).all():
        raise ValueError("Scores absents")
    # Une colonne par étude, en conservant à chaque tirage sa meilleure série.
    groups = sorted(set(ids))
    by_study = np.column_stack([sim[:, np.array(ids) == h].max(axis=1) for h in groups])
    for name, drop in families(keys, ids):
        keep = np.array([k not in drop for k in keys])
        if name in groups:
            maxima = np.delete(by_study, groups.index(name), axis=1).max(axis=1)
        elif drop:
            maxima = sim[:, keep].max(axis=1)
        else:
            maxima = by_study.max(axis=1)
        values = adjusted(maxima, z[keep])
        if name == "aucun":
            np.testing.assert_array_equal(values, original)
        if (
            not (unadjusted[keep] <= values).all()
            or not (values <= original[keep]).all()
        ):
            raise ValueError("Comparaison non monotone")
        yield {
            "omis": name,
            "comptes": int(keep.sum()),
            "etudes": len(set(np.array(ids)[keep])),
            "seul_sous_005": int((unadjusted[keep] < 0.05).sum()),
            "corrige_sous_005": int((values < 0.05).sum()),
            "minimum_corrige": format(values.min(), ".5f"),
        }


def draws(gaps, size, seed=20261221, n=49999):
    m = gaps.shape[1]
    if m % size or n < 1:
        raise ValueError("Taille de bloc ou tirages incorrects")
    k = m // size
    starts = np.random.default_rng(seed + size).integers(0, m, size=(n, k))
    sums = np.zeros((len(gaps), m))
    for day in range(size):
        sums += np.roll(gaps, -day, axis=1)
    sd = sums.std(axis=1) * np.sqrt(k)
    mean = sums.mean(axis=1)
    if sd.min() <= 0:
        raise ValueError("Trajectoire constante")
    scores = gaps.sum(axis=1) / sd
    frequency = np.zeros((n, m))
    np.add.at(frequency, (np.arange(n)[:, None], starts), 1)
    simulated = frequency @ ((sums.T - mean) / sd)
    return scores, simulated


def control():
    keys, gaps = previous.load()
    if keys.pop() != "h51-delay-sur-base" or len(keys) != 528:
        raise ValueError("Contraste ou population non conformes")
    with (previous.OUT / "blocs.csv").open() as f:
        rows = {(r["serie"], int(r["bloc_mois"])): r for r in csv.DictReader(f)}
    for size in (6, 3, 12):

        def column(field, sz=size):
            return np.array([float(rows[k, sz][field]) for k in keys])

        ids = [rows[k, size]["id"] for k in keys]
        scores, simulation = draws(gaps[:-1], size)
        np.testing.assert_allclose(scores, column("score"), rtol=0, atol=5.1e-9)
        for record in compare(
            keys, ids, scores, simulation, column("p_seule"), column("p_maximum")
        ):
            yield {"bloc_mois": size, **record}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--publier", action="store_true", help="Enregistrer le contrôle complémentaire"
    )
    args = parser.parse_args()
    records = list(control())
    buf = io.StringIO()
    out = csv.DictWriter(buf, fieldnames=records[0], lineterminator="\n")
    out.writeheader()
    out.writerows(records)
    expected = buf.getvalue().encode()
    if args.publier:
        TABLE.write_bytes(expected)
    if TABLE.read_bytes() != expected:
        raise ValueError("Rapprochement différent")
    print("Périmètres vérifiés", len(records))


if __name__ == "__main__":
    main()
