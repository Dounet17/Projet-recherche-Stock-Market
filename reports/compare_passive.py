"""Lecture des résultats publiés, sans simulation supplémentaire. Correction commune H32 à H37."""

from pathlib import Path

import numpy as np
import pandas as pd

LAB = Path(__file__).resolve().parent / "lab_2026-11"


def read(study, file):
    return pd.read_csv(LAB / study / "results" / (file + ".csv"))


def holm(values):
    """Probabilités ajustées, remises dans l'ordre des identifiants."""
    order = values.sort_values()
    if order.empty or not order.between(0, 1).all() or order.index.has_duplicates:
        raise ValueError("Tests absents ou répétés")
    return (
        (order * np.arange(len(order), 0, -1))
        .cummax()
        .clip(upper=1)
        .reindex(values.index)
    )


def collect():
    stocks = read("liquid_fusion", "verdicts").set_index("hypothesis")
    world = read("global_factors", "results").set_index("candidate")
    etfs = read("index_rotation", "decisions").set_index("rule")
    result = pd.concat(
        [
            stocks.rename(
                columns={"beats_both": "economic", "economic_gate": "robust"}
            ),
            world.assign(economic=~world.behind_passive, robust=world.meets_economics),
            etfs.rename(columns={"joint": "p_joint"}),
        ]
    )[["p_joint", "economic", "robust"]].sort_index()
    if (
        result.index.tolist() != [f"H{i}" for i in range(32, 38)]
        or result.isna().any().any()
    ):
        raise ValueError("Famille incomplète")
    result["holm6"] = holm(result.p_joint)
    result["status"] = np.select(
        [~result.economic, result.robust & (result.holm6 < 0.05)],
        ["echec", "passage"],
        default="nulle",
    )
    return result.rename_axis("id")


def contrasts(size=10):
    """Analyse supplémentaire, y compris les témoins secondaires et longueurs de blocs alternatives."""
    stocks = read("liquid_fusion", "comparisons").rename(
        columns={
            "hypothesis": "rule",
            "control": "ref",
            "p_one_sided": "p",
            "block_months": "block",
        }
    )
    world = read("global_factors", "tests").rename(
        columns={"candidate": "rule", "benchmark": "ref"}
    )
    index = read("index_rotation", "paired").rename(columns={"benchmark": "ref"})
    funds = (
        read("factor_etfs", "tests")
        .rename(columns={"benchmark": "ref"})
        .assign(rule="H38")
    )
    old = read("sector_transfer", "paired").assign(rule="H39", ref="BusEq", block=12)
    members = read("historical_members", "paired").assign(block=36)
    tables = []
    studies = [
        (stocks, 3),
        (world, 12),
        (index, 12),
        (funds, 6),
        (old, 12),
        (members, 36),
    ]
    if size not in {10, 13, 14}:
        raise ValueError("Nombre de règles incorrect")
    if size >= 13:
        for study, rule, region in [
            ("country_styles", "H42", "18_countries"),
            ("market_transfer", "H43", "16_countries"),
        ]:
            studies.append((read(study, "tests").assign(rule=rule, region=region), 12))
        stocks_sec = (
            read("stock_styles", "comparisons")
            .rename(
                columns={"control": "ref", "p_one_sided": "p", "block_months": "block"}
            )
            .assign(rule="H44")
        )
        studies.append((stocks_sec, 3))
    if size == 14:
        early = read("us_transfer", "tests").assign(rule="H45")
        # H45 travaille sur des années civiles, conversion en mois pour la synthèse.
        early["block"] = early.block * 12
        studies.append((early, 24))
    for frame, length in studies:
        frame["main_block"] = frame.block.eq(length)
        if "region" not in frame:
            frame["region"] = "us"
        tables.append(frame[["rule", "region", "ref", "block", "main_block", "p"]])
    pairs = pd.concat(tables, ignore_index=True).rename(
        columns={"block": "block_months"}
    )
    central = pairs.loc[pairs.main_block, "p"]
    expected = {10: (39, 105), 13: (49, 135), 14: (52, 144)}[size]
    if (len(central), len(pairs)) != expected or pairs.duplicated(
        ["rule", "region", "ref", "block_months"]
    ).any():
        raise ValueError("Jeu de comparaisons incomplet")
    pairs[f"holm{len(central)}"] = holm(central)
    pairs[f"holm{len(pairs)}"] = holm(pairs.p)
    return pairs


def main():
    result = collect()
    result.to_csv(LAB / "comparaison_passive.csv", float_format="%.8g")
    print(result.to_string())
    extra = read("historical_members", "decisions").set_index("rule").p_joint
    all_p = pd.concat(
        [
            result.p_joint,
            pd.Series(
                {
                    "H38": read("factor_etfs", "results").p_joint.item(),
                    "H39": read("sector_transfer", "paired").p.item(),
                }
            ),
            extra,
        ]
    )
    pd.DataFrame({"p_joint": all_p, "holm10": holm(all_p)}).to_csv(
        LAB / "sensibilite_dix.csv", index_label="id", float_format="%.8g"
    )
    contrasts().to_csv(
        LAB / "sensibilite_comparaisons.csv", index=False, float_format="%.8g"
    )

    expanded = pd.concat(
        [
            all_p,
            pd.Series(
                {
                    "H42": read("country_styles", "decision").p_joint.item(),
                    "H43": read("market_transfer", "decision").p_joint.item(),
                    "H44": read("stock_styles", "verdict").p_joint.item(),
                }
            ),
        ]
    )
    combined = pd.concat(
        [expanded, pd.Series({"H45": read("us_transfer", "decision").p_joint.item()})]
    )
    for values, name in [(expanded, "treize"), (combined, "quatorze")]:
        count = len(values)
        if values.index.tolist() != [f"H{i}" for i in range(32, 32 + count)]:
            raise ValueError("Hypothèses manquantes ou désordonnées")
        pd.DataFrame(
            {
                "p_joint": values,
                f"holm{count}": holm(values),
                f"bonferroni{count}": (values * count).clip(upper=1),
            }
        ).to_csv(LAB / f"sensibilite_{name}.csv", index_label="id", float_format="%.8g")
        contrasts(count).to_csv(
            LAB / f"sensibilite_comparaisons_{name}.csv",
            index=False,
            float_format="%.8g",
        )


if __name__ == "__main__":
    main()
