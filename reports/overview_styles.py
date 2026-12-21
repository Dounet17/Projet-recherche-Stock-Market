"""Courbes H42 et H43 pour la vue rapide. Lecture seule, sans lanceur d’étude.

La première valeur précède le premier rendement. Chaque départ de janvier
reconstitue l’achat et les poids initiaux. La dernière valeur inclut la vente.
"""

import io
from contextlib import redirect_stdout

import numpy as np
import pandas as pd

if __package__:
    from . import check_style_windows as windows
else:
    import check_style_windows as windows

COUNTRIES = {
    "aus": "Australie",
    "aut": "Autriche",
    "bel": "Belgique",
    "bra": "Brésil",
    "can": "Canada",
    "che": "Suisse",
    "chn": "Chine",
    "deu": "Allemagne",
    "dnk": "Danemark",
    "esp": "Espagne",
    "fin": "Finlande",
    "fra": "France",
    "gbr": "Royaume-Uni",
    "hkg": "Hong Kong",
    "idn": "Indonésie",
    "ind": "Inde",
    "isr": "Israël",
    "ita": "Italie",
    "jpn": "Japon",
    "kor": "Corée du Sud",
    "kwt": "Koweït",
    "mex": "Mexique",
    "mys": "Malaisie",
    "nld": "Pays-Bas",
    "nor": "Norvège",
    "pol": "Pologne",
    "qat": "Qatar",
    "sau": "Arabie saoudite",
    "sgp": "Singapour",
    "swe": "Suède",
    "tha": "Thaïlande",
    "tur": "Turquie",
    "twn": "Taïwan",
    "zaf": "Afrique du Sud",
}


def _curve(model, first, count):
    """Axes mois de réalisation, pays puis ensemble, comptes JKP."""
    stop = np.arange(first + 1, model.months + 1)
    paths = model.range(np.full_like(stop, first), stop)
    # range valorise une liquidation à chaque fin de fenêtre. La courbe
    # continue hors liquidation jusqu’au dernier mois de décembre 2024.
    paths[:-1] /= 1 - windows.FEE
    group = paths[:, :count].mean(axis=1, keepdims=True)
    return np.concatenate([paths, group], axis=1)


def _check(study, months, names, curves, published):
    db = windows.PROTOCOLS[study][0]
    archive = pd.read_csv(windows.LAB / db / "results/monthly.csv")
    archive = archive.rename(columns={study: "selection"}).set_index(
        ["month", "country"]
    )
    index = pd.MultiIndex.from_product([months.astype(str), names])
    initial = curves[str(months[0].year)]
    np.testing.assert_allclose(
        initial.reshape(len(index), -1),
        archive.loc[index, windows.FIELDS].to_numpy(),
        atol=1e-8,
        rtol=1e-10,
    )
    # Comparer les fins de fenêtre après leur propre vente, y compris 2018–2024.
    subset = published.loc[published.study == study].set_index(
        ["start", "end", "country"]
    )
    for (begin, end), part in subset.groupby(level=["start", "end"]):
        size = months.get_loc(end) - months.get_loc(begin) + 1
        amounts = curves[begin[:4]][size - 1]
        if end != str(months[-1]):
            amounts = amounts * (1 - windows.FEE)
        expected = part.droplevel(["start", "end"]).loc[names, windows.FIELDS]
        np.testing.assert_allclose(amounts, expected.to_numpy(), atol=1e-8, rtol=1e-10)


def _accounts(study, published):
    db, _, start = windows.PROTOCOLS[study]
    with redirect_stdout(io.StringIO()):
        model, names, count, months, _ = windows.load(study)
    if str(months[-1]) != "2024-12" or str(months[0]) != start:
        raise ValueError(f"{study} – calendrier incorrect")
    curves = {
        str(m.year): _curve(model, i, count)
        for i, m in enumerate(months)
        if m.month == 1
    }
    april = _curve(model, months.get_loc("2023-04"), count)
    names = [*names, "group"]
    _check(study, months, names, curves, published)

    def series(code, key, label, hold=False, country=False):
        pos = names.index(code)
        col = windows.FIELDS.index("hold" if hold else "selection")

        def amounts(block):
            return [windows.CASH, *block[:, pos, col].tolist()]

        result = {
            "id": study,
            "name": label,
            "key": key,
            "start": start,
            "end": str(months[-1]),
            "values": amounts(curves[start[:4]]),
            "source": f"reports/lab_2026-11/{db}/RESULTATS.md",
            "note": (
                "Paniers théoriques JKP conservés. Leurs titres restent renouvelés."
                if hold
                else "Paniers théoriques JKP rééquilibrés chaque mois, frais inclus."
            ),
        }
        if country:
            result["country"] = True
        result["origins"] = {year: amounts(values) for year, values in curves.items()}
        result["origins"]["2023-04"] = amounts(april)
        return result

    targets = [
        (
            "group",
            "international" if study == "H42" else "international-16",
            f"{count} pays",
        )
    ]
    if study == "H42":
        targets.insert(0, ("usa", "us", "États-Unis"))
    for code, key, region in targets:
        yield series(code, key, f"Trois critères · {region}")
        yield series(
            code, f"hold-{key}", f"Trois groupes conservés · {region}", hold=True
        )
    for code in names[:count]:
        yield series(code, code, f"Trois critères · {COUNTRIES[code]}", country=True)


def collect() -> list[dict]:
    """Six courbes agrégées ou américaines et 34 nationales à départ variable."""
    checks = pd.concat(
        [
            pd.read_csv(windows.DEST / name)
            for name in ("windows.csv.gz", "project.csv")
        ],
        ignore_index=True,
    )
    january = checks.loc[checks.start.str.endswith("-01")]
    output = [row for study in ("H42", "H43") for row in _accounts(study, january)]
    if len(output) != 40 or len({row["key"] for row in output}) != 40:
        raise ValueError("Séries de la vue rapide absentes ou répétées")
    return sorted(output, key=lambda row: row.get("country", False))
