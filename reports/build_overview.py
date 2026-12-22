"""Construit le comparateur statique des hypothèses à partir des comptes archivés."""

import csv
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
LAB = HERE / "lab_2026-11"
PAGE = ROOT / "web/toutes_hypotheses.html"
sys.path.insert(0, str(HERE))
import overview_early
import overview_middle
import overview_native
import overview_public
import overview_styles
from catalogue_verdicts import SUCCESSES, check_verdicts

CASH = 10000
NO_ACCOUNT = {
    "H09": "Rendements par événement. Les périodes se chevauchent.",
    "H14": "445 annonces exécutables sur 686. Écart de +0,73 point par séance active en 2018–2024.",
    "H16": "129 opérations sur 47 séances en 2018–2021. Perte moyenne de 0,72 point de base par achat.",
    "H20": "685 annonces avec prix d’entrée et de sortie. +0,11 % par séance avant emprunt en 2018–2024.",
    "H26": "Prévisions sur 13 304 annonces en 2023–2024. Le test mesure la précision des probabilités.",
}


def results(folder, filename="monthly.csv"):
    return LAB / folder / "results" / filename


def levels(data, expected=None):
    if list(data.index) != list(
        pd.period_range(data.index[0], data.index[-1], freq="M").astype(str)
    ):
        raise ValueError(f"Calendrier incomplet pour {data.name}")
    if expected is not None:
        np.testing.assert_allclose(data.iloc[-1], expected, rtol=1e-8)
    return [CASH, *data.astype(float).tolist()]


def item(code, name, data, source, expected=None, *, extra=False, note=""):
    return {
        "id": code,
        "name": name,
        "start": data.index[0],
        "end": data.index[-1],
        "source": source.relative_to(ROOT).as_posix(),
        "note": note,
        "extra": extra,
        "values": levels(data, expected),
    }


def companies():
    cases = {
        "central": "",
        "double_cost": "frais doubles",
        "bar_open": "ouverture alternative",
        "deferred_exit": "règlements différés",
        "no_alert": "sans alerte",
        "whole_targets": "parts entières",
        "optimistic_exit": "sorties optimistes",
        "pessimistic_exit": "sorties pessimistes",
        "free": "sans frais",
    }
    for db, study, labels in [
        (
            "liquid_fusion",
            "H32",
            {
                "H32": "Régularité et sommet annuel",
                "H33": "Tendance et réactions aux dépôts SEC",
                "trend": "Tendance seule · actions liquides",
                "initial_50": "50 actions initiales conservées",
                "monthly_50": "50 actions liquides renouvelées",
            },
        ),
        (
            "stock_styles",
            "H44",
            {
                "H44": "Trois critères · comptes SEC",
                "mix_held": "Sélection SEC initiale conservée",
                "winners_held": "Gagnants SEC initiaux conservés",
                "initial": "Univers SEC initial conservé",
                "monthly": "Univers SEC renouvelé",
            },
        ),
    ]:
        path = results(db, "daily.csv.gz")
        df = pd.read_csv(
            path, usecols=["realization", "period", "spec", "portfolio", "equity"]
        )
        finals = (
            pd.read_csv(results(db, "accounts.csv"))
            .set_index(["period", "spec", "portfolio"])
            .final_usd
        )
        for key, name in {
            **labels,
            "SPY": "SPY conservé",
            "QQQ": "QQQ conservé",
        }.items():
            code = key if key.startswith("H") else study
            data = df.loc[df.portfolio == key]
            frames = {}
            for period, block in data.groupby("period"):
                daily = block.pivot(
                    index="realization", columns="spec", values="equity"
                )
                frames[period] = daily.groupby(daily.index.str[:7]).last()
            for spec, monthly in frames["primary"].items():
                if spec != "central" and all(
                    f[spec].equals(f.central) for f in frames.values()
                ):
                    continue
                title = name + (" · " + cases[spec] if cases[spec] else "")
                row = item(
                    code,
                    title,
                    monthly,
                    path,
                    finals["primary", spec, key],
                    extra=spec != "central" or key != code,
                )
                recent = frames["recent"][spec]
                row["origins"] = {
                    recent.index[0]: levels(recent, finals["recent", spec, key])
                }
                yield row


def factors():
    regions = {"us": "États-Unis", "ex_us": "Hors États-Unis", "em": "Émergents"}
    for db, labels in [
        (
            "global_factors",
            {
                "H34": "Mélange fixe",
                "H35": "Allocation adaptative",
                "winners": "Gagnants seuls",
                "value_profit": "Rentabilité et prix",
                "initial_H34": "Mélange fixe conservé",
                "initial_H35": "Allocation initiale conservée",
                "large_H34": "Grandes entreprises",
                "neutral": "Panier neutre rééquilibré",
                "market": "Marché régional",
                "passive": "Panier régional conservé",
            },
        ),
        (
            "factor_etfs",
            {
                "H38": "Trois ETF rééquilibrés",
                "hold": "Trois ETF conservés",
                "ITOT": "ITOT",
                "SPY": "SPY",
                "IDEV": "IDEV",
                "IEFA": "IEFA",
            },
        ),
    ]:
        path = results(db)
        metrics = pd.read_csv(results(db, "performance.csv")).query(
            "scenario=='central'"
        )
        for region, frame in pd.read_csv(path, index_col="month").groupby("region"):
            checks = metrics[metrics.region == region]
            for key, data in (
                frame.drop(columns="region").dropna(axis=1, how="all").items()
            ):
                code = (
                    "H38" if db == "factor_etfs" else ("H35" if "H35" in key else "H34")
                )
                totals = checks[checks.account == key]
                if db == "global_factors":
                    totals = totals[totals.window == "full"]
                row = item(
                    code,
                    labels[key] + " · " + regions[region],
                    data,
                    path,
                    totals.final.item(),
                    extra=key != code or region == "em",
                    note="Portefeuilles de recherche de Kenneth French."
                    if code != "H38"
                    else "Fonds cotés.",
                )
                if key in (
                    "H34",
                    "H35",
                    "winners",
                    "value_profit",
                    "large_H34",
                    "neutral",
                ):
                    # À chaque mois ces comptes reprennent leurs poids cibles.
                    # Seul le coût d’entrée initial diffère pour une nouvelle origine.
                    for saved in checks[
                        (checks.account == key) & (checks.end == data.index[-1])
                    ].itertuples():
                        if saved.start == data.index[0]:
                            continue
                        series = data.loc[saved.start :]
                        ratio = saved.final / series.iloc[-1]
                        np.testing.assert_allclose(
                            ratio * data.shift().loc[saved.start], CASH, rtol=0.002
                        )
                        row.setdefault("origins", {})[saved.start] = levels(
                            series * ratio, saved.final
                        )
                yield row


def indices():
    for db, periods, labels in [
        (
            "index_rotation",
            ["full", "recent", "lab"],
            {
                "H36": "Filtre défensif · Nasdaq",
                "H37": "Rotation Nasdaq et Dow Jones",
                "H36_DIA": "Filtre défensif · Dow Jones",
                "H36_SPY": "Filtre défensif · SPY",
                "trend": "Tendance seule · Nasdaq",
                "winner": "Rotation sans filtre",
                "QQQ": "QQQ conservé",
                "DIA": "DIA conservé",
                "SPY": "SPY conservé",
                "half": "Moitié QQQ, moitié DIA",
            },
        ),
        (
            "sector_transfer",
            ["full"],
            {
                "H39": "Filtre sectoriel historique",
                "trend": "Tendance sectorielle seule",
                "filtered_market": "Filtre sur le marché américain",
                "BusEq": "Équipements d’entreprise conservés",
                "Market": "Marché américain",
            },
        ),
    ]:
        metrics = (
            pd.read_csv(results(db, "metrics.csv"))
            .query("case=='base'")
            .set_index(["period", "rule"])
        )
        rows = {}
        for period in periods:
            path = results(
                db, f"months_{period}.csv" if db == "index_rotation" else "monthly.csv"
            )
            frame = CASH * np.exp(pd.read_csv(path, index_col="month").cumsum())
            for key, data in frame.items():
                code = (
                    "H39"
                    if db == "sector_transfer"
                    else ("H37" if key in ("H37", "winner", "half") else "H36")
                )
                amount = metrics.loc[(period, key), "final"]
                if key in rows:
                    rows[key].setdefault("originSources", {})[data.index[0]] = (
                        path.relative_to(ROOT).as_posix()
                    )
                    rows[key].setdefault("origins", {})[data.index[0]] = levels(
                        data, amount
                    )
                else:
                    rows[key] = item(
                        code, labels[key], data, path, amount, extra=key != code
                    )
        yield from rows.values()


def history():
    for db, labels in [
        (
            "historical_members",
            {
                "H40": "Membres du S&P · sélection stricte",
                "H41": "Membres du S&P · conservation élargie",
                "monthly": "Membres du S&P · poids égaux mensuels",
                "initial": "Membres initiaux conservés",
                "market": "Marché américain",
            },
        ),
        (
            "us_transfer",
            {
                "H45": "Trois critères · États-Unis avant 1991",
                "hold": "Trois groupes conservés avant 1991",
                "neutral": "Panier neutre avant 1991",
                "market": "Marché américain avant 1991",
            },
        ),
    ]:
        path = results(db)
        df = pd.read_csv(path, index_col="month")
        annual = pd.read_csv(results(db, "annual.csv"), index_col="year")
        if db == "historical_members":
            df = df.loc["1971-01":]
            annual = CASH * (annual + 1).cumprod()
        for key, name in labels.items():
            code = "H45" if db == "us_transfer" else ("H41" if key == "H41" else "H40")
            np.testing.assert_allclose(
                df[key].iloc[11::12].values, annual[key].values, rtol=1e-8
            )
            yield item(code, name, df[key], path, extra=key != code)


def benchmark():
    # Complément de 1928 à 1950, même colonne que les comptes annuels H40 et H45.
    # https://pages.stern.nyu.edu/~adamodar/New_Home_Page/datafile/histretSP.html
    first = (
        pd.read_csv(
            LAB / "passive_indices/annual_1928_1950.csv", index_col="year"
        ).sp_percent
        / 100
    )
    middle = pd.read_csv(results("us_transfer", "annual.csv"), index_col="year").sp500
    last = pd.read_csv(
        results("historical_members", "annual.csv"), index_col="year"
    ).sp500
    yearly = pd.concat(
        [first, middle / middle.shift(fill_value=CASH) - 1, last.loc[1991:]]
    )
    assert list(yearly.index) == list(range(1928, 2016))
    np.testing.assert_allclose(
        (middle / middle.shift() - 1).loc[1971:], last.loc[:1990], atol=1e-9
    )
    monthly = (
        pd.read_csv(LAB / "passive_indices/monthly.csv", index_col="month")
        .query("study=='H42'")
        .SP500TR
    )
    assert (monthly.index[0], monthly.index[-1]) == ("1991-01", "2024-12")
    # Les périodes commençant avant 1991 restent annuelles. Après 2015 on
    # prolonge la série annuelle avec les variations de décembre à décembre.
    dec = monthly.iloc[11::12].pct_change()
    annual = np.r_[yearly.values, dec.loc["2016-12":].values]
    long = np.r_[yearly.loc[:1996].values, dec.loc["1997-12":].values]
    return {
        "long": [CASH, *(CASH * np.cumprod(1 + long)).tolist()],
        "monthly": levels(monthly),
        "annual": [CASH, *(CASH * np.cumprod(1 + annual)).tolist()],
    }


def rotation(rows):
    """Les quantiles successifs ne sont pas des comptes. Ils ont une vue distincte."""
    root = LAB / "rotation_univers"
    src = root / "results"
    rect = root / "corrected"
    monthly = pd.read_csv(src / "monthly.csv", index_col="month")
    corrected = pd.read_csv(rect / "monthly.csv", index_col="month")
    assert corrected.index.equals(monthly.index)
    monthly.update(corrected)
    accounts = (
        pd.read_csv(src / "accounts.csv").query("case=='base'").set_index("portfolio")
    )
    fix = pd.read_csv(rect / "accounts.csv", index_col="case").loc["base"]
    accounts.at["cap_rolling", "active"] = fix.active
    accounts.at["cap_rolling", "renewed_equal"] = fix.equal
    titles = {
        "liquidity": "Liquidité",
        "momentum": "Hausses passées",
        "cap": "Capitalisation",
    }
    names = {
        "fixed": "liste fixe",
        "rolling": "liste renouvelée",
        "hold": "sept conservées",
        "equal": "sept à parts égales chaque mois",
    }
    for kind, title in titles.items():
        for variant, caption in names.items():
            key = kind + "_" + variant
            code = (
                kind + "_fixed"
                if variant == "hold"
                else kind + "_rolling"
                if variant == "equal"
                else key
            )
            field = {"hold": "held", "equal": "renewed_equal"}.get(variant, "active")
            path = (rect if key in corrected else src) / "monthly.csv"
            note = (
                "Sept titres parmi les sociétés ayant des comptes SEC exploitables à la date du choix. Unité BGNE corrigée."
                if kind == "cap"
                else "Sept titres parmi les 50 sociétés liquides admissibles à la date du choix."
            )
            entry = item(
                "H46",
                title + " · " + caption,
                monthly[key],
                path,
                accounts.loc[code, field],
                extra=variant in ("hold", "equal"),
                note=note,
            )
            rows.append({**entry, "key": key})
    original = item(
        "H46",
        "Sept titres de H03 conservés au départ",
        monthly.original_hold,
        src / "monthly.csv",
        accounts.loc["original_fixed", "held"],
        extra=True,
        note="Achat à parts égales et conservation sans rotation de la liste connue après coup.",
    )
    rows.append({**original, "key": "original_hold"})
    calendar = pd.read_csv(LAB / "price/megacap_top1_positions.csv")
    archived = next(r for r in rows if r.get("key") == "mega")
    if "values" in archived:
        np.testing.assert_allclose(archived["values"][1:], calendar.capital, atol=0.006)
    else:
        archived["values"] = [CASH, *calendar.capital.tolist()]
        archived.pop("final")
        archived["source"] = "reports/lab_2026-11/price/megacap_top1_positions.csv"
    orders = pd.read_csv(src / "orders.csv")
    fixed = pd.read_csv(rect / "orders.csv")
    for field in ("ids", "symbols", "order"):
        orders.loc[orders.portfolio == "cap_rolling", field] = fixed[
            "corrected_" + field
        ].to_numpy()
    maps = {}
    for k, g in orders.groupby("portfolio"):
        records = []
        for row in g.iloc[1:].itertuples():
            names = dict(zip(row.ids.split("|"), row.symbols.split("|"), strict=True))
            symbol = "CASH" if row.order == "CASH" else names[row.order]
            records.append([row.trade, symbol, row.symbols])
        assert len(records) == 84
        maps["mega" if k == "original_fixed" else k] = records
    summary = pd.read_csv(src / "summary.csv").query("case=='base'")
    detail = pd.read_csv(src / "conditional.csv")
    pools = pd.read_csv(src / "pools.csv")
    samples = pd.read_csv(
        src / "draws.csv.gz", usecols=["pool", "contains_exit", "active_base"]
    )
    stats = []
    for row in summary.to_dict("records"):
        key = row["pool"]
        sub = detail.loc[detail.pool.eq(key)].set_index("subset")
        survivors = samples.loc[
            samples.pool.eq(key) & ~samples.contains_exit, "active_base"
        ]
        stats.append(
            {
                **row,
                "survivors": {"n": len(survivors), "median": float(survivors.median())},
                "exits": int(pools.loc[pools.pool.eq(key), "exited"].sum()),
                "neither": sub.loc["neither"].to_dict(),
                "both": sub.loc["both"].to_dict(),
                "band": {
                    suffix: [CASH, *monthly[key + "_" + suffix].round(2).tolist()]
                    for suffix in ["active_p10", "active_p50", "active_p90", "held_p50"]
                },
            }
        )
    return {"stats": stats, "orders": maps}


def learned_rotation():
    """Les deux blocs terminés avant 2025. Le site d'ensemble charge aussi l'extension."""
    src = results("rotation_apprise")
    months = pd.read_csv(src)
    finals = pd.read_csv(src.with_name("accounts.csv")).set_index(["window", "case"])
    for window, prefix, note in (
        ("2018-2024", "h56-", "Modèle figé fin 2017. H51 atteint 41 172,18 USD. La période suivante est présentée séparément."),
        ("2007-2017", "h56-early-", "Contrôle sur clôtures nominales, sans les enchères. Modèle estimé sur 1997–2006."),
    ):
        for case, name in (("ridge", "Changer ou conserver avec Ridge"), ("inertia", "Conserver si possible")):
            sub = months[(months.window == window) & (months.case == case)].set_index("month")
            final = finals.loc[(window, case)]
            assert sub.net.iloc[0] == CASH and sub.date.iloc[0] == final.start and sub.date.iloc[-1] == final.end
            row = item("H56", name + " · " + window, sub.net.iloc[1:], src, final.net,
                       note=note if case == "ridge" else "Témoin sans apprentissage. Garder tant que le titre reste admissible et H51 active.",
                       extra=case != "ridge" or window != "2018-2024")
            yield dict(row, key=prefix + case)


def collect():
    with (LAB / "registre_hypotheses.csv").open() as f:
        declarations = {row["id"]: row for row in csv.DictReader(f)}
        registry = [
            {
                "id": r["id"],
                "title": r["titre"],
                "info": NO_ACCOUNT.get(r["id"], ""),
                "report": r["rapport"],
                "status": r["statut"],
                "result": r["resultat"],
            }
            for r in declarations.values()
        ]
    for r in registry:
        if r["id"] in SUCCESSES:
            r["verdict"], r["testedKey"] = SUCCESSES[r["id"]][:2]
        else:
            r["verdict"] = r["status"]
    rows = overview_early.collect()
    # Une seconde fenêtre de la même règle remplace le simple changement de base.
    middle = {}
    for row in sorted(overview_middle.collect(), key=lambda r: r["start"]):
        k = row["id"], row["name"]
        if k in middle and "values" in row:
            if (
                row["start"] <= middle[k]["start"]
                or row["end"] != middle[k]["end"]
                or row["start"] in middle[k].get("origins", {})
            ):
                raise ValueError(f"Départ en double ou intervalle incohérent pour {k}")
            middle[k].setdefault("origins", {})[row["start"]] = row["values"]
            middle[k].setdefault("originSources", {})[row["start"]] = row["source"]
            middle[k].setdefault("originNotes", {})[row["start"]] = row["note"]
            continue
        row["extra"] = (
            "values" not in row
            or " · " in row["name"]
            and row["name"].split(" · ")[-1] not in ("1 pb", "nuit seule")
            or any(
                s in row["name"]
                for s in (
                    "conservé",
                    "Liquidités",
                    "Tous les titres",
                    "Calendrier",
                    "Sharpe",
                    "renouvelés",
                    "Dépôts récents",
                    "60 %",
                    "Persistance H23",
                    "Modèle H24",
                )
            )
        )
        middle[k] = row
    rows.extend(middle.values())
    rows.extend(
        [*companies(), *factors(), *indices(), *history(), *overview_styles.collect()]
    )
    detail = rotation(rows)
    public_rows, public = overview_public.collect()
    rows.extend(public_rows)
    older = {r["id"] for r in rows} | set(NO_ACCOUNT)
    for study in registry:
        if study["id"] in older:
            continue
        if study["status"] in {"proposee", "protocole_fige", "abandonnee"}:
            study.update(kind="sans_resultat", info="Aucun résultat publié.")
            continue
        if study["id"] == "H56":
            # Ajouter les comptes dans l'ordre du registre pour préserver les identifiants de H55.
            rows.extend(learned_rotation())
            continue
        archived = overview_native.archive(declarations[study["id"]])
        rows.extend(archived.pop("rows"))
        study.update(archived)
    covered = {r["id"] for r in rows}
    if {r["id"] for r in registry if not r["info"]} != covered:
        raise ValueError("Des résultats ou des mesures sont manquants")
    for i, row in enumerate(rows):
        row.setdefault("key", f"r{i}")
        if (
            row.get("country")
            or row["key"].startswith("hold-")
            or row.get("benchmark")
            or row["key"] == "us"
        ):
            row["extra"] = True
        assert row["id"] in {r["id"] for r in registry}
        assert "1928-01" <= row["start"] <= row["end"] <= "2024-12"
        if "values" not in row:
            assert np.isfinite(row["final"]) and row["final"] > 0
            row["final"] = round(row["final"], 2)
            continue
        origins = row.pop("origins", {})
        for start, values in [(row["start"], row["values"]), *origins.items()]:
            start = start + "-01" if len(start) == 4 else start
            assert row["start"] <= start <= row["end"] and values[0] == CASH
            assert len(values) == 1 + len(pd.period_range(start, row["end"], freq="M"))
            assert np.isfinite(values).all() and min(values) > 0
            amounts = np.round(values, 4).tolist()
            if start == row["start"]:
                row["values"] = amounts
            else:
                row.setdefault("origins", {})[start] = amounts
    assert len({r["key"] for r in rows}) == len(rows)
    check_verdicts(registry, rows)
    return {
        "registry": registry,
        "series": rows,
        "sp": benchmark(),
        "rotation": detail,
        "public": public,
    }


def main():
    from build_catalogue import build

    data = collect()
    payload = json.dumps(
        data, ensure_ascii=False, allow_nan=False, separators=(",", ":")
    ).replace("<", r"\u003c")
    template = (HERE / "overview_template.html").read_text()
    marker = "/* REPLAY_JS */"
    assert template.count("OVERVIEW_DATA") == 1 and template.count(marker) == 1
    template = template.replace(marker, (HERE / "overview_replay.js").read_text())
    build(data, overview=template.replace("OVERVIEW_DATA", payload))
    print(
        PAGE,
        len(data["registry"]),
        "hypothèses,",
        len(data["series"]),
        "séries et soldes",
    )


if __name__ == "__main__":
    main()
