"""Insère les seules trajectoires publiées dans une page autonome, sans relancer les études."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "reports"))
from style_countries import COUNTRIES

LAB = ROOT / "reports/lab_2026-11"
PAGE = ROOT / "web/comparaison_passive.html"


def read(study, file):
    return pd.read_csv(LAB / study / "results" / file)


def package(title, values, choices, refs, story, years, expected, frequency="mois"):
    """Vérifier l'alignement et la valeur liquidée de chaque courbe affichée."""
    columns = list(dict.fromkeys([*choices, *refs]))
    values = values[columns]
    if (
        not values.index.is_unique
        or not values.index.is_monotonic_increasing
        or len(values) != years * (12 if frequency == "mois" else 1)
    ):
        raise ValueError(f"{title} : dates")
    if not np.isfinite(values).all().all() or (values <= 0).any().any():
        raise ValueError(title)
    np.testing.assert_allclose(
        values.iloc[-1], expected.loc[columns].astype(float), rtol=1e-8
    )
    return {
        "title": title,
        "dates": list(map(str, values.index)),
        "years": years,
        "story": story,
        "choices": choices,
        "refs": refs,
        "frequency": frequency,
        "series": {k: [10000, *values[k].round(2).tolist()] for k in columns},
    }


def country_panels():
    details = pd.read_csv(LAB / "style_checks/country.csv")
    if set(details.country) != set(COUNTRIES):
        raise ValueError("Échantillon des pays")
    output = []
    context = pd.read_csv(LAB / "passive_indices/monthly.csv")
    published = pd.read_csv(LAB / "passive_indices/summary.csv")
    for db, signal, n, label, note in [
        (
            "country_styles",
            "H42",
            34,
            "18 pays · 1991–2024",
            "Sur toute la période, la règle bat le marché et le panier neutre dans 18 pays sur 18. Elle devance les mêmes trois groupes conservés dans 7 pays. Sur 2017–2024, elle bat les deux références dans 12 pays.",
        ),
        (
            "market_transfer",
            "H43",
            20,
            "16 autres pays · 2005–2024",
            "Sur toute la période, les trois critères gagnent face aux deux références dans chacun des 16 pays. Conserver les trois groupes donne 58 $ de plus pour l’ensemble. Sur 2017–2024, la règle bat les deux références dans 13 pays.",
        ),
    ]:
        balances = read(db, "capital.csv").query("scale==1")
        monthly = read(db, "monthly.csv")
        codes = details.query("study==@db and window=='full'").country
        choices = {
            signal: signal + " · Rééquilibrage",
            "hold": "Trois groupes conservés",
        }
        refs = {
            "market": "Marché local",
            "neutral": "Panier neutre",
            "hold": "Trois groupes conservés",
            signal: signal + " · Rééquilibrage",
        }
        nested = {}
        for code in ["group", *sorted(codes, key=lambda k: COUNTRIES[k])]:
            frame = monthly[monthly.country == code].set_index("month")
            expected = balances[balances.country == code].set_index("window")
            text = note
            title = label
            targets = refs.copy()
            if code == "group":
                targets["market"] = "Marchés locaux"
            else:
                title = COUNTRIES[code]
                text = f"{title} · La sélection est refaite dans chaque pays. Chaque nouveau départ réinvestit 10 000 $ et paie les coûts d’entrée et de liquidation. Les périodes 2017–2024 et 2018–2024 sont incluses dans la seconde moitié."
            entry = package(
                title, frame, choices, targets, text, n, expected.loc["full"]
            )
            entry["periods"] = [
                {
                    "label": row.start[:4] + "–" + row.end[:4],
                    "values": {k: round(row[k], 2) for k in entry["series"]},
                }
                for _, row in expected.loc[["first", "second", "recent"]].iterrows()
            ]
            if code == "group":
                extra = {
                    "SP500TR": "S&P 500 avec dividendes",
                    "developed": "Tous pays développés",
                }
                if signal == "H42":
                    extra["ex_us"] = "Développés hors États-Unis"
                else:
                    extra.update(
                        {
                            "em": "Pays émergents",
                            "QQQ": "QQQ conservé",
                            "DIA": "DIA conservé",
                        }
                    )
                other = context.query("study==@signal").set_index("month")
                checked = published.query("study==@signal").set_index(
                    ["window", "rule"]
                )
                if not other.index.equals(frame.index):
                    raise ValueError(f"{signal} : calendriers des références")
                for name, description in extra.items():
                    curve = other[name]
                    if not np.isfinite(curve).all() or not (curve > 0).all():
                        raise ValueError(f"{signal} : référence {name}")
                    np.testing.assert_allclose(
                        curve.iloc[-1], checked.loc[("full", name), "final"], rtol=1e-10
                    )
                    entry["refs"][name] = description
                    entry["series"][name] = [10000, *curve.round(2).tolist()]
                    entry["periods"][-1]["values"][name] = round(
                        checked.loc[("recent", name), "final"], 2
                    )
                entry["extra"] = list(extra)
                output.append(entry)
            else:
                nested[code] = entry
        output[-1]["countries"] = nested
    return output


def add_horizons(data, american):
    """Relier chaque horizon à ses dates et à toutes ses références disponibles."""
    windows = pd.read_csv(LAB / "style_windows/windows.csv.gz")
    project = pd.read_csv(LAB / "style_windows/project.csv").set_index(
        ["study", "country"]
    )
    references = pd.read_csv(LAB / "style_windows/summary.csv").set_index(
        ["study", "country", "years", "ref"]
    )
    grouped = windows.groupby(["study", "country", "years"])
    entries = {}
    for code, panel in zip(("H42", "H43"), data[:2], strict=True):
        entries[code, "group"] = panel
        for key, sub in panel["countries"].items():
            entries[code, key] = sub
    entries["H42", "usa"] = american
    if set(entries) != set(project.index) or len(grouped) != 3 * len(entries):
        raise ValueError("Fenêtres ou pays manquants")
    for (code, key), panel in entries.items():
        names = {
            name: "selection" if name == code else name for name in panel["series"]
        }
        values = project.loc[(code, key)]
        panel["project"] = {
            name: round(values[field], 2) for name, field in names.items()
        }
        panel["horizons"] = {}
        for years in (1, 5, 10):
            part = grouped.get_group((code, key, years))
            if (
                part.start.tolist() != panel["dates"][: 1 - years * 12]
                or part.end.tolist() != panel["dates"][years * 12 - 1 :]
                or not (part[list(names.values())] > 0).all().all()
            ):
                raise ValueError(f"{code}, {key}, {years} ans")
            curves = {
                name: part[field].round(6).tolist() for name, field in names.items()
            }
            for name in panel["refs"]:
                if name == code:
                    continue
                expected = references.loc[(code, key, years, name)]
                if (
                    len(part) != expected.windows
                    or (np.array(curves[code]) > curves[name]).sum() != expected.wins
                ):
                    raise ValueError(f"Décompte {code}, {key}, {years} ans, {name}")
            panel["horizons"][str(years)] = curves


def panels():
    data = country_panels()
    sec = read("stock_styles", "daily.csv.gz").query("spec=='central'")
    sec_results = read("stock_styles", "accounts.csv").query("spec=='central'")
    for period, title, n, story in [
        (
            "primary",
            "2018–2024",
            7,
            "La règle sélectionne en moyenne 150 titres par mois à partir des prix et des rapports annuels déjà publiés. Elle termine derrière le panier initial et SPY. L’achat des actions du mélange initial sans arbitrage finit devant les deux.",
        ),
        (
            "recent",
            "2023–2024",
            2,
            "Le compte repart en janvier 2023 avec une nouvelle sélection. La règle devance de 75 $ le panier de départ et reste derrière SPY. Ce compte est inclus dans la période longue.",
        ),
    ]:
        df = sec.query("period==@period").pivot(
            index="realization", columns="portfolio", values="equity"
        )
        exp = sec_results.query("period==@period").set_index("portfolio").final_usd
        data.append(
            package(
                "Comptes SEC · " + title,
                df.groupby(df.index.str[:7]).last(),
                {
                    "H44": "H44 · Trois critères",
                    "mix_held": "Sélection initiale conservée",
                    "winners_held": "Gagnants initiaux conservés",
                },
                {
                    "initial": "Titres initiaux conservés",
                    "SPY": "SPY conservé",
                    "QQQ": "QQQ conservé",
                    "mix_held": "Sélection initiale conservée",
                    "monthly": "Tous les titres mensuels",
                    "H44": "H44 · Trois critères",
                },
                story,
                n,
                exp,
            )
        )
    prior = read("us_transfer", "annual.csv").set_index("year")
    expected = (
        read("us_transfer", "capital.csv").query("window=='full' and scale==1").iloc[0]
    )
    data.append(
        package(
            "États-Unis · 1951–1990",
            prior,
            {"H45": "H45 · Trois critères", "hold": "Trois groupes conservés"},
            {
                "sp500": "S&P historique",
                "market": "Marché américain",
                "neutral": "Panier neutre",
                "hold": "Trois groupes conservés",
                "H45": "H45 · Trois critères",
            },
            "Sur 40 ans, la règle dépasse le S&P historique et reste derrière les trois groupes conservés. Le test corrigé reste non concluant (p = 0,131). Les soldes sont annuels. Avant le lancement du S&P 500 en 1957, la série est rétrospective.",
            40,
            expected,
            "an",
        )
    )
    american = (
        read("country_styles", "monthly.csv").query("country=='usa'").set_index("month")
    )
    american["SP500TR"] = (
        pd.read_csv(LAB / "passive_indices/monthly.csv")
        .query("study=='H42'")
        .set_index("month")
        .SP500TR
    )
    amer_exp = (
        read("country_styles", "capital.csv")
        .query("country=='usa' and window=='full' and scale==1")
        .iloc[0]
        .copy()
    )
    amer_exp["SP500TR"] = (
        pd.read_csv(LAB / "passive_indices/summary.csv")
        .query("study=='H42' and window=='full' and rule=='SP500TR'")
        .final.item()
    )
    data.append(
        package(
            "États-Unis · 1991–2024",
            american,
            {"H42": "H42 · Trois critères", "hold": "Trois groupes conservés"},
            {
                "SP500TR": "S&P 500 avec dividendes",
                "market": "Marché américain",
                "neutral": "Panier neutre",
                "hold": "Trois groupes conservés",
                "H42": "H42 · Trois critères",
            },
            "Contrôle américain séparé des 18 pays de H42. Sur l’ensemble des 34 ans, la règle théorique dépasse le S&P 500. De décembre 2017 à décembre 2024, elle progresse moins que le marché américain. Les valeurs p des 18 pays ne s’appliquent pas ici.",
            34,
            amer_exp,
        )
    )
    add_horizons(data, data[-1])
    for region, label, n, text in [
        (
            "ex_us",
            "Pays développés hors États-Unis",
            34,
            "Le mélange fixe dépasse le marché et le panier dans 316 des 349 fenêtres de cinq ans. Sur un nouveau départ en 2018, il finit à 12 824 $ contre 13 251 $ pour le marché. Ces paniers théoriques sont recomposés par le fournisseur.",
        ),
        (
            "us",
            "États-Unis",
            34,
            "Le mélange fixe gagne face aux deux passifs dans 196 des 349 fenêtres de cinq ans. Sur 2018–2024, il termine à 20 027 $ contre 24 218 $ pour le marché. Les petites entreprises pèsent beaucoup dans la performance de long terme.",
        ),
        (
            "em",
            "Pays émergents",
            33,
            "Contrôle descriptif. La définition des paniers diffère ici car le croisement de la rentabilité et du prix ne sépare pas les tailles des entreprises. Le résultat ne compte pas dans le verdict de H34 et H35.",
        ),
    ]:
        df = (
            read("global_factors", "monthly.csv")
            .query("region==@region")
            .set_index("month")
        )
        exp = (
            read("global_factors", "performance.csv")
            .query("region==@region and window=='full' and scenario=='central'")
            .set_index("account")
            .final
        )
        data.append(
            package(
                "Styles · " + label,
                df,
                {
                    "H34": "H34 · Mélange fixe",
                    "H35": "H35 · Modèle adaptatif",
                    "winners": "Gagnants seuls",
                    "value_profit": "Rentabilité et prix seuls",
                },
                {
                    "market": "Marché régional",
                    "passive": "Panier passif",
                    "initial_H34": "Sélection initiale de H34",
                    "H34": "H34 · Mélange fixe",
                },
                text,
                n,
                exp,
            )
        )
    for region, label, first, second, text in [
        (
            "ex_us",
            "International",
            "IDEV",
            "IEFA",
            "Le mélange des trois fonds devance son panier conservé de 67 $ sur sept ans. Ce petit écart ne suffit pas à démontrer l'intérêt du rééquilibrage. Les fonds reproduisent imparfaitement H34.",
        ),
        (
            "us",
            "États-Unis",
            "ITOT",
            "SPY",
            "Acheter et conserver les fonds de styles fait un peu mieux que rééquilibrer chaque mois. Les deux placements sont derrière les deux indices américains.",
        ),
    ]:
        df = (
            read("factor_etfs", "monthly.csv")
            .query("region==@region")
            .set_index("month")
        )
        exp = (
            read("factor_etfs", "performance.csv")
            .query("region==@region and scenario=='central'")
            .set_index("account")
            .final
        )
        data.append(
            package(
                "Fonds cotés · " + label,
                df,
                {"H38": "H38 · Rééquilibrage", "hold": "Panier conservé"},
                {
                    "hold": "Panier conservé",
                    first: first + " conservé",
                    second: second + " conservé",
                },
                text,
                7,
                exp,
            )
        )
    stocks = read("liquid_fusion", "daily.csv.gz").query("spec=='central'")
    for period, title, n, story in [
        (
            "primary",
            "2018–2024",
            7,
            "Le classement par tendance seule dépasse les deux combinaisons. NVIDIA, Tesla et Zoom expliquent 66 % de son avance sur SPY.",
        ),
        (
            "recent",
            "2023–2024",
            2,
            "À partir de janvier 2023, H33 gagne contre les 50 actions de départ et SPY. QQQ dépasse les deux règles. Ce compte est inclus dans la période longue.",
        ),
    ]:
        df = stocks.query("period==@period").pivot(
            index="realization", columns="portfolio", values="equity"
        )
        exp = (
            read("liquid_fusion", "accounts.csv")
            .query("spec=='central' and period==@period")
            .set_index("portfolio")
            .final_usd
        )
        data.append(
            package(
                "Actions liquides · " + title,
                df.groupby(df.index.str[:7]).last(),
                {
                    "trend": "Tendance seule",
                    "H32": "H32 · Régularité et sommet",
                    "H33": "H33 · Réactions aux dépôts",
                },
                {
                    "initial_50": "50 titres conservés",
                    "SPY": "SPY conservé",
                    "QQQ": "QQQ conservé",
                    "monthly_50": "50 titres mensuels",
                },
                story,
                n,
                exp,
            )
        )
    for period, title, n, story in [
        (
            "full",
            "2000–2024",
            25,
            "Le filtre H36 gagne sur 55 des 241 fenêtres de cinq ans. Fin 2002, il reste 6 266 $ contre 2 550 $ pour QQQ. Sur le reste du parcours, chaque dollar de H36 progresse moins que celui de QQQ.",
        ),
        (
            "lab",
            "2018–2024",
            7,
            "H36 ne connaît que deux épisodes de sortie sur ces sept ans. Le filtre évite une partie de la baisse de 2022 et manque le début du rebond suivant.",
        ),
    ]:
        logs = read("index_rotation", f"months_{period}.csv").set_index("month")
        exp = (
            read("index_rotation", "metrics.csv")
            .query("case=='base' and period==@period")
            .set_index("rule")
            .final
        )
        refs = {
            "QQQ": "QQQ conservé",
            "DIA": "DIA conservé",
            "half": "Moitié QQQ, moitié DIA",
            "trend": "Tendance seule",
        }
        if period == "lab":
            refs["SPY"] = "SPY conservé"
        data.append(
            package(
                "Indices · " + title,
                1e4 * np.exp(logs.cumsum()),
                {
                    "H36": "H36 · Filtre sectoriel",
                    "H37": "H37 · Rotation",
                    "H36_DIA": "Filtre sur DIA",
                },
                refs,
                story,
                n,
                exp,
            )
        )
    logs = read("sector_transfer", "monthly.csv").set_index("month")
    exp = (
        read("sector_transfer", "metrics.csv")
        .query("case=='base' and period=='full'")
        .set_index("rule")
        .final
    )
    data.append(
        package(
            "Secteurs · 1928–1998",
            1e4 * np.exp(logs.cumsum()),
            {"H39": "H39 · Filtre sectoriel", "trend": "Moyenne seule"},
            {"BusEq": "Secteur conservé", "Market": "Marché américain"},
            "Cette expérience reproduit le mécanisme de H36 sur un secteur de substitution. Elle réduit les pertes maximales, mais termine derrière la conservation du secteur.",
            71,
            exp,
        )
    )
    df = read("historical_members", "annual.csv").set_index("year")
    exp = (
        read("historical_members", "metrics.csv")
        .query("period=='full' and case in ['central','passive']")
        .set_index("rule")
        .final
    )
    data.append(
        package(
            "Membres du S&P 500 · 1971–2015",
            1e4 * (1 + df).cumprod(),
            {
                "H41": "H41 · Conservation élargie",
                "H40": "H40 · Classement strict",
                "monthly": "Tous à poids égaux",
            },
            {
                "sp500": "S&P 500 avec dividendes",
                "market": "Marché américain",
                "initial": "Titres initiaux puis espèces",
                "monthly": "Tous à poids égaux",
            },
            "Conserver les actions plus longtemps réduit les frais. Le panier diversifié rééquilibré chaque mois devance les deux règles. Les cours manquants lors des sorties sont estimés.",
            45,
            exp,
            "an",
        )
    )
    return data


def main():
    before, body = PAGE.read_text().split('id="panelData">', 1)
    _, after = body.split("</script>", 1)
    items = panels()
    payload = json.dumps(
        items, ensure_ascii=False, separators=(",", ":"), allow_nan=False
    ).replace("<", r"\u003c")
    PAGE.write_text(before + 'id="panelData">' + payload + "</script>" + after)
    print(len(items), "comparaisons vérifiées")


if __name__ == "__main__":
    main()
