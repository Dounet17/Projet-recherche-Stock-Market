"""Courbes déjà calculées, H01 à H13, sur les seules périodes de développement.

Les fichiers de rendements sont des sorties des expériences. Aucune règle de
négociation n'est rejouée. Les portefeuilles du laboratoire sont datés à
l'ouverture de départ de chaque intervalle. Leur valeur est constatée à
l'ouverture suivante, y compris pour le changement de mois.
"""

import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
LAB = HERE / "lab_2026-11"
END = "2024-12"
INITIAL = 10_000.0

MUSK = {
    "prices": "TSLA · prix seuls",
    "prices_jev": "TSLA · prix et Jev",
    "prices_finbert": "TSLA · prix et FinBERT",
    "prices_activity": "TSLA · prix et activité de Musk",
    "intraday_always_long": "TSLA · toutes les séances sans les nuits",
    "tsla_buy_hold": "TSLA conservée",
    "cash": "Liquidités",
}
MODELS = {
    "chronos2": "Chronos-2",
    "chronos_synth": "Chronos-2-Synth",
    "timesfm3": "TimesFM-3",
    "kronos_s1": "Kronos-small",
}
INPUTS = {
    "univariate": "TSLA",
    "market": "TSLA et QQQ",
    "jev": "Jev",
    "zero_jev": "Jev neutralisé",
    "finbert": "FinBERT",
}
DECLARED = (
    "megacap_top3_mom",
    "TSLA__market_filter_qqq",
    "TSLA__vol_target_30",
    "news_finbert_exit_5__5bps__zero",
)
SINGLE = {
    "sma200": "moyenne 200 séances",
    "sma200_monthly": "moyenne 200, décision mensuelle",
    "sma100": "moyenne 100 séances",
    "golden_cross": "croisement 50 et 200 séances",
    "tsmom_252": "momentum 252 séances",
    "tsmom_126": "momentum 126 séances",
    "donchian_100_50": "canal de Donchian 100/50",
    "bollinger_reversion": "bandes de Bollinger",
    "rsi2_reversion": "RSI sur deux séances",
    "vol_target_30": "volatilité cible de 30 %",
    "trend_vol_target_30": "tendance et volatilité cible de 30 %",
    "vol_regime": "filtre de volatilité",
    "drawdown_stop_25": "sortie sur baisse de 25 %",
    "market_filter_qqq": "filtre QQQ sur 200 séances",
    "ml_logistic": "régression logistique",
    "ml_boosting": "arbres de gradient",
}
ROTATION = {
    "dual_momentum": "Double momentum",
    "gtaa5_trend": "Tendance sur cinq actifs",
    "gtaa9_trend": "Tendance sur neuf actifs",
    "sector_top3_mom": "Trois secteurs gagnants",
    "sector_top3_mom_nofilter": "Trois secteurs gagnants sans filtre",
    "assets_top3_mom": "Trois actifs gagnants",
    "inverse_vol_4": "Quatre actifs pondérés par volatilité inverse",
    "qqq_trend_ief": "Tendance QQQ ou IEF",
    "qqq_trend_gld": "Tendance QQQ ou GLD",
    "spy_trend_ief": "Tendance SPY ou IEF",
    "megacap_equal": "Sept grandes valeurs à parts égales chaque mois",
    "megacap_top3_mom": "Rotation entre trois des sept grandes valeurs",
    "megacap_top3_mom_nofilter": "Trois grandes valeurs sans filtre",
    "megacap_top1_mom": "Une action sur sept · liste choisie après coup",
    "megacap_top3_voladj": "Trois grandes valeurs, momentum ajusté du risque",
}
SOCIAL = {
    "earnings_positive_20": "Achat après surprise positive, 20 séances",
    "earnings_negative_exit_10": "Sortie après surprise négative, 10 séances",
    "earnings_exit_3": "Sortie après résultats, 3 séances",
    "earnings_proxy_drift_10": "Achat avant résultats estimés, 10 jours",
    "earnings_proxy_exit_3": "Sortie autour des résultats estimés",
    "musk_activity_exit_5": "Pic des publications de Musk",
    "musk_other_exit_5": "Pic des publications de Musk hors Tesla",
    "musk_finbert_exit_5": "Publications négatives de Musk selon FinBERT",
    "musk_jev_exit_5": "Publications négatives de Musk selon Jev",
    "news_activity_exit_5": "Pic des dépêches",
    "news_finbert_exit_5": "Sortie sur dépêches négatives selon FinBERT",
    "hybrid_musk_trend_200": "Tendance et activité de Musk",
    "hybrid_news_trend_200": "Tendance et dépêches",
    "control_trend_200": "Tendance seule, 200 séances",
    "control_half_tsla": "Exposition constante à 50 %",
}
UNIVERSE = {
    "test_a_momentum__lookback=252__top=50": (
        "H04",
        "Momentum sur douze mois",
        "50 gagnants sur 252 séances.",
    ),
    "control_liquid_equal_weight__top=500": (
        "H04",
        "500 actions liquides à parts égales",
        "Témoin mensuel des tests A et B.",
    ),
    "test_b_low_pe__liquid=1000__min_pe=3.0__top=50": (
        "H05",
        "Faible ratio cours sur bénéfice",
        "Le bénéfice historique peut inclure des révisions ultérieures.",
    ),
    "step3_sma200_by_stock": (
        "H06",
        "Moyenne mobile 200 séances",
        "Chaque action est traitée séparément.",
    ),
    "step4_bollinger_by_stock": (
        "H07",
        "Bandes de Bollinger",
        "Chaque action est traitée séparément.",
    ),
    "step4_rsi2_by_stock": (
        "H07",
        "RSI sur deux séances",
        "Chaque action est traitée séparément.",
    ),
    "step5_ml_rank__top=50": (
        "H08",
        "Classement par arbres de gradient",
        "50 actions, réapprentissage annuel.",
    ),
    "analyst_upgrades_hold20": (
        "H11",
        "Relèvements de recommandation",
        "Conservation pendant 20 séances.",
    ),
    "pe_eps_growth_top100_quarterly": (
        "H12",
        "Croissance du bénéfice par action",
        "100 titres par trimestre.",
    ),
    "pe_eps_growth_sector_ep_top100_quarterly": (
        "H13",
        "Croissance et valorisation par secteur",
        "100 titres par trimestre.",
    ),
}


def _row(
    study,
    name,
    start,
    source,
    note,
    final,
    returns=None,
    *,
    extra=False,
    benchmark=False,
):
    row = {
        "id": study,
        "name": name,
        "start": start,
        "end": END,
        "source": source.relative_to(HERE.parent).as_posix(),
        "note": note,
    }
    if extra:
        row["extra"] = True
    if benchmark:
        row["benchmark"] = True
    if returns is None:
        row["final"] = float(final)
        return row
    dates = returns.index
    if (
        not dates.is_unique
        or not dates.is_monotonic_increasing
        or not np.isfinite(returns).all()
    ):
        raise ValueError(f"Série incomplète ou mal ordonnée pour {name}")
    levels = INITIAL * (1 + returns).cumprod()
    monthly = levels.groupby(dates.to_period("M")).last()
    if not monthly.index.equals(pd.period_range(start, END, freq="M")):
        raise ValueError(f"Mois absents ou hors périmètre pour {name}")
    if not np.isclose(monthly.iloc[-1], final, atol=1e-5, rtol=0):
        raise ValueError(f"Capital différent du journal pour {name}")
    row["values"] = [INITIAL, *monthly.round(2).tolist()]
    return row


def _intraday(study, folder):
    source = folder / "daily_returns.csv"
    daily = pd.read_csv(
        source, index_col="day", parse_dates=["day"], float_precision="round_trip"
    )
    metrics = pd.read_csv(folder / "metrics.csv").query("cost_bps_per_side == 5")
    for data in metrics.itertuples():
        key = data.strategy
        benchmark = False
        if study == "H01":
            name = MUSK[key]
            benchmark = key in ("tsla_buy_hold", "cash")
            extra = key in ("prices_activity", "intraday_always_long", "cash")
            note = "Grille de 15 minutes, 5 pb par côté."
            if benchmark:
                note = (
                    "Nuits comprises, 5 pb par côté."
                    if key == "tsla_buy_hold"
                    else "Espèces sans intérêts."
                )
        else:
            model = next(m for m in MODELS if key.startswith(m + "_"))
            inputs = key[len(model) + 1 :]
            margin = data.rule == "margin10bp"
            extra = inputs != "univariate" or margin
            name = f"{MODELS[model]} · {INPUTS[inputs]} · " + (
                "marge 0,10 %" if margin else "signe"
            )
            key += "_" + data.rule
            note = "TSLA à 15 minutes, 5 pb par côté. Chevauchement possible du préentraînement."
        yield _row(
            study,
            name,
            "2022-01",
            source,
            note,
            data.final_capital,
            daily[key + "_cost5"],
            extra=extra,
            benchmark=benchmark,
        )


def _lab_name(owner, key):
    if owner == "codex":
        rule, cost, cash = key.split("__")
        suffix = (
            " · BIL"
            if cash == "BIL_proxy"
            else " · frais doubles"
            if cost == "10bps"
            else ""
        )
        return f"TSLA · {SOCIAL[rule]}{suffix}"
    if key in ROTATION:
        return ROTATION[key]
    if "__" in key:
        asset, rule = key.split("__")
        return f"{asset} · {SINGLE[rule]}"
    if m := re.fullmatch(r"robust_mega_top(\d+)_lb(\d+)", key):
        return f"Contrôle · {m[1]} grandes valeurs sur {m[2]} séances"
    if m := re.fullmatch(r"robust_mega_top3_without_(\w+)", key):
        return f"Contrôle · trois grandes valeurs hors {m[1]}"
    if m := re.fullmatch(r"robust_tsla_filter_(\w+)_(\d+)", key):
        return f"Contrôle · TSLA et filtre {m[1]} sur {m[2]} séances"
    raise ValueError(f"Essai inconnu dans le laboratoire initial {key}")


def _laboratory():
    for owner in ("claude", "codex", "universe"):
        ledger = LAB / f"ledger_{owner}.csv"
        totals = pd.read_csv(ledger, index_col="name").final_capital
        for key in UNIVERSE if owner == "universe" else totals.index:
            if owner == "universe":
                study, name, note = UNIVERSE[key]
                extra = key.startswith("control_")
            else:
                study, name, extra = "H03", _lab_name(owner, key), key not in DECLARED
                note = (
                    "Exploration parmi 244 essais."
                    if extra
                    else "Une des quatre règles déclarées."
                )
                note += " Développement uniquement, sélection rétrospective des titres."
            source = LAB / "trials" / owner / (key + ".parquet")
            returns = None
            if source.is_file():
                returns = pd.read_parquet(source, columns=["return"])["return"]
                if (
                    len(returns) != 1760
                    or returns.index[0] != pd.Timestamp("2018-01-02")
                    or returns.index[-1] != pd.Timestamp("2024-12-30")
                ):
                    raise ValueError(f"Fenêtre de développement inattendue pour {key}")
                returns.index = returns.index[1:].append(
                    pd.DatetimeIndex(["2024-12-31"])
                )
            else:
                # Les journaux CSV sont versionnés, les fichiers de rendements locaux ne le sont pas.
                source = ledger
            row = _row(
                study,
                name,
                "2018-01",
                source,
                note,
                totals.at[key],
                returns,
                extra=extra,
            )
            if key == "megacap_top1_mom":
                row["key"] = "mega"
            yield row


def collect() -> list[dict]:
    """Un point initial, puis le dernier capital constaté de chaque mois, ou le solde seul."""
    rows = list(_intraday("H01", HERE / "backtest_musk_2026-10-25"))
    rows.extend(_intraday("H02", HERE / "foundation_benchmark_2026-10-25"))
    rows.extend(_laboratory())
    # H09 ne publie que des rendements événementiels qui se chevauchent.
    source = LAB / "minute_study/summary.json"
    amounts = json.loads(source.read_text())["portfolio_usd"]
    for key, name in (
        ("strategy", "Achat des bonnes surprises"),
        ("strategy_double_costs", "Bonnes surprises · frais doubles"),
        ("spy_buy_and_hold", "SPY conservé"),
        ("spy_intraday_same_days", "SPY sur les mêmes séances"),
    ):
        note = (
            "Ouverture à clôture sur 1 211 séances."
            if key != "spy_buy_and_hold"
            else "Nuits comprises."
        )
        rows.append(
            _row(
                "H10",
                name,
                "2018-01",
                source,
                note,
                amounts[key],
                extra=key in ("strategy_double_costs", "spy_intraday_same_days"),
                benchmark=key == "spy_buy_and_hold",
            )
        )
    return sorted(
        rows, key=lambda r: (r["id"], r.get("extra", False), r.get("benchmark", False))
    )
