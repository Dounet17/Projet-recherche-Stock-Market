"""Relecture mathématique sans SQLite ni import du programme de calcul.

Reprendre l'export du graphique, compter les mois tirés, puis multiplier les
observations d'origine par ces poids. Vérifier les 1 587 lignes du diagnostic.
"""

import csv
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports/lab_2026-11/controle_2026-12-21/selection"
SPAN = "2018-01/2024-12"


def load():
    page = (ROOT / "web/toutes_hypotheses.html").read_text()
    d = json.loads(page.split('id="payload">')[1].split("</script>")[0])
    rows = {}
    for r in d["series"]:
        if "values" not in r:
            continue
        windows = {r["start"] + "/" + r["end"]: r["values"]}
        windows.update({k + "/" + r["end"]: v for k, v in r.get("origins", {}).items()})
        windows.update(r.get("spans", {}))
        if SPAN not in windows:
            continue
        level = windows[SPAN]
        if len(level) != 85 or level[0] != 10000 or r["key"] in rows:
            raise ValueError("Fenêtre incohérente")
        rows[r["key"]] = level
    keys = sorted(rows)
    market = np.array(d["sp"]["monthly"][-85:])
    values = np.array([rows[k] for k in keys])
    rel = values / market
    relative = np.vstack(
        [rel, values[keys.index("h51-delay")] / values[keys.index("h51-base")]]
    )
    keys.append("h51-delay-sur-base")
    return keys, np.log(relative[:, 1:] / relative[:, :-1])


def main():
    with (OUT / "blocs.csv").open() as stream:
        raw = list(csv.DictReader(stream))
    data = {(r["serie"], int(r["bloc_mois"])): r for r in raw}
    keys, gaps = load()
    if not len(data) == len(raw) == 1587 or gaps.shape != (529, 84):
        raise ValueError("Taille de la famille")
    for size in (3, 6, 12):
        # Matrice des poids de chaque mois dans tous les blocs circulaires.
        matrix = np.array(
            [[(m - start) % 84 < size for m in range(84)] for start in range(84)],
            dtype=float,
        )
        k = 84 // size
        n = 49_999
        begins = np.random.default_rng(20261221 + size).integers(0, 84, size=(n, k))
        counts = np.zeros((n, 84))
        np.add.at(counts, (np.arange(n)[:, None], begins), 1)
        weights = counts @ matrix
        np.testing.assert_array_equal(weights.sum(axis=1), 84)
        # Variance exacte du tirage de la moyenne, via la covariance des mois comptés.
        covariance = (matrix.T @ matrix / 84 - (size / 84) ** 2) * k / (84 * 84)
        sd = np.sqrt(np.einsum("ij,ij->i", gaps @ covariance, gaps))
        if sd.min() <= 1.0e-13:
            raise ValueError("Série constante inattendue")
        mean = gaps.sum(axis=1) / 84
        trials = (weights @ gaps.T) / 84
        z = mean / sd
        ref = (trials - mean) / sd
        cutoff = z - 1.0e-12
        rawp = ((ref >= cutoff).sum(axis=0) + 1) / 50000
        mx = np.sort(ref[:, :-1].max(axis=1))
        family = (50000 - np.searchsorted(mx, cutoff, side="left")) / 50000
        q = np.percentile(trials, [2.5, 97.5], axis=0)
        expected = {
            "moyenne_log_annuelle_pct": 1200 * mean,
            "borne_basse_pct": q[0] * 1200,
            "borne_haute_pct": q[1] * 1200,
            "erreur_type_pct": 1200 * sd,
            "score": z,
            "p_seule": rawp,
            "p_maximum": family[:-1],
        }
        for field, e in expected.items():
            found = np.array([float(data[key, size][field]) for key in keys[: len(e)]])
            np.testing.assert_allclose(found, e, atol=5.1e-9, rtol=0, err_msg=field)
        if data[keys[-1], size]["p_maximum"]:
            raise ValueError("Contraste inclus par erreur dans le maximum")
        print(
            f"Blocs de {size} mois, {len(keys)} lignes concordantes. Seuil de 5 % pour {(rawp[:-1] < 0.05).sum()} lignes individuelles et {(family[:-1] < 0.05).sum()} après correction."
        )


if __name__ == "__main__":
    main()
