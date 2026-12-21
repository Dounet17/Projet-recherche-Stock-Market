"""Relecture de H01–H29 sur les pièces publiées jusqu'au 31 décembre 2024.

Depuis la racine, `venv/bin/python -IB reports/audit_early_studies.py` contrôle les
archives locales et le catalogue existant, sans les modifier. L'option
`--exporter` produit les seules pièces de contrôle sous controle_2026-12-21.
Seul le chargeur verrouillé de H03 vient du laboratoire. Aucun moteur de
résultats n'est appelé. Aucun apprentissage ou choix de nouvelle règle.
"""

import argparse
import csv
import hashlib
import importlib.util
import itertools
import json
import math
import pickletools
import re
import sqlite3
import zlib
from collections import Counter
from contextlib import closing
from functools import cache
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.csv as arrow_csv
import pyarrow.dataset as ds
import pyarrow.parquet as pq
from scipy import sparse, stats
from scipy.optimize import brentq
from scipy.special import expit
from sklearn.utils import murmurhash3_32
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "reports/lab_2026-11"
OUT = LAB / "controle_2026-12-21/anciennes"
MUSK = ROOT / "reports/backtest_musk_2026-10-25"
FOUNDATION = ROOT / "reports/foundation_benchmark_2026-10-25"
EVENTS = ROOT / "data/events"
SHOCKS = LAB / "index_shocks"
REMAIN = LAB / "remaining"
LITERATURE = LAB / "literature_portfolios"
PRICES = ROOT / "data/universe_clean/prices_dev.parquet"
NAMES = ROOT / "data/universe_clean/securities_dev.parquet"
AUCTIONS = ROOT / "data/night/auction_prices.parquet"
DIVIDENDS = ROOT / "data/universe/cash_dividends_dev.parquet"
ACTIONS = ROOT / "data/universe/corporate_actions_dev.parquet"
NIGHT = LAB / "night"
AUCTION_LOTS = ROOT / "data/night/auctions_raw"
NEWS = ROOT / "data/news"
COMMUNIQUES = LAB / "earnings_documents"
DOC_CACHE = ROOT / "data/earnings_documents/events.parquet"
DOC_MODELS = DOC_CACHE.parent / "predictors.joblib"
DOC_BODIES = DOC_CACHE.parent / "body_counts.npz"
DOC_TONES = DOC_CACHE.parent / "sentiment.parquet"
SEC_PROOFS = ROOT / "data/sec/dev_instances.parquet"
SEC_FILINGS = ROOT / "data/sec/dev_filings.parquet"
EXPLICIT = ROOT / "data/literature_portfolios/explicit_symbols.parquet"
ANNUAL = ROOT / "data/literature_portfolios/annual.parquet"
QUARTERS = ROOT / "data/universe_clean/fundamentals_quarterly_dev.parquet"
SECTORS = ROOT / "data/reference/sectors.parquet"
H19_FROZEN = ROOT / "data/remaining/h19.joblib"
NIGHT_MODELS = ROOT / "data/remaining/night_models"
MUSK_TIMES = ROOT / "data/musk_posts.parquet"
TESLA = ROOT / "data/tsla_1min.parquet"
NASDAQ = ROOT / "data/qqq_1min.parquet"
FINBERT = ROOT / "data/finbert_musk_tesla.parquet"
JEV = ROOT / "data/jev_musk_tesla.parquet"
FOUNDATION_INPUTS = ROOT / "data/foundation_inputs.npz"
FOUNDATION_QUOTES = ROOT / "data/foundation_regular_bars.parquet"
LOADER = ROOT / "src/lab.py"
PRICES_H03 = ROOT / "data/lab_daily_adjusted.parquet"
LIMITED = {DIVIDENDS, ACTIONS, MUSK_TIMES, PRICES_H03}
CAPITAL = 10_000.0
END = "2024-12-31"
IDS = {f"H{n:02}" for n in range(1, 30)}
INPUTS = (
    MUSK,
    FOUNDATION,
    LAB / "passive_indices",
    LAB / "trials",
    LAB / "per_stock",
    LAB / "ml",
    LAB / "events",
    LAB / "minute_study",
    LAB / "analyst_study",
    LAB / "pe_eps_study",
    LAB / "experiments",
    SHOCKS,
    LAB / "earnings_documents",
    LAB / "night",
    LITERATURE,
    ROOT / "data/per_stock",
    EVENTS,
    ROOT / "data/remaining/monthly",
    *(REMAIN / code for code in ("H17", "H18", "H19", "H24", "H25")),
)
SINGLE_FILES = {
    PRICES,
    NAMES,
    AUCTIONS,
    DIVIDENDS,
    ACTIONS,
    LOADER,
    PRICES_H03,
    MUSK_TIMES,
    NIGHT_MODELS / "H24.joblib",
    NIGHT_MODELS / "H25.joblib",
    DOC_CACHE,
    DOC_MODELS,
    DOC_BODIES,
    DOC_TONES,
    H19_FROZEN,
    TESLA,
    NASDAQ,
    FINBERT,
    JEV,
    FOUNDATION_INPUTS,
    FOUNDATION_QUOTES,
    SEC_PROOFS,
    SEC_FILINGS,
    EXPLICIT,
    ANNUAL,
    QUARTERS,
    SECTORS,
    *(AUCTION_LOTS / f"batch_{i:04d}.parquet" for i in (0, 41)),
    NEWS / "news_scored.parquet",
    NEWS / "news_links.parquet",
    NEWS / "news_articles.parquet",
    NEWS / "earnings_surprise_verified.parquet",
    *(LAB / f"ledger_{name}.csv" for name in ("claude", "codex", "universe")),
    LAB / "falling_markets/daily_night_2018_2024.csv.gz",
    LAB / "falling_markets/daily_2018_2024.csv.gz",
    LAB / "price/megacap_top1_positions.csv",
    LAB / "price/annual_candidates.csv",
    LAB / "price/results.csv",
    LAB / "price/robustness.csv",
    LAB / "social/daily_returns.parquet",
    LAB / "social/annual_metrics.csv",
    LAB / "social/metrics.csv",
    LAB / "social/corrected_pvalues.csv",
    LAB / "social/daily_features.csv",
    LAB / "social/news_finbert.parquet",
    ROOT / "data/tsla_news.parquet",
    LAB / "family_pvalues.csv",
    ROOT / "data/reference/buy_hold_by_cohort.parquet",
    ROOT / "data/ml/step5_ml_rank_scores.parquet",
    ROOT / "data/calendar.parquet",
    *(REMAIN / code / f"development{suffix}" for code in ("H14", "H20") for suffix in (".json", "_events.csv.gz")),
}


def require(condition, label):
    """Les contrôles restent actifs même en mode Python optimisé."""
    if not condition:
        raise ValueError(label)


def same(actual, expected, label, tol=1e-8, relative=1e-11):
    np.testing.assert_allclose(actual, expected, rtol=relative, atol=tol, equal_nan=False, err_msg=label)


def relative(path):
    return path.relative_to(ROOT).as_posix()


def safe_path(path):
    """Filtrer les chemins avant l'ouverture. H15 nomme « validation » 2022–24."""
    path = Path(path)
    if path not in SINGLE_FILES and not any(path.is_relative_to(folder) for folder in INPUTS):
        raise ValueError(f"Pièce hors périmètre {path}")
    parts = relative(path).lower().split("/")
    if path.is_relative_to(MUSK) or path.is_relative_to(FOUNDATION) or path.is_relative_to(LAB):
        parts = parts[2:]
    if any("holdout" in p or "2025" in p or "2026" in p or p == ".." for p in parts):
        raise ValueError(f"Pièce réservée {path}")
    if any("validation" in p for p in parts) and not path.is_relative_to(SHOCKS / "validation"):
        raise ValueError(f"Validation hors périmètre {path}")
    require(path.resolve() == path, f"Lien ou détour interdit {path}")
    return path


@cache
def digest(path):
    path = safe_path(path)
    if path in LIMITED:
        require(path in filtered_hash, "Lecture intégrale interdite")
        return filtered_hash[path]
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


_inputs = set()
filtered_hash = {}


def source(path):
    path = safe_path(path)
    _inputs.add(path)
    return path


def table(path, **kwargs):
    path = source(path)
    require(path not in LIMITED, "Projection et bornes obligatoires avant lecture")
    if path.suffix == ".parquet":
        return pd.read_parquet(path, **kwargs)
    return pd.read_csv(path, float_precision="round_trip", **kwargs)


def document(path):
    require(Path(path) not in LIMITED, "Projection et bornes obligatoires avant lecture")
    return json.loads(source(path).read_text())


def dates(values, earliest="2016-01-01", last=END, *, ordered=False):
    index = pd.DatetimeIndex(values)
    require(
        len(index)
        and not index.hasnans
        and index.min().strftime("%Y-%m-%d") >= earliest
        and index.max().strftime("%Y-%m-%d") <= last,
        "Date absente ou hors de la période autorisée",
    )
    if ordered:
        require(index.is_monotonic_increasing and index.is_unique, "Calendrier non strict")
    return index


def equity(returns):
    """Cumuler en logarithmes, indépendamment des produits cumulés des moteurs."""
    r = np.asarray(returns, dtype=float)
    require(np.isfinite(r).all() and (r > -1).all(), "Rendement invalide")
    return CAPITAL * np.exp(np.cumsum(np.log1p(r)))


def drawdown(values):
    capital = np.r_[CAPITAL, values]
    return np.min(capital / np.maximum.accumulate(capital) - 1)


def holm(raw):
    """Correction pour essais multiples, p triées puis ramenées à l'ordre initial."""
    p = np.asarray(raw)
    order = np.argsort(p)
    out = np.empty_like(p, dtype=float)
    out[order] = np.maximum.accumulate(p[order] * np.arange(len(p), 0, -1)).clip(0, 1)
    return out


def usd(value):
    return f"{value:,.2f}".replace(",", " ").replace(".", ",") + " $"


def quantity(n):
    return f"{int(n):,}".replace(",", " ")


def french_text(message):
    message = re.sub(r"(?<=\d)\.(?=\d)", ",", message)
    return re.sub(r"(?<![\d,.-])(?!20\d{2}\b)(\d{4,})(?![\d,-])", lambda m: quantity(m[1]), message)


class Audit:
    """Appariement par hypothèse, nom ou fichier et dates, jamais par numéro de compte."""

    def __init__(self, db):
        self.cards = {}
        self.evidence = []
        self.totals = []
        self.measures = []
        self.night_incidents = []
        self.lit_accounts = []
        self.dev_accounts = []
        self.trial_accounts = []
        self.eligibility_dates = []
        self.cutoffs = []
        self.execution_events = []
        self.news_issues = []
        self.months = {}
        self.years = {}
        self.accounts = list(
            db.execute(
                """SELECT compte_id, hypothese_id, nom, source, debut, fin, initial,
                      final, sp500, type, principal FROM comparaison
               WHERE hypothese_id BETWEEN 'H01' AND 'H29' AND debut>='2018-01'
                 AND fin<='2024-12' ORDER BY hypothese_id, nom, debut"""
            )
        )
        self.pending = {r["compte_id"] for r in self.accounts}
        for r in self.accounts:
            i = r["compte_id"]
            self.months[i] = list(
                db.execute(
                    """SELECT mois,capital FROM solde WHERE compte_id=? AND mois<='2024-12'
                   ORDER BY mois""",
                    (i,),
                )
            )
            self.years[i] = list(
                db.execute(
                    """SELECT an,capital_debut,capital_fin,rendement_pct,sp500_pct,complete
                   FROM annee WHERE compte_id=? AND an<=2024 ORDER BY an""",
                    (i,),
                )
            )
        self.expected = list(
            db.execute(
                """SELECT hypothese_id, indicateur, valeur, decimales, periode
               FROM mesure WHERE hypothese_id BETWEEN 'H01' AND 'H29' AND
               substr(periode,-4) <= '2024' ORDER BY hypothese_id,rang"""
            )
        )
        passive = table(LAB / "passive_indices/monthly.csv", usecols=["month", "study", "SP500TR"])
        ref = passive.loc[passive.study.eq("H42")].set_index("month").SP500TR
        self.sp = ref.loc["2017-12":"2024-12"]
        require(len(self.sp) == 85 and self.sp.index.is_unique, "Période de l'indice")

    def card(self, code, level, summary, limit, path):
        require(code in IDS and code not in self.cards, f"Fiche ambiguë {code}")
        require(level in {"journal", "serie", "synthese", "document", "ecart"}, "Niveau")
        self.cards[code] = {
            "id": code,
            "niveau": level,
            "controle": french_text(summary),
            "limite": french_text(limit),
            "source": relative(source(path)),
        }

    def evidence_row(self, code, label, observation, path):
        self.evidence.append(
            {"id": code, "controle": label, "constat": french_text(observation), "source": relative(source(path))}
        )

    def metric(self, code, values, path):
        targets = [m for m in self.expected if m["hypothese_id"] == code]
        require(set(values) == {m["indicateur"] for m in targets}, f"Mesures attendues {code}")
        for row in targets:
            name, expected = row["indicateur"], row["valeur"]
            actual = float(values[name])
            same(actual, expected, code + " " + name, 0.5 * 10 ** -row["decimales"], 0)
            self.measures.append(
                {
                    "id": code,
                    "periode": row["periode"],
                    "indicateur": name,
                    "calcule": actual,
                    "catalogue": expected,
                    "decimales": row["decimales"],
                    "source": relative(source(path)),
                }
            )

    def account(
        self,
        code,
        path,
        *,
        name=None,
        calendar=None,
        values=None,
        final=None,
        start=None,
        level="serie",
        original=None,
    ):
        """Vérifier toutes les fins de mois plus chaque année et l'indice commun."""
        origin = relative(source(path))
        if values is not None:
            days = dates(calendar, "2018-01-01", ordered=True)
            require(days[-1].strftime("%Y-%m") == "2024-12", f"Fin du compte {code}")
            months = pd.Series(np.asarray(values), index=days.strftime("%Y-%m")).groupby(level=0).tail(1)
            start = months.index[0]
            final = float(months.iloc[-1])
        selected = [
            r
            for r in self.accounts
            if r["hypothese_id"] == code
            and r["debut"] == start
            and r["fin"] == "2024-12"
            and r["source"] == origin
            and (name is None or r["nom"] == name)
        ]
        label = f"{code} {name} {start} {origin}"
        require(len(selected) == 1, "Appariement ambigu " + label)
        row = selected[0]
        i = row["compte_id"]
        require(i in self.pending, "Compte en double " + label)
        self.pending.remove(i)
        require(row["initial"] == CAPITAL, "Mise " + label)
        tolerance = 0.005001 if values is None or code <= "H13" else 0.000051
        same(final, row["final"], "Solde " + label, tolerance, 0)
        prev = str(pd.Period(start, "M") - 1)
        benchmark = CAPITAL * self.sp.at["2024-12"] / self.sp.at[prev]
        same(benchmark, row["sp500"], "Indice " + label, 0.0001)
        worst = abs(final - row["final"])
        if values is None:
            require(row["type"] == "solde" and not self.months[i] and not self.years[i], "Solde seul " + label)
        else:
            require(row["type"] == "courbe" and np.isfinite(values).all(), "Courbe " + label)
            published = self.months[i]
            labels = [str(x) for x in pd.period_range(prev, "2024-12", freq="M")]
            require([r["mois"] for r in published] == labels == [prev, *months.index], "Mois " + label)
            computed = np.r_[CAPITAL, months.values]
            printed = np.array([r["capital"] for r in published])
            same(computed, printed, "Trajectoire " + label, tolerance, 0)
            worst = float(np.max(np.abs(computed - printed)))
            initial = 0
            by_year = self.years[i]
            for entry, end in zip(
                by_year, (j for j in range(1, len(labels)) if labels[j].endswith("-12")), strict=True
            ):
                require(
                    entry["an"] == int(labels[end][:4]) and entry["complete"] == (end - initial == 12),
                    "Année " + label,
                )
                same([entry["capital_debut"], entry["capital_fin"]], printed[[initial, end]], label)
                same(entry["rendement_pct"], 100 * (printed[end] / printed[initial] - 1), label)
                reference = 100 * (self.sp.at[labels[end]] / self.sp.at[labels[initial]] - 1)
                same(entry["sp500_pct"], reference, "S&P annuel " + label, 0.000001)
                initial = end
        self.totals.append(
            {
                "id": code,
                "nom": row["nom"],
                "debut": start,
                "fin": row["fin"],
                "niveau": level,
                "chiffres": len(self.months[i]) or 1,
                "solde_calcule": round(final, 8),
                "solde_site": row["final"],
                "ecart_max_usd": round(worst, 9),
                "sp500": round(benchmark, 6),
                "piece": relative(source(original or path)),
                "source_site": origin,
            }
        )

    def finish(self, export=False):
        require(set(self.cards) == IDS, f"Fiches manquantes {sorted(IDS - set(self.cards))}")
        require(not self.pending, f"{len(self.pending)} comptes sans lecture")
        require(len(self.measures) == len(self.expected), "Inventaire des mesures")
        print(
            f"{len(self.cards)} études, {len(self.totals)} comptes, "
            f"{sum(map(len, self.months.values()))} soldes, {sum(map(len, self.years.values()))} années, "
            f"{len(self.measures)} mesures"
        )
        if export:
            OUT.mkdir(parents=True, exist_ok=True)
            require(OUT.resolve() == OUT, "Dossier de sortie inattendu")
            for filename, rows in (
                ("fiches.csv", [self.cards[k] for k in sorted(self.cards)]),
                ("comptes.csv", sorted(self.totals, key=lambda r: (r["id"], r["nom"], r["debut"]))),
                ("mesures.csv", sorted(self.measures, key=lambda r: r["id"])),
                ("controles.csv", sorted(self.evidence, key=lambda r: r["id"])),
                ("anomalies_nuit.csv", self.night_incidents),
                ("comptes_litterature.csv", self.lit_accounts),
                ("comptes_developpement.csv", self.dev_accounts),
                ("comptes_h03.csv", self.trial_accounts),
                ("admissibilite.csv", self.eligibility_dates),
                ("effet_bord_h11.csv", self.cutoffs),
                ("incidents_execution.csv", self.execution_events),
                ("anomalies_notes_h17.csv", self.news_issues),
                (
                    "sources.csv",
                    [
                        {
                            "source": relative(p),
                            "sha256": digest(p),
                            "empreinte": "extrait filtré" if p in filtered_hash else "fichier entier",
                        }
                        for p in sorted(_inputs)
                    ],
                ),
            ):
                target = OUT / filename
                require(not target.is_symlink(), "Lien de sortie inattendu")
                with target.open("w", encoding="utf-8", newline="") as stream:
                    writer = csv.DictWriter(stream, fieldnames=rows[0].keys(), lineterminator="\n")
                    writer.writeheader()
                    writer.writerows(rows)


def catalogue():
    db = ROOT / "web/hypotheses.sqlite"
    conn = sqlite3.connect(db.as_uri() + "?mode=ro&immutable=1", uri=True)
    conn.row_factory = sqlite3.Row
    with closing(conn):
        return Audit(conn)


def trade_grid(events, decisions, rate):
    """Acheter en fractions et vendre aux deux bornes de chaque bloc de détention."""
    n = len(events)
    entry, leave = events.entry_price.to_numpy(), events.exit_price.to_numpy()
    pos = np.asarray(decisions, dtype=bool)
    opens = dates(events.entry_ts, "2022-01-01", ordered=True)
    closes = dates(events.exit_ts, "2022-01-01", ordered=True)
    require(
        pos.size == n and (opens < closes).all() and (opens[1:] >= closes[:-1]).all(),
        "Intervalles intrajournaliers superposés",
    )
    require((entry > 0).all() and (leave > 0).all(), "Prix intrajournalier")
    contiguous = (opens[1:] == closes[:-1]) & pos[1:] & pos[:-1]
    same(entry[1:][contiguous], leave[:-1][contiguous], "Prix au raccord intrajournalier")
    buy = pos & ~np.r_[False, contiguous]
    sell = pos & ~np.r_[contiguous, False]
    # Les blocs sont disjoints. Les espèces restent constantes en dehors de chacun.
    first, last = np.flatnonzero(buy), np.flatnonzero(sell)
    require(len(first) == len(last), "Aller-retour incomplet")
    path = np.full(n, CAPITAL)
    fees = 0.0
    if len(first):
        gross = entry[first] * (1 + rate)
        proceeds = leave[last] * (1 - rate)
        before = np.r_[CAPITAL, equity(proceeds / gross - 1)]
        shares = before[:-1] / gross
        fees = np.sum(shares * (entry[first] + leave[last]) * rate)
        path = before[sell.cumsum()]
        holding = pos & ~sell
        path[holding] = shares[buy.cumsum()[holding] - 1] * leave[holding]
    return path, buy, sell, fees


def verify_intraday(audit):
    ref = MUSK / "predictions.parquet"
    pred = table(ref)
    held_passive = intraday_inputs(audit, pred)
    n = len(pred)
    days = dates(pred.day.unique(), "2022-01-01", ordered=True)
    require(n == 18000 and len(days) == 753, "H01 grille")
    require((pred.exit_ts - pred.entry_ts == pd.Timedelta(minutes=15)).all(), "H01 horizon")
    require(
        (pred.entry_ts.dt.tz_convert("America/New_York").dt.date == pred.day.dt.date).all(),
        "H01 séances américaines",
    )
    actual = (pred.exit_price / pred.entry_price - 1).to_numpy()
    same(actual, pred.asset_return, "H01 rendements d'actifs")
    same(actual > 0, pred.target_up, "H01 cible")
    for row in table(MUSK / "folds.csv").itertuples():
        chunk = pred.loc[pred.day.dt.year.eq(row.test_year)]
        cutoff = pd.Timestamp(f"{row.test_year}-01-01", tz="UTC")
        require(
            pd.Timestamp(row.last_train_exit)
            < cutoff
            <= pd.Timestamp(row.first_test_entry)
            == chunk.entry_ts.min(),
            "H01 purge",
        )
        require(
            row.test_rows == len(chunk) and row.social_intervals == chunk.social_count_60.gt(0).sum(),
            "H01 effectif du pli",
        )
        predicted = chunk["prob_" + row.model].gt(0.5)
        same(predicted, chunk["position_" + row.model], "H01 seuil")
        same((predicted == chunk.target_up).mean(), row.accuracy, "H01 précision")
    forecasts = table(FOUNDATION / "forecast_returns.parquet")
    scores = table(FOUNDATION / "forecast_metrics.csv").set_index("strategy")
    require(len(scores) == 14 and set(scores.index) == set(forecasts), "H02 modèles")
    for alg in forecasts:
        archive = FOUNDATION / f"predictions_{alg}.npz"
        with np.load(source(archive), allow_pickle=False) as data:
            paths = data["paths"].astype(float)
            require(paths.shape == (n, 17), "H02 trajectoires")
            estimated = paths[:, 16] / paths[:, 1] - 1
        same(estimated, forecasts[alg], "H02 prévision")
        score = scores.loc[alg]
        correct = (actual > 0) == (estimated > 0)
        same(correct.mean(), score.accuracy, "H02 précision")
        same(correct[pred.social_count_60.gt(0)].mean(), score.social_subset_accuracy, "H02 social")
        balanced = np.mean([correct[group].mean() for group in (actual > 0, actual <= 0)])
        same(balanced, score.balanced_accuracy, "H02 précision équilibrée")
        same(np.abs(estimated - actual).mean(), score.mae_return, "H02 erreur absolue")
    pilot = table(FOUNDATION / "kit_pilot.csv")
    require(
        len(pilot) == 36
        and pilot.reference_index.is_unique
        and dates(pilot.entry_ts).equals(pd.DatetimeIndex(pred.loc[pilot.reference_index, "entry_ts"])),
        "H02 dates du pilote",
    )
    same(actual[pilot.reference_index], pilot.actual_return, "H02 cible pilote")
    hits = int((pilot.predicted_return.gt(0) == pilot.actual_return.gt(0)).sum())
    require(hits == 24 and pilot.actual_return.gt(0).sum() == 21, "H02 pilote")
    labels = {
        "cash": "Liquidités",
        "tsla_buy_hold": "TSLA conservée",
        "prices": "TSLA · prix seuls",
        "prices_jev": "TSLA · prix et Jev",
        "prices_finbert": "TSLA · prix et FinBERT",
        "prices_activity": "TSLA · prix et activité de Musk",
        "intraday_always_long": "TSLA · toutes les séances sans les nuits",
    }
    models = {
        "chronos2": "Chronos-2",
        "chronos_synth": "Chronos-2-Synth",
        "kronos_s1": "Kronos-small",
        "timesfm3": "TimesFM-3",
    }
    features = {
        "univariate": "TSLA",
        "market": "TSLA et QQQ",
        "jev": "Jev",
        "zero_jev": "Jev neutralisé",
        "finbert": "FinBERT",
    }
    finals = {}
    for code, folder in (("H01", MUSK), ("H02", FOUNDATION)):
        path = folder / "daily_returns.csv"
        daily = table(path, index_col="day")
        require(dates(daily.index, ordered=True).equals(days), code + " calendrier")
        metrics = table(folder / "metrics.csv")
        for r in metrics.itertuples():
            key, fee = r.strategy, r.cost_bps_per_side / 10000
            column = key
            order_file = ref
            if code == "H02":
                column += "_" + r.rule
                model = next(m for m in models if key.startswith(m + "_"))
                label = models[model] + " · " + features[key[len(model) + 1 :]] + " · "
                label += {"sign": "signe", "margin10bp": "marge 0,10 %"}[r.rule]
                same(r.threshold, 0 if r.rule == "sign" else 0.001, "H02 marge")
                pos = forecasts[key].gt(r.threshold)
                order_file = FOUNDATION / "forecast_returns.parquet"
            else:
                label = labels[key]
                pos = (
                    pred["position_" + key]
                    if key in {"prices", "prices_finbert", "prices_jev", "prices_activity"}
                    else np.full(n, int(key != "cash"))
                )
            expected = equity(daily[column + f"_cost{r.cost_bps_per_side}"])
            if key == "tsla_buy_hold":
                closing = held_passive / (1 + fee)
                closing[-1] *= 1 - fee
                curve, trades = closing, 1
                paid = CAPITAL * fee / (1 + fee) + closing[-1] * fee / (1 - fee)
                order_file = TESLA
            else:
                curve, buy, sell, paid = trade_grid(pred, pos, fee)
                trades = buy.sum()
                closing = curve[np.r_[pred.day.values[1:] != pred.day.values[:-1], True]]
                if r.cost_bps_per_side == 5:
                    saved = table(folder / f"curve_{column}.parquet")
                    require(
                        saved.entry_ts.equals(pred.entry_ts) and saved.exit_ts.equals(pred.exit_ts),
                        f"{code} horodatage {column}",
                    )
                    for field, values in (("buy", buy), ("sell", sell), ("position", pos), ("equity", curve)):
                        same(saved[field], values, f"{code} {column} {field}", tol=1e-6)
            same(trades, r.round_trips, code + " allers-retours")
            same(closing, expected, code + " soldes journaliers", tol=1e-6)
            same(closing[-1], r.final_capital, code + " solde final", tol=1e-6)
            same(drawdown(curve), r.max_drawdown_grid, code + " baisse maximale")
            if r.cost_bps_per_side == 5:
                finals[key] = closing[-1]
                audit.account(
                    code, path, name=label, calendar=days, values=closing, level="journal", original=order_file
                )
                audit.evidence_row(
                    code,
                    label,
                    f"{quantity(trades)} {'aller-retour' if trades == 1 else 'allers-retours'}, "
                    f"{usd(paid)} de frais bruts cumulés à 5 pb par côté.",
                    order_file,
                )
    event_stats = table(MUSK / "event_metrics.csv")
    for horizon, rows in event_stats.groupby("hold_minutes"):
        event_file = MUSK / f"event_entries_{horizon}m.parquet"
        entries = table(event_file)
        posted = pd.to_datetime((entries.post_id.to_numpy() >> 22) + 1288834974657, unit="ms", utc=True)
        require(
            posted.equals(pd.DatetimeIndex(entries.post_ts))
            and ((entries.entry_ts - posted).dt.total_seconds() >= 60).all(),
            "H01 heure des posts",
        )
        require(
            ((entries.exit_ts - entries.entry_ts).dt.total_seconds() == 60 * horizon).all(), "H01 horizon post"
        )
        for r in rows.itertuples():
            curve, buy, _, _ = trade_grid(entries, np.ones(len(entries)), r.cost_bps_per_side / 10000)
            require(buy.sum() == r.round_trips and r.event_intervals == len(entries), "H01 positions après post")
            same(curve[-1], r.final_capital, "H01 compte après post")
    audit.card(
        "H01",
        "journal",
        f"18 000 intervalles de 2022 à 2024. Prix seuls {usd(finals['prices'])}, "
        f"Jev {usd(finals['prices_jev'])}, FinBERT {usd(finals['prices_finbert'])}. Achats, ventes et quatre coûts retrouvés.",
        "Les constantes des régressions manquent. Couverture des messages et historique de préentraînement incertains. Le témoin passif conserve aussi les nuits.",
        ref,
    )
    audit.card(
        "H02",
        "journal",
        f"14 séries de 18 000 prévisions, deux règles et quatre coûts. "
        f"Précision de {scores.accuracy.min() * 100:.2f} à {scores.accuracy.max() * 100:.2f} %. Pilote KiT distinct, {hits}/36.",
        "Risque de chevauchement avec le préentraînement. Les directions justes ne mesurent ni les montants gagnés ni le coût des ordres.",
        FOUNDATION / "forecast_returns.parquet",
    )


DAILY = LAB / "falling_markets/daily_2018_2024.csv.gz"
UNIVERSE = {
    "control_liquid_equal_weight__top=500": ("H04", "liquid500"),
    "test_a_momentum__lookback=252__top=50": ("H04", "momentum"),
    "test_b_low_pe__liquid=1000__min_pe=3.0__top=50": ("H05", "low_pe"),
    "step3_sma200_by_stock": ("H06", "sma200"),
    "step4_bollinger_by_stock": ("H07", "bollinger"),
    "step4_rsi2_by_stock": ("H07", "rsi2"),
    "step5_ml_rank__top=50": ("H08", "ml_rank"),
    "analyst_upgrades_hold20": ("H11", "analysts"),
    "pe_eps_growth_top100_quarterly": ("H12", "eps_growth"),
    "pe_eps_growth_sector_ep_top100_quarterly": ("H13", "eps_sector"),
}
DECLARED = {
    "TSLA__vol_target_30": "vol_target",
    "TSLA__market_filter_qqq": "filter_qqq",
    "megacap_top3_mom": "rotation",
    "news_finbert_exit_5__5bps__zero": "news_exit",
}


def stationary_weights(n, draws):
    """Fréquences par séance des tirages publiés, bloc stationnaire moyen de 21 jours.

    Pour une moyenne, un tirage est le vecteur d'effectifs des jours. La variable
    « début » suit le plus récent recommencement de bloc, avec retour en cercle.
    """
    rng = np.random.default_rng(0)
    first = rng.integers(n, size=draws)
    restart = rng.random((draws, n)) < 1 / 21
    seeds = rng.integers(n, size=(draws, n))
    seeds[:, 0] = first
    freq = np.empty((draws, n), dtype=np.int16)
    time = np.arange(n)
    for k in range(draws):
        start = np.maximum.accumulate(time * restart[k])
        sample = (seeds[k, start] + time - start) % n
        freq[k] = np.bincount(sample, minlength=n)
    return freq.astype(float) / n


def rw_log(diffs, means):
    """Correction séquentielle de Romano et Wolf, sans changer l'ensemble testé."""
    obs = diffs.mean(axis=0)
    scale = diffs.std(axis=0, ddof=1)
    identical = scale <= 1e-15
    require((np.abs(obs[identical]) <= 1e-15).all(), "Écart constant différent de zéro")
    scale[identical] = 1.0
    stats0 = obs / scale
    stats0[identical] = 0.0
    order = np.argsort(stats0)[::-1]
    null = (means - obs) / scale
    null[:, identical] = 0.0
    joint = np.maximum.accumulate(null[:, order[::-1]], axis=1)[:, ::-1]
    p = (joint >= stats0[order]).mean(axis=0)
    return np.maximum.accumulate(p)[np.argsort(order)]


def compare_log(diff, weights, record, label):
    point = np.mean(diff) * 252
    reps = weights @ diff * 252
    same(point, record["annual_log_excess"], label + " écart annuel")
    same(np.quantile(reps, [0.025, 0.975]), record["excess_ci95"], label + " intervalle")
    p = np.mean(reps >= 2 * point)
    same(p, record["excess_p_one_sided"], label + " p unilatérale")
    return p


def check_lab_stats(row, returns, curve):
    v = returns.std(ddof=1) * np.sqrt(252)
    semidev = np.sqrt((returns.clip(max=0) ** 2).mean() * 252)
    dd = drawdown(curve)
    rate = (curve[-1] / CAPITAL) ** (252 / len(returns)) - 1
    same(
        [
            curve[-1],
            curve[-1] / CAPITAL - 1,
            rate,
            v,
            returns.mean() * 252 / v if v else 0,
            returns.mean() * 252 / semidev if semidev else 0,
            dd,
            rate / -dd if dd else 0,
        ],
        [
            row.final_capital,
            row.total_return,
            row.cagr,
            row.volatility,
            row.sharpe,
            row.sortino,
            row.max_drawdown,
            row.calmar,
        ],
        row.name + " statistiques",
        tol=1e-6,
    )


def verify_lab(audit):
    daily = table(DAILY)
    begin = dates(daily.date, "2018-01-01", ordered=True)
    end = dates(daily.end_date, "2018-01-01", ordered=True)
    require(
        len(begin) == 1760 and begin[1:].equals(end[:-1]) and str(end[-1].date()) == END,
        "Dates ouverture à ouverture",
    )
    same(daily.spy_next_open[:-1], daily.spy_open[1:], "H03–H13 repère SPY")
    family = table(LAB / "family_pvalues.csv").set_index("trial")
    social = table(LAB / "social/daily_returns.parquet")
    annual = table(LAB / "social/annual_metrics.csv").set_index(["name", "year"])
    snapshot = table(LAB / "price/annual_candidates.csv").set_index("date")
    social_names = set()
    projections = set()
    shared = {"megacap_equal": "megacap_equal", **DECLARED}
    by_name = {}
    relevant = set()
    for owner in ("claude", "codex", "universe"):
        ledger = table(LAB / f"ledger_{owner}.csv")
        require(ledger.name.is_unique and ledger.owner.eq(owner).all(), "Journal ambigu")
        for r in ledger.itertuples():
            key = r.name
            require(re.fullmatch(r"[a-zA-Z0-9_.=]+", key) is not None, "Nom de trajectoire")
            path = LAB / "trials" / owner / (key + ".parquet")
            f = table(path, columns=["return"])
            require(f.index.equals(begin.as_unit(f.index.unit)), f"{key} calendrier")
            values = f["return"].to_numpy()
            curve = equity(values)
            check_lab_stats(r, values, curve)
            if owner == "universe":
                code, alias = UNIVERSE[key]
                relevant.add(key)
            else:
                code, alias = "H03", shared.get(key)
                projections.add(f"{owner}:{key}")
            if alias is not None:
                same(values, daily[alias], key + " recopie du journal")
                by_name[alias] = (path, curve[-1], r)
            label = "serie" if code == "H03" and r.family == "ml" else "journal"
            proof = (path if label == "serie" else PRICES_H03) if code == "H03" else PRICES
            if code in ("H06", "H07"):
                proof = ROOT / "data/per_stock" / (key + ".parquet")
            elif code == "H08":
                proof = ROOT / "data/ml/step5_ml_rank_scores.parquet"
            elif code == "H11":
                proof = EVENTS / "analyst_study/portfolio_signals.parquet"
            audit.account(code, path, calendar=end, values=curve, level=label, original=proof)
            if owner == "codex":
                social_names.add(key)
                same(values, social[key], key + " historique social")
                yearly = f["return"].add(1).groupby(begin.year).prod() - 1
                same(yearly, annual.loc[key].sort_index().strategy_return, key + " années sociales")
            if key == "megacap_top1_mom":
                choices = table(LAB / "price/megacap_top1_positions.csv")
                require(
                    (dates(choices.signal, ordered=True) < dates(choices.execution, ordered=True)).all(),
                    "H03 signal et exécution",
                )
                monthly = pd.Series(curve, index=end.to_period("M")).groupby(level=0).last()
                require(list(monthly.index.astype(str)) == choices.month.tolist(), "H03 calendrier du contrôle")
                same(monthly, choices.capital, "H03 grande valeur, contrôle mensuel", 0.005001, 0)
    require(
        relevant == set(UNIVERSE)
        and len(projections) == 244
        and projections == set(family.index)
        and social_names == set(social),
        "Inventaire des essais",
    )
    for col, name in (
        ("rotation", "megacap_top3_mom"),
        ("filter_qqq", "tsla_filter_qqq_200"),
        ("vol_target", "TSLA_vol_target_30"),
        ("megacap_equal", "megacap_equal"),
    ):
        same((1 + daily[col]).groupby(begin.year).prod() - 1, snapshot[name], "Années H03", 0.000501)
    for key, col in DECLARED.items():
        path, final, r = by_name[col]
        benchmark = daily[r.benchmark]
        # Le journal de prix compare la rotation à sa propre série de SPY.
        # La comparaison du grand univers emploie une autre version ajustée.
        if r.benchmark == "SPY":
            factors = (daily.spy_next_open / daily.spy_open).to_numpy(copy=True)
            factors[[0, -1]] *= 0.9995
            benchmark = factors - 1
            price_report = table(LAB / "price/results.csv", index_col=0)
            same(equity(benchmark)[-1], price_report.loc[key, "benchmark_final"], "H03 SPY")
        same(
            np.mean(np.log1p(daily[col]) - np.log1p(benchmark)) * 252,
            r.annual_log_excess,
            key + " écart de développement",
        )
        p = family.loc[r.owner + ":" + key, "rw_p_excess_all"]
        audit.evidence_row(
            "H03",
            key,
            f"Développement {usd(final)} contre {usd(equity(benchmark)[-1])} pour {r.benchmark}. "
            f"p corrigée sur les 244 essais, vérifiée sur tirages communs {p:.5f}.",
            path,
        )
    audit.card(
        "H03",
        "journal",
        "224 comptes depuis les consignes et les cours, 20 autres par leurs états déduits. "
        "Sur 244 essais, p corrigée de 0,147 pour la rotation à 711 558,84 $.",
        "Sept entreprises choisies après coup. Les 20 modèles sans prédictions publiées sont contrôlés par leur trajectoire, sans réapprentissage.",
        LAB / "ledger_claude.csv",
    )
    raw = table(LAB / "ledger_universe.csv").set_index("name")
    spy = equity(daily.SPY)[-1]
    same(raw.benchmark_final, spy, "SPY après frais")
    # Les résumés originaux rattachent le rendement à l'ouverture initiale.
    for key, (code, col) in UNIVERSE.items():
        strategy = daily[col]
        origin = (1 + strategy).groupby(begin.year).prod() - 1
        realized = (1 + strategy).groupby(end.year).prod() - 1
        before = "/".join(f"{r * 100:.2f}" for r in origin)
        after = "/".join(f"{r * 100:.2f}" for r in realized)
        audit.evidence_row(
            code, key, f"2018 à 2024 en %. Début d’intervalle {before}. Réalisation {after}.", by_name[col][0]
        )
        if col in {"momentum", "low_pe", "liquid500", "ml_rank"}:
            summary = table(LAB / "experiments" / (key.split("__")[0] + ".csv")).set_index("name").loc[key]
            columns = [
                "final_capital",
                "final_capital_cost_x2",
                "final_capital_optimistic",
                "final_capital_pessimistic",
                "benchmark_final",
            ]
            same(summary[columns].astype(float), raw.loc[key, columns].astype(float), "Résumé " + key)
    # Les p brutes contre SPY ont employé 1 000 tirages et les p corrigées 4 000.
    matrix = (
        np.log1p(daily[[UNIVERSE[key][1] for key in raw.index]].to_numpy())
        - np.log1p(daily.SPY.to_numpy())[:, None]
    )
    same(matrix.mean(axis=0) * 252, raw.annual_log_excess, "Écarts contre SPY")
    draws = stationary_weights(len(daily), 1000) @ matrix
    same((draws >= 2 * matrix.mean(axis=0)).mean(axis=0), raw.excess_p_one_sided, "p brutes du journal")
    weights = stationary_weights(len(daily), 4000)
    draws = weights @ matrix
    adjusted = table(LAB / "per_stock/adjusted_p_all_trials.csv", index_col=0)
    cols = raw.index.get_indexer(adjusted.index)
    require((cols >= 0).all(), "Famille des six premières règles quotidiennes")
    same(rw_log(matrix[:, cols], draws[:, cols]).round(4), adjusted.romano_wolf_p, "Romano et Wolf H06–07")
    complete = pd.Series(rw_log(matrix, draws), index=raw.index)
    for col, code, limit in (
        (
            "momentum",
            "H04",
            "Quatre cours masqués lors des décisions dépendent de la séance suivante. Faible liquidité préalable sur chacun. Effet indirect inconnu.",
        ),
        (
            "low_pe",
            "H05",
            "Les dépôts tardifs peuvent interrompre des fenêtres historiques de bénéfice. Les entreprises disparues sont moins bien couvertes.",
        ),
    ):
        path, final, r = by_name[col]
        audit.card(
            code,
            "journal",
            f"85 listes, achats, frais et retraits retrouvés. {usd(final)} contre {usd(spy)} pour SPY. "
            f"{usd(r.final_capital_cost_x2)} aux frais doubles.",
            limit,
            PRICES if code == "H04" else QUARTERS,
        )
    verify_cohorts(audit, daily, weights, by_name)
    verify_ranks(audit, by_name)
    verify_eps(audit, daily, weights, by_name, complete)
    return daily


def verify_cohorts(audit, daily, weights, by_name):
    refpath = ROOT / "data/reference/buy_hold_by_cohort.parquet"
    keys = ["start", "horizon", "security_id"]
    fields = ["base", "optimistic", "pessimistic", "liquidity_rank"]
    ref = table(refpath, columns=keys + fields, filters=[("start", ">=", pd.Timestamp("2018-01-01"))])
    dates(ref.start)
    ref = ref.set_index(keys)
    require(ref.index.is_unique, "H06–07 doublons de référence")
    require(len(ref) == 701210, "Taille de la base des cohortes")
    totals = {}
    same_names = None
    for alias in ("sma200", "bollinger", "rsi2"):
        _path, final, entry = by_name[alias]
        key = entry.name
        code = UNIVERSE[key][0]
        sourcefile = ROOT / "data/per_stock" / (key + ".parquet")
        f = table(sourcefile)
        require(len(f) == 670326 and not f.duplicated(keys).any(), key + " table d'observations")
        ids = pd.MultiIndex.from_frame(f[keys])
        same(f[fields], ref.reindex(ids)[fields], "H06–07 références individuelles")
        stats_path = LAB / "per_stock" / (key + "_cohorts.csv")
        published = table(stats_path, parse_dates=["start"]).set_index(["tier", "start", "horizon"])
        summary = document(LAB / "per_stock" / (key + "_january2018.json"))
        first = f.start.min()
        f["wins"] = f.rule_base > f.base
        for tier, limit in (("all", np.inf), ("top500", 500), ("top1000", 1000)):
            subset = f[f.liquidity_rank <= limit]
            grouped = subset.groupby(["start", "horizon"])
            expected = published.loc[tier]
            check = grouped.agg(
                count=("base", "size"),
                mean_rule=("rule_base", "mean"),
                mean_bh=("base", "mean"),
                median_rule=("rule_base", "median"),
                median_bh=("base", "median"),
                share_rule_wins=("wins", "mean"),
                mean_rule_pessimistic=("rule_pessimistic", "mean"),
                mean_rule_optimistic=("rule_optimistic", "mean"),
                switches=("switches", "mean"),
            )
            require(len(check) == len(expected), key + " effectifs des cohortes")
            same(check, expected.reindex(check.index)[check.columns], "H06–07 agrégation " + tier)
            initial = subset[(subset.start == first) & (subset.horizon == -1)]
            old = summary[tier]
            same(len(initial), old["stocks"], key + " lignes initiales")
            same(initial.rule_base.mean() * CAPITAL, old["rule"]["final_capital"], key + " solde initial")
            same(initial.base.mean() * CAPITAL, old["buy_hold"]["final_capital"], key + " témoin conservé")
            same(initial.wins.mean(), old["share_rule_wins"], key + " proportion de titres battus")
            if tier == "all":
                names = set(initial.security_id)
                require(len(names) == 2908 and same_names in (None, names), "H06–07 titres incomparables")
                same_names = names
                same(initial.rule_base.mean() * CAPITAL, final, key + " concordance journal")
                same(initial.base.mean() * CAPITAL, equity(daily.cohort_hold)[-1], "H06–07 passif")
                totals[alias] = final
                audit.evidence_row(
                    code,
                    key,
                    f"{len(f)} observations, {len(ref) - len(f)} lignes de référence exclues. "
                    f"{100 * initial.wins.mean():.3f} % des 2 908 titres battent leur propre conservation.",
                    sourcefile,
                )
        gap = np.log1p(daily[alias].to_numpy()) - np.log1p(daily.cohort_hold.to_numpy())
        compare_log(gap, weights, summary["all"]["vs_own_buy_hold"], key + " conservation")
    benchmark = usd(equity(daily.cohort_hold)[-1])
    audit.card(
        "H06",
        "journal",
        f"2 908 actions, moyenne des soldes individuels {usd(totals['sma200'])} "
        f"contre {benchmark} en conservation. 670 326 comparaisons par titre, date et horizon.",
        "Seuls les titres avec assez d’historique sont comparés. Les cohortes se chevauchent. Le rapport surestime l’effectif de 197 observations.",
        ROOT / "data/per_stock/step3_sma200_by_stock.parquet",
    )
    audit.card(
        "H07",
        "journal",
        f"Mêmes 2 908 titres. Bollinger {usd(totals['bollinger'])}, "
        f"RSI {usd(totals['rsi2'])}, conservation {benchmark}. Frais inclus dans les soldes individuels.",
        "La rotation publiée omet certaines ventes avant retrait. Les frais sont bien prélevés. Un moindre recul peut refléter l’encaisse.",
        ROOT / "data/per_stock/step4_bollinger_by_stock.parquet",
    )


def verify_ranks(audit, by_name):
    scorefile = ROOT / "data/ml/step5_ml_rank_scores.parquet"
    scores = table(scorefile)
    dates(scores.index, "2018-01-01", ordered=True)
    chosen = scores.rank(axis=1, ascending=False, method="first") <= 50
    require(len(scores) == 84 and chosen.sum(axis=1).eq(50).all(), "H08 dates du classement")
    freq = chosen.sum()
    same(freq[["MSFT#0", "AAPL#0", "GOOGL#0", "AMZN#0"]], [49, 44, 38, 35], "H08 mois choisis")
    monthly = table(LAB / "ml/step5_ml_rank_monthly.csv")
    require(
        len(monthly) == 83
        and (dates(monthly.date, ordered=True) == scores.index[:-1]).all()
        and (monthly.stocks.to_numpy() <= scores.notna().sum(axis=1).to_numpy()[:-1]).all(),
        "H08 diagnostics mensuels",
    )
    corr = monthly.rank_correlation
    delta = monthly.top50_mean - monthly.universe_mean
    same(
        [corr.mean(), corr.mean() / corr.sem(), delta.mean(), delta.mean() / delta.sem()],
        [0.034129, 3.01, -0.002637, -0.92],
        "H08 diagnostic arrondi",
        0.00501,
        0,
    )
    audit.evidence_row(
        "H08",
        "Diagnostics du classement",
        f"{len(chosen)} décisions. 83 diagnostics complets, "
        f"corrélation moyenne {corr.mean():.6f}. Écart des 50 premiers à la moyenne, avant frais, "
        f"{100 * delta.mean():.4f} % par mois.",
        scorefile,
    )
    _path, final, _ = by_name["ml_rank"]
    audit.card(
        "H08",
        "journal",
        f"{usd(final)} après frais, 84 classements vérifiés. "
        "MSFT apparaît 49 fois, AAPL 44. 83 mois de rendement complet pour le diagnostic.",
        "Aucun réentraînement du modèle. La corrélation sur l’ensemble des titres ne garantit pas la rentabilité des 50 premiers.",
        scorefile,
    )


def verify_eps(audit, daily, weights, by_name, complete):
    path = LAB / "pe_eps_study/summary.json"
    summary = document(path)
    decisions = pd.DataFrame(summary["decision_table"])
    schedule = dates(decisions.date, ordered=True)
    require(
        len(decisions) == 28
        and np.isin(schedule.month, [3, 6, 9, 12]).all()
        and decisions[["n_E1", "n_E2"]].eq(100).all().all(),
        "H12–13 décisions",
    )
    first = pd.DatetimeIndex(daily.date)
    expected = first[~first.to_period("M").duplicated()]
    require((schedule == expected[np.isin(expected.month, [3, 6, 9, 12])]).all(), "H12–13 calendrier")
    labels = {
        "E1": "eps_growth",
        "E2": "eps_sector",
        "control_E1": "eligible_eps",
        "control_E2": "eligible_sector",
        "SPY": "SPY",
    }
    portfolios = summary["portfolios"]
    for key, col in labels.items():
        r = daily[col]
        same(equity(r)[-1], portfolios[key]["final_capital"], key + " solde")
        annual = r.add(1).groupby(first.year).prod() - 1
        same(annual, [portfolios[key]["by_year"][str(y)] for y in annual.index], key + " années")
    pairs = {
        "confirmatory": {"P1": ("E1", "control_E1"), "P2": ("E2", "control_E2")},
        "secondary": {
            "S1_E1_vs_SPY": ("E1", "SPY"),
            "S2_E2_vs_SPY": ("E2", "SPY"),
            "S3_control_E1_vs_SPY": ("control_E1", "SPY"),
        },
    }
    for family, tests in pairs.items():
        p = []
        for k, (active, control) in tests.items():
            ratio = np.log1p(daily[labels[active]].to_numpy()) - np.log1p(daily[labels[control]].to_numpy())
            p.append(compare_log(ratio, weights, summary[family][k], k))
        column = "p_holm" if family == "confirmatory" else "p_holm_secondary"
        same(holm(p), [summary[family][k][column] for k in tests], "H12–13 Holm")
    for model, code in (("E1", "H12"), ("E2", "H13")):
        _f, final, entry = by_name[labels[model]]
        same(complete[entry.name], summary["romano_wolf_ledger"][entry.name], code + " Romano et Wolf")
        result = summary["confirmatory"]["P" + model[-1]]
        ref = portfolios["control_" + model]["final_capital"]
        audit.evidence_row(
            code,
            model,
            f"Test de l’écart de rendements logarithmiques. "
            f"p brute {result['excess_p_one_sided']:.5f}, Holm {result['p_holm']:.5f}, "
            f"Romano et Wolf sur les dix comptes {complete[entry.name]:.5f}.",
            path,
        )
        audit.card(
            code,
            "journal",
            f"{usd(final)} contre {usd(ref)} pour son propre univers. "
            "28 sélections, frais, retraits, 4 000 tirages par blocs et correction de Holm retrouvés.",
            (
                "Le secteur actuel de chaque société sert au classement historique. Les changements d’activité peuvent modifier les rangs."
                if code == "H13"
                else "Comptes trimestriels reconstruits. Leur disponibilité dépend des dates et du rattachement à la société dans le fichier nettoyé."
            ),
            QUARTERS,
        )


def session_table():
    sessions = table(ROOT / "data/calendar.parquet").copy()
    require(len(sessions) == 1761, "Calendrier de développement")
    index = dates(sessions.date, "2018-01-01", ordered=True)
    for k in ("open", "close"):
        require((sessions[k].dt.normalize() == sessions.date).all(), "Date de séance " + k)
        sessions[k] = sessions[k].dt.tz_localize("America/New_York").dt.tz_convert("UTC")
    return sessions.set_index(index)


def nw_quarter(x):
    """Newey et West à un retard, sous la forme d'une somme de carrés de paires."""
    x = np.asarray(x)
    n = len(x)
    centered = x - x.mean()
    padded = np.r_[0, centered, 0]
    variance = np.square(padded[1:] + padded[:-1]).sum() / (2 * n * n)
    t = x.mean() / np.sqrt(variance)
    return t, 2 * stats.t.sf(abs(t), n - 1)


def paired_quarter_p(x):
    """20 000 tirages de paires de trimestres adjacents. La dernière peut être tronquée."""
    n = len(x)
    indices = np.random.default_rng(0).integers(n, size=(20_000, (n + 1) // 2))
    shifted = np.asarray(x) - np.mean(x)
    totals = shifted[indices].sum(axis=1)
    totals += shifted[(indices[:, : n // 2] + 1) % n].sum(axis=1)
    return (np.count_nonzero(abs(totals / n) >= abs(np.mean(x))) + 1) / 20001


def verify_earnings(audit):
    path = EVENTS / "earnings_events.parquet"
    events = table(path, columns=["filed", "cik", "has_8k", "announced"])
    filed = dates(events.filed, "2009-01-01")
    require((events.has_8k == events.announced.notna()).all(), "H09 présence de 8-K")
    initial = (filed < "2018-01-01").sum()
    timed = EVENTS / "earnings_study_after_8k_time_available.parquet"
    matched = table(timed, columns=["entry_date", "accepted_time"])
    require(matched.accepted_time.notna().all(), "H09 heure du dépôt")
    dates(matched.entry_date, "2018-01-01")
    audit.metric(
        "H09",
        {
            "Publications recensées": len(events),
            "Sociétés de la table": events.cik.nunique(),
            "Publications associées à un formulaire 8-K de résultats": 100 * events.has_8k.mean(),
            "Événements datés à l’heure du 8-K": len(matched),
        },
        path,
    )
    next(m for m in audit.measures if m["id"] == "H09" and m["indicateur"].startswith("Événements"))["source"] = (
        relative(timed)
    )
    audit.evidence_row(
        "H09",
        "Table complète",
        f"Dates de dépôt du {filed.min().date()} au {filed.max().date()}. "
        f"{initial} lignes antérieures à 2018, {len(events) - initial} à partir de 2018.",
        path,
    )
    original = table(LAB / "events/earnings_study_results.csv")
    require(len(original) == 40 and not original.duplicated(["case", "tier", "horizon"]).any(), "H09 inventaire")
    p_nw, p_block = np.empty(40), np.empty(40)
    datesets = {
        "after_8k_retrospective": "sue_retrospective",
        "after_8k_available": "sue_available",
        "after_filing": "sue_filing",
        "after_8k_time_retrospective": "sue_time_retrospective",
        "after_8k_time_available": "sue_time_available",
    }
    for case, score in datesets.items():
        archive = EVENTS / f"earnings_study_{case}.parquet"
        frame = table(archive)
        dates(frame.entry_date, "2018-01-01")
        require(not frame.duplicated(["cik", "entry_date"]).any(), "H09 doublons")
        require(frame[score].equals(frame.sue), "H09 nature du signal")
        if "time" in case:
            require(
                (
                    frame.accepted_time + pd.Timedelta(minutes=5)
                    <= frame.entry_date + pd.Timedelta(hours=9, minutes=30)
                ).all(),
                "H09 délai de cinq minutes",
            )
        elif case == "after_filing":
            require((frame.filed < frame.entry_date).all(), "H09 entrée après dépôt")
        else:
            require((frame.announced < frame.entry_date).all(), "H09 entrée après publication")
        late = (frame.sue.notna() & frame.filed.ge(frame.entry_date)).sum()
        if "retrospective" not in case:
            require(late == 0, "H09 bénéfice indisponible")
        q = frame.entry_date.dt.to_period("Q")
        for period in q.unique():
            old = frame.sue[q == period - 1].dropna()
            current = frame.loc[q == period]
            if len(old) < 50:
                require(current.group.isna().all(), "H09 classement non documenté")
                continue
            require(current.sue.isna().equals(current.group.isna()), "H09 valeur ou groupe manquant")
            thresholds = np.quantile(old, [0.2, 0.4, 0.6, 0.8])
            valid = current.dropna(subset=["sue"])
            same(
                1 + (valid.sue.to_numpy()[:, None] >= thresholds).sum(axis=1),
                valid.group,
                "H09 quintiles de la période antérieure",
            )
        for r in original.loc[original.case == case].itertuples():
            field = f"abnormal_{r.horizon}"
            known = frame[frame.group.notna() & frame[field].notna()]
            if r.tier == "top1000":
                known = known[known.liquidity_rank <= 1000]
            grouped = known.groupby([q.loc[known.index], "group"])[field].mean().unstack()
            gap = (grouped[5] - grouped[1]).dropna()
            test, p = nw_quarter(gap)
            pb = paired_quarter_p(gap)
            p_nw[r.Index], p_block[r.Index] = p, pb
            same(
                [len(known), len(gap), gap.mean(), test, p, pb, (gap > 0).mean()],
                [
                    r.events,
                    r.quarters,
                    r.spread,
                    r.t_newey_west,
                    r.p_newey_west,
                    r.p_block_bootstrap,
                    r.share_quarters_positive,
                ],
                "H09 " + case,
            )
            same(
                known.groupby("group")[field].mean(),
                [getattr(r, f"group_{i}") for i in range(1, 6)],
                "H09 niveaux des groupes",
            )
        audit.evidence_row(
            "H09",
            case,
            f"{len(frame)} événements, {frame.group.notna().sum()} groupes exploitables, "
            f"{late} scores dont le dépôt date du jour d’entrée ou d’après.",
            archive,
        )
    same(holm(p_nw), original.holm_newey_west, "H09 Holm Newey et West")
    same(holm(p_block), original.holm_block_bootstrap, "H09 Holm par blocs")
    audit.card(
        "H09",
        "journal",
        "206 569 dépôts de 2009 à 2024, 5 784 sociétés, 75,1 % avec 8-K. "
        "Sur 2018–2024, cinq horloges, 40 écarts et deux corrections de Holm vérifiés.",
        "Deux dépôts de CTRN précèdent la fin du trimestre dans la variante après dépôt. Les versions rétrospectives peuvent lire le bénéfice après l’entrée.",
        path,
    )


def verify_entry_dates(events, calendar):
    entry = dates(events.entry_date, "2018-01-01")
    known = dates(events.available_at, "2017-12-01")
    ready = known + pd.Timedelta(minutes=5)
    expected = calendar.index[pd.DatetimeIndex(calendar.open).searchsorted(ready)]
    require((entry == expected).all(), "Séance d'entrée non conforme à l'annonce")
    if "available_ns" in events:
        same(known.as_unit("ns").asi8, events.available_ns, "Horodatage en nanosecondes", 0, 0)


def quarterly_result(df, col, expected, *, spread=True, plain=False):
    """Vérifier groupes, poids égaux des trimestres et les deux tests d'origine."""
    obs = df.dropna(subset=[col])
    q = obs.entry_date.dt.to_period("Q")
    if spread:
        positive = obs.positive
        same(
            [positive.sum(), (~positive).sum()],
            [expected["events_positive"], expected["events_negative"]],
            col + " nombre d'événements",
        )
        x = (obs.loc[positive, col].groupby(q).mean() - obs.loc[~positive, col].groupby(q).mean()).dropna()
    else:
        same(len(obs), expected["events"], col + " événements achetés")
        x = obs[col].groupby(q).mean()
    ordinary = (x.mean() / x.sem(), 2 * stats.t.sf(abs(x.mean() / x.sem()), len(x) - 1))
    corrected = nw_quarter(x)
    main = ordinary if plain else corrected
    same([len(x), x.mean(), *main], [expected["quarters"], expected["mean"], expected["t"], expected["p"]], col)
    se = abs(x.mean() / main[0])
    same(
        stats.t.interval(0.95, len(x) - 1, loc=x.mean(), scale=se),
        [expected["ci_low"], expected["ci_high"]],
        col + " limites",
    )
    if plain:
        other = expected["newey_west"]
        same(corrected, [other["t"], other["p"]], col + " ajusté")
    else:
        same(ordinary, [expected["t_plain"], expected["p_plain"]], col + " simple")
    return main[1]


def quarterly_family(tasks, results, *, secondary=False, plain=False, extra=None):
    raw = {}
    ordinary = []
    for k, (frame, column, spread) in tasks.items():
        raw[k] = quarterly_result(frame, column, results[k], spread=spread, plain=plain)
        if "p_plain" in results[k]:
            ordinary.append(results[k]["p_plain"])
    if extra:
        raw.update(extra)
    require(set(raw) == set(results), "Tests trimestriels attendus")
    key = "p_holm_secondary" if secondary else "p_holm"
    same(holm(list(raw.values())), [results[name][key] for name in raw], "Holm trimestriel")
    if not plain and not secondary:
        same(holm(ordinary), [results[name]["p_holm_plain"] for name in tasks], "Holm simple")


def verify_minutes(audit, daily, calendar):
    path = EVENTS / "minute_study/events.parquet"
    summary_path = LAB / "minute_study/summary.json"
    detail = document(summary_path)
    columns = [
        "entry_date",
        "available_at",
        "available_ns",
        "positive",
        "principal",
        "tradable",
        "zero",
        "h1",
        "h1_spy",
        "net_h1",
        "ab_h1",
        "net_ab_h1",
        "cost_bps",
        "entry_delay_s",
        "liquid",
        "ab_d5_base",
        "ab_open_30m",
        "ab_open_60m",
        "ab_d1_base",
        "ab_d20_base",
        "ab_late",
        "ab_extended",
        "net_ab_extended",
        "ab_placebo",
        "surprise",
        "updated_at",
        "created_at",
    ]
    events = table(path, columns=columns)
    verify_entry_dates(events, calendar)
    require(
        (events.available_at >= events.created_at).all()
        and (events.positive == events.surprise.gt(0)).all()
        and (events.zero == events.surprise.eq(0)).all(),
        "H10 disponibilité ou signe",
    )
    broad = events[events.tradable & ~events.zero]
    main = broad[broad.principal]
    liquid = main.loc[main.liquid]
    up = main.loc[main.positive]
    buys = up.dropna(subset=["h1"])
    require(buys.entry_delay_s.between(0, 300).all(), "H10 délai d'entrée")
    same(buys.net_h1, (1 + buys.h1) * (1 - buys.cost_bps / 10000) ** 2 - 1, "H10 coût par achat")
    same(buys.h1 - buys.h1_spy, buys.ab_h1, "H10 écart brut")
    same(buys.net_h1 - buys.h1_spy, buys.net_ab_h1, "H10 écart net")
    confirm = detail["confirmatory"]
    quarterly_family(
        {"H1": (main, "ab_h1", True), "H2": (main, "ab_d5_base", True), "H3": (up, "net_ab_h1", False)}, confirm
    )
    quarterly_family(
        {
            "S1_open_30m": (main, "ab_open_30m", True),
            "S2_open_60m": (main, "ab_open_60m", True),
            "S3_daily_1": (main, "ab_d1_base", True),
            "S4_daily_20": (main, "ab_d20_base", True),
            "S5_entry_0935": (main, "ab_late", True),
            "S6_extended_spread": (liquid, "ab_extended", True),
            "S7_extended_long_net": (liquid[liquid.positive], "net_ab_extended", False),
            "S8_verified_H1": (broad, "ab_h1", True),
            "S9_verified_H2": (broad, "ab_d5_base", True),
        },
        detail["secondary"],
        secondary=True,
    )
    placebo = detail["controls"]["placebo_previous_session"]
    quarterly_result(main, "ab_placebo", placebo)
    totals = detail["portfolio_usd"]
    days = pd.DatetimeIndex(sorted(buys.entry_date.unique()))
    same(len(days), totals["days_with_trades"], "H10 séances actives")
    actual = {}
    for key, factor in (("strategy", 1), ("strategy_double_costs", 2)):
        by_day = ((1 + buys.h1) * (1 - factor * buys.cost_bps / 10000) ** 2).groupby(buys.entry_date).mean()
        actual[key] = CAPITAL * math.prod(by_day)
    # H11 archive le rendement brut de chaque titre et l'écart de ce même titre
    # à SPY. La différence doit être unique pour chaque séance, quel que soit le titre.
    spyfile = EVENTS / "analyst_study/events.parquet"
    other = table(spyfile, columns=["entry_date", "raw_1_base", "ab_1_base"])
    spreads = (other.raw_1_base - other.ab_1_base).groupby(other.entry_date)
    same((spreads.max() - spreads.min()).dropna(), 0, "H10 repère SPY commun")
    intraday = spreads.first()
    require(intraday.reindex(days).notna().all(), "H10 SPY intrajournalier incomplet")
    actual["spy_intraday_same_days"] = CAPITAL * math.prod((1 + intraday.loc[days]) * 0.9995**2)
    # Le témoin quotidien a déjà payé l'entrée et la vente, sa dernière marque
    # est l'ouverture du 31 décembre. H10 vend à la clôture du même jour.
    actual["spy_buy_and_hold"] = equity(daily.SPY)[-1] * (1 + intraday.loc[END])
    labels = {
        "strategy": "Achat des bonnes surprises",
        "strategy_double_costs": "Bonnes surprises · frais doubles",
        "spy_buy_and_hold": "SPY conservé",
        "spy_intraday_same_days": "SPY sur les mêmes séances",
    }
    for key, value in actual.items():
        same(value, totals[key], "H10 " + key)
        audit.account(
            "H10",
            summary_path,
            name=labels[key],
            final=value,
            start="2018-01",
            level="journal",
            original=path if key.startswith("strategy") else PRICES,
        )
    audit.evidence_row(
        "H10",
        "SPY à horaires comparables",
        f"{len(days)} séances. Fin à {usd(actual['spy_intraday_same_days'])} après deux frais de 5 pb. "
        f"Avec les nuits {usd(actual['spy_buy_and_hold'])}.",
        spyfile,
    )
    audit.evidence_row(
        "H10",
        "Tests principaux",
        f"Écart bonnes moins mauvaises {100 * confirm['H1']['mean']:.4f} points, "
        f"p de Holm {confirm['H1']['p_holm']:.6f}. Achat des bonnes net contre SPY brut "
        f"{100 * confirm['H3']['mean']:.4f} point. Placebo {100 * placebo['mean']:.4f} point.",
        path,
    )
    audit.card(
        "H10",
        "journal",
        f"{quantity(len(buys))} achats répartis sur {quantity(len(days))} séances. "
        f"{usd(actual['strategy'])} contre {usd(actual['spy_intraday_same_days'])} pour SPY intrajournalier. "
        "Quatre soldes et 12 tests trimestriels retrouvés.",
        "La vérification SEC est postérieure à 396 achats. L’écart entre surprises positives et négatives existe déjà en partie la veille.",
        path,
    )


def verify_analysts(audit, daily, calendar):
    folder = EVENTS / "analyst_study"
    path = folder / "events.parquet"
    report = document(LAB / "analyst_study/summary.json")
    cols = [
        "entry_date",
        "available_at",
        "available_ns",
        "family",
        "near_earnings",
        "tradable",
        "positive",
        "net_ab_20_base",
        "ab_1_base",
        "ab_5_base",
        "ab_20_base",
        "ab_60_base",
        "ab_placebo_base",
        "raw_20_base",
        "cost_bps",
        "liquid",
        "kind",
        "security_id",
    ]
    events = table(path, columns=cols)
    verify_entry_dates(events, calendar)
    require((events.positive == events.kind.isin(["upgrade", "target_up"])).all(), "H11 sens")
    require(not events.duplicated(["entry_date", "family", "security_id"]).any(), "H11 doublon")
    rating = events[events.family.eq("rating") & events.tradable]
    main = rating[~rating.near_earnings]
    targets = events[events.family.eq("target") & events.tradable & ~events.near_earnings]
    liquid = main[main.liquid]
    up = main[main.positive]
    known = up.dropna(subset=["raw_20_base"])
    costs = (1 + known.raw_20_base) * (1 - (1 - known.cost_bps / 10000) ** 2)
    same(known.ab_20_base - costs, known.net_ab_20_base, "H11 frais sur 20 séances")
    choices = table(
        folder / "portfolio_signals.parquet",
        columns=[
            "kind",
            "decision_date",
            "available_at",
            "tradable_a3",
            "past_earnings",
            "decision_row",
            "security_id",
        ],
    )
    news_ready = dates(choices.available_at) + pd.Timedelta(minutes=5)
    close = pd.DatetimeIndex(calendar.close)
    require(
        (calendar.index[close.searchsorted(news_ready)] == choices.decision_date).all()
        and not choices.duplicated(["decision_date", "security_id"]).any()
        and choices.kind.eq("upgrade").all(),
        "H11 horloge des décisions",
    )
    selected = choices[choices.tradable_a3 & ~choices.past_earnings & choices.decision_row.ge(0)]
    strategy = report["portfolio_A3"]
    same(len(selected), strategy["buys"], "H11 relèvements")
    same((choices.tradable_a3 & choices.past_earnings).sum(), strategy["excluded_past_earnings"], "H11 exclusions")
    final = equity(daily.analysts)[-1]
    spy = equity(daily.SPY)[-1]
    same([final, spy], [strategy["strategy"]["final_capital"], strategy["spy"]["final_capital"]], "H11 soldes")
    gap = np.log1p(daily.analysts.to_numpy()) - np.log1p(daily.SPY.to_numpy())
    p = compare_log(gap, stationary_weights(len(gap), 4000), strategy["compare_vs_spy"], "H11 compte")
    confirm = report["confirmatory"]
    same(
        [p, final, spy], [confirm["A3"]["p"], confirm["A3"]["final_capital"], confirm["A3"]["spy_final"]], "H11 A3"
    )
    quarterly_family(
        {"A1": (main, "ab_20_base", True), "A2": (up, "net_ab_20_base", False)},
        confirm,
        plain=True,
        extra={"A3": p},
    )
    quarterly_family(
        {
            "S1_A1_5": (main, "ab_5_base", True),
            "S2_A1_60": (main, "ab_60_base", True),
            "S3_A1_entry_day": (main, "ab_1_base", True),
            "S4_targets_20": (targets, "ab_20_base", True),
            "S5_A1_near_earnings": (rating[rating.near_earnings], "ab_20_base", True),
            "S6_A1_liquid": (liquid, "ab_20_base", True),
            "S7_A2_liquid": (liquid[liquid.positive], "net_ab_20_base", False),
        },
        report["secondary"],
        secondary=True,
        plain=True,
    )
    placebo = report["controls"]["placebo_60_sessions_earlier"]["base"]
    quarterly_result(main, "ab_placebo_base", placebo, plain=True)
    audit.evidence_row(
        "H11",
        "Analyse des notes",
        f"{len(events)} observations. "
        f"Écart à 20 séances {100 * confirm['A1']['mean']:.4f} point, p corrigée {confirm['A1']['p_holm']:.6f}. "
        f"Placebo 60 séances avant {100 * placebo['mean']:.4f} point.",
        path,
    )
    audit.card(
        "H11",
        "journal",
        f"{quantity(len(selected))} signaux, frais et retraits retrouvés. {usd(final)} contre {usd(spy)} pour SPY. "
        "Tests trimestriels et correction de Holm vérifiés.",
        "Calendrier tronqué en janvier 2018. Des dépôts anciens excluent à tort 140 notes de A1, dont 76 de A2, et 51 signaux de A3. Populations en partie communes.",
        path,
    )


def session_test(frame, day, value):
    """Chaque date active a le même poids, quel que soit le nombre d'événements."""
    by_day = frame.groupby(day)[value].mean().to_numpy()
    count = len(by_day)
    require(count >= 2 and np.isfinite(by_day).all(), "Séances du test")
    avg = by_day.mean()
    sd = np.sqrt(np.dot(by_day - avg, by_day - avg) / (count * (count - 1)))
    t = avg / sd
    return (
        count,
        avg,
        t,
        2 * stats.t.cdf(-abs(t), count - 1),
        avg + np.array([-1, 1]) * sd * stats.t.ppf(0.975, count - 1),
    )


def verify_negative(audit, calendar):
    prior = table(
        EVENTS / "minute_study/events.parquet",
        columns=[
            "id",
            "symbol",
            "available_at",
            "surprise",
            "basis",
            "period",
            "correction",
            "late_relay",
            "eps_conflict",
            "n_stocks",
            "eps_ok",
        ],
    )
    observations = []
    comparisons = []
    for code in ("H14", "H20"):
        path = REMAIN / code / "development_events.csv.gz"
        rows = table(path)
        summary = document(REMAIN / code / "development.json")
        require(
            len(rows) == 686
            and rows.id.is_unique
            and not rows.duplicated(["symbol", "session"]).any()
            and rows.hypothesis.eq(code).all()
            and rows.past_liquidity.ge(100e6).all(),
            code + " filtre et unicité",
        )
        dates(rows.session, "2018-01-01")
        rows["available_at"] = pd.to_datetime(rows.available_at, utc=True)
        known = dates(rows.available_at, "2018-01-01")
        matched = rows.merge(prior, on=["id", "symbol", "available_at"])
        require(
            len(matched) == len(rows)
            and matched.id.is_unique
            and matched.surprise.lt(0).all()
            and matched.basis.isin(["gaap", "adjusted"]).all()
            and matched.period.eq("quarter").all()
            and not (matched.correction | matched.late_relay | matched.eps_conflict).any()
            and matched.n_stocks.eq(1).all()
            and matched.eps_ok.all(),
            code + " appariement avec H10",
        )
        days = (
            calendar.open.searchsorted(known, side="right")
            if code == "H14"
            else (calendar.open.searchsorted(known + pd.Timedelta(minutes=5), side="left"))
        )
        require(pd.DatetimeIndex(rows.session).equals(calendar.index[days]), code + " séance")
        observations.append(set(rows.id))
        priced = rows[rows.priced].copy()
        require(
            rows.loc[~rows.priced, "net_difference"].isna().all()
            and priced[["entry_adj", "exit_adj"]].gt(0).all().all(),
            code + " prix",
        )
        buys = dates(pd.to_datetime(priced.entry_utc, utc=True), "2018-01-01")
        sells = dates(pd.to_datetime(priced.exit_bar_utc, utc=True), "2018-01-01")
        opens = pd.DatetimeIndex(calendar.loc[priced.session, "open"])
        closes = pd.DatetimeIndex(calendar.loc[priced.session, "close"])
        ready = dates(priced.available_at) + pd.Timedelta(minutes=5) if code == "H14" else opens
        require(
            (
                (buys >= ready)
                & (buys <= ready + pd.Timedelta(minutes=5))
                & (buys <= sells)
                & (sells >= closes - pd.Timedelta(minutes=5))
                & (sells < closes)
            ).all(),
            code + " fenêtres d'exécution",
        )
        ratio = priced.exit_adj / priced.entry_adj
        # Une vente suivie d'un retour en position, ou une vente à découvert avec rachat.
        if code == "H14":
            edge = (1 - 0.0015) / 1.0005 - ratio
        else:
            edge = 0.9995 / 1.0005 - ratio
            require(
                priced.loan_source.isna().all()
                and priced.net_after_documented_loan.isna().all()
                and summary["known_roundtrip_costs"] == summary["priced_with_confirmed_loan"] == 0,
                "H20 preuve d'emprunt",
            )
            same(edge * 1e4, priced.break_even_loan_bps_per_roundtrip, "H20 seuil d'emprunt")
        same(ratio - 1, priced.return_held, code + " conservation")
        same(edge, priced.net_difference, code + " écart net")
        priced["net"] = edge
        n, avg, t, p, ci = session_test(priced, "session", "net")
        for key, value in {
            "announcements": len(rows),
            "priced": len(priced),
            "issuers": priced.symbol.nunique(),
            "active_sessions": n,
            "mean_event_pct": 100 * edge.mean(),
            "mean_session_pct": 100 * avg,
            "interval95_pct": ci * 100,
            "p": p,
        }.items():
            same(value, summary[key], code + " " + key)
        comparisons.append((p, summary["p_holm"]))
        audit.metric(
            code,
            {
                "Annonces examinées": len(rows),
                ("Annonces exécutables" if code == "H14" else "Annonces avec entrée et sortie"): len(priced),
                ("Écart par séance active" if code == "H14" else "Résultat par séance avant emprunt"): 100 * avg,
            },
            path,
        )
        audit.evidence_row(
            code,
            "Disponibilité et test",
            f"{sum(buys < opens)} entrées avant l’ouverture de référence. Sur {n} séances, t = {t:.6f}, "
            f"p = {p:.8f}, Holm = {summary['p_holm']:.8f}. Intervalle à 95 % de {ci[0] * 100:.5f} à {ci[1] * 100:.5f} points.",
            path,
        )
        audit.card(
            code,
            "journal",
            f"{len(priced)} annonces cotées sur {len(rows)}, {n} séances. "
            f"Écart moyen {avg * 100:+.4f} point, p corrigée {summary['p_holm']:.4f}.",
            (
                "241 annonces sans double cotation. 148 entrées sur les 445 précèdent le document de vérification. La vente suppose les actions déjà détenues."
                if code == "H14"
                else "Aucun emprunt confirmé. Le gain théorique exclut le coût des titres empruntés. 31 entrées précèdent le document de vérification."
            ),
            path,
        )
    require(observations[0] == observations[1], "H14/H20 populations comparables")
    same(holm([p for p, _ in comparisons]), [h for _, h in comparisons], "H14/H20 Holm")


ETFS = ("SPY", "QQQ", "DIA")


def etf_ledger(trades, days, recorded, prefix):
    """Comptes distincts, sans transfert d'argent d'un ETF à l'autre."""
    dates_recorded = dates(recorded.date, "2022-01-01", ordered=True)
    require(days.equals(dates_recorded), "Calendrier des ETF")
    require(trades.symbol.isin(ETFS).all() and trades.date.isin(days).all(), "Ordres hors calendrier")
    book = np.full((len(days), 3), CAPITAL / 3)
    for j, key in enumerate(ETFS):
        rows = trades.loc[trades.symbol.eq(key)]
        increments = np.zeros(len(days))
        np.add.at(increments, days.get_indexer(rows.date), np.log1p(rows.net))
        book[:, j] *= np.exp(increments.cumsum())
        same(book[:, j], recorded[prefix + key], prefix + "poche " + key)
    total = book.sum(axis=1)
    same(total, recorded[prefix + "total"], prefix + "portefeuille")
    return total


def verify_shocks(audit, calendar, market):
    selection = document(SHOCKS / "design/selection.json")
    lengths = (calendar.close - calendar.open).dt.total_seconds() / 60
    design = {}
    for folder in ("design", "validation"):
        path = SHOCKS / folder / "trades.csv.gz"
        trades = table(path)
        period = ("2018-01-01", "2021-12-31") if folder == "design" else ("2022-01-01", END)
        trades["date"] = dates(trades.date, *period)
        keys = ["hypothesis", "k", "h", "version"]
        variants = table(SHOCKS / folder / "variants.csv").set_index(keys)
        require(
            len(variants) == (24 if folder == "design" else 2)
            and variants.index.is_unique
            and set(variants.index) == set(trades.groupby(keys).groups),
            "Scénarios archivés des chocs",
        )
        require(
            trades.symbol.isin(ETFS).all()
            and trades.direction.abs().eq(1).all()
            and trades.loc[trades.version.eq("long"), "direction"].eq(1).all(),
            "H15/H16 sens",
        )
        prior = trades.sort_values("shock_min").groupby([*keys, "symbol", "date"]).exit_min.shift(1)
        require(
            trades.shock_min.gt(prior.reindex(trades.index).fillna(-1)).all()
            and trades.shock_min.ge(15).all()
            and trades.entry_min.eq(trades.shock_min + 2).all()
            and trades.exit_min.eq(trades.entry_min + trades.h - 1).all()
            and (trades.exit_min.to_numpy() < lengths.loc[trades.date].to_numpy()).all(),
            "H15/H16 ordre ou chevauchement",
        )
        # Inverser le rendement à trois points de base, puis facturer les deux autres tarifs.
        gross = (trades.net_3bp * 1.0003 + trades.direction + 0.0003) / (trades.direction - 0.0003)
        require(gross.gt(0).all() and trades.net_adverse.le(trades.net + 1e-12).all(), "H15/H16 rapport de prix")
        for key, cost in (("net", np.where(trades.symbol.eq("DIA"), 0.0002, 0.0001)), ("net_5bp", 0.0005)):
            calc = (trades.direction * (gross - 1) - cost * (1 + gross)) / (1 + cost)
            same(calc, trades[key], "H15/H16 frais " + key)
        for idx, frame in trades.groupby(keys):
            row = variants.loc[idx]
            n, avg, t, p, _ = session_test(frame, "date", "net")
            obs = {
                "trades": len(frame),
                "active_days": n,
                "shorts": frame.direction.eq(-1).sum(),
                "mean_session_bp": avg * 1e4,
                "t": t,
                "p_two_sided": p,
            }
            for column in ["net", "net_3bp", "net_5bp", "net_adverse"]:
                obs[f"mean_{column}_bp"] = 1e4 * frame[column].mean()
            same([obs[k] for k in row.index], row.to_numpy(dtype=float), f"Chocs {idx}")
        if folder == "design":
            for code in ("H15", "H16"):
                candidates = variants.xs((code, "long"), level=["hypothesis", "version"]).sort_index()
                require(len(candidates) == 6, "H15/H16 grille")
                key = candidates.t.idxmax()
                chosen, stored = candidates.loc[key], selection[code]
                require(
                    key == (stored["k"], stored["h"]) and (chosen.mean_net_bp > 0) == stored["passes"],
                    code + " sélection initiale",
                )
                same([chosen.t, chosen.mean_net_bp], [stored["t"], stored["mean_net_bp"]], code + " sélection")
                design[code] = chosen
                audit.evidence_row(
                    code,
                    "Conception 2018–2021",
                    f"Douze variantes, choix au t maximal parmi six acheteuses. Seuil {key[0]}, durée {key[1]} minutes, t = {chosen.t:.5f}, "
                    f"{int(chosen.trades)} opérations, moyenne {chosen.mean_net_bp:+.5f} pb.",
                    path,
                )
            chosen = design["H16"]
            audit.metric(
                "H16",
                {
                    "Opérations": chosen.trades,
                    "Séances actives": chosen.active_days,
                    "Résultat par achat": chosen.mean_net_bp,
                },
                path,
            )
            audit.card(
                "H16",
                "journal",
                "129 achats sur 47 séances. La moyenne par opération vaut −0,724 pb. Les coûts et la sélection sont retrouvés.",
                "Le meilleur t de conception privilégie la moyenne des séances. Le gain par ordre reste négatif, sans suite sur 2022–2024.",
                path,
            )
        else:
            require(
                selection["H15"]["passes"]
                and not selection["H16"]["passes"]
                and set(variants.index) == {("H15", 12, 15, k) for k in ("long", "symmetric")},
                "H15 seule retenue",
            )
            primary = table(SHOCKS / folder / "primary.csv")
            row = variants.loc[("H15", 12, 15, "long")]
            require(len(primary) == 1 and primary.hypothesis.iat[0] == "H15", "H15 primaire")
            same(primary.iloc[0][row.index].to_numpy(float), row.to_numpy(float), "H15 résultat")
            same(primary.p_holm.iat[0], row.p_two_sided, "H15 correction à un seul test")
            long = trades[trades.version.eq("long")]
            days = calendar.index[calendar.index.year >= 2022]
            ledger = SHOCKS / folder / "equity.csv"
            accounts = table(ledger)
            totals = etf_ledger(long, days, accounts, "H15_")
            same(accounts.cash, np.full(len(days), CAPITAL), "H15 liquidités")
            reconstructed = {"H15_total": totals, "cash": np.full(len(days), CAPITAL)}
            opening, closing = market
            for symbol in ("SPY", "QQQ"):
                quantity = CAPITAL / (opening.at[days[0], symbol] * 1.0001)
                nav = quantity * closing.loc[days, symbol].to_numpy()
                nav[-1] *= 0.9999
                same(nav, accounts[symbol], "H15 conservation de " + symbol)
                reconstructed[symbol] = nav
            for key, name in {
                "H15_total": "Continuation après un choc",
                "SPY": "SPY conservé",
                "QQQ": "QQQ conservé",
                "cash": "Liquidités",
            }.items():
                audit.account(
                    "H15",
                    ledger,
                    name=name,
                    calendar=days,
                    values=reconstructed[key],
                    level="journal",
                    original=path if key == "H15_total" else (ledger if key == "cash" else PRICES_H03),
                )
            audit.card(
                "H15",
                "journal",
                f"37 achats sur 17 séances en 2022–2024. Solde {usd(totals[-1])} avec trois poches, p = {row.p_two_sided:.5f}.",
                "Les 37 achats sont retrouvés à la minute. Deux occurrences de conception sont omises faute de prix de sortie futur. Le test repose sur peu de jours.",
                path,
            )
            audit.evidence_row(
                "H15",
                "Tarification et inférence",
                f"{len(trades)} lignes avec symétrie incluse. Base {row.mean_net_bp:+.6f} pb par achat, "
                f"3 pb {row.mean_net_3bp_bp:+.6f}, 5 pb {row.mean_net_5bp_bp:+.6f}, scénario défavorable {row.mean_net_adverse_bp:+.6f}.",
                path,
            )


def verify_patterns(audit, calendar):
    folder = REMAIN / "H19"
    path = folder / "windows.csv.gz"
    windows = table(path)
    windows["date"] = dates(windows.date, "2022-01-01")
    require(
        not windows.duplicated(["symbol", "date", "minute"]).any()
        and windows.symbol.isin(ETFS).all()
        and windows.minute.ge(30).all()
        and windows.minute.mod(15).eq(0).all()
        and windows.probability.between(0, 1).all(),
        "H19 fenêtres, scores ou symboles",
    )
    lengths = (calendar.close - calendar.open).dt.total_seconds().to_numpy() / 60
    require(
        (windows.minute.to_numpy() + 15 < lengths[calendar.index.get_indexer(windows.date)]).all(),
        "H19 sortie avant clôture",
    )
    buys = windows.probability.gt(0.5)
    orders = windows.loc[buys]
    n, _, _, p, _ = session_test(orders, "date", "net")
    ledger = folder / "equity.csv"
    days = calendar.index[calendar.index.year >= 2022]
    totals = etf_ledger(orders, days, table(ledger), "")
    summary = document(folder / "summary.json")
    # Retrouver les 1 000 échantillons de comparaison publiés avec la même graine.
    rng = np.random.default_rng(42)
    null = np.zeros(1000)
    for _, g in windows.groupby(["symbol", windows.date.dt.year, "minute"]):
        k = int(buys.loc[g.index].sum())
        if k:
            values = g.net.to_numpy()
            null += [values[rng.choice(len(g), k, replace=False)].sum() for _ in range(len(null))]
    null *= 1e4 / len(orders)
    accuracy = buys.eq(windows.net.gt(0)).mean()
    ctr = 1 - windows.net.gt(0).mean()
    avg = orders.net.mean() * 1e4
    for key, value in {
        "test_windows": len(windows),
        "trades": len(orders),
        "active_days": n,
        "final_usd": totals[-1],
        "mean_trade_bp": avg,
        "accuracy": accuracy,
        "class_positive_share": 1 - ctr,
        "random_mean_bp": null.mean(),
        "random_95_bp": np.quantile(null, [0.025, 0.975]),
    }.items():
        same(value, summary[key], "H19 " + key)
    same(p, summary["p_session"], "H19 test des séances", tol=1e-33, relative=1e-9)
    require(summary["passes"] == (totals[-1] > 10000 and avg > null.mean()), "H19 conclusion")
    audit.account(
        "H19", ledger, name="Réseau sur 30 minutes", calendar=days, values=totals, level="journal", original=path
    )
    audit.card(
        "H19",
        "journal",
        f"{quantity(len(windows))} scores, {quantity(len(orders))} ordres, {n} séances. "
        f"{avg:.4f} pb par achat, {usd(totals[-1])}. Les 1 000 tirages de référence concordent.",
        "23 fenêtres cotées à l’entrée sont écartées faute de cours de sortie futur. La précision brute est inférieure à celle de la classe majoritaire.",
        path,
    )
    audit.evidence_row(
        "H19",
        "Classe et référence publiée",
        f"Précision {accuracy * 100:.5f} %, classe non positive {ctr * 100:.5f} %. Moyenne des tirages "
        f"{null.mean():.5f} pb contre {avg:.5f} pb par achat. p par séance = {p:.5g}.",
        path,
    )


def daily_mean_test(values, record, label):
    """Estimateur de Newey-West à cinq retards écrit comme des sommes glissantes."""
    x = np.asarray(values, float)
    n = len(x)
    centered = x - x.mean()
    rolling = np.convolve(centered, np.ones(6), mode="full")
    t = x.sum() / np.sqrt((rolling @ rolling) / 6)
    p = 2 * stats.t.cdf(-abs(t), n - 1)
    same([n, x.mean() * 1e4, t, p], [record[k] for k in ("n", "moyenne_pb", "t", "p")], label)
    return t, p


def read_monthly_account(
    days,
    opens,
    closes,
    fees,
    compensation,
    orders,
    *,
    initial=None,
    analysts=False,
    bil=None,
    financials=None,
    events=None,
):
    """Relire les listes du laboratoire par quantités fractionnaires et encaisse.

    Le journal est daté à l'ouverture qui précède le rendement observé. La
    commission à cette ouverture est prise avant de fixer les quantités. Une
    sortie définitive produit du disponible pour la prochaine ouverture.
    """
    require(
        (len(days) == 502 and len(orders) in {1, 24})
        or (len(days) == 1761 and (analysts or len(orders) in {28, 84})),
        "Historique d'ordres hors des études",
    )
    m = opens.shape[1]
    cash = CAPITAL
    holding = np.zeros(m)
    prices = np.zeros(m)
    active = np.ones(m, dtype=bool)
    endpoints = np.full(m, len(days))
    # Dernière clôture connue de chaque colonne ayant une clause de retrait.
    row, col = np.nonzero(np.isfinite(closes) & np.isfinite(compensation)[None, :])
    endpoints[np.unique(col)] = -1
    np.maximum.at(endpoints, col, row)
    before = np.full(len(days), np.nan)
    charges = 0.0
    turnover = invested = 0.0
    forced = freezes = missing_buys = missing_final = 0
    for i, day in enumerate(days):
        valid = np.isfinite(opens[i])
        prices[valid] = opens[i, valid]
        sold = holding * prices
        before[i] = cash + sold.sum()
        if i == len(days) - 1:
            missing_final = (holding > 0) & ~valid
            stale = sold[missing_final] * (1 - fees[i, missing_final])
            final_fee = np.dot(sold, fees[i])
            turnover += sold.sum() / before[i]
            charges += final_fee
            before[i] -= final_fee
            if events is not None:
                for j in np.flatnonzero(missing_final):
                    events.append((day, j, "prix final reporté", sold[j], -fees[i, j], sold[j] * (1 - fees[i, j])))
            break
        if (i and days[i - 1] in orders) or (not i and initial is not None):
            chosen = orders[days[i - 1]] if i else initial
            requested = np.zeros(m, dtype=bool)
            requested[chosen] = True
            require(requested.sum() == len(chosen), "Ordre en double")
            blocked = ~valid & active
            freezes += ((holding > 0) & blocked).sum()
            missing_buys += (requested & blocked).sum()
            amounts = np.zeros(m)
            amounts[blocked] = sold[blocked]
            fill = requested & valid & active
            if fill.any():
                cap = max(10, len(chosen)) if analysts else len(chosen)
                amounts[fill] = min(before[i] / cap, (before[i] - amounts.sum()) / fill.sum())
            cost = np.dot(abs(amounts - sold), fees[i])
            turnover += abs(amounts - sold).sum() / before[i]
            invested += amounts.sum() / before[i]
            charges += cost
            amounts *= 1 - cost / before[i]
            if events is not None:
                for j in np.flatnonzero(blocked & ((holding > 0) | requested)):
                    label = (
                        "cible figée"
                        if requested[j] and holding[j] > 0
                        else ("achat empêché" if requested[j] else "vente empêchée")
                    )
                    # Les frais du reste du portefeuille réduisent aussi les
                    # quantités dont le poids avant frais est resté inchangé.
                    drag = sold[j] - amounts[j]
                    events.append((day, j, label, sold[j], np.nan, np.nan, drag))
            cash = before[i] - cost - amounts.sum()
            holding = np.divide(amounts, prices, out=np.zeros(m), where=prices > 0)
        else:
            invested += sold.sum() / before[i]
        if bil is not None:
            cash *= bil[i + 1] / bil[i]
        leaving = endpoints == i
        if leaving.any():
            forced += (holding[leaving] > 0).sum()
            if events is not None:
                for j in np.flatnonzero(leaving & (holding > 0)):
                    marked = holding[j] * closes[i, j]
                    events.append(
                        (
                            day,
                            j,
                            "retrait à la dernière clôture",
                            marked,
                            compensation[j],
                            marked * (1 + compensation[j]),
                        )
                    )
            cash += np.dot(holding[leaving], closes[i, leaving] * (1 + compensation[leaving]))
            active[leaving] = False
            holding[leaving] = 0
        require(cash >= -1e-6 and np.isfinite(before[i]) and before[i] > 0, "Encaisse du laboratoire")
    if financials is not None:
        financials.update(turnover_per_year=turnover * 252 / (len(days) - 1), exposure=invested / (len(days) - 1))
    return before[1:], (charges, forced, freezes, missing_buys, missing_final, stale)


def execution_events(audit, code, name, titles, events, original):
    """Les montants des incidents sont des flux locaux, aux quantités du compte d'origine."""
    for day, j, incident, nominal, rate, credited, *frozen in events:
        origin = original
        if frozen:
            origin = PRICES
        elif incident == "prix final reporté":
            origin = original.with_name("open.parquet") if original.name == "exits.parquet" else PRICES
        audit.execution_events.append(
            {
                "id": code,
                "compte": name,
                "jour": str(day.date()),
                "titre": titles[j],
                "evenement": incident,
                "montant_avant_usd": round(float(nominal), 8),
                "taux": float(rate) if np.isfinite(rate) else "",
                "montant_apres_usd": round(float(credited), 8) if np.isfinite(credited) else "",
                "frais_sur_ligne_figee_usd": round(float(frozen[0]), 8) if frozen and nominal > 0 else "",
                "source": relative(origin),
            }
        )


def review_execution_notes(audit):
    """Qualifier les événements du journal aux seules dates effectivement constatées."""
    events = audit.execution_events
    names = table(NAMES, columns=["security_id", "exit_reason"]).set_index("security_id")
    waiting = [r for r in events if r["taux"] == ""]
    symbols = sorted({r["titre"] for r in waiting})
    q = table(
        PRICES,
        filters=[("security_id", "in", symbols)],
        columns=["security_id", "ts_utc", "traded", "open", "close", "ret_adj", "suspect_print"],
    )
    q["jour"] = dates(q.ts_utc).tz_convert("America/New_York").strftime("%Y-%m-%d")
    keyed = q.set_index(["security_id", "jour"])
    require(keyed.index.is_unique, "Doublon des incidents de prix")
    masks = []
    for row in events:
        note = ""
        key = (row["titre"], row["jour"])
        if row["taux"] == "":
            if key not in keyed.index:
                note = "ligne de cotation absente"
            else:
                mark = keyed.loc[key]
                if not mark.traded:
                    note = "séance non traitée"
                elif mark.suspect_print:
                    note = f"alerte quotidienne, ouverture {usd(mark.open)} et clôture {usd(mark.close)}"
                    masks.append(key)
                elif np.isfinite(mark.open) and not 1 / 3 <= mark.open / mark.close <= 3:
                    note = f"rapport ouverture {usd(mark.open)} sur clôture {usd(mark.close)} hors bande"
                    masks.append(key)
                else:
                    raise ValueError(f"Empêchement sans motif {key}")
        elif row["evenement"].startswith("retrait"):
            note = names.at[row["titre"], "exit_reason"]
            require(pd.notna(note), "Retrait sans qualification du fichier")
        else:
            note = "vente finale imputée au dernier prix connu"
        row["qualification"] = note
    require(
        set(masks) == {("BHVN#0", "2022-10-04"), ("MFA#0", "2020-03-24")},
        "Refus d’ouverture par un filtre de clôture",
    )
    audit.evidence_row(
        "H04",
        "Témoin liquide et prix imputés",
        "Le 4 octobre 2022, achat de BHVN écarté par l’alerte calculée avec la clôture du jour. "
        "Ouverture 7,30 $, clôture 8,30 $, clôture antérieure 151,80 $. "
        "BCR et LK relèvent d’une cotation absente ou sans échange.",
        PRICES,
    )
    held = next(r for r in waiting if r["titre"] == "MFA#0")
    audit.evidence_row(
        "H11",
        "Vérification des ordres empêchés",
        f"MFA le 24 mars 2020, ouverture 2,92 $ et clôture 0,60 $. Le filtre sur le rapport à la "
        f"clôture future fige une cible valorisée à {usd(held['montant_avant_usd'])}. "
        "BIIB le 6 novembre 2020, absence de transaction.",
        PRICES,
    )
    for key in ("H22a", "H22b", "H23", "H24", "H25"):
        sample = [r for r in events if r["compte"] == key + " nuit"]
        before = sum(r["montant_avant_usd"] for r in sample)
        after = sum(r["montant_apres_usd"] for r in sample)
        audit.evidence_row(
            key[:3],
            key + " · immobilisations à la sortie",
            f"Mises nettes cumulées {usd(before)}. Règlements imputés {usd(after)} avant "
            "éventuelle distribution. Somme sans capitalisation aux dates des retraits.",
            NAMES,
        )


def h18_parameters(path, receipt, train):
    """Lire les 77 tableaux bruts de H18, sans exécuter de code sérialisé."""
    expected = "78cae79eb2142f9e2c67b8d5d7487e79bd82f9ff3ef8a5091d15e4e0276cd1df"
    require(digest(source(path)) == expected == receipt["model_sha256"], "H18 empreinte de modèle")
    keys, arrays = [], []
    with ZipFile(path) as archive:
        require(archive.read("H18/byteorder") == b"little", "H18 ordre des octets")
        # Analyse des seules constantes numériques du flux de métadonnées.
        for op, value, _ in pickletools.genops(archive.read("H18/data.pkl")):
            if op.name == "BINFLOAT":
                keys.append(value)
        for i in range(77):
            arrays.append(np.frombuffer(archive.read(f"H18/data/{i}"), dtype="<f4"))
    require(sum(len(x) for x in arrays) == receipt["parameters"], "H18 nombre de paramètres")
    mean = train.mean(axis=(0, 1), dtype="float64").astype("float32")
    scale = train.std(axis=(0, 1), dtype="float64").astype("float32")
    require(np.array_equal(keys, np.r_[mean, scale]), "H18 normalisation d’apprentissage")
    return arrays, mean, scale


def h18_scores(weights, features):
    """Évaluation NumPy des six couches et six têtes du réseau figé, sans PyTorch."""

    def linear(x, i):
        matrix = weights[i].reshape(-1, x.shape[-1])
        out = x.reshape(-1, x.shape[-1]) @ matrix.T
        out += weights[i + 1]
        return out.reshape(*x.shape[:-1], -1)

    def normalize(x, i):
        centered = x - x.mean(axis=-1, keepdims=True)
        var = (centered * centered).mean(axis=-1, keepdims=True)
        return centered / np.sqrt(var + 1e-5) * weights[i] + weights[i + 1]

    h = linear(features, 1) + weights[0].reshape(1, 12, 384)
    for i in range(3, 75, 12):
        parts = linear(h, i).reshape(len(h), 12, 3, 6, 64)
        q, k, v = parts.transpose(2, 0, 3, 1, 4)
        attention = (q @ k.swapaxes(-1, -2)) * 0.125
        probs = np.exp(attention - np.max(attention, axis=-1, keepdims=True))
        probs /= probs.sum(axis=-1, keepdims=True)
        heads = (probs @ v).transpose(0, 2, 1, 3).reshape(len(h), 12, 384)
        h = normalize(h + linear(heads, i + 2), i + 8)
        expanded = linear(h, i + 4)
        np.maximum(expanded, 0.0, out=expanded)
        h = normalize(h + linear(expanded, i + 6), i + 10)
    return linear(h.mean(axis=1), 75).ravel()


def verify_monthly_predictions(audit, code, archive, samples, training, scores):
    train = samples.split.eq("train").to_numpy()
    if code == "H17":
        path = archive / "H17.joblib"
        features = np.load(source(archive / "features.npy"), allow_pickle=False)
        y = np.load(source(archive / "target.npy"), allow_pickle=False)
        require(training["features"] == document(archive / "features.json"), "H17 noms des variables")
        average, forest = frozen_trees(code, training)
        same(average, np.mean(y[train], dtype="float64"), "H17 centre initial")
        predicted = collect_model_scores(average, forest, features[~train].T)
        detail = "200 arbres relus nœud par nœud."
    else:
        path = archive / "H18.pt"
        features = np.load(source(archive / "tokens.npy"), allow_pickle=False)
        tensors, mean, scale = h18_parameters(path, training, features[train])
        test = (features[~train] - mean) / scale
        with threadpool_limits(limits=4, user_api="blas"):
            predicted = np.concatenate([h18_scores(tensors, test[i : i + 256]) for i in range(0, len(test), 256)])
        detail = "10 654 465 paramètres relus. Calcul NumPy sur processeur."
    require(len(predicted) == len(scores), "H17/H18 prévisions")
    error = float(np.max(abs(predicted - scores.score)))
    limit = 1e-12 if code == "H17" else 3e-6
    require(error <= limit, f"{code} écart de score {error}")
    changes = []
    for _, group in scores.groupby("date"):
        expected = np.argsort(-group.score.to_numpy(), kind="stable")[:50]
        got = np.argsort(-predicted[group.index], kind="stable")[:50]
        changes.append(len(set(expected) - set(got)))
    require(not sum(changes), code + " frontière des cinquante premiers")
    audit.evidence_row(
        code,
        "Scores et paramètres figés",
        f"{detail} Écart maximal de score {error:.3e} sur {quantity(len(predicted))} observations. "
        "Les 24 listes de 50 sont identiques.",
        path,
    )


def verify_monthly(audit, calendar):
    archive = ROOT / "data/remaining/monthly"
    dates_full = calendar.index[calendar.index.year >= 2023]
    months = dates_full[~dates_full.to_period("M").duplicated()]
    samples = table(archive / "samples.parquet")
    dates(samples.date)
    train = samples[samples.split.eq("train")]
    future = samples[samples.split.eq("test")]
    require(
        len(samples) == len(train) + len(future)
        and train.date.max() <= pd.Timestamp("2021-11-01")
        and pd.DatetimeIndex(future.date.unique()).equals(months)
        and not samples.duplicated(["security_id", "date"]).any(),
        "H17/H18 séparation et unicité",
    )
    prices = table(archive / "open.parquet")
    columns = prices.columns
    close = table(archive / "close.parquet")
    fees = table(archive / "cost_bps.parquet")
    for mat in (prices, close, fees):
        require(
            mat.columns.equals(columns) and dates(mat.index, "2023-01-01", ordered=True).equals(dates_full),
            "H17/H18 axes de valorisation",
        )
    withdrawals = table(archive / "exits.parquet")
    require(
        withdrawals.index.equals(columns)
        and columns.is_unique
        and (columns.to_numpy()[future.col.to_numpy()] == future.security_id.to_numpy()).all(),
        "H17/H18 sécurité des colonnes",
    )
    opens, closes, cost = prices.to_numpy(), close.to_numpy(), fees.to_numpy() / 10000
    require(np.isin(fees.to_numpy(), [5, 15, 40, 100]).all(), "H17/H18 barème")
    spy_path = archive / "bench.parquet"
    spy = table(spy_path, columns=["SPY"])
    require(spy.index.equals(dates_full), "H17/H18 dates SPY")
    spy_account = CAPITAL * spy.SPY.to_numpy()[1:] / spy.SPY.iat[1] * (1 - 0.0005)
    spy_account[0] = CAPITAL
    spy_account[-1] *= 1 - 0.0005
    book = {"SPY": spy_account}
    details = {}
    for code, title in (("H17", "Classement hybride"), ("H18", "Transformeur de prix et volumes")):
        folder = REMAIN / code
        training = document(folder / "training.json")
        require(
            training["train_samples"] == len(train) and training["test_predictions"] == len(future),
            code + " échantillons",
        )
        path = archive / f"{code}_scores.parquet"
        scores = table(path)
        keys = ["date", "security_id"]
        require(
            scores[keys].equals(future[keys].reset_index(drop=True)) and np.isfinite(scores.score).all(),
            code + " identité des exemples de test",
        )
        verify_monthly_predictions(audit, code, archive, samples, training, scores)
        rankings = scores.assign(idx=columns.get_indexer(scores.security_id))
        require(rankings.idx.ge(0).all(), code + " colonne inconnue")
        first = (
            rankings.sort_values(["date", "score", "idx"], ascending=[True, False, True]).groupby("date").head(50)
        )
        selection = folder / "selections.csv"
        selected = table(selection, parse_dates=["date"])
        require(
            len(selected) == len(first) == 24 * 50
            and set(map(tuple, first[keys].values)) == set(map(tuple, selected[keys].values)),
            code + " 24 listes",
        )
        chosen = {day: columns.get_indexer(rows.security_id) for day, rows in selected.groupby("date")}
        all_stocks = {day: rows.idx.to_numpy() for day, rows in rankings.groupby("date")}
        positions = {"model": chosen, "monthly_all": all_stocks, "buy_hold": {months[0]: all_stocks[months[0]]}}
        calc = document(folder / "summary.json")
        require(
            calc["months"] == 24
            and calc["initial_universe"] == len(all_stocks[months[0]])
            and calc["first_decision"] == str(months[0].date())
            and calc["liquidation"] == END,
            code + " bornes de la synthèse",
        )
        ledger = folder / "daily.csv"
        daily = table(ledger, index_col="date")
        require(
            dates(daily.index, "2023-01-01", ordered=True).equals(dates_full[:-1]) and daily.iloc[0].eq(0).all(),
            code + " datation des intervalles",
        )
        for model, targets in positions.items():
            for case in ("base", "optimistic", "pessimistic") if model == "model" else ("base",):
                label = model if case == "base" else model + "_" + case
                if model == "model" or label not in book:
                    incidents = [] if case == "base" else None
                    book[label], details[label] = read_monthly_account(
                        dates_full, opens, closes, cost, withdrawals[case].to_numpy(), targets, events=incidents
                    )
                    if incidents is not None:
                        execution_events(
                            audit,
                            code if model == "model" else "H17 et H18",
                            model,
                            columns,
                            incidents,
                            archive / "exits.parquet",
                        )
                if case == "base":
                    charge, forced, freezes, skipped, missing, stale = details[label]
                    audit.evidence_row(
                        code,
                        "Frais et retraits · " + model,
                        f"Frais {usd(charge)}. Retraits en position {forced}, positions figées {freezes}, "
                        f"demandes sans cours {skipped}, lignes sans ouverture finale {missing.sum()}.",
                        selection if model == "model" else path,
                    )
                    if missing.any():
                        grouped = [
                            f"{ticker} ({prices[ticker].last_valid_index().date()})" for ticker in columns[missing]
                        ]
                        audit.evidence_row(
                            code,
                            "Liquidation théorique · " + model,
                            f"Net au dernier prix connu {usd(stale.sum())} sur " + ", ".join(grouped) + ".",
                            archive / "open.parquet",
                        )
        require(set(book) == set(daily.columns) == set(calc["capital"]), code + " comptes")
        for label, totals in book.items():
            same(totals, equity(daily[label]), code + " solde journalier " + label, 1e-6)
            same(totals[-1], calc["capital"][label], code + " solde capital " + label)
            if label.startswith("model_"):
                same(totals, book["model"], code + " scénario des retraits")
        t, p = daily_mean_test(daily.model - daily.buy_hold, calc["mean_paired"], code + " appariement")
        require((book["model"][-1] > book["buy_hold"][-1]) == calc["passed"], code + " critère historique")
        for label, name in {
            "model": title,
            "buy_hold": "Panier initial conservé",
            "monthly_all": "Tous les titres chaque mois",
            "SPY": "SPY conservé",
        }.items():
            audit.account(
                code,
                ledger,
                name=name,
                calendar=dates_full[1:],
                values=book[label],
                level="journal",
                original=selection if label == "model" else spy_path if label == "SPY" else path,
            )
        audit.evidence_row(
            code,
            "Test de la moyenne",
            f"501 intervalles, t = {t:.7f} et p = {p:.7f} face au panier de départ. Le compte démarre à la décision du 3 janvier, première entrée le 4.",
            ledger,
        )
        audit.card(
            code,
            "journal",
            f"70 193 scores, 24 listes de 50, coûts et retraits contrôlés. Solde {usd(book['model'][-1])}, "
            f"panier {usd(book['buy_hold'][-1])}, SPY {usd(book['SPY'][-1])}.",
            (
                "Une contradiction future peut écarter une note. Dix exemples de test touchés, aucun acheté ce mois-là. Effet indirect inconnu. SPY finit plus haut."
                if code == "H17"
                else "Deux années de test pour un modèle à 10,65 millions de paramètres. Aucune réestimation. Résultat inférieur aux deux références."
            ),
            selection,
        )


def limited_actions():
    """Lire les seuls champs utiles, avec filtres Arrow appliqués avant conversion.

    Les notices de détachement ne servent à aucun encaissement après 2024.
    Empreinte de l'extrait uniquement pour les deux fichiers mêlant plusieurs dates.
    """
    payout = ds.field("ex_date") <= pd.Timestamp(END)
    cash = (
        ds.dataset(source(DIVIDENDS))
        .to_table(
            columns=["symbol", "ex_date", "rate"],
            filter=payout & (ds.field("ex_date") >= pd.Timestamp("2016-01-01")),
        )
        .to_pandas()
    )
    dates(cash.ex_date)
    fields = {
        "forward_splits": ("symbol",),
        "reverse_splits": ("symbol",),
        "stock_dividends": ("symbol",),
        "spin_offs": ("source_symbol",),
        "unit_splits": ("old_symbol", "new_symbol"),
        "stock_mergers": ("acquirer_symbol", "acquiree_symbol"),
        "stock_and_cash_mergers": ("acquiree_symbol",),
        "cash_mergers": ("acquiree_symbol",),
    }
    stamps = ("ex_date", "effective_date", "process_date")
    expr = ds.scalar(True)
    for key in stamps:
        expr &= ds.field(key).is_null() | ((ds.field(key) >= "2016-01-01") & (ds.field(key) <= END))
    cols = [
        "kind",
        *stamps,
        "new_rate",
        "old_rate",
        "rate",
        *sorted({k for keys in fields.values() for k in keys}),
    ]
    actions = ds.dataset(source(ACTIONS)).to_table(columns=cols, filter=expr).to_pandas()
    for path, frame in ((DIVIDENDS, cash), (ACTIONS, actions)):
        filtered_hash[path] = hashlib.sha256(
            frame.to_csv(index=False, lineterminator="\n", date_format="%Y-%m-%d").encode()
        ).hexdigest()
    changes = []
    for k, syms in fields.items():
        day = (
            "ex_date"
            if k in ("forward_splits", "reverse_splits", "stock_dividends", "spin_offs")
            else "effective_date"
        )
        for sym in syms:
            item = actions.loc[actions.kind.eq(k), [sym, day]].dropna()
            item.columns = ["symbol", "ex_date"]
            changes.append(item)
    quantity = pd.concat(changes, ignore_index=True)
    quantity["ex_date"] = dates(quantity.ex_date)
    return cash, quantity, actions


def night_distributions(metadata):
    owners = metadata[["security_id", "symbol"]]
    aliases = metadata[["security_id", "alias_symbols"]].explode("alias_symbols").dropna()
    all_names = pd.concat([owners, aliases.rename(columns={"alias_symbols": "symbol"})]).drop_duplicates()
    unique = all_names.drop_duplicates("symbol", keep=False).set_index("symbol").security_id
    cash, changes, _ = limited_actions()
    for frame in (cash, changes):
        frame["security_id"] = frame.symbol.map(unique)
    keys = ["ex_date", "security_id"]
    payouts = cash.groupby(keys).agg(total=("rate", "sum"), sources=("symbol", "nunique"))
    unambiguous = payouts.loc[payouts.sources.eq(1)]
    ids = pd.MultiIndex.from_frame(changes.dropna()[keys])
    return unambiguous.loc[~unambiguous.index.isin(ids), "total"].rename_axis(["date", "security_id"])


def load_nights(ids, metadata, distributions):
    """Prix et dividendes des seuls titres présents dans les paniers archivés.

    La chaîne de changements d'unité est construite vers l'avant à partir d'une
    unité arbitraire au premier prix. Les dividendes en espèces ne changent
    jamais le nombre d'actions. Les alertes restent des diagnostics séparés.
    """
    labels = pd.Index(sorted(ids), name="security_id")
    q = table(
        PRICES,
        filters=[
            ("security_id", "in", labels.tolist()),
            ("ts_utc", ">=", pd.Timestamp("2016-01-01", tz="UTC")),
            ("ts_utc", "<", pd.Timestamp("2025-01-01", tz="UTC")),
        ],
        columns=[
            "security_id",
            "ts_utc",
            "traded",
            "suspect_print",
            "open",
            "close",
            "adj_close",
            "ret_adj",
            "volume",
        ],
    )
    q["date"] = q.pop("ts_utc").dt.tz_convert("America/New_York").dt.tz_localize(None).dt.normalize()
    days = dates(sorted(q.date.unique()), ordered=True)
    require(not q.duplicated(["security_id", "date"]).any(), "H21–25 doublon de prix")
    shape = (len(days), len(labels))

    def matrix(data, key, index, dtype=float, fill=np.nan):
        mat = np.full(shape, fill, dtype=dtype)
        mat[index] = data[key].to_numpy(dtype=dtype)
        return mat

    pos = (days.get_indexer(q.date), labels.get_indexer(q.security_id))
    traded = matrix(q, "traded", pos, bool, False)
    alert = matrix(q, "suspect_print", pos, bool, False)
    close = matrix(q, "close", pos)
    close[~traded] = np.nan
    op = matrix(q, "open", pos)
    high = matrix(q, "adj_close", pos) / close
    change = matrix(q, "ret_adj", pos)
    prior = pd.DataFrame(close).ffill().shift().to_numpy()
    step = high / pd.DataFrame(high).ffill().shift().to_numpy()
    payouts = distributions.unstack().reindex(index=days, columns=labels).to_numpy()
    explicit = np.isfinite(step) & (np.abs(step * (1 - payouts / prior) - 1) <= 0.005)
    # La comptabilité ci-dessous suit les unités en partant du début du
    # fichier. Pour la relecture des seuils flottants à zéro, conserver aussi
    # l'échelle exacte utilisée dans les entrées archivées du modèle.
    original_factor = high.copy()
    original_factor[:-1] *= np.multiply.accumulate(np.where(explicit, step, 1.0)[:0:-1], axis=0)[::-1]
    original_cash = np.where(explicit, payouts * original_factor, 0.0)
    doubt = alert & (np.abs(close / prior - 1 - change) > 0.5) & ~explicit
    if (explicit & alert).any():
        nxt = q.sort_values(["security_id", "date"]).groupby("security_id").ret_adj.shift(-1).reindex(q.index)
        following = np.full(shape, np.nan)
        following[pos] = nxt
        flagged = (
            ((change >= 1) & (following <= -0.5))
            | ((change <= -0.5) & (following >= 1))
            | (change >= 3)
            | (change <= -0.9)
        )
        alert &= ~explicit | flagged
    step[~np.isfinite(step) | explicit] = 1.0
    jump = np.abs(step - 1) > 0.02
    factor = np.cumprod(step, axis=0)
    factor[~np.isfinite(high)] = np.nan
    cash = np.where(explicit, payouts * factor, 0.0)
    dollars = np.full(shape, np.nan)
    dollars[pos] = np.where(q.traded, q.close * q.volume, 0.0)
    med = pd.DataFrame(dollars).rolling(20, min_periods=10).median().to_numpy()
    eligible = traded & (close >= 5) & (med >= 100e6)
    del prior, high, payouts, change, explicit, dollars, step, q
    quotes = table(
        AUCTIONS,
        columns=[
            "date",
            "security_id",
            "matched",
            "open_price",
            "close_price",
            "bar_open",
            "bar_close",
            "n_matched",
        ],
        filters=[("security_id", "in", labels.tolist()), ("date", "<=", pd.Timestamp(END))],
    )
    dates(quotes.date)
    require(not quotes.duplicated(["date", "security_id"]).any(), "H21–25 doublon d'enchère")
    ij = (days.get_indexer(quotes.date), labels.get_indexer(quotes.security_id))
    require(min(ij[0]) >= 0 and min(ij[1]) >= 0, "H21–25 enchère sans séance")
    closing_ok = (quotes.close_price / quotes.bar_close - 1).abs() <= 0.02
    opening_ok = (quotes.open_price / quotes.bar_open - 1).abs() <= 0.02
    require(
        (quotes.matched == (closing_ok | (quotes.close_price.isna() & opening_ok))).all(),
        "H21–25 règle de rattachement",
    )
    require((quotes.matched == quotes.n_matched.gt(0)).all(), "H21–25 enchères retenues")
    official = matrix(quotes, "matched", ij, bool, False)
    competing = matrix(quotes, "n_matched", ij, int, 0) > 1
    raw_open, raw_close = (matrix(quotes, k, ij) for k in ("open_price", "close_price"))
    auction_open = official & (raw_open > 0) & np.isfinite(factor)
    auction_close = official & (raw_close > 0) & np.isfinite(factor)
    disallowed = (~official) & (raw_open > 0) & np.isfinite(raw_close) & np.isfinite(factor)
    filtered = disallowed & ~np.isclose(raw_open, op, rtol=0.0, atol=1e-8)
    ratio = op / close
    bar_open = np.where((ratio >= 1 / 3) & (ratio <= 3), op, np.nan)
    adj_open = np.where(auction_open, raw_open, bar_open) * factor
    adj_close = np.where(auction_close, raw_close, close) * factor
    book_open = np.where(auction_open, raw_open, bar_open) * original_factor
    book_close = np.where(auction_close, raw_close, close) * original_factor
    book_night = np.full_like(adj_open, np.nan)
    book_night[1:] = (book_open[1:] + original_cash[1:]) / book_close[:-1] - 1
    book_night[jump] = np.nan
    meta = metadata.set_index("security_id").loc[labels]
    exits = meta[["exit_return_base", "exit_return_optimistic", "exit_return_pessimistic"]].copy()
    exits.loc[meta.alive_at_end] = np.nan
    return {
        "days": days,
        "ids": labels,
        "buy": adj_close,
        "sell": adj_open,
        "units": factor,
        "liquidity": med,
        "book_night": book_night,
        "book_day": book_close / book_open - 1,
        "age": np.cumsum(traded, axis=0, dtype="int16"),
        "bar_buy": close * factor,
        "bar_sell": bar_open * factor,
        "cash": cash,
        "alert": alert,
        "doubt": doubt,
        "jump": jump,
        "auction_open": auction_open,
        "auction_close": auction_close,
        "declined": disallowed,
        "filtered": filtered,
        "competing": competing,
        "eligible": eligible,
        "exits": exits.to_numpy(),
    }


def night_eligible_ids(metadata):
    """Réduire la largeur des matrices aux titres admissibles au moins un jour.

    Ce filtre de mémoire n'attribue aucune date d'entrée. Chaque date est
    ensuite vérifiée avec ses prix et volumes courants et passés uniquement.
    """
    columns = pd.Index(
        metadata.loc[metadata.security_type.isin(["common", "adr"]) & ~metadata.too_short, "security_id"]
    )
    origin = np.datetime64("2016-01-01", "D")
    length = int((np.datetime64(END) - origin).astype(int)) + 1
    sessions = np.zeros(length, dtype=bool)
    turnover = np.full((length, len(columns)), np.nan)
    price_floor = np.zeros_like(turnover, dtype=bool)
    for batch in pq.ParquetFile(source(PRICES)).iter_batches(
        batch_size=400000, columns=["security_id", "ts_utc", "traded", "close", "volume"]
    ):
        frame = batch.to_pandas()
        dates(frame.ts_utc)
        i = (
            frame.ts_utc.dt.tz_convert("America/New_York").dt.tz_localize(None).to_numpy(dtype="datetime64[D]")
            - origin
        ).astype(int)
        j = columns.get_indexer(frame.security_id)
        sessions[i] = True
        keep = j >= 0
        xy = i[keep], j[keep]
        turnover[xy] = np.where(frame.traded, frame.volume * frame.close, 0.0)[keep]
        price_floor[xy] = (frame.traded & frame.close.ge(5)).to_numpy()[keep]
    require(sessions.sum() == 2264, "H21–25 calendrier de conception")
    dollars = pd.DataFrame(turnover[sessions])
    liquid = dollars.rolling(20, min_periods=10).median().to_numpy() >= 100e6
    return set(columns[(liquid & price_floor[sessions]).any(axis=0)])


def night_instructions():
    listing = NIGHT / "baskets_top10_dividendes.csv"
    published = table(listing)
    second = table(NIGHT / "audit5/baskets_top10.csv")
    require(published.equals(second), "H22–23 liste d'audit divergente")
    require(
        not published.duplicated(["hypothese", "mois", "security_id"]).any()
        and published.groupby(["hypothese", "mois"]).size().eq(10).all(),
        "H22–23 listes distinctes",
    )
    dated = {}
    ids = {"TSLA#0", *published.security_id}
    for model in ["H24", "H25"]:
        sels = table(REMAIN / model / "selections.csv.gz")
        sels["date"] = dates(sels.date, "2021-12-31", "2024-12-30")
        require(
            not sels.duplicated(["date", "security_id"]).any()
            and sels.groupby("date").size().eq(10).all()
            and sels.sort_values(["date", "score", "security_id"], ascending=[True, False, True]).equals(sels)
            and np.isfinite(sels.score).all(),
            model + " dix titres ordonnés",
        )
        dated[model] = sels
        ids.update(sels.security_id)
    meta = table(
        NAMES,
        columns=[
            "security_id",
            "symbol",
            "alias_symbols",
            "security_type",
            "too_short",
            "exit_return_base",
            "exit_return_optimistic",
            "exit_return_pessimistic",
            "alive_at_end",
        ],
    )
    distributions = night_distributions(meta)
    eligible = night_eligible_ids(meta)
    require(ids.issubset(eligible), "H21–25 titres jamais admissibles")
    data = load_nights(eligible, meta, distributions)
    keys = data["ids"]
    days = data["days"]
    orders = {"H21": [(keys.get_loc("TSLA#0"),)] * len(days)}
    for code, group in published.groupby("hypothese"):
        blocks = {k: tuple(keys.get_indexer(rows.security_id)) for k, rows in group.groupby("mois")}
        orders[code] = [blocks.get(day, ()) for day in days.strftime("%Y-%m")]
        first = 0
        for day in blocks:
            offset = days.searchsorted(pd.Timestamp(day + "-01"))
            require(
                offset > first and data["eligible"][offset - 1, list(blocks[day])].all(), code + " admissibilité"
            )
            first = offset
    start = days.searchsorted(pd.Timestamp("2021-12-31"))
    for code, rows in dated.items():
        require(pd.DatetimeIndex(rows.date.unique()).equals(days[start:-1]), code + " couverture")
        orders[code] = (
            [()] * start + [tuple(keys.get_indexer(r.security_id)) for _, r in rows.groupby("date")] + [()]
        )
        require(
            all(data["eligible"][t - 1, list(orders[code][t])].all() for t in range(start, len(days) - 1)),
            code + " admissibilité veille",
        )
    return data, orders


def terminal_days(quotes):
    """Dernière ligne cotée par titre, pour vérifier la convention rétrospective publiée."""
    exists = np.isfinite(quotes)
    return np.where(exists.any(axis=0), len(quotes) - 1 - np.argmax(exists[::-1], axis=0), -1)


def nights_from_orders(panel, orders, key, tariff, scenario, *, bars=False):
    """Journal des lots prescrits. Les seuls ordres lus sont les listes publiées.

    Un lot est suivi par ses quantités, sa mise nette, son dividende et les deux
    alertes. Le produit d'une vente tardive au fixing du soir ne finance aucun
    achat de ce même fixing. Le compte du matin sert de référence à la série.
    """
    days = panel["days"]
    model = key in ("H24", "H25")
    first = days.searchsorted(pd.Timestamp("2022-01-03" if model else "2018-01-02"))
    slots = 1 if key == "H21" else 10
    buy_cost, sell_cost = {
        "plancher": (0, 3e-5),
        "central": (0.0001, 0.0001),
        "2pb": (0.0002, 0.0002),
        "5pb": (0.0005, 0.0005),
    }[tariff]
    evening = panel["bar_buy" if bars else "buy"]
    morning = panel["bar_sell" if bars else "sell"]
    amount = panel["cash"]
    refund = panel["exits"][:, scenario]
    last = np.maximum(terminal_days(evening), terminal_days(morning))
    account = np.zeros((len(days), 3))
    stats_count = Counter()
    cash = CAPITAL
    lots = {}
    discount = doubtful = expenses = 0.0
    forced = []
    issues = []
    events = []
    for t in range(first - 1 if model else 0, len(days)):
        # Ventes au matin ou, si l'ouverture manque, opérations différées.
        for j in list(lots):
            qty, basis, payout, alert, crossed = lots[j]
            alarm = alert or panel["alert"][t, j] or panel["jump"][t, j]
            unconfirmed = crossed or panel["doubt"][t, j]
            stats_count["doubt"] += int(unconfirmed and not crossed)
            payout += amount[t, j] * qty
            if t >= first:
                stats_count["dividends"] += int(amount[t, j] > 0)
            if np.isfinite(morning[t, j]):
                proceeds = qty * morning[t, j]
                fee = proceeds * sell_cost
                reference = basis * (1 - sell_cost)
                if t >= first:
                    stats_count["sold"] += 1
                    stats_count["open_bar"] += int(not panel["auction_open"][t, j])
                    for k in ("declined", "competing", "filtered"):
                        stats_count[k] += int(panel[k][t, j])
                    if panel["declined"][t, j] or panel["competing"][t, j]:
                        issues.append((t, j, qty * panel["units"][t, j], proceeds))
            elif t > last[j] and np.isfinite(refund[j]):
                proceeds = basis * (1 + refund[j])
                fee = 0.0
                reference = basis
                if t >= first:
                    forced.append(f"{panel['ids'][j]} ({days[t].date()})")
                    events.append((days[t], j, "retrait au premier matin absent", basis, refund[j], proceeds))
            else:
                lots[j] = (qty, basis, payout, alarm, unconfirmed)
                continue
            paid = proceeds - fee + payout
            cash += paid
            if t >= first:
                expenses += fee
            if alarm:
                discount += max(paid - reference, 0.0)
            if unconfirmed:
                doubtful += paid
            del lots[j]
        blocked = sum(v[1] for v in lots.values())
        requests = [j for j in orders[t] if j not in lots] if t < len(days) - 1 else []
        stake = min((cash + blocked) / slots, cash / len(requests)) if requests else 0.0
        for j in list(lots):
            if np.isfinite(evening[t, j]):
                qty, basis, payout, alarm, unconfirmed = lots.pop(j)
                fee = qty * evening[t, j] * sell_cost
                paid = qty * evening[t, j] - fee + payout
                if t >= first:
                    expenses += fee
                    stats_count["late"] += 1
                cash += paid
                if alarm:
                    discount += max(paid - basis * (1 - sell_cost), 0.0)
                if unconfirmed:
                    doubtful += paid
        total = cash + sum(v[1] for v in lots.values())
        account[t] = (total, total - discount, total - doubtful)
        if t == first - 1:
            stats_count["blocked_at_start"] = len(lots)
        for j in requests:
            require(j >= 0, key + " identifiant absent")
            if stake <= 0 or not np.isfinite(evening[t, j]):
                if t >= first - 1:
                    stats_count["unfilled"] += 1
                continue
            basis = stake / (1 + buy_cost)
            cash -= stake
            lots[j] = (basis / evening[t, j], basis, 0.0, panel["alert"][t, j], False)
            if t >= first - 1:
                expenses += stake - basis
                stats_count["fills"] += 1
                stats_count["close_bar"] += int(not panel["auction_close"][t, j])
        if t == first - 1:
            stats_count["initial_lots"] = len(lots)
        require(cash >= -1e-6 and np.isfinite(cash), key + " solde disponible")
    stats_count["fees"] = expenses * CAPITAL / account[first - 1, 0]
    ratio = CAPITAL / account[first - 1, 0]
    stats_count["withdrawal_values"] = [
        (day, j, k, base * ratio, rate, after * ratio) for day, j, k, base, rate, after in events
    ]
    stats_count["forced"] = forced
    stats_count["issues"] = [
        (t, j, q * CAPITAL / account[first - 1, 0], value * CAPITAL / account[first - 1, 0])
        for t, j, q, value in issues
    ]
    stats_count["remaining"] = len(lots)
    return account[first:] * CAPITAL / account[first - 1], stats_count


def kept_night_baskets(panel, orders, scenario, *, origin=None):
    """Suivre le panier conservé par quantités et réinvestir ses dividendes.

    Le budget des rééquilibrages est résolu en dollars par une racine scalaire.
    Les lignes gelées gardent leur quantité jusqu'au retour d'une clôture.
    """
    days = panel["days"]
    first = days.searchsorted(pd.Timestamp("2018-01-02"))
    evening, amount = panel["buy"], panel["cash"]
    slots = max(map(len, orders))
    rates = panel["exits"][:, scenario]
    last = terminal_days(evening)
    wealth = np.full(len(days), CAPITAL)
    cash = CAPITAL
    held = {}
    marks = {}
    pending = set()
    evening_fee = 0.0001
    fees = 0.0
    forced = []
    for t, chosen in enumerate(orders):
        for j in list(held):
            if np.isfinite(evening[t, j]):
                marks[j] = evening[t, j]
                held[j] *= 1 + amount[t, j] / marks[j]
            elif t > last[j] and np.isfinite(rates[j]):
                cash += held.pop(j) * marks[j] * (1 + rates[j])
                pending.discard(j)
                if t >= first:
                    forced.append(f"{panel['ids'][j]} ({days[t].date()})")
                continue
            if j in pending and np.isfinite(evening[t, j]):
                redeemed = held.pop(j) * marks[j]
                cash += redeemed * (1 - evening_fee)
                if t >= first:
                    fees += redeemed * evening_fee
                pending.remove(j)
        if t == 0 or set(chosen) != set(orders[t - 1]):
            frozen = {j for j in held if not np.isfinite(evening[t, j])}
            pending = frozen - set(chosen)
            old = {j: held[j] * marks[j] for j in held if j not in frozen}
            available = cash + sum(old.values())
            total = available + sum(held[j] * marks[j] for j in frozen)
            required = {j for j in chosen if np.isfinite(evening[t, j])}

            def commission(per_asset, old=old, required=required):
                return evening_fee * sum(
                    abs(old.get(j, 0) - (per_asset if j in required else 0.0)) for j in set(old) | required
                )

            target = total / slots
            if target * len(required) + commission(target) > available:
                target = brentq(
                    lambda p, names=required, cost=commission, budget=available: p * len(names) + cost(p) - budget,
                    0.0,
                    target,
                    xtol=1e-13,
                )
            charge = commission(target)
            cash = available - charge - target * len(required)
            if t >= first:
                fees += charge
            held = {j: held[j] for j in frozen}
            for j in required:
                held[j] = target / evening[t, j]
                marks[j] = evening[t, j]
        wealth[t] = cash + sum(qty * marks[j] for j, qty in held.items())
        if t == first - 1 and origin is not None:
            origin["lines"] = len(held)
        require(cash >= -1e-6 and np.isfinite(wealth[t]), "Panier de nuit à découvert")
    return wealth[first:] * CAPITAL / wealth[first - 1], fees * CAPITAL / wealth[first - 1], forced


def day_placebo(panel, orders):
    """Jambe de jour du panier acheté la veille, une place vide reste liquide."""
    sessions = panel["days"] >= pd.Timestamp("2018-01-02")
    slots = max(map(len, orders))
    daily = np.zeros(len(sessions))
    for t in np.flatnonzero(sessions):
        ix = list(orders[t - 1])
        ratio = panel["buy"][t, ix] / panel["sell"][t, ix]
        daily[t] = np.nansum(ratio * 0.9999 / 1.0001 - 1) / slots
    return daily[sessions]


def night_performance(curve, days, record, label):
    daily = curve / np.r_[CAPITAL, curve[:-1]] - 1
    annual = np.exp(np.log(curve[-1] / CAPITAL) * 365.25 / (days[-1] - days[0]).days) - 1
    same(
        [len(curve), curve[-1], annual, daily.std(ddof=1) * np.sqrt(252), drawdown(curve)],
        [record[k] for k in ("seances", "capital_final", "rendement_annuel", "volatilite_annuelle", "pire_chute")],
        label,
        1e-7,
    )


def inspect_opening_links(audit, panel, incident_by_key):
    """Diagnostics à quantités publiées reconstituées. Aucun autre compte calculé.

    L'écart est le produit de la vente comptabilisée moins celui de l'enchère
    écartée, après la seule commission de vente. Ne rien monétiser si l'identité
    du symbole ou sa correspondance avec le prix d'ouverture est douteuse.
    """
    affected = sorted({panel["ids"][j] for rows in incident_by_key.values() for _, j, _, _ in rows["issues"]})
    securities = table(NAMES, columns=["symbol", "alias_symbols", "security_id"])
    names = pd.concat(
        [
            securities[["symbol", "security_id"]],
            securities[["security_id", "alias_symbols"]]
            .explode("alias_symbols")
            .rename(columns={"alias_symbols": "symbol"}),
        ]
    )
    owners = names.drop_duplicates().groupby("symbol").size()
    data = table(
        AUCTIONS,
        columns=[
            "security_id",
            "symbol",
            "date",
            "open_price",
            "close_price",
            "bar_open",
            "bar_close",
            "matched",
            "n_matched",
        ],
        filters=[("security_id", "in", affected)],
    )
    dates(data.date)
    hits = data.groupby("security_id").matched.sum()
    disputed = data[data.security_id.eq("B#0")]
    require(
        len(disputed) == 2264
        and not disputed.matched.any()
        and ((disputed.bar_open / disputed.open_price - 1).abs().dropna() > 0.1).all(),
        "H23–25 identité du symbole B",
    )
    quote = data.set_index(["security_id", "date"])
    aliases = pd.concat(
        [
            table(
                AUCTION_LOTS / f"batch_{i:04d}.parquet",
                columns=["date", "symbol", "open_price", "close_price"],
                filters=[("symbol", "=", sym), ("date", "<=", pd.Timestamp(END))],
            )
            for i, sym in ((0, "ABC"), (41, "COR"))
        ]
    )
    dates(aliases.date)
    raw = aliases.set_index(["symbol", "date"])
    require(raw.index.is_unique, "H23 enchères concurrentes uniques par symbole")
    for key, stats_count in incident_by_key.items():
        deltas, excluded, competing = [], [], 0
        for t, j, qty, notional in stats_count["issues"]:
            security, day = panel["ids"][j], panel["days"][t]
            previous = quote.loc[(security, panel["days"][t - 1])]
            r = quote.loc[(security, day)]
            agreement = (
                previous.matched
                and previous.symbol == r.symbol
                and owners.at[r.symbol] == 1
                and abs(r.open_price / r.bar_open - 1) <= 0.02
            )
            gap = (r.bar_open / r.open_price - 1) * 1e4
            if r.n_matched > 1:
                require(
                    security == "COR#0" and r.symbol == "ABC" and agreement and r.matched,
                    "H23 continuité de l'alias ABC",
                )
                other = raw.loc[("COR", day)]
                require(abs(other.close_price / r.bar_close - 1) <= 0.02, "H23 second candidat")
                same(r.open_price, raw.loc[(previous.symbol, day), "open_price"], "H23 enchère ABC de la veille")
                same(notional, r.open_price * qty, "H23 prix retenu")
                delta = None
                reason = "Concurrence, même alias ABC que la veille"
                competing += 1
            else:
                require(
                    not r.matched and abs(r.close_price / r.bar_close - 1) > 0.02, "Rejet fondé sur la clôture"
                )
                same(notional, r.bar_open * qty, key + " montant de la vente")
                if agreement:
                    delta = (r.bar_open - r.open_price) * qty * 0.9999
                    deltas.append(delta)
                    reason = "Même symbole que la veille, ouverture cohérente"
                else:
                    require(security == "B#0" and hits.at[security] == 0, "Identité à revoir " + security)
                    reason = "Identité incompatible, montant non estimé"
                    delta = None
                    excluded.append(abs(gap))
            audit.night_incidents.append(
                {
                    "id": key[:3],
                    "variante": key,
                    "date": str(day.date()),
                    "security_id": security,
                    "symbole": r.symbol,
                    "symbole_veille": previous.symbol,
                    "rattache_veille": int(previous.matched),
                    "candidats": int(r.n_matched),
                    "ecart_barre_sur_enchere_pb": round(gap, 6),
                    "quantite_reconstituee": round(qty, 9),
                    "effet_direct_usd": None if delta is None else round(delta, 8),
                    "diagnostic": reason,
                }
            )
        summary = (
            f"{stats_count['declined']} {'rejet' if stats_count['declined'] == 1 else 'rejets'} "
            f"sur {quantity(stats_count['sold'])} ventes au matin, "
            f"{competing} rattachements concurrents. "
        )
        if deltas:
            summary += (
                f"Pour {len(deltas)} cas de même symbole à l’ouverture cohérente, différence directe "
                f"{sum(deltas):+.5f} $ et somme des écarts absolus {sum(map(abs, deltas)):.5f} $. "
            )
        if excluded:
            summary += (
                f"Identité de B incompatible sur {len(excluded)} rejets. Écarts absolus entre barre et "
                f"enchère de {min(excluded) / 100:.2f} à {max(excluded) / 100:.2f} %, médiane "
                f"{np.median(excluded) / 100:.2f} %. Aucun montant attribuable."
            )
        audit.evidence_row(key[:3], key + " · prix d’ouverture imputés", summary.strip(), AUCTIONS)


def verify_nights(audit, calendar):
    panel, orders = night_instructions()
    night_ages(audit, panel, orders)
    summaries = NIGHT / "summary_dividendes.json"
    frozen = document(summaries)
    listing = NIGHT / "baskets_top10_dividendes.csv"
    file = LAB / "falling_markets/daily_night_2018_2024.csv.gz"
    archived = table(file)
    days = dates(archived.date, "2018-01-01", ordered=True)
    require(calendar.index.equals(days) and panel["days"][-len(days) :].equals(days), "H21–25 séances")
    info = {}
    intraday = {}
    for key, label in (
        ("H21", "Tesla"),
        ("H22a", "Attention et actualités"),
        ("H22b", "Volatilité"),
        ("H23", "Persistance des nuits"),
    ):
        code = key[:3]
        sales = orders[key]
        summary = frozen["titres_seuls"]["TSLA"] if key == "H21" else frozen["hypotheses"][key]
        book = summary["portefeuille" if key == "H21" else "portefeuille_top10"]
        alone = {}
        for price in ("central", "plancher", "2pb", "5pb"):
            trail, report = nights_from_orders(panel, sales, key, price, 0)
            night_performance(trail[:, 0], days, book["nuit_seule"][price], key + " " + price)
            alone[price] = trail[:, 0]
            if price == "central":
                info[key] = report
                prudent = trail[-1, 1]
                same(prudent, book["nuit_seule_prudente"]["capital_final"], key + " prudence")
                same(trail[-1, 2], book["nuit_seule_si_ces_nuits_perdent_tout"], key + " doute")
                same(report["doubt"], book["nuits_a_ajustement_douteux"], key + " lots douteux")
                intraday[key + "_1"] = trail[-753:, 0] / trail[-754:-1, 0] - 1
            if price == "2pb":
                intraday[key + "_2"] = trail[-753:, 0] / trail[-754:-1, 0] - 1
        central = alone["central"]
        origin = {}
        held, kept_cost, exits = kept_night_baskets(panel, sales, 0, origin=origin)
        n = info[key]["initial_lots"]
        require(
            n == origin["lines"]
            and info[key]["blocked_at_start"] == 0
            and n == {"H21": 1, "H22a": 0, "H22b": 10, "H23": 10}[key],
            key + " positions de départ",
        )
        audit.evidence_row(
            code,
            key + " · dates de départ",
            f"Au 29 décembre 2017, {n} {'ligne conservée' if n == 1 else 'lignes conservées'} "
            f"et {n} {'achat' if n == 1 else 'achats'} pour la nuit. "
            "La base de la nuit précède les frais du soir. La conservation reprend la valeur de clôture.",
            listing if code != "H21" else AUCTIONS,
        )
        night_performance(held, days, book["panier_conserve"], key + " conservation")
        same(central, equity(archived[key]), key + " capital de nuit")
        same(held, equity(archived[key + "_basket"]), key + " capital de la conservation")
        t, p = daily_mean_test(
            archived[key] - archived[key + "_basket"],
            book["nuit_moins_panier_par_seance"],
            key + " nuit moins panier",
        )
        for designation, values in (("nuit seule", central), ("conservation", held)):
            audit.account(
                code,
                file,
                name=f"{label} · {designation}",
                calendar=days,
                values=values,
                level="journal",
                original=AUCTIONS if code == "H21" else listing,
            )
        counter = equity(day_placebo(panel, sales))
        night_performance(counter, days, book["jour_seul_placebo"], key + " placebo")
        endings = {
            "frais planchers": alone["plancher"][-1],
            "2 pb par côté": alone["2pb"][-1],
            "5 pb par côté": alone["5pb"][-1],
            "jour seul": counter[-1],
            "mesure prudente": prudent,
        }
        if code != "H21":
            for j, case in ((1, "optimistes"), (2, "pessimistes")):
                end = nights_from_orders(panel, sales, key, "central", j)[0][-1, 0]
                alternative = kept_night_baskets(panel, sales, j)[0][-1]
                record = book["sorties_" + case]
                same([end, alternative], [record["nuit_seule"], record["panier_conserve"]], key + " " + case)
                if j == 2:
                    endings["sorties pessimistes"] = end
                    endings["conservation, sorties pessimistes"] = alternative
            by_bar = nights_from_orders(panel, sales, key, "central", 0, bars=True)[0][-1, 0]
            same(by_bar, summary["nuit_seule_aux_prix_des_barres"], key + " prix des barres")
        for designation, value in endings.items():
            audit.account(
                code,
                summaries,
                name=f"{label} · {designation}",
                start="2018-01",
                final=value,
                level="journal",
                original=AUCTIONS if code == "H21" else listing,
            )
        record_night_fills(audit, key, info[key], label)
        execution_events(audit, code, key + " nuit", panel["ids"], info[key]["withdrawal_values"], NAMES)
        audit.evidence_row(
            code,
            key + " · compte conservé",
            f"Frais {usd(kept_cost)} sur les rééquilibrages dans la fenêtre. Retraits {len(exits)}. "
            f"Nuit moins panier, t = {t:.6f}, p = {p:.7f}.",
            listing if code != "H21" else AUCTIONS,
        )
    audit.card(
        "H21",
        "journal",
        "1 761 ventes le matin. TSLA de nuit 77 328,02 $, conservation 194 527,94 $. Frais et cinq mesures secondaires contrôlés.",
        "Compte renormalisé début 2018 sur une position existante. Le prix imputé le 18 décembre 2020 utilise un contrôle de clôture postérieur.",
        AUCTIONS,
    )
    audit.card(
        "H22",
        "journal",
        "Attention et volatilité, 17 344 et 17 348 achats. Comptes de nuit 17 047,19 $ et 7 216,85 $. Les paniers conservés valent 8 633,22 $ et 2 664,62 $.",
        "Les deux tests d’existence échouent. Prix de repli parfois choisis après clôture, retraits forfaitaires et frais très sensibles à la rotation.",
        listing,
    )
    audit.card(
        "H23",
        "journal",
        "17 510 achats, dix retraits. 26 126,08 $ de nuit et 21 575,20 $ en conservation. À 2 pb par côté la nuit finit à 18 408,94 $.",
        "Historique déjà étudié. Symbole B incompatible sur 43 ventes. Le test des quintiles et l’écart de rentabilité entre comptes mesurent deux effets distincts.",
        listing,
    )
    for code, reference, label, other in (
        ("H24", "H23", "Nuits classées par modèle", "Persistance H23"),
        ("H25", "H24", "Nuits et actualités", "Modèle H24"),
    ):
        folder = REMAIN / code
        selections = folder / "selections.csv.gz"
        archive = folder / "daily.csv"
        series = table(archive)
        summary = document(folder / "summary.json")
        training = document(folder / "training.json")
        d = dates(series.date, "2022-01-01", ordered=True)
        require(
            len(d) == 753
            and d.equals(days[-753:])
            and summary["sessions"] == len(d)
            and summary["comparator"] == reference
            and training["last_target"] == "2021-12-31"
            and training["decision_cutoff"] == "previous session close",
            code + " chronologie",
        )
        orders_model = orders[code]
        paired = [
            panel["auction_close"][t, j] and panel["auction_open"][t + 1, j]
            for t, order in enumerate(orders_model)
            for j in order
        ]
        require(
            len(paired) == 7530 and panel["eligible"][-755:-2].sum() == training["scored_stock_days"],
            code + " éligibilité et nombre de décisions",
        )
        same(np.mean(paired), summary["at_both_auctions"], code + " couverture")
        totals = {}
        for unit, price in ((1, "central"), (2, "2pb")):
            trail, report = nights_from_orders(panel, orders_model, code, price, 0)
            if code == "H24":
                companion, _ = nights_from_orders(panel, orders["H23"], code, price, 0)
                same(equity(intraday["H23_" + str(unit)]), companion[:, 0], "H24 départ H23 en espèces")
            if unit == 1:
                info[code] = report
            intraday[code + f"_{unit}"] = trail[:, 0] / np.r_[CAPITAL, trail[:-1, 0]] - 1
            for key, description in ((code, label), (reference, other)):
                col = key + f"_{unit}"
                same(intraday[col], series[col], code + " " + col)
                amount = equity(intraday[col])
                same(amount[-1], summary["capital"][col], code + " solde " + col)
                totals[col] = amount[-1]
                audit.account(
                    code,
                    archive,
                    name=f"{description} · {unit} pb",
                    calendar=d,
                    values=amount,
                    level="journal",
                    original=listing if key == "H23" else REMAIN / key / "selections.csv.gz",
                )
        t, p = daily_mean_test(
            series[code + "_1"] - series[reference + "_1"], summary["mean_paired"], code + " appariement"
        )
        require(
            summary["passed"] == (totals[code + "_1"] > totals[reference + "_1"]), code + " condition de passage"
        )
        record_night_fills(audit, code, info[code], label)
        execution_events(audit, code, code + " nuit", panel["ids"], info[code]["withdrawal_values"], NAMES)
        audit.evidence_row(
            code,
            "Décisions du soir",
            f"Du 31 décembre 2021 au 30 décembre 2024. {sum(paired)} doubles enchères sur 7 530 ordres. "
            f"Test apparié face à {reference}, t = {t:.6f} et p = {p:.7f}.",
            selections,
        )
        audit.card(
            code,
            "journal",
            f"753 nuits, 7 530 titres demandés. À 1 pb, {usd(totals[code + '_1'])} face à {usd(totals[reference + '_1'])} pour {reference}. "
            f"À 2 pb, {usd(totals[code + '_2'])}.",
            (
                "Le gain face à H23 reste incertain, p = 0,6403. Neuf replis liés au symbole B. Modèle relu sans réapprentissage."
                if code == "H24"
                else "Apport des actualités non établi, p = 0,1774 face à H24. Dix replis liés au symbole B. Classement de KSS sensible à l’arrondi."
            ),
            selections,
        )
    inspect_opening_links(audit, panel, info)
    night_cross_section(audit, calendar, panel, orders, frozen)
    review_night_scores(audit, calendar, panel)


def record_night_fills(audit, key, events, label):
    require(
        events["fills"] == events["sold"] + events["late"] + len(events["forced"]) and events["remaining"] == 0,
        key + " conservation des quantités",
    )
    audit.evidence_row(
        key[:3],
        label + " · compte de nuit",
        f"Achats {events['fills']}, ordres non exécutés {events['unfilled']}. "
        f"Replis sur barres du soir {events['close_bar']}, du matin {events['open_bar']}. "
        f"Lots avec dividende {events['dividends']}, frais cumulés {usd(events['fees'])}.",
        AUCTIONS,
    )
    if events["forced"]:
        audit.evidence_row(key[:3], label + " · retraits présumés", ", ".join(events["forced"]) + ".", NAMES)


def pct_ranks(x):
    count = np.isfinite(x).sum()
    return stats.rankdata(x, nan_policy="omit") / count if count else np.full(len(x), np.nan)


def press_counts(calendar, days, labels):
    articles = table(NEWS / "news_scored.parquet", columns=["id", "available_at", "created_at", "updated_at"])
    links = table(NEWS / "news_links.parquet", columns=["id", "security_id", "conflict"])
    moments = dates(articles.available_at, "2018-01-01")
    require(
        articles.id.is_unique and (articles.available_at >= articles.created_at).all(),
        "H22a horodatage des annonces",
    )
    articles["session"] = calendar.close.searchsorted(moments, side="left")
    articles = articles[articles.session.lt(len(calendar))]
    links = links[~links.conflict & links.security_id.isin(labels)].drop_duplicates(["security_id", "id"])
    tagged = links.merge(articles[["id", "session"]], on="id", validate="many_to_one")
    counts = np.zeros((len(days), len(labels)))
    offset = len(days) - len(calendar)
    counts[:offset] = np.nan
    i, j = tagged.session.to_numpy() + offset, labels.get_indexer(tagged.security_id)
    np.add.at(counts, (i, j), 1.0)
    return counts


def frozen_trees(code, training):
    """Nœuds C contigus de trois modèles figés. Aucun chargement de code objet."""
    location, expected = {
        "H17": (20944, "f1c93278ad2d0c2a67088b841225dff0d922e92bde7a661e93fd4be5525f21e0"),
        "H24": (19024, "0e935c93d031c6f34c9c48543156aa7ade6a56092bb4e06a651144f5c48302bf"),
        "H25": (21968, "798bbec0178ece6a7bfa0d7174fd96ad57e6a6326dcebf4d17fceb2ef9de7581"),
    }[code]
    base = ROOT / "data/remaining/monthly" if code == "H17" else NIGHT_MODELS
    archive = source(base / f"{code}.joblib").read_bytes()
    require(
        hashlib.sha256(archive).hexdigest() == expected == training.get("sha256", training.get("model_sha256")),
        code + " empreinte inconnue",
    )
    # La structure de chaque fichier est immuable tant que son empreinte est exacte.
    # 29 nœuds de 56 octets par arbre, deux tableaux de catégories vides entre arbres.
    layout = np.dtype(
        [
            ("value", "<f8"),
            ("count", "<u4"),
            ("feature", "<i8"),
            ("split", "<f8"),
            ("left_nan", "u1"),
            ("left", "<u4"),
            ("right", "<u4"),
            ("gain", "<f8"),
            ("depth", "<u4"),
            ("leaf", "u1"),
            ("bin", "u1"),
            ("cat", "u1"),
            ("bits", "<u4"),
        ]
    )
    start = np.frombuffer(archive, dtype="<f8", count=1, offset=location)[0]
    count = 200 if code == "H17" else 100
    positions = [location + 480] + [location + 480 + 1856 + i * 1808 for i in range(count - 1)]
    forest = np.stack([np.frombuffer(archive, dtype=layout, count=29, offset=i) for i in positions])
    ntrain = training.get("training_stock_days", training.get("train_samples"))
    require(
        (forest["count"][:, 0] == ntrain).all()
        and (forest["leaf"].sum(axis=1) == 15).all()
        and not forest["cat"].any()
        and forest["feature"].min() >= 0
        and forest["feature"].max() < len(training["features"]),
        code + " structure des arbres",
    )
    branch = forest["leaf"] == 0
    r, c = np.where(branch)
    left, right = forest["left"][r, c], forest["right"][r, c]
    require(
        ((c < left) & (left < 29) & (c < right) & (right < 29)).all()
        and (forest["count"][r, c] == forest["count"][r, left] + forest["count"][r, right]).all(),
        code + " ordre et effectif des enfants",
    )
    return start, forest


def collect_model_scores(start, forest, inputs):
    """Parcourir chaque arbre manuellement et sommer les valeurs des feuilles."""
    output = np.full(inputs.shape[1], start, dtype="float64")
    all_rows = np.arange(len(output))
    for tree in forest:
        todo = [(0, all_rows)]
        while todo:
            i, rows = todo.pop()
            node = tree[i]
            if node["leaf"]:
                output[rows] += node["value"]
                continue
            # Les entrées étaient arrondies en flottants de 32 bits avant
            # comparaison avec les seuils en double précision du modèle.
            x = inputs[node["feature"], rows].astype("float64")
            goes_left = np.where(np.isnan(x), bool(node["left_nan"]), x <= node["split"])
            if goes_left.any():
                todo.append((node["left"], rows[goes_left]))
            if not goes_left.all():
                todo.append((node["right"], rows[~goes_left]))
    return output


def posts_for_night(calendar, through):
    """Projection exclusive des heures nécessaires à la variable propre à Tesla."""
    lower = pd.Timestamp("2021-12-29 21:00", tz="UTC")
    upper = pd.Timestamp("2024-12-27 21:00", tz="UTC")
    require(
        calendar.close.iloc[calendar.index.get_loc(through[0]) - 1] == lower
        and calendar.close.at[through[-1]] == upper,
        "H25 seule fenêtre nécessaire",
    )
    col = ds.field("ts_utc")
    stamps = (
        ds.dataset(source(MUSK_TIMES))
        .to_table(columns=["ts_utc"], filter=(col > lower) & (col <= upper))
        .to_pandas()
    )
    require(stamps.columns.tolist() == ["ts_utc"], "H25 projection de la seule heure")
    events = dates(stamps.ts_utc, "2021-12-29", "2024-12-27")
    require(events.min() > lower and events.max() <= upper, "H25 fenêtre des messages")
    filtered_hash[MUSK_TIMES] = hashlib.sha256(
        stamps.to_csv(index=False, lineterminator="\n").encode()
    ).hexdigest()
    i = calendar.close.searchsorted(events)
    return pd.Series(np.bincount(i, minlength=len(calendar)), index=calendar.index).loc[through].to_numpy()


def news_for_night(calendar, days, labels):
    """H25 compte les articles même sans score, contrairement à H22a."""
    linked = table(NEWS / "news_links.parquet", columns=["id", "security_id", "conflict"])
    linked = linked.loc[
        ~linked.conflict & linked.security_id.isin(labels), ["id", "security_id"]
    ].drop_duplicates()
    counts = np.zeros((len(days), len(labels)))
    scores = np.full_like(counts, np.nan)
    begin = calendar.index.get_loc(days[0])
    require(calendar.index[begin : begin + len(days)].equals(days), "H25 calendrier des dépêches")
    for tab in ("news_articles", "news_scored"):
        columns = ["id", "available_at"] + (["score"] if tab == "news_scored" else [])
        news = table(NEWS / f"{tab}.parquet", columns=columns)
        dates(news.available_at, "2018-01-01")
        news["day"] = calendar.close.searchsorted(news.available_at) - begin
        news = news[news.day.ge(0) & news.day.lt(len(days))]
        events = linked.merge(news, on="id", validate="many_to_one")
        if tab == "news_articles":
            np.add.at(counts, (events.day.to_numpy(), labels.get_indexer(events.security_id)), 1.0)
        else:
            means = events.groupby(["day", "security_id"]).score.mean().reset_index()
            scores[means.day.to_numpy(), labels.get_indexer(means.security_id)] = means.score
    return np.log1p(counts), scores


def review_night_scores(audit, calendar, panel):
    """Reprendre les scores H24 et H25 à paramètres publiés, sans aucun apprentissage."""
    days, labels = panel["days"], panel["ids"]
    first = days.get_loc("2021-12-31")
    evening, morning, cash = panel["buy"], panel["sell"], panel["cash"]
    logs = np.full_like(evening, np.nan)
    logs[1:] = np.log1p((morning[1:] + cash[1:]) / evening[:-1] - 1)
    logs[panel["jump"]] = np.nan
    archived_overnight = np.log1p(panel["book_night"])
    archived_day = np.log1p(panel["book_day"])
    matching_cells(archived_overnight, logs, "H24–25 unité de nuit")
    matching_cells(archived_day, np.log1p(evening / morning - 1), "H24–25 unité de séance")
    target_ok = panel["eligible"][: first - 1] & np.isfinite(logs[2 : first + 1])
    # La moyenne des rangs fractionnels sur une séance de n titres vaut (n+1)/(2n).
    ntrain = int(target_ok.sum())
    base = 0.5 + 0.5 * target_ok.any(axis=1).sum() / ntrain
    session, column = np.nonzero(panel["eligible"][first - 1 : -2])
    lag = (session + first - 1, column)
    data = np.full((11, len(session)), np.nan, dtype="float32")
    for shift, signals in ((0, archived_overnight), (3, archived_day)):
        data[shift] = signals[lag]
        for inc, n in enumerate([5, 20], start=1):
            data[shift + inc] = pd.DataFrame(signals).rolling(n).sum().to_numpy()[lag]
    data[6] = pd.DataFrame(archived_overnight).rolling(20, min_periods=10).std().to_numpy()[lag]
    data[7] = np.log1p(panel["liquidity"][lag])
    inputs = days[first - 1 : -2]
    dates_of_choice = days[first:-1]
    require((inputs < dates_of_choice).all() and len(inputs) == 753, "H24–25 dates des observations")
    for j, f in enumerate(news_for_night(calendar, inputs, labels), start=8):
        data[j] = f[session, column]
    musk = posts_for_night(calendar, inputs)
    tesla = labels[column].str.startswith("TSLA#")
    data[10, tesla] = musk[session[tesla]]
    positive = logs[lag] > 0
    moved = positive != (data[0] > 0)
    require(np.max(np.abs(logs[lag][moved])) < 1e-12, "H24–25 proximité du seuil zéro")
    kss = np.flatnonzero((dates_of_choice[session] == pd.Timestamp("2023-06-07")) & (labels[column] == "KSS#0"))
    require(len(kss) == 1 and moved[kss[0]], "H25 seuil de KSS")
    audit.evidence_row(
        "H25",
        "Arrondis aux seuils des arbres",
        f"Sur {quantity(len(session))} observations, {moved.sum()} changent de côté du seuil zéro selon "
        "l’unité comptable du rendement de la dernière nuit. Le classement du 7 juin 2023 "
        "est sensible à cet arrondi sur KSS. La relecture reprend l’unité d’origine.",
        PRICES,
    )
    for code in ("H24", "H25"):
        receipt = document(REMAIN / code / "training.json")
        initial, forest = frozen_trees(code, receipt)
        same(initial, base, code + " moyenne des rangs initiaux", tol=1e-13)
        require(
            ntrain == receipt["training_stock_days"]
            and len(session) == receipt["scored_stock_days"]
            and str(days[first].date()) == receipt["last_target"],
            code + " périodes d’apprentissage et d’épreuve",
        )
        scores = collect_model_scores(initial, forest, data[: len(receipt["features"])])
        target = table(REMAIN / code / "selections.csv.gz")
        order = np.lexsort((column, -scores, session))
        origin = np.flatnonzero(np.r_[True, np.diff(session[order]) != 0])
        require(
            len(origin) == len(inputs) and np.diff(np.r_[origin, len(scores)]).min() > 10, code + " classement"
        )
        chosen = order[origin[:, None] + np.arange(10)].ravel()
        require(
            np.array_equal(labels[column[chosen]], target.security_id)
            and np.array_equal(dates_of_choice[session[chosen]], pd.to_datetime(target.date)),
            code + " ordre des dix premiers",
        )
        same(scores[chosen], target.score, code + " scores des 7 530 lignes", tol=1e-13)
        gap = scores[order[origin + 9]] - scores[order[origin + 10]]
        ties = int(np.sum(gap == 0))
        audit.evidence_row(
            code,
            "Modèle figé et classements",
            f"{quantity(ntrain)} observations initiales et {quantity(len(session))} scores des 100 arbres. "
            f"Départage par identifiant entre les rangs dix et onze sur {ties} "
            f"{'séance' if ties == 1 else 'séances'}. "
            f"Écart absolu maximal sur les scores publiés {np.max(abs(scores[chosen] - target.score)):.2e}.",
            NIGHT_MODELS / f"{code}.joblib",
        )


def recheck_halves(series, days, stats_by_time, title):
    assignments = {
        "tout": np.ones(len(days), bool),
        "jusqu_a_2019": days.year < 2020,
        "2020_2024": days.year >= 2020,
        **{str(y): days.year == y for y in range(2016, 2025)},
    }
    for key, mask in assignments.items():
        obs = stats_by_time.get(key, stats_by_time["par_annee"].get(key))
        part = series[mask & np.isfinite(series)]
        require(len(part) == obs["n"], f"{title} nombre {key}")
        if len(part):
            daily_mean_test(part, obs, f"{title} {key}")


def exact_night_verdict(summary, base, conservative, advantage, prudent):
    """Les critères publiés distinguent le test des quintiles du compte de dix titres."""

    def passes(distribution):
        return distribution["tout"]["t"] >= 2 and all(
            distribution[k]["moyenne_pb"] > 0 for k in ("jusqu_a_2019", "2020_2024")
        )

    book = summary["portefeuille"] if "portefeuille" in summary else summary["portefeuille_top10"]
    threshold = min(advantage, prudent) >= 4
    existence = passes(base) and passes(conservative)
    beats = (
        min(
            book["nuit_seule"]["central"]["capital_final"],
            book["nuit_seule_prudente"]["capital_final"],
            book["nuit_seule_si_ces_nuits_perdent_tout"],
        )
        > book["panier_conserve"]["capital_final"]
    )
    enough = book["nuits_a_ajustement_douteux"] <= 5
    require(
        summary["verdict"]
        == {
            "existence": existence,
            "seuil_de_4_pb": threshold,
            "bat_le_panier_conserve": beats,
            "donnees_suffisantes": enough,
            "passe_en_validation": existence and threshold and beats and enough,
        },
        "Critères initiaux de nuit",
    )


def night_cross_section(audit, calendar, panel, orders, frozen):
    days, labels = panel["days"], panel["ids"]
    evening, morning, cash = panel["buy"], panel["sell"], panel["cash"]
    prev = np.roll(evening, 1, axis=0)
    prev[0] = np.nan
    overnight = (morning + cash) / prev - 1.0
    day = evening / morning - 1.0
    alerts = panel["alert"] | np.roll(panel["alert"], 1, axis=0) | panel["jump"]
    returns = np.where(panel["jump"], np.nan, (evening + cash) / prev - 1.0)
    logs = np.where(panel["jump"], np.nan, np.log1p(overnight))
    overnight[panel["doubt"]] = np.nan
    spread = overnight - day
    safe = np.where(alerts, np.nan, spread)
    tesla = labels.get_loc("TSLA#0")
    documented = frozen["titres_seuls"]["TSLA"]
    for field, arr in (("nuit", overnight), ("jour", day), ("nuit_moins_jour", spread)):
        recheck_halves(arr[:, tesla], days, documented[field], "H21 " + field)
    unflagged = safe[:, tesla]
    conservative = {}
    for key, mask in [
        ("tout", np.full(len(days), True)),
        ("jusqu_a_2019", days.year < 2020),
        ("2020_2024", days.year >= 2020),
    ]:
        x = unflagged[mask & np.isfinite(unflagged)]
        corrected_t = x.sum() / np.sqrt((np.convolve(x - x.mean(), np.ones(6)) ** 2).sum() / 6)
        conservative[key] = {"t": corrected_t, "moyenne_pb": 1e4 * x.mean()}
    exact_night_verdict(
        documented,
        documented["nuit_moins_jour"],
        conservative,
        1e4 * np.nanmean(spread[:, tesla]),
        1e4 * np.nanmean(unflagged),
    )
    audit.evidence_row(
        "H21",
        "Test de conception 2016–2024",
        f"Écart nuit moins jour, t = {documented['nuit_moins_jour']['tout']['t']:.7f} "
        "sur 2 263 observations. Les deux sous-périodes et chaque année concordent.",
        AUCTIONS,
    )
    news = press_counts(calendar, days, labels)
    starts = np.flatnonzero(~days.to_period("M").duplicated())
    # Les signaux de formation de fin de mois s'appliquent aux clôtures du mois suivant.
    per_key = {}
    for key in ("H22a", "H22b", "H23"):
        per_key[key] = {"metrics": np.full((len(days), 6), np.nan), "excluded": np.zeros((2, 2), int)}
    for k, start in enumerate(starts[1:], start=1):
        next_start = starts[k + 1] if k + 1 < len(starts) else len(days)
        valid = panel["eligible"][start - 1]
        monthly = returns[max(start - 60, 0) : start]
        volatility = np.full(len(labels), np.nan)
        usable = (np.isfinite(monthly).sum(axis=0) >= 40) & valid
        volatility[usable] = np.nanstd(monthly[:, usable], axis=0, ddof=1)
        intensity = news[max(0, start - 20) : start].sum(axis=0)
        intensity[~valid] = np.nan
        memory = logs[max(0, start - 20) : start]
        trend = np.nansum(memory, axis=0)
        trend[~valid | (np.isfinite(memory).sum(axis=0) < 15)] = np.nan
        attention = (pct_ranks(volatility) + pct_ranks(intensity)) * 0.5
        for key, score in (("H22a", attention), ("H22b", volatility), ("H23", trend)):
            numeric = np.flatnonzero(np.isfinite(score))
            best = numeric[np.argsort(-score[numeric], kind="stable")[:10]]
            require(set(best) == set(orders[key][start]), key + " sélection " + str(days[start].date()))
            if not len(numeric):
                continue
            rank = pct_ranks(score)
            period = slice(start + 1, min(next_start + 1, len(days)))
            part = per_key[key]
            legs = []
            for group, which in enumerate((rank > 0.8, rank <= 0.2)):
                values = spread[period, :][:, which]
                part["excluded"][group] += [
                    np.isnan(values).sum(),
                    (np.isfinite(values) & alerts[period, :][:, which]).sum(),
                ]
                cols = [np.nanmean(arr[period, :][:, which], axis=1) for arr in (spread, safe, overnight, day)]
                legs.append(np.column_stack(cols))
            part["metrics"][period, :4] = legs[0] - legs[1]
            part["metrics"][period, 4:] = legs[0][:, :2]
    all_p = []
    for key, record in per_key.items():
        summary = frozen["hypotheses"][key]
        for j, field in enumerate(
            (
                "ecart_haut_moins_bas",
                "ecart_mesure_prudente",
                "ecart_nuit_seule",
                "ecart_jour_seul",
                "nuit_moins_jour_du_quintile_haut",
            )
        ):
            recheck_halves(record["metrics"][:, j], days, summary[field], key + " " + field)
        valid = record["metrics"][:, 5]
        daily_mean_test(
            valid[np.isfinite(valid)],
            summary["nuit_moins_jour_du_quintile_haut_prudente"],
            key + " quintile supérieur prudent",
        )
        for j, field in enumerate(("seances_titres_hors_test", "seances_titres_touchant_une_alerte")):
            same(record["excluded"][:, j], [summary[field][k] for k in ("haut", "bas")], key + " " + field)
        result = summary["ecart_haut_moins_bas"]
        exact_night_verdict(
            summary,
            result,
            summary["ecart_mesure_prudente"],
            1e4 * np.nanmean(record["metrics"][:, 4]),
            1e4 * np.nanmean(valid),
        )
        all_p.append((result["tout"]["p"], result["p_holm"]))
        audit.evidence_row(
            key[:3],
            key + " · classement et quintiles",
            f"Listes mensuelles exactes. {result['tout']['n']} observations en conception, "
            f"t = {result['tout']['t']:.7f}, p = {result['tout']['p']:.8f}, Holm = {result['p_holm']:.8f}. "
            "Les tests des deux sous-périodes et des années sont retrouvés.",
            NIGHT / "baskets_top10_dividendes.csv",
        )
    same(holm([p for p, _ in all_p]), [c for _, c in all_p], "H22–23 Holm")


def document_universe(calendar):
    """Réassembler l'éligibilité des paires archivées et leurs étiquettes à cinq séances."""
    dataset = table(
        DOC_CACHE,
        columns=[
            "id",
            "cik",
            "security_id",
            "accession",
            "doc_hash",
            "source_batch",
            "doc_length",
            "passage_kind",
            "passage_start",
            "passage_end",
            "created_at",
            "updated_at",
            "sec_at",
            "available",
            "wire_at",
            "quarter",
        ],
    )
    require(
        len(dataset) == 48594
        and dataset.doc_length.between(500, 499999).all()
        and (
            dataset.passage_start.ge(0)
            & dataset.passage_start.lt(dataset.passage_end)
            & dataset.passage_end.le(dataset.doc_length)
        ).all(),
        "H26 pièces et extraits",
    )
    for item in ["id", "doc_hash", "accession"]:
        require(dataset[item].is_unique, "H26 réutilisation de " + item)
    for field in ("available", "sec_at", "wire_at", "created_at", "updated_at"):
        dates(dataset[field], "2018-01-01")
    require(
        (dataset.wire_at == dataset[["created_at", "updated_at"]].max(axis=1)).all()
        and (dataset.available == dataset[["wire_at", "sec_at"]].max(axis=1)).all()
        and ((dataset.wire_at - dataset.sec_at).abs() <= pd.Timedelta(days=1)).all()
        and dataset.groupby("cik").available.diff().min() >= pd.Timedelta(days=45)
        and dataset.groupby(["cik", "quarter"]).available.diff().min() >= pd.Timedelta(days=245),
        "H26 date d'information et intervalles minimaux",
    )
    positions = calendar.open.searchsorted(dataset.available + pd.Timedelta(minutes=15))
    require(positions.min() > 0 and positions.max() + 5 < len(calendar), "H26 borne de calendrier")
    for lag, name in ((-1, "prev"), (0, "entry_day"), (5, "end_day")):
        dataset[name] = calendar.index.take(positions + lag)

    def stage(date):
        return np.select([date.dt.year <= 2021, date.dt.year == 2022], ["train", "calibration"], default="test")

    dataset["split"] = stage(dataset.entry_day)
    outside = stage(dataset.end_day) != dataset.split
    labels = ["base", "pessimistic", "optimistic"]
    metadata = table(
        NAMES,
        columns=[
            "security_id",
            "last_trade",
            "alive_at_end",
            "cik",
            "security_type",
            *["exit_return_" + k for k in labels],
        ],
    )
    dataset = dataset.merge(metadata, on=["security_id", "cik"], how="left", validate="m:1")
    require(dataset.security_type.isin(["adr", "common"]).all(), "H26 identité et type")
    dataset["last_day"] = dataset.last_trade.dt.tz_convert("America/New_York").dt.tz_localize(None).dt.normalize()
    keys = sorted(set(dataset.security_id) | {"SPY#0"})
    quotes = table(
        PRICES,
        filters=[
            ("security_id", "in", keys),
            ("ts_utc", ">=", pd.Timestamp("2017-01-01", tz="UTC")),
            ("ts_utc", "<", pd.Timestamp("2025-01-01", tz="UTC")),
        ],
        columns=["security_id", "ts_utc", "open", "close", "adj_close", "traded", "volume", "suspect_print"],
    )
    dates(quotes.ts_utc, "2017-01-01")
    quotes["day"] = quotes.pop("ts_utc").dt.tz_convert("America/New_York").dt.tz_localize(None).dt.normalize()
    quotes = quotes.set_index(["security_id", "day"])
    require(quotes.index.is_unique, "H26 doublon de prix")

    def points(field, prices=quotes):
        idx = pd.MultiIndex.from_arrays([dataset.security_id, dataset[field]])
        return prices.reindex(idx).reset_index(drop=True)

    def valid(frame):
        return frame.traded.eq(True) & frame.suspect_print.eq(False) & frame.close.gt(0) & frame.volume.gt(0)

    def open_price(frame):
        return (frame.open * (frame.adj_close / frame.close)).where(
            valid(frame) & frame.open.gt(0) & frame.adj_close.gt(0)
        )

    prior = points("prev")
    start = open_price(points("entry_day"))
    end = open_price(points("end_day"))
    last = points("last_day")
    final = last.adj_close.where(valid(last) & last.adj_close.gt(0))
    liquid = valid(prior) & prior.close.ge(5) & (prior.close * prior.volume).ge(1e6)
    impute = (
        ~dataset.alive_at_end
        & end.isna()
        & dataset.last_day.ge(dataset.entry_day)
        & dataset.last_day.lt(dataset.end_day)
        & final.notna()
        & dataset.exit_return_base.ge(-1)
    )
    dataset["exit_imputed"] = impute
    for name in labels:
        last_cost = final * (1 + dataset["exit_return_" + name])
        dataset["ret_" + name] = end.where(~impute, last_cost) / start - 1
    spy = quotes.loc["SPY#0"].sort_index()
    del points, quotes
    require(calendar.index.isin(spy.index).all(), "H26 SPY complet")
    spy_adjusted = spy.adj_close.where(valid(spy))
    spy_start = open_price(spy)
    moving = spy_adjusted.rolling(200).mean()
    dataset["prior_weak_spy"] = dataset.prev.map(spy_adjusted.lt(moving).where(moving.notna()))
    dataset["spy_return"] = dataset.end_day.map(spy_start) / dataset.entry_day.map(spy_start) - 1
    dataset["status"] = np.select(
        [
            outside,
            ~liquid,
            start.isna(),
            dataset.ret_base.isna(),
            dataset.spy_return.isna(),
            dataset.prior_weak_spy.isna(),
        ],
        ["boundary", "prior_liquidity", "no_open", "unresolved_exit", "no_spy_open", "no_spy_history"],
        "scored",
    )
    year = dataset.available.dt.tz_convert("America/New_York").dt.year
    coverage = table(COMMUNIQUES / "coverage.csv").set_index(["year", "status"])
    groups = dataset.groupby([year, "status"])
    require(set(groups.groups) == set(coverage.index), "H26 familles de cas")
    for key, bucket in groups:
        same(
            [len(bucket), bucket.cik.nunique(), int((~bucket.alive_at_end).sum())],
            coverage.loc[key, ["n", "issuers", "gone"]],
            "H26 couverture " + str(key),
        )
    return dataset[dataset.status.eq("scored")]


def binary_scores(y, p):
    """Brier, entropie et aire ROC par rang moyen, avec gestion des ex æquo."""
    y = np.asarray(y, bool)
    p = np.asarray(p, float)
    n = len(y)
    require(n > 0 and np.all((p > 0) & (p < 1)), "H26 probabilités")
    positives = int(y.sum())
    auc = np.nan
    if 0 < positives < n:
        u = stats.rankdata(p)[y].sum() - positives * (positives + 1) / 2
        auc = u / (positives * (n - positives))
    return {
        "n": n,
        "drop_rate": positives / n,
        "mean_probability": p.mean(),
        "brier": np.mean((p - y) ** 2),
        "log_loss": -np.mean(np.log(np.where(y, p, 1 - p))),
        "auc": auc,
        "accuracy": np.mean((p >= 0.5) == y),
    }


def document_bootstrap(records, names):
    """Blocs de deux mois. Compter les présences de chaque mois dans les 9 999 tirages publiés."""
    truth = records.ret_base.lt(0).to_numpy(float)
    probs = records[names].to_numpy()
    errors = (probs - truth[:, None]) ** 2
    delta = errors[:, [-1]] - errors[:, :-1]
    observed = delta.mean(axis=0)
    month = ((records.entry_day.dt.year - 2023) * 12 + records.entry_day.dt.month - 1).to_numpy(int)
    require(set(month) == set(range(24)), "H26 vingt-quatre mois")
    aggregate = np.zeros((24, 3))
    np.add.at(aggregate, month, delta)
    index = np.random.default_rng(2603).integers(24, size=(9999, 12))
    count_by_month = np.zeros((9999, 24), int)
    np.add.at(count_by_month, (np.arange(9999)[:, None], index), 1)
    count_by_month += np.roll(count_by_month, 1, axis=1)
    denominator = count_by_month @ np.bincount(month)
    ratios = (count_by_month @ aggregate) / denominator[:, None]
    p = (1 + np.count_nonzero(ratios <= 2 * observed, axis=0)) / 10000
    low, high = np.quantile(ratios, [0.025, 0.975], axis=0)
    return np.column_stack([observed, low, high, p, holm(p)])


def headline_tokens(strings):
    """Reprendre les mots et paires adjacentes, puis additionner les collisions."""
    split = re.compile(r"\b[a-zA-Z]{2,}\b").findall
    columns = []
    offsets = [0]
    for text in strings:
        words = split(text.lower())
        grams = words + [a + " " + b for a, b in itertools.pairwise(words)]
        columns.extend(abs(murmurhash3_32(gram)) % 65536 for gram in grams)
        offsets.append(len(columns))
    result = sparse.csr_matrix(
        (np.ones(len(columns), dtype="float32"), columns, offsets), shape=(len(strings), 65536)
    )
    result.sum_duplicates()
    return result


def document_numeric(data):
    """Sept mesures comptables transformées et deux indicateurs de norme."""
    eps = data.eps.to_numpy(float)
    forecast = data.eps_estimate.to_numpy(float)
    sales = np.where(data.sales_ok, data.sales, np.nan).astype(float)
    expected = np.where(data.sales_ok, data.sales_estimate, np.nan).astype(float)
    gap = eps - forecast
    real = np.column_stack(
        (
            eps,
            forecast,
            gap,
            gap / np.maximum(abs(forecast), 0.05),
            sales,
            expected,
            (sales - expected) / np.maximum(abs(expected), 1),
        )
    )
    return np.column_stack((np.sign(real) * np.log1p(abs(real)), data.basis.eq("adjusted"), data.basis.eq("gaap")))


def document_weights(counts, mask, archived, description):
    """Fréquences inverses bornées aux titres d’apprentissage, puis norme par ligne."""
    counts = counts.tocsr()
    counts.sum_duplicates()
    require(len(mask) == counts.shape[0] and counts.data.min() > 0, "H26 termes " + description)
    frequencies = np.bincount(counts[mask].indices, minlength=counts.shape[1])
    idf = np.log(np.float32(1 + mask.sum()) / (1 + frequencies).astype("float32")) + 1
    same(idf, archived, "H26 fréquences inverses " + description, tol=1e-6)
    counts.data = ((1 + np.log(counts.data)) * idf[counts.indices]).astype("float64")
    norm = np.sqrt(np.asarray(counts.multiply(counts).sum(axis=1)).ravel())
    counts.data /= np.repeat(np.where(norm > 0, norm, 1), np.diff(counts.indptr))
    return counts


def review_document_models(audit, scored, forecast, report):
    """Vérifier les coefficients gelés des trois branches, sans entraînement."""
    archive = source(DOC_MODELS).read_bytes()
    expected = "c91a5e6f695c30103e03868155f531c51fa87237b5bb02460a8c8280b941f91e"
    require(
        hashlib.sha256(archive).hexdigest() == expected == report["checkpoint_sha256"],
        "H26 format des modèles inconnu",
    )
    packed = zlib.decompress(archive)

    def tensor(offset, n=1, dtype="<f8"):
        return np.frombuffer(packed, dtype=dtype, offset=offset, count=n)

    cols = [
        "id",
        "accession",
        "eps",
        "eps_estimate",
        "sales",
        "sales_estimate",
        "sales_ok",
        "basis",
        "matrix_row",
        "headline",
    ]
    events = table(DOC_CACHE, columns=cols)
    tone = table(DOC_TONES)
    aligned = events.merge(tone, on=["id", "accession"], validate="one_to_one").set_index("id")
    require(len(aligned) == len(events) == len(tone) and aligned.matrix_row.is_unique, "H26 matrices et avis")
    x = aligned.loc[scored.id]
    mask = scored.split.eq("train").to_numpy()
    cal = scored.split.eq("calibration").to_numpy()
    target = scored.ret_base.lt(0).to_numpy(float)
    selected = x.index.get_indexer(forecast.index)
    require(
        selected.min() >= 0 and (scored.split.to_numpy()[selected] == "test").all(), "H26 dates des prévisions"
    )
    numeric = document_numeric(x)
    middle = np.nanmedian(numeric[mask], axis=0)
    same(middle, tensor(496, 9), "H26 médianes de départ")
    numbers = np.hstack((np.where(np.isnan(numeric), middle, numeric), np.isnan(numeric)))

    def rescale(values, mean_pos, scale_pos):
        mean = values[mask].mean(axis=0, dtype="float64")
        scale = values[mask].std(axis=0, dtype="float64")
        scale[scale == 0] = 1.0
        same(mean, tensor(mean_pos, len(mean)), "H26 moyenne d’apprentissage")
        same(scale, tensor(scale_pos, len(scale)), "H26 dispersion d’apprentissage")
        return (values - mean) / scale

    matrix = sparse.csr_matrix(rescale(numbers, 832, 1248))
    for name, coefs, bias, slope, constant in (
        ("numbers", 1872, 2080, 2480, 2544),
        ("headline", 265408, 789904, 790240, 790304),
        ("document", 1315168, 2888256, 2888592, 2888656),
    ):
        if name == "headline":
            words = document_weights(headline_tokens(x.headline), mask, tensor(2800, 2**16, "<f4"), name)
            tone = rescale(x[["p_positive", "p_negative"]].to_numpy(), 265056, 265184)
            matrix = sparse.hstack([matrix, words, tone], format="csr")
            del words
        if name == "document":
            full = sparse.load_npz(source(DOC_BODIES))
            require(full.shape == (len(events), 2**17), "H26 taille du vocabulaire des communiqués")
            words = document_weights(full[x.matrix_row], mask, tensor(790416, 2**17, "<f4"), name)
            del full
            tone = rescale(x[["body_positive", "body_negative"]].to_numpy(), 1314816, 1314944)
            matrix = sparse.hstack([matrix, words, tone], format="csr")
            del words
        beta = tensor(coefs, matrix.shape[1])
        intercept = tensor(bias)[0]
        a = tensor(slope)[0]
        b = tensor(constant)[0]
        score = matrix @ beta + intercept
        pred = expit(a * score + b)
        error = abs(pred[selected] - forecast[name]).max()
        same(pred[selected], forecast[name], "H26 probabilités " + name, tol=3e-9)
        # Équations de vraisemblance pénalisée du calibrage de 2022.
        residual = pred[cal] - target[cal]
        gradient = max(abs(residual.sum()), abs(residual @ score[cal] + a)) / cal.sum()
        require(gradient < 1e-4, "H26 paramètres du calibrage " + name)
        audit.evidence_row(
            "H26",
            "Paramètres figés de " + name,
            f"{quantity(matrix.shape[1])} coefficients. Pente de calibration {a:+.7f}. "
            f"Gradient maximal en calibration {gradient:.3e}. Écart maximal de probabilité {error:.3e} "
            f"sur les {quantity(len(selected))} observations de test.",
            DOC_MODELS,
        )


def verify_documents(audit, calendar):
    files = COMMUNIQUES
    archive = files / "predictions.csv.gz"
    scored = document_universe(calendar)
    report = document(files / "summary.json")
    for key, group in scored.groupby("split"):
        section = report["split_table"][key]
        require(
            int(section["n"]) == len(group) == report["samples"][key]
            and int(section["issuers"]) == group.cik.nunique()
            and section["first_entry"] == str(group.entry_day.min().date())
            and section["last_outcome"] == str(group.end_day.max().date()),
            "H26 tranche " + key,
        )
    test = scored.loc[scored.split.eq("test")].set_index("id")
    names = ["prior", "numbers", "headline", "document"]
    forecast = table(archive, index_col="id", parse_dates=["entry_day", "end_day"])
    require(forecast.index.is_unique and set(test.index) == set(forecast.index), "H26 événements de test")
    actual = test.loc[forecast.index]
    for field in forecast:
        if field in names:
            continue
        if field in ("created_at", "updated_at", "sec_at", "available"):
            require((pd.to_datetime(forecast[field], utc=True) == actual[field]).all(), "H26 date " + field)
        elif field.startswith("ret_") or field == "spy_return":
            same(forecast[field], actual[field], "H26 étiquette " + field, 1e-12)
        else:
            require((forecast[field] == actual[field]).all(), "H26 rapprochement " + field)
    prior = scored.loc[scored.split.eq("train"), "ret_base"].lt(0).mean()
    same(forecast.prior, np.full(len(forecast), prior), "H26 fréquence historique")
    review_document_models(audit, scored, forecast, report)
    scopes = {
        "all": pd.Series(True, index=forecast.index),
        "spy_below_prior_sma200": forecast.prior_weak_spy,
        "spy_at_or_above_prior_sma200": ~forecast.prior_weak_spy,
        "spy_falls_over_horizon": forecast.spy_return.lt(0),
        "spy_flat_or_rises_over_horizon": forecast.spy_return.ge(0),
        "TSLA": forecast.security_id.eq("TSLA#0"),
    }
    metrics = table(files / "metrics.csv").set_index(["scope", "model"])
    scores = {}
    for (group, method), row in metrics.iterrows():
        records = forecast.loc[scopes[group]]
        reconstructed = binary_scores(records.ret_base.lt(0), records[method])
        reconstructed.update(
            underperform_spy=records.ret_base.lt(records.spy_return).mean(),
            mean_stock_return=records.ret_base.mean(),
            mean_spy_return=records.spy_return.mean(),
        )
        for col, value in reconstructed.items():
            if np.isnan(value):
                require(np.isnan(row[col]), "H26 groupe unique")
            else:
                same(value, row[col], f"H26 {group} {method} {col}")
        if group == "all":
            scores[method] = reconstructed["brier"]
    require(len(metrics) == 24 and metrics.index.is_unique, "H26 groupes et modèles")
    calibration = table(files / "calibration.csv")
    require(len(calibration) == 40 and not calibration.duplicated(["model", "lower"]).any(), "H26 calibration")
    for bucket in calibration.itertuples():
        pred = forecast[bucket.model]
        selected = forecast[pred.ge(bucket.lower) & pred.lt(bucket.upper)]
        require(len(selected) == bucket.n, "H26 classe de probabilité")
        if len(selected):
            same(
                [selected[bucket.model].mean(), selected.ret_base.lt(0).mean()],
                [bucket.probability, bucket.observed],
                "H26 calibration",
            )
    scenarios = table(files / "exit_sensitivity.csv").set_index(["scenario", "model"])
    require(len(scenarios) == 12 and scenarios.index.is_unique, "H26 scénarios")
    for (scenario, method), row in scenarios.iterrows():
        target = forecast["ret_" + scenario].lt(0)
        reconstructed = binary_scores(target, forecast[method])
        reconstructed["changed"] = target.ne(forecast.ret_base.lt(0)).sum()
        same([reconstructed[k] for k in row.index], row.to_numpy(float), "H26 " + scenario + " " + method)
    comparisons = table(files / "comparisons.csv").set_index("control").loc[names[:-1]]
    observed = document_bootstrap(forecast, names)
    same(observed, comparisons[["delta_brier", "low95", "high95", "p_one_sided", "p_holm"]], "H26 tirages", 1e-12)
    status = (
        "lancee"
        if ((observed[:, 0] < 0) & (observed[:, -1] < 0.05)).all()
        else ("echec" if observed[2, 0] >= 0 else "nulle")
    )
    require(status == report["status"], "H26 critère antérieur")
    audit.metric(
        "H26",
        {
            "Annonces évaluées": len(forecast),
            "Brier du communiqué": scores["document"],
            "Brier de la fréquence historique": scores["prior"],
            "Brier des seules données chiffrées": scores["numbers"],
            "Brier du titre de la dépêche": scores["headline"],
            "Valeur p corrigée face à la fréquence historique": observed[0, -1],
        },
        archive,
    )
    audit.card(
        "H26",
        "journal",
        "13 304 probabilités sur cinq séances. Brier du communiqué 0,249717, fréquence historique 0,249908, p corrigée 0,4239. Les 9 999 tirages concordent.",
        "Prévisions de baisse et aucun compte d’investissement. Le communiqué enrichit un modèle qui inclut déjà chiffres et titre. Deux années de test.",
        archive,
    )
    audit.evidence_row(
        "H26",
        "Publications et prix",
        f"48 594 couples. Apprentissage 20 800, calibration 6 265, test 13 304. Accès au plus tard des deux horodatages, délai 15 minutes. "
        f"Deux retraits imputés, {', '.join(forecast.loc[forecast.exit_imputed, 'security_id'])}.",
        DOC_CACHE,
    )
    for method, values in zip(names[:-1], observed, strict=True):
        delta, low, high, p, corrected = values
        audit.evidence_row(
            "H26",
            "Brier du communiqué moins " + method,
            f"Écart {delta:+.9f}, intervalle [{low:+.9f}, {high:+.9f}], "
            f"p unilatérale {p:.4f}, Holm {corrected:.4f}.",
            archive,
        )


STUDY_NAMES = {
    "H27": ("H27", "Passage en obligations"),
    "H28": ("H28", "Périphérie du réseau"),
    "H29": ("H29", "Faible croissance des actifs"),
    "calendar_only": ("H27", "Calendrier seul"),
    "initial_60_40": ("H27", "60 % SPY et 40 % obligations"),
    "SPY": ("H27", "SPY conservé"),
    "QQQ": ("H27", "QQQ conservé"),
    "sharpe_ten": ("H28", "Dix meilleurs Sharpe passés"),
    "monthly_50": ("H28", "50 titres renouvelés"),
    "initial_50": ("H28", "50 titres conservés"),
    "fresh_filings": ("H29", "Dépôts récents"),
    "initial_500": ("H29", "500 titres conservés"),
}
STUDY_SPECS = {
    "central": "",
    "double_cost": " · frais doubles",
    "optimistic_exit": " · sorties optimistes",
    "pessimistic_exit": " · sorties pessimistes",
    "deferred_exit": " · règlements différés",
}
PERIODS = {"historical": "2018-01-02", "primary": "2023-04-03"}
ORDERS = LITERATURE / "decisions.csv.gz"
BASKETS = LITERATURE / "initial_baskets.csv.gz"
STUDY_DAILY = LITERATURE / "daily.csv.gz"
BENCH = {"SPY#0", "IEF#0", "QQQ#0"}


def symbols(series):
    return series.fillna("").str.upper().str.replace("[^A-Z0-9]", "", regex=True)


def dated_records():
    filings = table(
        SEC_PROOFS,
        columns=["adsh", "name", "cik", "sic", "form", "filed", "prefix"],
        filters=[("filed", "<=", pd.Timestamp(END)), ("form", "in", ["10-K", "10-Q"])],
    )
    dates(filings.filed, "2015-01-01")
    filings["symbol_key"] = symbols(filings.prefix)
    excluded = r"\b(?:etfs?|exchange[- ]traded funds?|special purpose acquisition|blank check|acquisition corp(?:oration)?)\b"
    filings["permitted"] = ~filings.sic.isin(["6722", "6726", "6770"]) & ~filings.name.fillna("").str.contains(
        excluded, case=False
    )
    explicit = table(EXPLICIT, columns=["symbol_key", "cik", "filed"])
    dates(explicit.filed)
    annual = table(ANNUAL)
    dates(annual.available, "2015-01-01")
    require(
        (annual.available == annual[["fsds_filed", "xbrl_filed"]].max(axis=1)).all(), "H29 date d'accès aux bilans"
    )
    filed = filings.loc[filings.form.eq("10-K"), ["adsh", "cik", "filed"]].rename(
        columns={"adsh": "accession", "filed": "fsds_filed"}
    )
    require(
        len(filed.merge(annual, on=["accession", "cik", "fsds_filed"], validate="one_to_one")) == len(annual),
        "H29 dépôts annuels authentifiés",
    )
    observed = annual.loc[annual.status.eq("ok") & annual.current_end.le(annual.available)].copy()
    require(
        (observed.current_end > observed.previous_end).all() and (observed.previous_assets > 0).all(),
        "H29 comparabilité",
    )
    same(observed.assets / observed.previous_assets - 1, observed.growth, "H29 croissance")
    observed = observed.sort_values(["cik", "current_end", "available", "accession"])
    keys = ["cik", "current_end"]
    early = observed[observed.available.eq(observed.groupby(keys).available.transform("min"))]
    unique = early.drop_duplicates([*keys, "assets", "previous_assets", "previous_end"])
    known = unique.drop_duplicates(keys, keep=False)
    return filings.sort_values(["filed", "adsh"]), explicit.sort_values("filed"), known


def dated_symbols(filings, symbols, decision):
    # Le dernier dépôt admissible n'est retenu que si les deux preuves concordent
    # sur un seul et même CIK au cours des 550 jours strictement antérieurs.
    def unique(frame):
        a, b = frame.filed.searchsorted([decision - pd.Timedelta(days=550), decision])
        history = frame.iloc[a:b]
        last = history.drop_duplicates("symbol_key", keep="last").set_index("symbol_key")
        one = history.drop_duplicates(["symbol_key", "cik"]).drop_duplicates("symbol_key", keep=False)
        if "permitted" in last:
            last = last.loc[last.permitted]
        return last.loc[last.index.isin(one.symbol_key), "cik"]

    legal = unique(filings)
    named = unique(symbols)
    return legal[legal.eq(named.reindex(legal.index))]


def literature_market(calendar, filings, explicit):
    """Lire le développement. Le calendrier du SPY précède les 1 761 séances de compte."""
    meta = table(
        NAMES,
        columns=[
            "security_id",
            "symbol",
            "alive_at_end",
            "exit_return_base",
            "exit_return_optimistic",
            "exit_return_pessimistic",
        ],
    ).set_index("security_id")
    normalized = symbols(meta.symbol)
    instruments = set(filings.symbol_key) & set(explicit.symbol_key)
    # La seconde classe n'est lue que pour le contrôle en parts entières déjà publié.
    labels = pd.Index(
        sorted(set(normalized[normalized.isin(instruments)].index) | BENCH | {"BRK.B#0"}), name="security_id"
    )
    warm = table(
        PRICES,
        filters=[("security_id", "=", "SPY#0"), ("ts_utc", "<", pd.Timestamp("2018-01-01", tz="UTC"))],
        columns=["ts_utc"],
    )
    pre = pd.DatetimeIndex(warm.ts_utc).tz_convert("America/New_York").tz_localize(None).normalize().sort_values()
    days = dates(pre.append(calendar.index), ordered=True)
    require(len(days) == 2264, "H27–29 préhistorique et calendrier")
    shape = (len(days), len(labels))
    op, cl, raw_open, raw_close, turnover = [np.full(shape, np.nan) for _ in range(5)]
    for b in pq.ParquetFile(source(PRICES)).iter_batches(
        batch_size=400000, columns=["security_id", "ts_utc", "traded", "volume", "close", "open", "adj_close"]
    ):
        q = b.to_pandas()
        dates(q.ts_utc)
        j = labels.get_indexer(q.security_id)
        use = (j >= 0) & q.traded & q.volume.gt(0) & q.close.gt(0)
        if not use.any():
            continue
        q = q.loc[use]
        i = days.get_indexer(q.ts_utc.dt.tz_convert("America/New_York").dt.tz_localize(None).dt.normalize())
        require(i.min() >= 0, "H27–29 séance absente")
        ix = (i, j[use])
        raw_open[ix] = q.open.where(q.open.gt(0))
        raw_close[ix] = q.close
        turnover[ix] = q.close * q.volume
        cl[ix] = q.adj_close.where(q.adj_close.gt(0))
        op[ix] = raw_open[ix] * (cl[ix] / raw_close[ix])
    liquidity = pd.DataFrame(turnover).rolling(20, min_periods=20).median().to_numpy()
    rates = meta.reindex(labels)[["exit_return_base", "exit_return_optimistic", "exit_return_pessimistic"]].copy()
    rates.loc[meta.alive_at_end.reindex(labels)] = np.nan
    return {
        "days": days,
        "ids": labels,
        "symbols": normalized.reindex(labels),
        "opens": op,
        "closes": cl,
        "raw_open": raw_open,
        "raw_close": raw_close,
        "liquidity": liquidity,
        "rates": rates.to_numpy(),
    }


def peripheral(history, names):
    """Arbre de corrélations maximales, construit par fusion explicite de composantes."""
    n = len(names)
    require(n == 50 and history.shape == (126, 50), "H28 fenêtre")
    logs = np.log(history[1:] / history[:-1])
    sharpe = logs.mean(axis=0) / logs.std(axis=0, ddof=1)
    matrix = np.corrcoef(logs.T)
    candidates = sorted((-matrix[i, j], i, j) for i in range(n) for j in range(i + 1, n))
    components = np.arange(n)
    links = np.zeros((n, n))
    for negative, i, j in candidates:
        if components[i] == components[j]:
            continue
        links[i, j] = links[j, i] = 0.5 * (1 - np.clip(negative, -1, 1))
        components[components == components[j]] = components[i]
        if (components == components[0]).all():
            break
    require((components == components[0]).all(), "H28 graphe non connexe")
    strength = links.sum(axis=1)
    scores = np.zeros(n)
    included = [int(strength.argmin())]
    for _ in range(1, n):
        internal = links[np.ix_(included, included)].sum()
        coefficient = (internal + 2 * links[included].sum(axis=0)) / (strength[included].sum() + strength)
        coefficient[included] = np.inf
        pick = int(np.argmin(coefficient))
        scores[pick] = coefficient[pick]
        included.append(pick)
    ranking = sorted(range(n), key=lambda i: (scores[i], -sharpe[i] if scores[i] == 0 else 0, i))
    by_sharpe = sorted(range(n), key=lambda i: (-sharpe[i], i))
    return {names[i] for i in ranking[:10]}, {names[i] for i in by_sharpe[:10]}


def known_baskets():
    df = table(ORDERS)
    df["decision"] = dates(df.decision, "2017-12-29")
    initial = table(BASKETS)
    initial["decision"] = dates(initial.decision, "2017-12-29")
    targets = {}
    for key, rows in df.groupby("portfolio"):
        targets[key] = {
            day: dict(zip(part.security_id, part.weight, strict=True)) for day, part in rows.groupby("decision")
        }
    initial_orders = {}
    for (period, key), rows in initial.groupby(["period", "portfolio"]):
        require(rows.decision.nunique() == 1, "H28–29 panier initial unique")
        initial_orders[period, key] = {rows.decision.iat[0]: dict(zip(rows.security_id, rows.weight, strict=True))}
    require(
        sum(len(x) for m in targets.values() for x in m.values()) == len(df) == 22850
        and sum(len(x) for m in initial_orders.values() for x in m.values()) == len(initial) == 1100,
        "H27–29 ordres en double",
    )
    for group in (targets, initial_orders):
        for result in group.values():
            for record in result.values():
                require(min(record.values()) > 0, "H27–29 poids positif")
                same(sum(record.values()), 1, "H27–29 budget", 1e-12)
    return targets, initial_orders


def verify_bonds(audit, market, targets):
    days = market["days"]
    spy, bond = market["ids"].get_indexer(["SPY#0", "IEF#0"])
    risk = market["closes"][:, spy]
    safe = market["closes"][:, bond]
    dates_by_month = days.to_period("M")
    boundaries = np.flatnonzero(~dates_by_month.duplicated(keep="last"))
    start = days.get_loc(pd.Timestamp("2017-12-29"))
    switches = {"H27": {}, "calendar_only": {}}
    previous = {k: None for k in switches}
    for t in range(start, len(days)):
        up = boundaries.searchsorted(t)
        anchor = boundaries[up - 1]
        in_window = 1 <= boundaries[up] - t <= 4
        decision = in_window and risk[t] * safe[anchor] > safe[t] * risk[anchor]
        for key, signal in (("H27", decision), ("calendar_only", in_window)):
            instrument = "IEF#0" if signal else "SPY#0"
            if previous[key] != instrument:
                switches[key][days[t]] = {instrument: 1.0}
            previous[key] = instrument
    require(all(switches[k] == targets[k] for k in switches), "H27 ordres de bascule")
    auction_file = LITERATURE / "ief_opening_auctions.csv"
    records = table(auction_file)
    sample = dates(records.date, "2023-04-03", ordered=True)
    require(sample.equals(days[-440:]) and records.symbol.eq("IEF").all(), "H27 fenêtre des enchères IEF")
    same(market["raw_open"][-440:, bond], records.daily_raw_open, "H27 IEF barres")
    gaps = (records.daily_raw_open / records.open_price - 1).abs() * 1e4
    same(gaps, records.abs_gap_bps, "H27 écarts enchères", 1e-6)
    exposure = table(STUDY_DAILY, usecols=["period", "portfolio", "spec", "entry", "realization", "ief_weight"])
    account = exposure.loc[
        exposure.period.eq("primary") & exposure.portfolio.eq("H27") & exposure.spec.eq("central")
    ].sort_values("entry")
    require(
        sample[:-1].equals(pd.DatetimeIndex(account.entry))
        and sample[1:].equals(pd.DatetimeIndex(account.realization)),
        "H27 dates des ouvertures",
    )
    w = np.rint(account.ief_weight)
    same(account.ief_weight, w, "H27 exposition entière à IEF")
    trades = np.diff(np.r_[0.0, w, 0.0]) != 0
    require(trades.sum() == 36 and ((gaps > 1e-8) & trades).sum() == 15, "H27 IEF sur les dates de transaction")
    audit.evidence_row(
        "H27",
        "Signaux SPY et IEF",
        f"{len(switches['H27'])} décisions, {len(switches['calendar_only'])} dans le calendrier seul. "
        "La dernière décision du 31 décembre 2024 n’entre pas dans le compte.",
        ORDERS,
    )
    audit.evidence_row(
        "H27",
        "Prix d’ouverture IEF",
        f"440 rapprochements, écart médian {gaps.median():.5f} pb. Sur les 36 mouvements d’IEF, "
        f"15 ouvertures de barre diffèrent de l’enchère, au plus {gaps[trades].max():.5f} pb.",
        auction_file,
    )


def check_allocation(actual, wanted, amount, label):
    expected = {s: amount / len(wanted) for s in wanted} if amount > 0 else {}
    if amount < 1:
        expected["SPY#0"] = 1 - amount
    require(set(actual) == set(expected), label + " identifiants")
    same([actual[k] for k in expected], list(expected.values()), label + " poids", 1e-13)


def verify_lists(audit, market, filings, explicit, annual, targets, initial):
    days, labels = market["days"], market["ids"]
    verify_bonds(audit, market, targets)
    coverage = table(LITERATURE / "coverage.csv", parse_dates=["decision"]).set_index("decision")
    trace_path = LITERATURE / "filings.csv.gz"
    journal = table(trace_path, parse_dates=["decision", "filing_available"])
    require(
        (journal.filing_available < journal.decision).all()
        and not journal.duplicated(["decision", "security_id"]).any(),
        "H29 publication du jour ou doublon",
    )
    calendar = days[days >= pd.Timestamp("2017-12-29")]
    weeks = calendar[~calendar.to_period("W-FRI").duplicated(keep="last")]
    months = calendar[~calendar.to_period("M").duplicated(keep="last")]
    for rule in ("H28", "sharpe_ten", "monthly_50"):
        require(list(targets[rule]) == list(months), "H28 calendrier mensuel")
    for rule in ("H29", "fresh_filings"):
        require(list(targets[rule]) == list(weeks) == list(coverage.index), "H29 calendrier hebdomadaire")
    initial_dates = {days[days.get_loc(pd.Timestamp(start)) - 1]: p for p, start in PERIODS.items()}
    for when in weeks.union(months).sort_values():
        i = days.get_loc(when)
        issuer = dated_symbols(filings, explicit, when)
        raw, turn = market["raw_close"][i], market["liquidity"][i]
        candidates = np.flatnonzero((raw >= 5) & (turn >= 1e7) & ~labels.isin(BENCH))
        ids = labels[candidates]
        cik = market["symbols"].loc[ids].map(issuer)
        ranked = pd.DataFrame({"turn": turn[candidates], "cik": cik}, index=ids).dropna()
        ranked = ranked.sort_values("turn", ascending=False, kind="stable")
        if when in months:
            panel = market["closes"][i - 125 : i + 1, labels.get_indexer(ranked.index)]
            ratio = panel[1:] / panel[:-1]
            valid = ((ratio >= 0.5) & (ratio <= 2)).all(axis=0) & (np.nan_to_num(ratio).std(axis=0) > 0)
            first = ranked.loc[valid].drop_duplicates("cik").index[:50].sort_values()
            check_allocation(targets["monthly_50"][when], first, 1.0, "H28 univers " + str(when.date()))
            tree, sharpe = peripheral(market["closes"][i - 125 : i + 1, labels.get_indexer(first)], first)
            check_allocation(targets["H28"][when], tree, 1.0, "H28 réseau " + str(when.date()))
            check_allocation(targets["sharpe_ten"][when], sharpe, 1.0, "H28 Sharpe " + str(when.date()))
            if when in initial_dates:
                check_allocation(
                    initial[initial_dates[when], "initial_50"][when], first, 1.0, "H28 panier d'origine"
                )
        if when not in weeks:
            continue
        ranked = ranked.drop_duplicates("cik")
        latest = annual[annual.available.lt(when)].drop_duplicates("cik", keep="last")
        latest = latest[latest.available.ge(when - pd.Timedelta(days=550))].set_index("cik")
        available = ranked.iloc[:500].join(latest[["growth", "available", "accession"]], on="cik")
        if when in initial_dates:
            check_allocation(
                initial[initial_dates[when], "initial_500"][when], available.index, 1.0, "H29 panier d'origine"
            )
        eligible = available.dropna().sort_index().sort_values("growth", kind="stable")
        age = i - days.searchsorted(pd.DatetimeIndex(eligible.available), side="right")
        fresh = eligible[(age >= 0) & (age < 21)]
        selected = set(eligible.index[: math.ceil(len(eligible) / 10)]) & set(fresh.index)
        sleeve = min(len(selected) * 0.1, 1.0)
        check_allocation(targets["H29"][when], selected, sleeve, "H29 sélection " + str(when.date()))
        check_allocation(targets["fresh_filings"][when], fresh.index, sleeve, "H29 récents " + str(when.date()))
        recorded = journal[journal.decision.eq(when)].set_index("security_id")
        require(
            set(recorded.index) == set(fresh.index) and set(recorded[recorded.selected].index) == selected,
            "H29 échantillon de dépôts",
        )
        observed = recorded.reindex(fresh.index)
        require(
            (fresh.accession == observed.accession).all()
            and (fresh.available == observed.filing_available).all()
            and (fresh.cik == observed.cik).all(),
            "H29 accès documentaire",
        )
        same(fresh.growth, observed.asset_growth, "H29 croissance publiée")
        same(
            [len(ranked), len(eligible), len(fresh), len(selected), sleeve],
            coverage.loc[when, ["eligible", "annual_available_top500", "fresh", "selected", "stock_sleeve"]],
            "H29 échantillons hebdomadaires",
        )
    audit.evidence_row(
        "H28",
        "Formation par réseau",
        f"{len(months)} listes de 50 émetteurs, graphe et dix titres retrouvés avec les 126 clôtures précédant l’exécution. "
        "Deux contrôles de symbole datés par société.",
        ORDERS,
    )
    audit.evidence_row(
        "H29",
        "Bilans à date",
        f"{len(weeks)} semaines, {len(journal)} associations à des dépôts, {int(journal.selected.sum())} lignes retenues. "
        "Premier couple de bilans, seuil de fraîcheur de 21 séances et poids de SPY vérifiés.",
        trace_path,
    )


def fixed_budget(old, cash, weights, tradeable, rates):
    """Résoudre en valeur la cible nette de commission, positions figées incluses."""
    orig = old.sum() + cash
    require(
        orig > 0 and cash >= -1e-6 and np.all(weights >= 0) and weights.sum() <= 1 + 1e-10,
        "Budget ou poids non finançables",
    )
    locked = old[~tradeable].sum()
    allowed = weights[tradeable]
    wanted = allowed.sum()
    before = old[tradeable]
    costs = rates[tradeable]

    def positions(x):
        return allowed * min(x, (x - locked) / wanted) if wanted else np.zeros(len(allowed))

    def due(x):
        return (rates[tradeable] @ abs(positions(x) - before)) + x - orig

    net = brentq(due, locked, orig, xtol=1e-12)
    settled = old.copy()
    settled[tradeable] = positions(net)
    changed = abs(settled - old)
    charges = float(costs @ changed[tradeable])
    available = orig - charges - settled.sum()
    require(available >= -1e-7, "H27–29 encaisse après frais")
    blocked = np.sum((~tradeable) & (abs(weights - old / orig) > 1e-10))
    return settled, max(0.0, available), charges, changed.sum() / orig, blocked


def rates_known(volume, etfs):
    """Tarif par côté au vu de la médiane des vingt séances antérieures."""
    bucket = np.searchsorted([1e6, 1e7, 1e8], np.nan_to_num(volume), side="right")
    rates = np.array([0.01, 0.004, 0.0015, 0.0005])[bucket]
    rates[..., etfs] = 0.0005
    return rates


def selected_orders(market, targets, initial, period, portfolio):
    days = market["days"]
    t = days.get_loc(pd.Timestamp(PERIODS[period]))
    if (period, portfolio) in initial:
        choices = initial[period, portfolio]
    elif portfolio in ("SPY", "QQQ"):
        choices = {days[t - 1]: {portfolio + "#0": 1.0}}
    elif portfolio == "initial_60_40":
        choices = {days[t - 1]: {"SPY#0": 0.6, "IEF#0": 0.4}}
    else:
        choices = targets[portfolio]
    dates_used = sorted(when for when in choices if when < days[-1])
    first = max(when for when in dates_used if when < days[t])
    result = {max(t, days.get_loc(d) + 1): choices[d] for d in dates_used if d >= first}
    require(min(result) == t and max(result) < len(days) - 1, portfolio + " calendrier d'ordres")
    return result


def lit_panel(market, orders):
    ids = pd.Index(sorted({symbol for values in orders.values() for symbol in values}))
    positions = market["ids"].get_indexer(ids)
    require(min(positions) >= 0, "H27–29 action sans marché")
    opens = market["opens"][:, positions]
    closes = market["closes"][:, positions]
    marks = pd.DataFrame(opens).ffill().fillna(0.0).to_numpy()
    rates = rates_known(np.roll(market["liquidity"][:, positions], 1, axis=0), ids.isin(BENCH))
    signals = {}
    for t, order in orders.items():
        w = np.zeros(len(ids))
        w[ids.get_indexer(list(order))] = list(order.values())
        signals[t] = w
    return {
        "ids": ids,
        "days": market["days"],
        "open": opens,
        "close": closes,
        "marks": marks,
        "raw": market["raw_open"][:, positions],
        "valid": np.isfinite(opens),
        "rates": rates,
        "terms": market["rates"][positions],
        "last": terminal_days(closes),
        "orders": signals,
    }


def replay_literature(panel, period, portfolio, spec, rare):
    """Reprendre les comptes scellés en quantités d'actions ajustées.

    Le montant indisponible des retraits différés reste isolé. Les espèces et
    les positions sont valorisées à chaque ouverture et la dernière clôture de
    chaque titre retiré fixe son montant de règlement selon le barème archivé.
    """
    days, ids, orders = panel["days"], panel["ids"], panel["orders"]
    scenario = {"optimistic_exit": 1, "pessimistic_exit": 2}.get(spec, 0)
    reimburse = panel["terms"][:, scenario]
    costs = panel["rates"] * (2 if spec == "double_cost" else 1)
    first, final = min(orders), len(days) - 1
    marks, valid, last = panel["marks"], panel["valid"], panel["last"]
    units = np.zeros(len(ids))
    cash = CAPITAL
    delayed = 0.0
    bond = ids.get_indexer(["IEF#0"])[0]
    fields = [
        "ret",
        "equity",
        "fees",
        "turnover",
        "exposure",
        "blocked",
        "delisted",
        "terminal_mark",
        "delisted_weight",
        "receivable",
        "ief_weight",
    ]
    book = np.zeros((final - first, len(fields)))
    fills = []
    for t in range(first, final):
        invested = units * marks[t]
        opening = cash + delayed + invested.sum()
        fee, rotation, blocked, terminal = 0.0, 0.0, 0, 0.0
        if t in orders:
            current = invested
            invested, cash, fee, rotation, blocked = fixed_budget(current, cash, orders[t], valid[t], costs[t])
            units = np.divide(invested, marks[t], out=np.zeros(len(ids)), where=marks[t] > 0)
            if (
                period == "primary"
                and spec == "central"
                and portfolio in ("H28", "initial_50", "monthly_50", "sharpe_ten", "SPY", "QQQ")
            ):
                for j in np.flatnonzero(orders[t]):
                    fills.append((days[t], ids[j], opening, current[j], invested[j]))
        basis = invested.sum() + cash + delayed
        exposure = invested.sum() / basis
        bond_weight = invested[bond] / basis if bond >= 0 else 0.0
        exit_mask = (last == t) & (units > 0) & np.isfinite(reimburse)
        exit_value = invested[exit_mask].sum()
        if exit_mask.any():
            proceeds = (units[exit_mask] * panel["close"][t, exit_mask] * (1 + reimburse[exit_mask])).sum()
            if spec == "deferred_exit":
                delayed += proceeds
            else:
                cash += proceeds
            units[exit_mask] = 0.0
        if spec == "central":
            exceptional = (units > 0) & ((marks[t + 1] > 3 * marks[t]) | (3 * marks[t + 1] < marks[t]))
            for col in np.flatnonzero(exceptional):
                rare.append(
                    (
                        period,
                        portfolio,
                        days[t],
                        ids[col],
                        marks[t + 1, col] / marks[t, col],
                        invested[col] / opening,
                        invested[col],
                        panel["raw"][t, col],
                    )
                )
        market_value = units * marks[t + 1]
        if t + 1 == final:
            terminal = market_value[~valid[final]].sum()
            market_value, cash, extra, turn, frozen = fixed_budget(
                market_value, cash, np.zeros(len(units)), valid[final], costs[final]
            )
            fee += extra
            rotation += turn
            blocked += frozen
        end = cash + delayed + market_value.sum()
        book[t - first] = [
            end / opening - 1,
            end,
            fee,
            rotation,
            exposure,
            blocked,
            exit_mask.sum(),
            terminal,
            exit_value / basis,
            delayed,
            bond_weight,
        ]
    return pd.DataFrame(book, index=days[first + 1 :], columns=fields), fills


def analyze_lit_account(audit, verified, reported, recorded, key):
    period, name, spec = key
    code, _title = STUDY_NAMES[name]
    values = verified.equity.to_numpy()
    n = len(verified)
    stamp = " ".join(key)
    require(dates(recorded.realization, ordered=True).equals(verified.index), stamp + " réalisation")
    amounts = recorded[
        [
            "ret",
            "equity",
            "fees",
            "turnover",
            "exposure",
            "blocked",
            "delisted",
            "terminal_mark",
            "delisted_weight",
            "receivable",
            "ief_weight",
        ]
    ]
    require(list(amounts.columns) == list(verified.columns), stamp + " champs")
    errors = abs(values - recorded.equity.to_numpy())
    same(verified.to_numpy(), amounts.to_numpy(), stamp + " lignes quotidiennes", 1e-6)
    same(equity(recorded.ret), recorded.equity, stamp + " capital publié", 1e-6)
    rebuilt = {
        "n": n,
        "final_usd": values[-1],
        "cagr": np.expm1(np.log(values[-1] / CAPITAL) * 252 / n),
        "max_drawdown": drawdown(values),
        "fees_usd": verified.fees.sum(),
        "turnover_per_year": verified.turnover.sum() * 252 / n,
        "exposure": verified.exposure.mean(),
        "blocked": verified.blocked.sum(),
        "delisted": verified.delisted.sum(),
        "terminal_mark": verified.terminal_mark.sum(),
        "delisted_weight_sum": verified.delisted_weight.sum(),
        "receivable_end": verified.receivable.iloc[-1],
        "ief_intervals": (verified.ief_weight > 1e-10).sum(),
    }
    row = reported.loc[key]
    same([rebuilt[k] for k in row.index], row.to_numpy(float), stamp + " synthèse", 1e-6)
    audit.lit_accounts.append(
        {
            "id": code,
            "periode": period,
            "compte": name,
            "scenario": spec,
            "intervalles": n,
            "solde_calcule": round(values[-1], 8),
            "solde_archive": row.final_usd,
            "frais_calcules": round(rebuilt["fees_usd"], 8),
            "frais_archives": row.fees_usd,
            "erreurs_max_soldes_usd": round(errors.max(), 10),
            "erreurs_max_frais_usd": round(np.abs(verified.fees.to_numpy() - recorded.fees).max(), 10),
            "ordres_bloques": int(rebuilt["blocked"]),
            "sorties": int(rebuilt["delisted"]),
            "solde_differe": round(rebuilt["receivable_end"], 8),
        }
    )


def literature_accounts(audit, market, targets, initial):
    daily = table(STUDY_DAILY, parse_dates=["entry", "realization"])
    idx = ["period", "portfolio", "spec"]
    reported = table(LITERATURE / "accounts.csv").set_index(idx)
    require(
        len(daily) == 131940 and len(reported) == 120 and reported.index.is_unique, "H27–29 taille des journaux"
    )
    days = market["days"]
    first = days.get_indexer(daily.entry)
    require((first >= 0).all() and (days[first + 1] == daily.realization).all(), "H27–29 ouvertures successives")
    spy = pd.Series(market["closes"][:, market["ids"].get_loc("SPY#0")])
    earlier = spy.lt(spy.rolling(200).mean()).shift()
    same(earlier.iloc[first].to_numpy(bool), daily.prior_weak_spy, "H27–29 régime connu à l'ouverture")
    rare, filled = [], []
    daily = daily.set_index(idx).sort_index()
    for period in PERIODS:
        for name, (code, title) in STUDY_NAMES.items():
            orders = selected_orders(market, targets, initial, period, name)
            extracted = lit_panel(market, orders)
            central = daily.loc[(period, name, "central")].equity.to_numpy()
            for spec, suffix in STUDY_SPECS.items():
                key = (period, name, spec)
                book, fills = replay_literature(extracted, period, name, spec, rare)
                record = daily.loc[key]
                analyze_lit_account(audit, book, reported, record, key)
                if spec == "central":
                    filled.extend([(name, *r) for r in fills])
                    if name == code:
                        audit.evidence_row(
                            code,
                            "Journal principal" if period == "primary" else "Journal de sept ans",
                            f"{len(book)} intervalles, {len(orders)} ordres de répartition, {usd(book.fees.sum())} de frais. "
                            f"Retraits {int(book.delisted.sum())}, blocages {int(book.blocked.sum())}.",
                            STUDY_DAILY,
                        )
                elif np.array_equal(central, record.equity.to_numpy()):
                    continue
                piece = (
                    BASKETS
                    if name in ("initial_50", "initial_500")
                    else (PRICES if name in ("SPY", "QQQ", "initial_60_40") else ORDERS)
                )
                audit.account(
                    code,
                    STUDY_DAILY,
                    name=title + suffix,
                    calendar=book.index,
                    values=book.equity.to_numpy(),
                    level="journal",
                    original=piece,
                )
    jumps = pd.DataFrame(
        rare,
        columns=["period", "portfolio", "entry", "security_id", "factor", "prior_weight", "position", "raw_start"],
    )
    published = table(LITERATURE / "price_jumps.csv", parse_dates=["entry"])
    merged = jumps.merge(
        published,
        on=["period", "portfolio", "entry", "security_id"],
        suffixes=("_calc", "_paper"),
        validate="one_to_one",
    )
    require(len(merged) == len(jumps) == len(published), "H27–29 sauts de cours")
    for field in ("factor", "prior_weight"):
        same(merged[field + "_calc"], merged[field + "_paper"], "H27–29 sauts " + field)
    fills = pd.DataFrame(
        filled,
        columns=[
            "portfolio",
            "execution",
            "security_id",
            "fractional_account_before",
            "fractional_prior_value",
            "fractional_filled_value",
        ],
    )
    return daily.reset_index(), reported, jumps, fills


def verify_lit_inference(audit, daily, reported):
    tests = table(LITERATURE / "comparisons.csv").set_index(["hypothesis", "control"])
    n = 21
    primary = daily[daily.period.eq("primary") & daily.spec.eq("central")]
    month = primary.realization.dt.to_period("M")
    changes = np.log1p(primary.ret).groupby([month, primary.portfolio]).sum().unstack()
    require(
        len(changes) == n and changes.columns.is_unique and not changes.isna().any().any(),
        "H27–29 appariement mensuel",
    )
    first = np.random.default_rng(272829).integers(n, size=(9999, 7))
    weights = np.zeros((9999, n))
    np.add.at(weights, (np.arange(9999)[:, None], first), 1.0)
    weights = weights + np.roll(weights, 1, axis=1) + np.roll(weights, 2, axis=1)
    controls = {
        "H27": ["SPY", "calendar_only"],
        "H28": ["SPY", "initial_50", "sharpe_ten"],
        "H29": ["SPY", "initial_500", "fresh_filings"],
    }
    verdict = table(LITERATURE / "verdicts.csv").set_index("hypothesis")
    joint = []
    require(len(tests) == 8 and len(verdict) == 3, "H27–29 comparaisons")
    for code, references in controls.items():
        raw = []
        for other in references:
            spread = (changes[code] - changes[other]).to_numpy()
            observed = spread.mean()
            replicates = weights @ spread / n
            p = (1 + np.count_nonzero(replicates >= 2 * observed)) / 10000
            limits = np.quantile(replicates, [0.025, 0.975]) * 1e4
            row = tests.loc[code, other]
            same([n, observed * 1e4, *limits, p], row.to_numpy(float), code + " test " + other, 1e-7)
            raw.append(p)
        joint.append(max(raw))
    adjusted = holm(joint)
    for k, (code, references) in enumerate(controls.items()):
        row = verdict.loc[code]
        same([joint[k], adjusted[k]], [row.p_joint, row.p_holm], code + " inférence globale")

        def above(period, price, bases, study=code):
            score = reported.loc[(period, study, price), "final_usd"]
            return all(score > reported.loc[(period, other, price), "final_usd"] for other in bases)

        direct = [s for s in references if s == "SPY" or s.startswith("initial_")]
        win = (
            adjusted[k] < 0.05
            and above("historical", "central", references)
            and all(
                above("primary", scenario, references) for scenario in STUDY_SPECS if scenario != "optimistic_exit"
            )
        )
        status = "lancee" if win else "nulle" if above("primary", "central", direct) else "echec"
        require(status == row.status, code + " règle de verdict")
        audit.evidence_row(
            code,
            "Tests publiés sur 21 mois",
            f"Blocs de trois mois. Maximum des p unilatérales {joint[k]:.4f}, après Holm {adjusted[k]:.4f}. "
            f"Statut initial « {status} » retrouvé.",
            LITERATURE / "comparisons.csv",
        )
    regimes = table(LITERATURE / "market_regimes.csv")
    portion = daily[daily.period.eq("historical") & daily.spec.eq("central")]
    for item in regimes.itertuples():
        bucket = portion.loc[
            portion.portfolio.eq(item.portfolio) & portion.prior_weak_spy.eq(item.prior_weak_spy), "ret"
        ]
        same(
            [len(bucket), bucket.mean() * 1e4, bucket.lt(0).mean()],
            [item.intervals, item.mean_net_bps_per_session, item.negative_fraction],
            "H27–29 régime " + item.portfolio,
        )
    for item in table(LITERATURE / "declines.csv", parse_dates=["peak", "trough"]).itertuples():
        group = portion[
            portion.portfolio.eq(item.portfolio)
            & portion.entry.ge(item.peak)
            & portion.realization.le(item.trough)
        ]
        same(
            [len(group), equity(group.ret)[-1] / CAPITAL - 1],
            [item.intervals, item.net_return],
            "H27–29 repli " + item.portfolio,
        )


def whole_lots(panel, actions, name):
    """Retrouver les quantités entières et la vente des fractions résiduelles."""
    ids, days, orders = panel["ids"], panel["days"], panel["orders"]
    names = {key.split("#")[0]: j for j, key in enumerate(ids)}
    require(len(names) == len(ids), "H28 symboles à plusieurs lignes")
    start = min(orders)
    end = len(days) - 1
    split = np.ones_like(panel["open"])
    for row in actions[actions.symbol.isin(names)].itertuples():
        require(
            row.kind != "stock_dividends" and row.new_rate > 0 and row.old_rate > 0, "H28 ratio du fractionnement"
        )
        j = names[row.symbol]
        t = days.get_loc(pd.Timestamp(row.ex_date))
        require(split[t, j] == 1, "H28 deux fractionnements simultanés")
        split[t, j] = row.new_rate / row.old_rate
    cash = CAPITAL
    holding = np.zeros(len(ids))
    nominal = np.zeros(len(ids))
    idle = []
    lines = []
    total_fees = drip = drip_fees = adjustment = 0.0
    for t in range(start, end + 1):
        nominal *= split[t]
        prior = holding * panel["marks"][t]
        opening = cash + prior.sum()
        if t in orders or t == end:
            weights = orders.get(t, np.zeros(len(ids)))
            raw = panel["raw"][t]
            rates = panel["rates"][t]
            valid = panel["valid"][t]
            require(not ((~valid) & ((prior > 0) | (weights > 0))).any(), "H28 position bloquée à un ordre entier")
            exposed = np.flatnonzero(valid)
            # Les quantités entières effectivement achetées restent la borne
            # inférieure lorsque l'ajustement est négatif à l'arrondi près.
            adjusted = prior[exposed] / raw[exposed]
            integer = np.maximum(np.floor(nominal[exposed] + 1e-10), np.floor(adjusted + 1e-10))
            previous_lot = np.zeros(len(ids))
            previous_lot[exposed] = integer * raw[exposed]
            remainders = prior - previous_lot
            require((remainders >= -0.01 * prior - 1e-8).all(), "H28 écart d'ajustement des unités")
            sold_residual = np.maximum(0, remainders)
            charged = sold_residual @ rates
            drip += sold_residual.sum()
            drip_fees += charged
            adjustment += np.maximum(-remainders, 0).sum()
            available = cash + remainders.sum() - charged
            budget = fixed_budget(previous_lot, available, weights, valid, rates)[0]
            nominal = np.zeros(len(ids))
            nominal[valid] = np.floor(budget[valid] / raw[valid])
            filled = np.zeros(len(ids))
            filled[valid] = nominal[valid] * raw[valid]
            fee = abs(filled - previous_lot) @ rates
            cash = opening - filled.sum() - fee - charged
            require(cash >= -1e-7, "H28 lots non financés")
            total_fees += fee + charged
            holding = np.divide(filled, panel["marks"][t], out=np.zeros(len(ids)), where=valid)
            for j in np.flatnonzero(weights):
                lines.append(
                    (
                        name,
                        days[t - 1],
                        days[t],
                        ids[j],
                        weights[j],
                        raw[j],
                        opening,
                        budget[j],
                        previous_lot[j],
                        filled[j],
                        nominal[j],
                    )
                )
        if t < end:
            require(
                not ((holding > 0) & (panel["last"] == t) & np.isfinite(panel["terms"][:, 0])).any(),
                "H28 retrait imprévu",
            )
            idle.append(cash / (cash + holding @ panel["marks"][t]))
    require((holding == 0).all(), "H28 clôture entière")
    metrics = {
        "intervals": len(idle),
        "order_dates": len(orders),
        "target_lines": len(lines),
        "whole_final_usd": cash,
        "whole_fees_usd": total_fees,
        "whole_mean_cash_weight": np.mean(idle),
        "whole_max_cash_weight": np.max(idle),
        "drip_residual_sales_usd": drip,
        "drip_residual_fees_usd": drip_fees,
        "adjustment_debits_usd": adjustment,
        "whole_delisted": 0,
        "whole_blocked": 0,
    }
    return metrics, lines


def verify_whole_lots(audit, market, targets, initial, reported, fractional):
    archive = LITERATURE / "whole_shares_accounts.csv"
    order_path = LITERATURE / "whole_shares_orders.csv"
    reported_lots = table(archive).set_index("portfolio")
    class_archive = LITERATURE / "whole_shares_berkshire.csv"
    alternate_class = table(class_archive).set_index("portfolio")
    observed = table(order_path, parse_dates=["decision", "execution"])
    require(
        len(observed) == len(fractional) == 1522 and set(alternate_class.index) == set(reported_lots.index),
        "H28 effectifs d'ordres entiers",
    )
    trade_list = []
    _, _, changes = limited_actions()
    split = changes[
        changes.kind.isin(["forward_splits", "reverse_splits", "stock_dividends"])
        & changes.ex_date.ge("2023-04-03")
    ]
    for name, row in reported_lots.iterrows():
        orders = selected_orders(market, targets, initial, "primary", name)
        block = lit_panel(market, orders)
        metrics, lines = whole_lots(block, split, name)
        trade_list += lines
        part = observed[observed.portfolio.eq(name)]
        benchmark = reported.loc["primary", name, "central"]
        metrics.update(
            fractional_final_usd=benchmark.final_usd,
            fractional_fees_usd=benchmark.fees_usd,
            whole_minus_fractional_usd=metrics["whole_final_usd"] - benchmark.final_usd,
            fractional_below_one=part.fractional_below_one.sum(),
            fractional_buy_below_one=part.fractional_buy_below_one.sum(),
            whole_below_one=part.whole_below_one.sum(),
            unaffordable_names_whole=part[part.whole_below_one].security_id.nunique(),
        )
        for label, value in metrics.items():
            same(value, row[label], "H28 entiers " + name + " " + label, 1e-6)
        audit.account(
            "H28",
            archive,
            name=STUDY_NAMES[name][1] + " · parts entières",
            start="2023-04",
            final=metrics["whole_final_usd"],
            level="journal",
            original=order_path,
        )
        # Relecture de la seule variante publiée où BRK.B sert à l'exécution de BRK.A.
        require("BRK.B#0" not in set(block["ids"]), "H28 classe B déjà présente")
        switch = {
            t: {("BRK.B#0" if s == "BRK.A#0" else s): w for s, w in allocations.items()}
            for t, allocations in orders.items()
        }
        result, details = whole_lots(lit_panel(market, switch), split, name)
        class_b = [line for line in details if line[3] == "BRK.B#0"]
        check = alternate_class.loc[name]
        same(
            [
                len(class_b),
                sum(line[-1] > 0 for line in class_b),
                metrics["whole_final_usd"],
                result["whole_final_usd"],
                result["whole_final_usd"] - metrics["whole_final_usd"],
                result["whole_fees_usd"],
            ],
            check.to_numpy(float),
            "H28 classe B " + name,
            1e-6,
        )
    cols = [
        "portfolio",
        "decision",
        "execution",
        "security_id",
        "target_weight",
        "raw_open",
        "whole_account_before",
        "whole_target_budget",
        "whole_prior_value",
        "whole_filled_value",
        "whole_target_units",
    ]
    computed = pd.DataFrame(trade_list, columns=cols).merge(
        fractional, on=["portfolio", "execution", "security_id"], validate="one_to_one"
    )
    computed["fractional_target_budget"] = computed.fractional_filled_value
    computed["fractional_below_one"] = computed.fractional_target_budget < computed.raw_open
    computed["fractional_buy_below_one"] = computed.fractional_below_one & (
        computed.fractional_target_budget > computed.fractional_prior_value + 1e-8
    )
    computed["whole_below_one"] = computed.whole_target_units.eq(0)
    idx = ["portfolio", "decision", "execution", "security_id"]
    actual = computed.set_index(idx).sort_index()
    reference = observed.set_index(idx).sort_index()
    require(actual.index.equals(reference.index) and set(actual) == set(reference), "H28 titres des lots")
    for field in reference:
        same(actual[field], reference[field], "H28 ligne en parts entières " + field, 1e-6)
    audit.evidence_row(
        "H28",
        "Parts entières et classes Berkshire",
        "1 522 lignes de six comptes, droits de fractionnement, liquidités et rotation vérifiés. "
        f"H28 termine à {usd(reported_lots.loc['H28', 'whole_final_usd'])} et "
        f"{usd(alternate_class.loc['H28', 'class_b_whole_usd'])} dans la sensibilité publiée sur la classe B.",
        order_path,
    )


def verify_attribution(audit, market, filled, summary):
    source_file = LITERATURE / "network_attribution.csv"
    attribution = table(source_file)
    days = market["days"]
    start = days.get_loc(pd.Timestamp("2023-04-03"))
    carried = {}
    for portfolio in ("H28", "SPY", "initial_50"):
        orders = filled[filled.portfolio.eq(portfolio)]
        basket = orders.pivot(index="execution", columns="security_id", values="fractional_filled_value").fillna(
            0.0
        )
        columns = market["ids"].get_indexer(basket.columns)
        marks = pd.DataFrame(market["opens"][start:, columns], index=days[start:], columns=basket.columns).ffill()
        quantity = (basket / marks.loc[basket.index]).reindex(marks.index).ffill().fillna(0.0)
        holdings = (quantity * marks).iloc[:-1].fillna(0.0)
        profit = (quantity * marks.diff().shift(-1)).iloc[:-1].fillna(0.0)
        carried[portfolio] = (holdings, profit)
    positions, pnl = carried["H28"]
    result = pd.DataFrame({"sessions_held": (positions > 0).sum(), "gain_usd": pnl.sum()})
    result = result.loc[result.sessions_held > 0]
    net = {"gain_usd": summary.loc[("primary", "H28", "central"), "final_usd"] - CAPITAL}
    for control in ("SPY", "initial_50"):
        allocation, profits = carried[control]
        growth = profits.sum(axis=1) / allocation.sum(axis=1)
        extra = pnl - positions.mul(growth, axis="index")
        # Accumuler les contributions en ordre chronologique dans la référence.
        total = np.zeros(len(extra.columns))
        for t, move in enumerate(growth):
            total = total * (1 + move) + extra.iloc[t].to_numpy()
        key = "active_vs_" + control.lower() + "_usd"
        result[key] = pd.Series(total, index=extra.columns)
        net[key] = net["gain_usd"] + CAPITAL - summary.loc[("primary", control, "central"), "final_usd"]
    actual = attribution[attribution.component.eq("holding")].set_index("security_id").drop(columns="component")
    require(set(result.index) == set(actual.index), "H28 attribution, titres")
    same(result.reindex(actual.index).to_numpy(), actual.to_numpy(), "H28 attribution", 1e-6)
    joins = attribution[attribution.component.ne("holding")].set_index("component")
    for field, value in net.items():
        total = result[field].sum()
        same(
            [total, value - total, value],
            joins.loc[["holdings_total", "fees", "net_change"], field],
            "H28 réconciliation des contributions " + field,
            1e-6,
        )
    audit.evidence_row(
        "H28",
        "Attribution du gain",
        f"Les {len(result)} actions expliquent {usd(result.gain_usd.sum())} avant frais. "
        f"Première contribution brute, {result.gain_usd.idxmax()} avec {usd(result.gain_usd.max())}.",
        source_file,
    )


def verify_rights(audit, market, daily, targets, jumps):
    """Retrouver les pièces supplémentaires H29, sans altérer la courbe scellée."""
    event_path = LITERATURE / "corporate_actions_events.csv"
    events = table(event_path, parse_dates=["begin", "end"])
    days, ids = market["days"], market["ids"]
    require(len(events) == len(jumps) == 6, "H29 opérations signalées")
    for item in events.itertuples():
        batch = jumps[
            (jumps.portfolio == item.portfolio)
            & (jumps.entry == item.begin)
            & (jumps.security_id == item.security_id)
            & (jumps.period == item.period)
        ]
        require(len(batch) == 1, "H29 événement unique")
        line = batch.iloc[0]
        j = ids.get_loc(item.security_id)
        next_day = days.get_loc(item.begin) + 1
        require(days[next_day] == item.end, "H29 opération à la séance suivante")
        same(
            [
                line.prior_weight,
                line.position,
                line.position / line.raw_start,
                line.raw_start,
                market["raw_open"][next_day, j],
                line.factor,
                line.position * (line.factor - 1),
            ],
            [
                item.prior_weight,
                item.prior_position_usd,
                item.raw_shares_before,
                item.before_raw_open,
                item.after_raw_open,
                item.sealed_factor,
                item.sealed_move_usd,
            ],
            "H29 variation du titre",
            1e-6,
        )

    def sale_cost(t, j):
        return rates_known(np.array([market["liquidity"][t - 1, j]]), np.array([False]))[0]

    history = daily[daily.period.eq("historical") & daily.spec.eq("central")]
    hwm = ids.get_loc("HWM#0")
    arconic = table(LITERATURE / "corporate_actions_arconic.csv", parse_dates=["sale"]).set_index("portfolio")
    deltas = {}
    for case in jumps[jumps.security_id.eq("ARNC#0")].itertuples():
        portfolio = case.portfolio
        archived = arconic.loc[portfolio]
        quantity = case.position / case.raw_start
        ex = days.get_loc(case.entry) + 1
        child = market["raw_open"][ex, ids.get_loc("ARNC#0")] / 4
        same(case.factor, child / case.raw_start, "H29 jambe enfant")
        factor = (child + market["raw_open"][ex, hwm]) / case.raw_start
        active = portfolio != "initial_500"
        if active:
            future = min(d for d in targets[portfolio] if d > case.entry)
            require(targets[portfolio][future] == {"SPY#0": 1.0}, "H29 réallocation intégrale après ARNC")
            sold = days.get_loc(future) + 1
        else:
            sold = len(days) - 1
        require(archived.sale == days[sold], "H29 date de vente HWM")
        cost = sale_cost(sold, hwm)
        adjusted_quantity = quantity * market["raw_open"][ex, hwm] / market["opens"][ex, hwm]
        proceeds = adjusted_quantity * market["opens"][sold, hwm] * (1 - cost)
        if active:
            account = history[history.portfolio.eq(portfolio)].set_index("realization")
            opening = account.at[days[sold], "equity"]
            order = account.loc[days[sold + 1]]
            require(order.blocked == order.delisted == 0, "H29 revente des droits sans blocage")
            same(order.exposure, 1.0, "H29 exposition complète après distribution")
            ratio = (proceeds / 1.0005) / (opening - order.fees)
            contribution = ratio * account.equity.iloc[-1]
            corrected = account.equity.copy()
            stamp = days[ex : sold + 1]
            corrected.loc[stamp] += market["opens"][ex : sold + 1, hwm] * adjusted_quantity
            corrected.loc[corrected.index > days[sold]] *= 1 + ratio
            same(corrected.iloc[-1] - account.equity.iloc[-1], contribution, "H29 supplément HWM")
            for label, series in (("sealed", account.equity), ("supplemental", corrected)):
                levels = series.to_numpy()
                realized = levels / np.r_[CAPITAL, levels[:-1]] - 1.0
                avg = np.mean(realized[account.prior_weak_spy]) * 1e4
                same(
                    [drawdown(levels), avg],
                    [archived[label + "_max_drawdown"], archived[label + "_prior_weak_mean_bps"]],
                    "H29 risque de la correction HWM",
                    1e-7,
                )
        else:
            contribution = proceeds
        same(
            [quantity, quantity / 4, quantity, factor, cost * 1e4, proceeds, contribution],
            [
                archived.raw_parent_shares,
                archived.child_shares_already_credited,
                archived.new_hwm_shares,
                archived.corrected_both_legs_open_factor,
                archived.hwm_sale_cost_bps,
                archived.hwm_net_sale_usd,
                archived.terminal_hwm_delta_usd,
            ],
            "H29 règlement ARNC/HWM",
            1e-6,
        )
        deltas[portfolio] = contribution
    whiting = table(LITERATURE / "corporate_actions_whiting.csv").iloc[0]
    pre = jumps[jumps.security_id.eq("WLL#0")].iloc[0]
    require(pre.portfolio == "initial_500" and pre.period == "historical", "H29 compte WLL")
    legacy = pre.position / pre.raw_start
    old, survivor = ids.get_indexer(["WLL#0", "CHRD#0"])
    at = days.get_loc(pre.entry)
    merged = days.get_loc(pd.Timestamp("2022-07-01"))
    last = merged - 1
    units = pre.position / market["opens"][at, old]
    uncorrected = units * market["closes"][last, old] * (1 + market["rates"][old, 0])
    common, wa, wb = legacy * np.array([0.013355796, 0.0523756707, 0.0261878353])
    require(max(common, wa, wb) < 0.5, "H29 arrondi des droits Whiting")
    balance = (
        common
        * market["raw_open"][at + 1, old]
        / market["opens"][at + 1, old]
        * market["closes"][last, old]
        / market["raw_close"][last, old]
    )
    # Le supplément publié passe à CHRD au cours de clôture de la fusion.
    same(market["raw_close"][merged, survivor], 109.30, "H29 cours de fusion")
    shares = balance * 0.5774
    cash = 6.25 * balance
    total_chord = cash + shares * market["raw_close"][merged, survivor] / market["closes"][
        merged, survivor
    ] * market["opens"][-1, survivor] * (1 - sale_cost(len(days) - 1, survivor))
    warrants = 0.99 * (11.25 * wa + 10.5 * wb)
    same(
        [legacy, common, wa, wb, shares, cash, uncorrected, total_chord, warrants, 0.0],
        [
            whiting.raw_predecessor_shares,
            whiting.new_common_shares,
            whiting.new_warrants_a,
            whiting.new_warrants_b,
            whiting.chord_shares_received,
            whiting.merger_cash_received,
            whiting.sealed_wll_cash_at_exit_usd,
            whiting.fractional_common_and_merger_cash_terminal_usd,
            whiting.illustrative_warrant_net_cash_usd,
            whiting.whole_holder_terminal_usd,
        ],
        "H29 règlements WLL/CHRD",
        1e-7,
    )
    cases = {
        "fractional_parent": ("droits corrigés", 0.0),
        "fractional_warrants_sold_at_merger": ("bons vendus", total_chord + warrants - uncorrected),
        "fractional_no_warrant_value": ("bons sans valeur", total_chord - uncorrected),
        "wll_rights_rounded_per_holder": ("droits arrondis", -uncorrected),
    }
    archive = LITERATURE / "corporate_actions_accounts.csv"
    for row in table(archive).itertuples():
        _, name = STUDY_NAMES[row.portfolio]
        suffix, other = cases[row.scenario]
        first = history.loc[history.portfolio.eq(row.portfolio), "equity"].iat[-1]
        effect = deltas[row.portfolio]
        final = first + effect + other
        same(
            [first, effect, other, final],
            [row.sealed_final_usd, row.arnc_delta_usd, row.wll_delta_usd, row.supplemental_final_usd],
            "H29 titres corrigés " + row.portfolio,
            1e-6,
        )
        audit.account(
            "H29",
            archive,
            name=name + " · " + suffix,
            start="2018-01",
            final=final,
            level="journal",
            original=event_path,
        )
    audit.evidence_row(
        "H29",
        "Correction des droits en historique",
        f"ARNC apporte {usd(deltas['H29'])} au compte H29 et {usd(deltas['initial_500'])} "
        f"au panier initial. Les {usd(uncorrected)} attribués à WLL dans ce panier sont remplacés "
        f"par {usd(total_chord + warrants)}, {usd(total_chord)} ou zéro selon les trois cas publiés.",
        archive,
    )


def verify_literature(audit, calendar):
    filings, explicit, annual = dated_records()
    market = literature_market(calendar, filings, explicit)
    targets, initial = known_baskets()
    verify_lists(audit, market, filings, explicit, annual, targets, initial)
    daily, reported, jumps, fills = literature_accounts(audit, market, targets, initial)
    verify_lit_inference(audit, daily, reported)
    verify_whole_lots(audit, market, targets, initial, reported, fills)
    verify_attribution(audit, market, fills, reported)
    verify_rights(audit, market, daily, targets, jumps)
    audit.card(
        "H27",
        "journal",
        "129 décisions retrouvées depuis les clôtures. Sur 21 mois, 14 673,12 $ contre 14 764,30 $ pour SPY. P corrigée 0,9708.",
        "Des commutations fréquentes coûtent cher. Les ouvertures proviennent de barres, avec des écarts aux enchères sur IEF.",
        ORDERS,
    )
    audit.card(
        "H28",
        "journal",
        "85 sélections par réseau contrôlées. Sur 21 mois, 18 098,18 $ en fractions et 16 186,15 $ en parts entières contre 14 764,30 $ pour SPY en fractions.",
        "P corrigée 0,6075. Forte sensibilité au prix unitaire des actions, au solde liquide et à quelques titres. Les quantités entières supposent le cours d’ouverture observable.",
        ORDERS,
    )
    audit.card(
        "H29",
        "journal",
        "367 sélections et dates de dépôt contrôlées. Solde principal 14 743,53 $, SPY 14 764,30 $. Solde 2018–2024 après correction ARNC 23 166,19 $.",
        "La courbe historique conserve l’omission de la jambe HWM. Les droits corrigés sont un solde séparé. La p corrigée 0,9708 porte sur les 21 mois principaux.",
        LITERATURE / "filings.csv.gz",
    )


def run_audit(export=False):
    """Le contenu des archives est le seul paramètre du contrôle."""
    audit = catalogue()
    calendar = session_table()
    print("H01–H02. Prévisions intrajournalières et opérations", flush=True)
    verify_intraday(audit)
    print("H03–H13. Portefeuilles, cohortes et événements", flush=True)
    daily = verify_lab(audit)
    verify_earnings(audit)
    verify_minutes(audit, daily, calendar)
    verify_analysts(audit, daily, calendar)
    print("H03–H13 et H17–H18. Origine des données, signaux et frais", flush=True)
    market = h03_inputs(calendar)
    weights = stationary_weights(len(daily), 4000)
    social = verify_social(audit, calendar, daily, weights, market)
    records = h03_read_books(audit, market, social)
    check_h03_probabilities(audit, weights, records)
    del weights, records, social
    verify_prices(audit, daily, calendar)
    print("H14–H20. Nouvelles, chocs, listes mensuelles et fenêtres", flush=True)
    verify_negative(audit, calendar)
    verify_shocks(audit, calendar, market)
    verify_monthly(audit, calendar)
    verify_patterns(audit, calendar)
    etf = etf_minutes(calendar)
    confirm_shocks(audit, calendar, etf)
    confirm_patterns(audit, calendar, etf)
    print("H21–H25. Enchères, distributions et classements", flush=True)
    verify_nights(audit, calendar)
    review_execution_notes(audit)
    print("H26. Horodatages, étiquettes et probabilités", flush=True)
    verify_documents(audit, calendar)
    print("H27–H29. Décisions, réallocations et droits", flush=True)
    verify_literature(audit, calendar)
    audit.finish(export=export)
    return audit


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exporter", action="store_true", help="Écrire les fiches et les tableaux de contrôle")
    args = parser.parse_args()
    run_audit(args.exporter)


def development_assets(calendar):
    """Aligner identifiants, ouvertures et clôtures de l'univers déjà nettoyé.

    L'archive des deux dernières années de H17 et H18 donne un contrôle
    supplémentaire des conventions de marquage et des coûts.
    """
    securities = table(NAMES).set_index("security_id")
    stocks = securities.loc[securities.security_type.isin(["common", "adr"]) & ~securities.too_short]
    n = len(stocks)
    funds = ["SPY#0", "BIL#0"]
    columns = stocks.index.append(pd.Index(funds))
    require(columns.is_unique and n == 8119, "H04–H13 univers de cotation")
    start = table(
        PRICES,
        filters=[("security_id", "=", "SPY#0"), ("ts_utc", "<", pd.Timestamp("2018-01-01", tz="UTC"))],
        columns=["ts_utc"],
    )
    pre = pd.DatetimeIndex(start.ts_utc).tz_convert("America/New_York").tz_localize(None).normalize()
    days = dates(pre.sort_values().append(calendar.index), ordered=True)
    require(len(days) == 2264, "H04–H13 calendrier étendu")
    shape = (len(days), len(columns))
    op, cl, raw, volume, ratio, delta, hi, lo = [np.full(shape, np.nan) for _ in range(8)]
    flags, seen, traded = [np.zeros(shape, dtype=bool) for _ in range(3)]
    for block in pq.ParquetFile(source(PRICES)).iter_batches(
        batch_size=400000,
        columns=[
            "security_id",
            "ts_utc",
            "open",
            "close",
            "high",
            "low",
            "adj_close",
            "volume",
            "traded",
            "suspect_print",
            "ret_adj",
        ],
    ):
        q = block.to_pandas()
        j = columns.get_indexer(q.security_id)
        use = j >= 0
        if not use.any():
            continue
        q = q.loc[use]
        i = days.get_indexer(q.ts_utc.dt.tz_convert("America/New_York").dt.tz_localize(None).dt.normalize())
        index = (i, j[use])
        require(
            i.min() >= 0 and not seen[index].any() and len(np.unique(i * shape[1] + index[1])) == len(i),
            "H04–H13 date ou doublon",
        )
        seen[index] = True
        traded[index] = q.traded
        flags[index] = q.suspect_print
        raw[index] = q.close
        delta[index] = q.ret_adj
        volume[index] = q.volume * q.close
        ratio[index] = q.adj_close / q.close
        op[index] = q.open.where((q.open / q.close).between(1 / 3, 3)) * ratio[index]
        hi[index] = q.high * ratio[index]
        lo[index] = q.low * ratio[index]
        cl[index] = q.adj_close
    volume[~traded & np.isfinite(raw)] = 0.0
    volume[flags] = np.nan
    op[flags | ~traded] = cl[flags | ~traded] = ratio[flags] = np.nan
    usable = traded & ~flags
    hi[~usable] = lo[~usable] = np.nan
    after = []
    neutralized = 0
    for j in np.flatnonzero(flags.any(axis=0)):
        rows = np.flatnonzero(seen[:, j])
        a, b = delta[rows[:-1], j], delta[rows[1:], j]
        uses_next = ((a >= 1) & (b <= -0.5) | (a <= -0.5) & (b >= 1)) & (a < 3) & (a > -0.9)
        for t in rows[:-1][uses_next]:
            require(flags[t, j], "H04–H13 masque de retournement")
            after.append((t, j, raw[t, j], traded[t, j]))
        # Au retour de cotation après un cours exclu, le nettoyage neutralise
        # une appréciation éventuelle. La baisse reste portée au compte.
        valid = np.flatnonzero(np.isfinite(cl[:, j]))
        if len(valid) < 2:
            continue
        crossed = np.diff(np.cumsum(flags[:, j])[valid]) > 0
        left, right = valid[:-1][crossed], valid[1:][crossed]
        reductions = np.ones(len(days))
        reductions[right] = np.minimum(cl[left, j] / cl[right, j], 1)
        neutralized += int((reductions < 1).sum())
        reductions = reductions.cumprod()
        op[:, j] *= reductions
        cl[:, j] *= reductions
        hi[:, j] *= reductions
        lo[:, j] *= reductions
    age = np.cumsum(traded[:, :n], axis=0, dtype="int16")
    require(np.array_equal(age[-1], stocks.traded_days), "H04–H13 nombre de séances cotées")
    del delta, seen, traded
    raw[flags] = np.nan
    liq = pd.DataFrame(volume).rolling(20, min_periods=10).median().to_numpy()
    eligible = usable & (raw >= 5) & (liq >= 1e6)
    fees = np.full((len(days), n), 0.01)
    for lower, unit in ((1e6, 0.004), (1e7, 0.0015), (1e8, 0.0005)):
        fees[1:][liq[:-1, :n] >= lower] = unit
    exit_rates = stocks[[f"exit_return_{tag}" for tag in ("base", "optimistic", "pessimistic")]].copy()
    exit_rates.loc[stocks.alive_at_end] = np.nan
    archive = ROOT / "data/remaining/monthly"
    for label, values in (
        ("open", op[-502:, :n]),
        ("close", cl[-502:, :n]),
        ("cost_bps", fees[-502:] * 10000),
        ("exits", exit_rates),
    ):
        cached = table(archive / (label + ".parquet"))
        if label == "exits":
            require(cached.index.equals(stocks.index), "H17–18 identités de sortie")
        else:
            require(
                cached.index.equals(days[-502:]) and cached.columns.equals(stocks.index),
                "H17–18 alignement de la matrice " + label,
            )
        np.testing.assert_allclose(
            np.asarray(values),
            cached.to_numpy(),
            rtol=1e-14,
            atol=1e-13,
            equal_nan=True,
            err_msg="H17–18 " + label,
        )
    return {
        "days": days,
        "stocks": stocks,
        "opens": op[:, :n],
        "closes": cl[:, :n],
        "raw": raw[:, :n],
        "high": hi[:, :n],
        "low": lo[:, :n],
        "dollars": volume[:, :n],
        "age": age,
        "factor": pd.DataFrame(ratio[:, :n]).ffill().to_numpy(),
        "announced_factor": ratio,
        "liquidity": liq[:, :n],
        "eligible": eligible[:, :n],
        "fees": fees,
        "rates": exit_rates.to_numpy(),
        "spy": op[:, n],
        "spy_close": cl[:, n],
        "bil": op[:, n + 1],
        "reversals": after,
        "discounts": neutralized,
    }


def best_columns(scores, allowed, n):
    """Tri stable par ordre des colonnes à score égal."""
    known = np.flatnonzero(allowed & np.isfinite(scores))
    require(len(known) >= n, "Nombre insuffisant de titres notés")
    return known[np.argsort(-scores[known], kind="stable")[:n]]


def development_lists(dev):
    days = dev["days"]
    rows = np.flatnonzero(~days.to_period("M").duplicated())[-85:]
    require(days[rows[0]] == pd.Timestamp("2017-12-01"), "H04 et H05 décision initiale")
    attention = list(zip(*dev["reversals"]))
    if attention:
        require(max(attention[1]) < len(dev["stocks"]), "H04–H13 mouvement au sein des ETF")
    scores = table(ROOT / "data/ml/step5_ml_rank_scores.parquet")
    require(
        scores.columns.equals(dev["stocks"].index) and scores.index.equals(days[rows[1:]]), "H08 jours et titres"
    )
    require(np.array_equal(scores.notna(), dev["eligible"][rows[1:]]), "H08 admissibilité des scores")
    rules = {key: {} for key in ("momentum", "liquid500", "ml_rank")}
    for i, t in enumerate(rows):
        day = days[t]
        liquid = dev["eligible"][t]
        strength = dev["closes"][t] / dev["closes"][t - 252] - 1
        rules["momentum"][day] = best_columns(strength, liquid, 50)
        rules["liquid500"][day] = best_columns(dev["liquidity"][t], liquid, 500)
        if i:
            rules["ml_rank"][day] = best_columns(scores.iloc[i - 1].to_numpy(), liquid, 50)
    return rows, rules


def matching_cells(left, right, label):
    """L'absence de cotation doit se trouver exactement aux mêmes emplacements."""
    left, right = np.asarray(left), np.asarray(right)
    require(np.array_equal(np.isnan(left), np.isnan(right)), label + " données manquantes")
    same(left[~np.isnan(left)], right[~np.isnan(right)], label, tol=5e-10)


def growth_after_entry(dev, start, column, horizon, scenario=0, *, to_close=False):
    """Brut et SPY pour les observations archivées de H08 à H11.

    À la clôture du jour h, une sortie le jour même est déjà prise en compte.
    À l'ouverture suivante, une radiation sur cette nouvelle séance reste à venir.
    """
    start = np.asarray(start)
    end = start + horizon - int(to_close)
    usable = (start >= 0) & (end < len(dev["days"])) & (column >= 0)
    i, j, k = start[usable], column[usable], end[usable]
    entry = dev["opens"][i, j]
    last = dev["last"][j]
    proceeds = dev["rates"][j, scenario]
    flag = np.isfinite(proceeds) & (last < i + horizon)
    marks = dev["cl_marks"] if to_close else dev["op_marks"]
    benchmark = dev["spy_close"] if to_close else dev["spy"]
    sold = marks[k, j].copy()
    sold[flag] = dev["closes"][last[flag], j[flag]] * (1 + proceeds[flag])
    raw = np.full(len(start), np.nan)
    spy = raw.copy()
    raw[usable] = sold / entry - 1
    spy[usable] = benchmark[k] / dev["spy"][i] - 1
    return raw, spy


def check_scores(dev, orders):
    scores = table(ROOT / "data/ml/step5_ml_rank_scores.parquet")
    actual = table(LAB / "ml/step5_ml_rank_monthly.csv")
    comparison = table(LAB / "ml/step5_ml_rank_deciles.csv")
    entries = dev["days"].get_indexer(scores.index) + 1
    deciles = []
    for r in actual.itertuples():
        i = r.Index
        x = scores.iloc[i].to_numpy()
        decision = scores.index[i]
        chosen = orders[decision]
        opening = np.full(len(x), entries[i])
        outcome, _ = growth_after_entry(dev, opening, np.arange(len(x)), entries[i + 1] - entries[i])
        ok = np.isfinite(x) & np.isfinite(outcome)
        known = outcome[ok]
        order_ranks = np.argsort(np.argsort(x[ok], kind="stable"))
        bucket = np.ceil((order_ranks + 1) / len(known) * 10)
        values = np.array([known[bucket == k].mean() for k in range(1, 11)])
        deciles.append(values)
        selected = outcome[chosen]
        selected = selected[np.isfinite(selected)]
        same(
            [
                len(known),
                stats.spearmanr(x[ok], known).statistic,
                known.mean(),
                selected.mean(),
                np.mean(selected < 0),
                values[-1] - values[0],
            ],
            [r.stocks, r.rank_correlation, r.universe_mean, r.top50_mean, r.top50_share_lost, r.top_minus_bottom],
            "H08 résultats bruts " + str(decision.date()),
        )
    same(np.mean(deciles, axis=0), comparison.mean_monthly_return, "H08 dix groupes de scores")


def announced_in_window(schedule, filers, filings, names, decisions, offsets):
    """Relire le placement dans le calendrier indiqué, y compris son effet de bord.

    Avec un calendrier tronqué, toute date de dépôt antérieure aboutit sur
    la séance zéro. Comparer au calendrier étendu pour repérer les faux rejets.
    """
    require(schedule.is_unique and schedule.is_monotonic_increasing, "H11 ordre du calendrier")
    positions = schedule.get_indexer(decisions)
    require((positions >= 0).all(), "H11 décision absente du calendrier")
    recorded = pd.MultiIndex.from_arrays([filers, schedule.searchsorted(filings)])
    return np.logical_or.reduce(
        [pd.MultiIndex.from_arrays([names, positions + offset]).isin(recorded) for offset in offsets]
    )


def notes_weights(audit, dev, calendar):
    path = EVENTS / "analyst_study/portfolio_signals.parquet"
    decisions = table(
        path,
        columns=[
            "decision_date",
            "decision_row",
            "decision_idx",
            "col",
            "cik",
            "security_id",
            "tradable_a3",
            "past_earnings",
        ],
    )
    row = dev["days"].get_indexer(decisions.decision_date)
    col = dev["stocks"].index.get_indexer(decisions.security_id)
    same(row, decisions.decision_row, "H11 séance complète")
    all_notes = table(
        EVENTS / "analyst_study/events.parquet",
        columns=[
            "security_id",
            "col",
            "cik",
            "entry_date",
            "entry_idx",
            "tradable",
            "positive",
            "family",
            "near_earnings",
            "ab_20_base",
        ],
    )
    coverage = {s.partition("#")[0] for s in set(all_notes.security_id) | set(decisions.security_id)}
    covered = dev["stocks"].index[dev["stocks"].symbol.isin(coverage)]
    for frame in (all_notes, decisions):
        same(covered.get_indexer(frame.security_id), frame.col, "H11 colonne de cotation")
    same(calendar.index.get_indexer(decisions.decision_date), decisions.decision_idx, "H11 date de décision")
    eligible = (row >= 0) & (col >= 0) & dev["eligible"][row, col]
    require(np.array_equal(eligible, decisions.tradable_a3), "H11 admissibilité des décisions")
    notices = table(
        SEC_FILINGS,
        filters=[("form", "=", "8-K"), ("filing_date", "<=", END)],
        columns=["cik", "items", "filing_date"],
    )
    keep = notices["items"].str.contains(r"\b2\.02\b", na=False)
    notices = notices[keep].dropna(subset=["cik", "filing_date"])
    notice_days = dates(notices.filing_date, "1900-01-01")
    inputs = (notices.cik, notice_days, decisions.cik, decisions.decision_date, (-2, -1))
    past = announced_in_window(calendar.index, *inputs)
    require(np.array_equal(past, decisions.past_earnings), "H11 exclusions antérieures à la décision")
    # Un dépôt ancien se projette sur la séance n° 0 si le calendrier vient
    # d'être tronqué. Compter uniquement les écarts de date au filtre décrit.
    full_days = dev["days"]
    dated = announced_in_window(full_days, *inputs)
    boundary = decisions[eligible & past & ~dated]
    require(not (eligible & dated & ~past).any(), "H11 exclusions manquantes")
    require(boundary.decision_date.max() <= pd.Timestamp("2018-01-04"), "H11 autre écart de calendrier")
    last_publications = notices.loc[notice_days < calendar.index[0]].groupby("cik").filing_date.max()
    recent = boundary.cik.map(last_publications)
    require(recent.notna().all() and recent.max() < "2017-12-29", "H11 audit des 8-K anciens")
    potential = table(EVENTS / "earnings_events.parquet", columns=["announced", "filed", "cik"])
    announcements = potential.announced.fillna(potential.filed)
    groups = (potential.cik, announcements, all_notes.cik, all_notes.entry_date, (-2, -1, 0, 1))
    require(
        np.array_equal(announced_in_window(calendar.index, *groups), all_notes.near_earnings),
        "H11 groupes de proximité",
    )
    full = announced_in_window(full_days, *groups)
    excess = all_notes[all_notes.tradable & all_notes.near_earnings & ~full]
    require(
        excess.entry_date.max() <= pd.Timestamp("2018-01-04")
        and excess.family.eq("rating").all()
        and not (all_notes.tradable & full & ~all_notes.near_earnings).any(),
        "H11 effet de bord",
    )
    same([len(excess), excess.positive.sum(), len(boundary)], [140, 76, 51], "H11 écarts de date signalés")
    require(excess.ab_20_base.notna().all(), "H11 note sans mesure disponible à 20 jours")
    same(excess.groupby("entry_date").size(), [51, 48, 41], "H11 notes du 2 au 4 janvier 2018")
    same(boundary.groupby("decision_date").size(), [31, 20], "H11 décisions des 3 et 4 janvier 2018")
    last_event = announcements.loc[announcements < calendar.index[0]].groupby(potential.cik).max()
    for event in excess.sort_values(["entry_date", "security_id"]).itertuples():
        audit.cutoffs.append(
            {
                "population": "A1 et A2" if event.positive else "A1",
                "date_evenement": str(event.entry_date.date()),
                "reference": "entrée",
                "titre": event.security_id,
                "cik": int(event.cik),
                "derniere_publication_avant_2018": str(last_event.at[event.cik].date()),
            }
        )
    for event in boundary.sort_values(["decision_date", "security_id"]).itertuples():
        audit.cutoffs.append(
            {
                "population": "A3",
                "date_evenement": str(event.decision_date.date()),
                "reference": "décision",
                "titre": event.security_id,
                "cik": int(event.cik),
                "derniere_publication_avant_2018": str(last_publications.at[event.cik]),
            }
        )
    audit.evidence_row(
        "H11",
        "Effet de bord sur les exclusions",
        f"Le 2 janvier 2018 sert de date à tous les dépôts antérieurs. Du 2 au 4 janvier, "
        f"{len(excess)} notes admissibles dont {excess.positive.sum()} positives sont classées proches d’une "
        f"publication hors des dates prévues. Dans A3, {len(boundary)} relèvements écartés les 3 et 4 janvier "
        f"à cause de 8-K du {recent.min()} au {recent.max()}. Populations en partie communes. "
        "Seuls les indicateurs de date sont examinés, sans toucher aux comptes ou aux tests.",
        SEC_FILINGS,
    )
    selected = eligible & ~past
    periods = np.zeros_like(dev["eligible"], dtype=bool)
    # Chaque relèvement admissible couvre les vingt séances suivantes. Les
    # plages jointives forment une seule période avant traitement des suspensions.
    for t, j in zip(row[selected], col[selected]):
        periods[t : t + 20, j] = True
    missed = 0
    stale = 0
    for j in np.flatnonzero(periods.any(axis=0)):
        groups = np.flatnonzero(np.diff(np.r_[False, periods[:, j], False])).reshape(-1, 2)
        gaps = np.convolve(np.isnan(dev["closes"][:, j]).astype("int16"), np.ones(5, dtype="int16"), mode="full")[
            : len(periods)
        ]
        for lo, hi in groups:
            hits = np.flatnonzero(gaps[lo:hi] == 5)
            if len(hits):
                t = lo + hits[0]
                stale += 1
                periods[t:hi, j] = False
                missed += int(np.sum(selected & (col == j) & (row >= t) & (row < hi)))
    shifts = np.flatnonzero(np.any(periods[1:] != periods[:-1], axis=1)) + 1
    orders = {dev["days"][t]: np.flatnonzero(periods[t]) for t in shifts}
    weights = 1 / np.maximum(10, periods[shifts].sum(axis=1))
    refused = (periods[shifts] & ~dev["eligible"][shifts]).sum(axis=1) @ weights
    total = periods[shifts].sum(axis=1) @ weights
    summary = document(LAB / "analyst_study/summary.json")["portfolio_A3"]
    same(refused / total, summary["extra"]["untradable_share"], "H11 poids devenu non admissible")
    audit.evidence_row(
        "H11",
        "Calendrier des relèvements",
        f"{len(decisions)} relèvements à contrôler, {selected.sum()} signaux pour {len(shifts)} réallocations. "
        f"{stale} arrêts pour 5 clôtures absentes et {missed} relèvements ultérieurs dans ces périodes.",
        path,
    )
    return orders


def check_event_windows(audit, dev):
    for code, folder, identifier, horizons in (
        ("H10", "minute_study", "event_security", (1, 5, 20)),
        ("H11", "analyst_study", "security_id", (1, 5, 20, 60)),
    ):
        path = EVENTS / folder / "events.parquet"
        frame = table(path)
        t = dev["days"].get_indexer(frame.entry_date)
        j = dev["stocks"].index.get_indexer(frame[identifier])
        good = (t > 0) & (j >= 0)
        require(
            np.array_equal(good, frame.in_daily)
            and np.array_equal(good & dev["eligible"][t - 1, j], frame.tradable),
            code + " données de marché et admissibilité",
        )
        same(dev["fees"][t[good], j[good]] * 1e4, frame.cost_bps[good], code + " barème à l'ouverture")
        matching_cells(dev["liquidity"][t[good] - 1, j[good]], frame.liquidity[good], code + " liquidité connue")
        require(np.array_equal(frame.liquid, frame.liquidity.ge(1e8)), code + " seuil des 100 M")
        prefix = "ab_d" if code == "H10" else "ab_"
        for k, tag in enumerate(("base", "optimistic", "pessimistic")):
            for horizon in horizons:
                raw, spy = growth_after_entry(dev, t, j, horizon, k, to_close=True)
                name = f"{horizon}_{tag}"
                matching_cells(raw - spy, frame[prefix + name], code + " excès " + name)
                if code == "H11":
                    matching_cells(raw, frame["raw_" + name], "H11 brut " + name)
                    if horizon == 20:
                        net = (raw + 1) * (1 - frame.cost_bps / 10000) ** 2 - 1 - spy
                        matching_cells(net, frame["net_ab_" + name], "H11 net " + name)
            if code == "H11":
                for key, starts in (("placebo", t - 60), ("before", frame.before_row.to_numpy() - 19)):
                    raw, spy = growth_after_entry(dev, starts, j, 20, k, to_close=True)
                    matching_cells(raw - spy, frame["ab_" + key + "_" + tag], "H11 " + key)
        if code == "H10":
            trades = frame.tradable & ~frame.zero & frame.principal & frame.positive & frame.h1.notna()
            rows = np.unique(t[trades])
            totals = document(LAB / "minute_study/summary.json")["portfolio_usd"]
            intraday = CAPITAL * math.prod(dev["spy_close"][rows] / dev["spy"][rows] * 0.9995**2)
            hold = CAPITAL * dev["spy_close"][-1] / dev["spy"][-1761] * 0.9995**2
            same(
                [intraday, hold],
                [totals["spy_intraday_same_days"], totals["spy_buy_and_hold"]],
                "H10 deux références directement sur les prix de SPY",
            )
        audit.evidence_row(
            code,
            "Confrontation aux cotations",
            f"{len(frame)} événements. Admissibilité de la veille, barème de frais à l’ouverture "
            f"et écarts à SPY vérifiés sur {len(horizons)} horizons et trois conventions de retrait.",
            path,
        )


def prepare_marks(dev):
    dev["last"] = terminal_days(dev["closes"])
    dev["op_marks"] = pd.DataFrame(dev["opens"]).ffill().to_numpy()
    dev["cl_marks"] = pd.DataFrame(dev["closes"]).ffill().to_numpy()


def shares_in_circulation(dev):
    """Mettre les bénéfices dans l'échelle d'actions de la décision documentée."""
    _, _, actions = limited_actions()
    part = actions[actions.kind.isin(["forward_splits", "reverse_splits", "stock_dividends"])].copy()
    part["ratio"] = (part.new_rate / part.old_rate).where(part.kind.ne("stock_dividends"), part.rate)
    part = part.loc[np.isfinite(part.ratio) & part.ratio.gt(0)].drop_duplicates(
        ["symbol", "ex_date", "kind", "ratio"]
    )
    part["ex_date"] = pd.to_datetime(part.ex_date)
    meta = dev["stocks"][["symbol", "first_trade", "last_trade"]].assign(col=np.arange(len(dev["stocks"])))
    links = part.merge(meta, on="symbol")
    first, last = (
        links[name].dt.tz_convert("America/New_York").dt.tz_localize(None).dt.normalize()
        for name in ("first_trade", "last_trade")
    )
    links = links[links.ex_date.between(first, last + pd.Timedelta(days=5))]
    rows = dev["days"].searchsorted(links.ex_date)
    ratio = np.ones_like(dev["opens"])
    np.multiply.at(ratio, (rows, links.col.to_numpy()), links.ratio.to_numpy())
    return np.cumprod(ratio, axis=0, out=ratio)


def causal_four(ends, filings, today):
    """Quatre fins de trimestre distinctes au vu des seuls dépôts déjà connus."""
    known = np.flatnonzero(filings < today)
    if len(known) < 4:
        return np.array([], dtype=int)
    near = np.diff(ends[known]) <= 20
    if near.any():
        groups = np.split(known, np.flatnonzero(~near) + 1)
        known = np.array([max(g, key=lambda k: (filings[k], ends[k])) for g in groups])
    chosen = known[-4:]
    gaps = np.diff(ends[chosen])
    if len(chosen) < 4 or gaps.min() < 70 or gaps.max() > 110 or today - ends[chosen[-1]] > 200:
        return np.array([], dtype=int)
    return chosen


def earnings_by_date(dev, rows, points, requested, *, with_adr=False):
    """Réassembler uniquement les valeurs nécessaires aux listes archivées.

    H05 parcourt des fenêtres de quatre fins de période adjacentes dans la
    table entière. H12 et H13 forment leurs groupes après restriction aux
    publications déjà déposées. Un indicateur signale tout dépôt trop précoce.
    """
    units = shares_in_circulation(dev)
    factor = dev["factor"]
    calendar = dev["days"].to_numpy().astype("datetime64[D]").astype("int64")
    quarters = table(QUARTERS)
    dates(quarters.filed, "2009-01-01")
    quarters = quarters[~quarters.eps_suspect].sort_values(["cik", "period_end"])
    source_rows = quarters.groupby("cik").indices
    ends = quarters.period_end.to_numpy().astype("datetime64[D]").astype("int64")
    filed = quarters.filed.to_numpy().astype("datetime64[D]").astype("int64")
    filing_row = np.minimum(calendar.searchsorted(filed), len(calendar) - 1)
    amount = quarters.eps.to_numpy()
    common = dev["stocks"].security_type.eq("common").to_numpy()
    old = np.full((len(rows), len(common)), np.nan)
    modern = np.full((len(points), len(common)), np.nan)
    old_early = np.zeros_like(old, dtype=bool)
    new_early = np.zeros_like(modern, dtype=bool)
    inserted = np.zeros_like(old, dtype=bool)
    now = calendar[rows]
    for j, cik in enumerate(dev["stocks"].cik):
        if (not with_adr and not common[j]) or pd.isna(cik) or int(cik) not in source_rows:
            continue
        take = source_rows[int(cik)]
        if len(take) < 4:
            continue
        f, e = filed[take], ends[take]
        premature = f < e
        scaled = amount[take] * factor[filing_row[take], j]
        values = amount[take] * units[filing_row[take], j]
        good = (np.diff(e) >= 70) & (np.diff(e) <= 110)
        # Chaque bloc complet et continu prend le pas sur le précédent à
        # compter du lendemain du dernier dépôt reçu dans ce bloc.
        for first in np.flatnonzero(good[:-2] & good[1:-1] & good[2:]) if len(rows) else ():
            four = slice(first, first + 4)
            low = now.searchsorted(f[four].max(), side="right")
            high = now.searchsorted(e[first + 3] + 200, side="right")
            if low >= high:
                continue
            old[low:high, j] = scaled[four].sum() / factor[rows[low:high], j]
            old_early[low:high, j] = premature[four].any()
        for loc in np.flatnonzero(requested[:, j]):
            t = points[loc]
            chosen = causal_four(e, f, calendar[t])
            if len(chosen):
                modern[loc, j] = values[chosen].sum() / units[t, j]
                new_early[loc, j] = premature[chosen].any()
        # Des dépôts tardifs insérés entre deux fins déjà connues peuvent
        # rendre incomplète une fenêtre ancienne. Mesurer la dépendance de
        # la chronologie, sans recalculer une liste concurrente.
        for k in np.flatnonzero(np.maximum.accumulate(f) > f) if len(rows) else ():
            for loc in np.flatnonzero((now > f[k]) & (now <= e[k] + 200)):
                known = np.flatnonzero(f[: k + 1] < now[loc])[-4:]
                if len(known) == 4 and known[-1] - known[0] > 3:
                    gap = np.diff(e[known])
                    if gap.min() >= 70 and gap.max() <= 110:
                        inserted[loc, j] = True
    return old, modern, units, old_early, new_early, inserted, int((filed < ends).sum())


def check_eps_lists(audit, dev, rows):
    """Retrouver les titres de H05, E1, E2 et leurs témoins aux jours publiés."""
    report = document(LAB / "pe_eps_study/summary.json")
    funds = {"E1": "eps_growth", "E2": "eps_sector", "control_E1": "eligible_eps", "control_E2": "eligible_sector"}
    orders = {name: {} for name in [*funds.values(), "low_pe"]}
    days = dev["days"]
    chosen_dates = np.flatnonzero((np.arange(len(rows)) > 0) & (days[rows].month % 3 == 0))
    quarterly = rows[chosen_dates]
    require(len(quarterly) == len(report["decision_table"]) == 28, "H12–13 dates publiées")
    old, now = quarterly - 252, quarterly
    points = np.unique(np.r_[now, old])
    liquid = dev["liquidity"][rows]
    commons = dev["stocks"].security_type.eq("common").to_numpy()
    allowed = pd.DataFrame(np.where(dev["eligible"][rows] & commons, liquid, np.nan))
    top = (allowed.rank(axis=1, ascending=False, method="first") <= 1000).to_numpy()
    top_b = (allowed.rank(axis=1, ascending=False) <= 1000).to_numpy()
    requested = np.zeros((len(points), len(commons)), dtype=bool)
    for subset in (old, now):
        requested[points.searchsorted(subset)] |= top[chosen_dates]
    eps, modern, units, early, anomalous, inserted, bad = earnings_by_date(dev, rows, points, requested)
    selected_b = np.zeros_like(top_b)
    for i, t in enumerate(rows):
        pe = np.divide(dev["raw"][t], eps[i], out=np.full(len(commons), np.nan), where=eps[i] > 0)
        stocks = best_columns(-pe, top_b[i] & (pe >= 3), 50)
        selected_b[i, stocks] = True
        orders["low_pe"][days[t]] = stocks
    audit.evidence_row(
        "H05",
        "Dépôts et fenêtres de bénéfice",
        f"{bad} lignes non signalées suspectes ont une date de dépôt antérieure à la fin de période. "
        f"Sur les 85 listes, {(early & top_b).sum()} couples date-titre des 1 000 plus liquides "
        f"emploient une telle ligne, dont {(early & selected_b).sum()} retenus. "
        f"{(inserted & top_b).sum()} cas de fenêtre interrompue par un dépôt tardif.",
        QUARTERS,
    )
    sector = table(SECTORS, columns=["sector12"]).sector12.reindex(dev["stocks"].index).reset_index(drop=True)
    known_sector = (sector.notna() & sector.ne("unknown")).to_numpy()
    selected_by_model = {k: np.zeros((28, len(commons)), dtype=bool) for k in funds}
    touched = np.zeros((28, len(commons)), dtype=bool)
    for k, i in enumerate(chosen_dates):
        t = rows[i]
        day = days[t]
        previous, current = points.searchsorted([t - 252, t])
        a, b = modern[previous], modern[current]
        touched[k] = anomalous[previous] | anomalous[current]
        base = a * units[t - 252] / units[t]
        growth = np.divide(b - base, base, out=np.full(len(base), np.nan), where=base > 0)
        universe = top[i] & (a > 0) & (b > 0)
        classified = universe & known_sector
        rate = b / dev["raw"][t]
        quantile = pd.Series(rate).where(classified).groupby(sector).rank(pct=True)
        composite = (quantile + pd.Series(growth).where(classified).rank(pct=True)).to_numpy() / 2
        e1 = best_columns(growth, universe, 100)
        e2 = best_columns(composite, classified, 100)
        cheap = best_columns(-dev["raw"][t] / np.where(b > 0, b, np.nan), universe, 100)
        baskets = {
            "E1": e1,
            "E2": e2,
            "control_E1": np.flatnonzero(universe),
            "control_E2": np.flatnonzero(classified),
        }
        summary = report["decision_table"][k]
        require(summary["date"] == str(day.date()), "H12–13 calendrier")
        differing = (np.isnan(b) != np.isnan(eps[i])) | (np.abs(b - eps[i]) > 0.01 * np.abs(eps[i]))
        actual = {
            "eligible": int(universe.sum()),
            "E1_E2_overlap": len(set(e1) & set(e2)),
            "E2_test_B_identities": int(selected_b[i, e2].sum()),
            "E2_lowest_pe_100_eligible_no_floor": len(set(e2) & set(cheap)),
            "eps_differs_from_universe_data_top1000": int(np.sum(top[i] & differing)),
        }
        for name, ids in baskets.items():
            orders[funds[name]][day] = ids
            selected_by_model[name][k, ids] = True
            actual["n_" + name] = len(ids)
            if name in {"E1", "E2"} and k:
                actual[name + "_kept"] = selected_by_model[name][k - 1, ids].sum()
        for key, value in actual.items():
            same(value, summary[key], "H12–13 " + str(day.date()) + " " + key)
    for name, pairs in selected_by_model.items():
        weight = (pairs / pairs.sum(axis=1)[:, None]).mean(axis=0)
        groups = pd.Series(weight).groupby(sector).sum()
        known = report["sector_weights"][name]
        same(groups.reindex(list(known)).round(4), list(known.values()), "H12–13 poids sectoriels " + name)
        same(
            np.isfinite(dev["rates"][:, 0])[np.nonzero(pairs)[1]].mean(),
            report["portfolios"][name]["share_later_delisted_pairs"],
            "H12–13 titres disparus",
        )
        if name in ("E1", "E2"):
            control = selected_by_model["control_" + name]
            audit.evidence_row(
                "H1" + str(int(name[-1]) + 1),
                "Vérification des dépôts",
                f"{int(control.sum())} couples date-titre admissibles et {int(pairs.sum())} retenus. "
                f"Un bénéfice daté avant sa fin de période entre dans {(touched & control).sum()} couples admissibles, "
                f"dont {(touched & pairs).sum()} retenus. Rang, intersections, secteurs et retraits vérifiés.",
                QUARTERS,
            )
    return orders


def filing_surprises(dev):
    """Recouper les 8-K datés par CIK et retrouver les cinq scores de H09."""
    events = table(EVENTS / "earnings_events.parquet")
    days = dev["days"]
    ordinary = dev["stocks"].security_type.eq("common").to_numpy()
    cols = np.flatnonzero(ordinary)[events["column"].to_numpy()]
    require(np.array_equal(events.security_id, dev["stocks"].index[cols]), "H09 identité par titre")
    require(np.array_equal(events.cik, dev["stocks"].cik.to_numpy()[cols]), "H09 identité par société")
    source_rows = table(QUARTERS)
    source_rows = source_rows.loc[~source_rows.eps_suspect]
    current = source_rows.merge(
        dev["stocks"][ordinary].dropna(subset=["cik"]).reset_index()[["security_id", "cik"]], on="cik", how="inner"
    )
    ids = ["security_id", "cik", "period_end", "filed", "source"]
    values = current.set_index(ids).eps
    require(
        len(current) == len(events) and values.index.is_unique and not events.duplicated(ids).any(),
        "H09 taille ou doublon des dépôts",
    )
    same(values.reindex(pd.MultiIndex.from_frame(events[ids])), events.eps, "H09 rattachement au bénéfice")
    filings = table(
        SEC_FILINGS,
        filters=[("form", "=", "8-K"), ("filing_date", "<=", END)],
        columns=["cik", "items", "filing_date"],
    )
    contacts = filings[filings["items"].str.contains(r"\b2\.02\b", na=False)].dropna()
    # La dernière annonce avant le dépôt est cherchée parmi les 8-K de la société.
    market_days = days.to_numpy().astype("datetime64[D]").astype("int64")
    ends = events.period_end.to_numpy().astype("datetime64[D]").astype("int64")
    deposited = events.filed.to_numpy().astype("datetime64[D]").astype("int64")
    as_day = dates(contacts.filing_date, "1900-01-01").to_numpy().astype("datetime64[D]").astype("int64")
    encoded = np.sort(contacts.cik.to_numpy().astype("int64") * 100000 + as_day)
    issuer = events.cik.to_numpy().astype("int64") * 100000
    hit = encoded.searchsorted(issuer + deposited, side="right") - 1
    announced = encoded[np.maximum(hit, 0)] - issuer
    present = (hit >= 0) & (announced > ends) & (announced <= ends + 150)
    require(np.array_equal(present, events.has_8k), "H09 rapprochement des 8-K")
    dates_8k = events.announced.to_numpy().astype("datetime64[D]").astype("int64")
    require(np.array_equal(announced[present], dates_8k[present]), "H09 dates des 8-K")
    for field, stamp in (
        ("announcement", events.announced),
        ("filing", events.filed),
        ("timed", events.accepted_time),
    ):
        reference = pd.DatetimeIndex(stamp.fillna(pd.Timestamp("1900-01-01")))
        if field == "timed":
            # 09 h 25 locales donnent cinq minutes avant l'ouverture de 09 h 30.
            before = (days + pd.Timedelta(hours=16)).searchsorted(reference, side="right") - 1
            entry = (days + pd.Timedelta(hours=9, minutes=25)).searchsorted(reference)
        else:
            before = days.searchsorted(reference) - 1
            entry = days.searchsorted(reference, side="right")
        same(before, events["pre_" + field], "H09 clôture " + field)
        same(entry, events["entry_" + field], "H09 ouverture " + field)
    require(events["column"].is_monotonic_increasing, "H09 ordre de la table")
    # Retrouver la période voisine de la même date un an avant, pour chaque titre.
    sector = events["column"].to_numpy() * 100000
    timestamps = sector + ends
    require(np.all(np.diff(timestamps) > 0), "H09 ordre trimestriel")
    prev = np.maximum(0, timestamps.searchsorted(timestamps - 340, side="right") - 1)
    comparable = (timestamps - timestamps[prev] >= 340) & (timestamps - timestamps[prev] <= 390)
    publication_row = np.minimum(days.searchsorted(events.filed), len(days) - 1)
    conversion = dev["factor"][publication_row, cols].copy()
    old = ~np.isfinite(conversion)
    first = np.argmax(np.isfinite(dev["factor"]), axis=0)
    conversion[old] = dev["factor"][first[cols[old]], cols[old]]
    eps = events.eps.to_numpy() * conversion
    change = np.where(comparable, eps - eps[prev], np.nan)
    known = np.maximum(deposited, deposited[prev])
    wrong = (deposited < ends) | (deposited[prev] < ends[prev])
    history = np.arange(len(events))[:, None] - np.arange(8, 0, -1)[None, :]
    prior = (history >= 0) & (sector[history] == sector[:, None]) & np.isfinite(change[history])
    issues = {}
    for kind, field in (("announcement", "available"), ("filing", "filing"), ("timed", "time_available")):
        decision = np.r_[market_days, market_days[-1] + 1][events["entry_" + kind].to_numpy()]
        ready = prior & (known[history] < decision[:, None])
        count = ready.sum(axis=1)
        total = np.where(ready, change[history], 0.0).sum(axis=1)
        residual = change[history] - np.divide(total, np.maximum(1, count))[:, None]
        std = np.sqrt(np.where(ready, residual**2, 0.0).sum(axis=1) / np.maximum(1, count - 1))
        usable = comparable & (deposited[prev] < decision) & (count >= 4) & (std > 1e-9)
        affected = wrong | (ready & wrong[history]).any(axis=1)
        score = np.divide(change, std, out=np.full(len(change), np.nan), where=usable)
        if field != "filing":
            note = "sue_" + field.replace("available", "retrospective")
            matching_cells(score, events[note], "H09 score rétrospectif " + kind)
            issues[note] = affected
        score[deposited >= decision] = np.nan
        matching_cells(score, events["sue_" + field], "H09 score disponible " + kind)
        issues["sue_" + field] = affected
    return events, cols, issues


def compare_earnings_cases(audit, dev):
    data, columns, issues = filing_surprises(dev)
    archive = LAB / "events"
    costs = table(archive / "earnings_study_net_of_costs.csv")
    delays = table(archive / "earnings_study_date_placebo.csv")
    exits = table(archive / "earnings_study_exit_sensitivity.csv")
    chronology = document(archive / "earnings_study_entry_changes.json")
    days = dev["days"]
    ordinary = dev["stocks"].security_type.eq("common").to_numpy()
    monthly_ranks = (
        pd.DataFrame(np.where(dev["eligible"] & ordinary, dev["liquidity"], np.nan))
        .rank(axis=1, ascending=False)
        .to_numpy()
    )
    frames = {}
    for case, kind, field in (
        ("after_8k_retrospective", "announcement", "sue_retrospective"),
        ("after_8k_available", "announcement", "sue_available"),
        ("after_filing", "filing", "sue_filing"),
        ("after_8k_time_retrospective", "timed", "sue_time_retrospective"),
        ("after_8k_time_available", "timed", "sue_time_available"),
    ):
        path = EVENTS / f"earnings_study_{case}.parquet"
        frame = table(path)
        row = data["entry_" + kind].to_numpy()
        pre = data["pre_" + kind].to_numpy()
        ok = (data.days_to_filing <= 150).to_numpy() & (pre >= 0) & (row >= len(days) - 1761) & (row < len(days))
        pool = np.flatnonzero(ok)
        keep = pool[
            dev["eligible"][pre[pool], columns[pool]] & np.isfinite(dev["opens"][row[pool], columns[pool]])
        ]
        allowed = data.loc[keep, ["cik", "period_end", "security_id"]].copy()
        allowed["liquidity"] = dev["liquidity"][pre[keep], columns[keep]]
        allowed["entry_date"] = days[row[keep]]
        ids = ["cik", "period_end"]
        # Une seule classe liquide, puis la période la plus récente en cas de cumul.
        selected = allowed.loc[allowed.groupby(ids).liquidity.idxmax()]
        selected = selected.loc[selected.groupby(["cik", "entry_date"]).period_end.idxmax()]
        key = ids + ["security_id", "entry_date"]
        order = pd.MultiIndex.from_frame(selected[key]).get_indexer(pd.MultiIndex.from_frame(frame[key]))
        require(
            len(selected) == len(frame) and (order >= 0).all() and len(set(order)) == len(frame),
            "H09 sélection d'événements " + case,
        )
        ix = selected.index.to_numpy()[order]
        t, j, p = row[ix], columns[ix], pre[ix]
        same(t, frame.entry_row, "H09 séance d'entrée")
        same(p, frame.pre_row, "H09 clôture de référence")
        matching_cells(data[field].to_numpy()[ix], frame.sue, "H09 score retenu")
        same(dev["liquidity"][p, j], frame.liquidity, "H09 médiane")
        same(monthly_ranks[p, j], frame.liquidity_rank, "H09 rang")
        same(dev["opens"][t, j] / dev["closes"][p, j] - 1, frame.gap, "H09 réaction")
        dates_inverted = frame.filed.lt(frame.period_end) & frame.group.notna()
        total_affected = int(np.sum(issues[field][ix] & frame.group.notna().to_numpy()))
        audit.evidence_row(
            "H09",
            "Chronologie " + case,
            f"{int(dates_inverted.sum())} dépôts courants antérieurs à la fin de période parmi les groupes. "
            f"{total_affected} {'observation' if total_affected == 1 else 'observations'} "
            "en comptant aussi les composantes historiques du score.",
            path,
        )
        q = frame.entry_date.dt.to_period("Q")

        def spread(returns, quarter=q, groups=frame.group):
            relative = pd.Series(returns).groupby([quarter, groups]).mean().unstack()
            return (relative[5] - relative[1]).mean()

        for horizon in (1, 5, 20, 60):
            raw, spy = growth_after_entry(dev, t, j, horizon)
            matching_cells(raw - spy, frame["abnormal_" + str(horizon)], "H09 écart contre SPY")
            for r in costs[(costs.case == case) & (costs.horizon == horizon)].itertuples():
                mask = (frame.group == 5) & (t + horizon < len(days))
                if r.tier == "top1000":
                    mask &= frame.liquidity_rank <= 1000
                x, y = t[mask], j[mask]
                a, b = dev["fees"][x, y], dev["fees"][x + horizon, y]
                gone = (dev["last"][y] < x + horizon) & np.isfinite(dev["rates"][y, 0])
                net = (raw[mask] + 1) * (1 - a) * np.where(gone, 1, 1 - b) - 1
                spy_net = (spy[mask] + 1) * 0.9995**2 - 1
                same(
                    [len(x), raw[mask].mean(), (a + b).mean(), net.mean(), (net - spy_net).mean()],
                    [r.events, r.gross, r.cost_round_trip, r.net, r.net_minus_spy],
                    "H09 frais " + case,
                )
            for record in delays[delays.case == case].itertuples():
                require(record.shift in (41, 63, 83), "H09 délai de placebo")
                raw, spy = growth_after_entry(dev, t + record.shift, j, horizon)
                same(spread(raw - spy), getattr(record, "spread_" + str(horizon)), "H09 placebo " + case)
        for record in exits[exits.case == case].itertuples():
            k = ("base", "optimistic", "pessimistic").index(record.scenario)
            raw, spy = growth_after_entry(dev, t, j, 60, k)
            same(spread(raw - spy), record.spread_60, "H09 sensibilité aux sorties")
        frames[case] = frame.set_index(ids).entry_row
    delay = (frames["after_8k_retrospective"] - frames["after_8k_time_retrospective"]).dropna()
    same(
        [len(delay), (delay == 0).mean(), (delay == 1).mean(), (~delay.isin([0, 1])).mean()],
        [chronology[x] for x in ("events_compared", "same_entry", "one_session_earlier", "other")],
        "H09 décalage selon la connaissance de l'heure",
    )


def check_daily_accounts(audit, daily, dev, rules):
    """Comptes des listes attestées, sans tirage de portefeuille de substitution."""
    meta = {column: (code, tag) for tag, (code, column) in UNIVERSE.items()}
    for key, code in (("eligible_eps", "H12"), ("eligible_sector", "H13")):
        meta[key] = (code, None)
    ids = dev["stocks"].index
    window = dev["days"][-1761:]
    prices = dev["spy"][-1761:]
    passive = CAPITAL * prices[1:] / prices[0] * 0.9995
    passive[-1] *= 0.9995
    same(passive, equity(daily.SPY), "H04–H13 SPY et frais d'aller-retour")
    ledger = table(LAB / "ledger_universe.csv").set_index("name")
    eps = document(LAB / "pe_eps_study/summary.json")["portfolios"]
    analysts = document(LAB / "analyst_study/summary.json")["portfolio_A3"]
    for column, targets in rules.items():
        code, name = meta[column]
        reference = equity(daily[column])
        if name:
            stats_row = data = ledger.loc[name]
        else:
            group = "control_E1" if code == "H12" else "control_E2"
            stats_row, data = eps[group], eps[group]["extra"]
        init_day = pd.Timestamp("2017-12-01")
        initial = targets.get(init_day)
        require(
            (initial is not None) == (column in {"low_pe", "liquid500", "momentum"}), "Signal initial " + column
        )
        members = np.unique(np.concatenate(list(targets.values())))
        scaled = {day: members.searchsorted(selected) for day, selected in targets.items() if day != init_day}
        if initial is not None:
            initial = members.searchsorted(initial)
        op, cl, rate = [dev[key][-1761:, members] for key in ("opens", "closes", "fees")]
        for case, idx, times in (("base", 0, 1), ("cost_x2", 0, 2), ("optimistic", 1, 1), ("pessimistic", 2, 1)):
            exposure = {}
            incidents = [] if case == "base" else None
            totals, details = read_monthly_account(
                window,
                op,
                cl,
                rate * times,
                dev["rates"][members, idx],
                scaled,
                initial=initial,
                analysts=column == "analysts",
                financials=exposure,
                events=incidents,
            )
            if case == "base":
                execution_events(audit, code, column, ids[members], incidents, NAMES)
                expected = stats_row["final_capital"]
                same(totals, reference, column + " valeurs journalières reconstituées", tol=1e-6)
                for key, amount in exposure.items():
                    same(amount, stats_row[key], column + " " + key)
                charge, forced, freezes, failed, missing, stale = details
                audit.evidence_row(
                    code,
                    "Cotations et frais · " + column,
                    f"{len(targets)} instructions, {len(members)} titres distincts. Frais cumulés {usd(charge)}, "
                    f"{forced} retraits en position, {freezes} {'position figée' if freezes == 1 else 'positions figées'}, "
                    f"{failed} demandes sans cours, {missing.sum()} lignes sans ouverture finale. "
                    f"Solde {usd(totals[-1])} contre {usd(data['final_capital_cost_x2'])} aux frais doubles.",
                    PRICES,
                )
                if missing.any():
                    audit.evidence_row(
                        code,
                        "Sortie théorique · " + column,
                        f"{usd(stale.sum())} sur " + ", ".join(ids[members[missing]]) + ".",
                        PRICES,
                    )
            else:
                expected = data["final_capital_" + case]
            same(totals[-1], expected, column + " " + case)
            audit.dev_accounts.append(
                {
                    "id": code,
                    "regle": column,
                    "convention": case,
                    "instructions": len(targets),
                    "titres": len(members),
                    "solde_calcule": round(float(totals[-1]), 8),
                    "solde_archive": round(float(expected), 8),
                    "frais_usd": round(details[0], 8),
                    "retraits": details[1],
                    "positions_figees": details[2],
                    "demandes_sans_cours": details[3],
                    "sans_cours_final": details[4].sum(),
                    "ecart_max_journalier_usd": f"{np.max(abs(totals - reference)):.3g}" if case == "base" else "",
                }
            )
        if column == "analysts":
            treasury, _ = read_monthly_account(
                window, op, cl, rate, dev["rates"][members, 0], scaled, analysts=True, bil=dev["bil"][-1761:]
            )
            same(treasury[-1], analysts["with_bil_cash_final"], "H11 placement du solde disponible")
    # Les quatre alertes à une décision concernent le filtre de liquidité,
    # quelle que soit une baisse ultérieure. Aucun panier concurrent n'est créé.
    flips = [a for a in dev["reversals"] if dev["days"][a[0]] >= window[0]]
    first = window[~window.to_period("M").duplicated()]
    alerts = [(t, j) for t, j, px, ok in flips if dev["days"][t] in first]
    require(len(flips) == 70 and len(alerts) == 4, "H04 retournements et calendrier")
    brief = [f"{ids[j]} le {dev['days'][t].date()} ({usd(dev['liquidity'][t - 1, j])})" for t, j in sorted(alerts)]
    audit.evidence_row(
        "H04",
        "Nettoyage utilisant la séance suivante",
        f"{len(flips)} retournements masqués. Quatre aux dates de décision. Montant médian négocié "
        "connu la veille pour " + ", ".join(brief) + ". Seuil de 1 M$. Effet indirect non calculé.",
        PRICES,
    )


def cohort_reference(dev, audit):
    """Les cohortes achètent le premier jour du mois, sur les données de la veille."""
    path = ROOT / "data/reference/buy_hold_by_cohort.parquet"
    frame = table(path, filters=[("start", ">=", pd.Timestamp("2018-01-01"))])
    days = dev["days"]
    rows = np.flatnonzero(~days.to_period("M").duplicated())[-84:]
    a = days.get_indexer(frame.start)
    months = rows.searchsorted(a)
    require((months < len(rows)).all() and np.array_equal(rows[months], a), "H06–07 départs mensuels")
    h = frame.horizon.to_numpy()
    require(np.isin(h, [-1, 12, 36, 60]).all() and (months + h < len(rows)).all(), "H06–07 horizons")
    b = np.where(h == -1, len(days) - 1, rows[months + h])
    j = dev["stocks"].index.get_indexer(frame.security_id)
    active = dev["eligible"][rows - 1] & np.isfinite(dev["opens"][rows])
    # L'entrée de chaque cohorte requiert une ouverture. Pour les seuls noms
    # qui manquent cette condition, distinguer interruption et filtre ex post.
    mo, jj = np.where(dev["eligible"][rows - 1] & ~np.isfinite(dev["opens"][rows]))
    symbols = dev["stocks"].index[jj]
    q = table(
        PRICES,
        filters=[("security_id", "in", symbols.unique().tolist())],
        columns=["security_id", "ts_utc", "traded", "open", "close", "suspect_print"],
    )
    q["session"] = dates(q.ts_utc).tz_convert("America/New_York").tz_localize(None).normalize()
    absent = pd.DataFrame({"security_id": symbols, "session": days[rows[mo]]}).merge(
        q, on=["security_id", "session"], how="left", validate="one_to_one"
    )
    traded = absent.traded.eq(True).to_numpy()
    marked = absent.suspect_print.eq(True).to_numpy() & traded
    ratio = (absent.open / absent.close).between(1 / 3, 3).to_numpy()
    require((~traded | marked | ~ratio).all(), "H06–07 prix de départ")
    same(
        [len(mo), absent.traded.isna().sum(), traded.sum(), marked.sum(), (mo == 0).sum()],
        [162, 149, 8, 6, 5],
        "H06–07 cours de départ absents",
    )
    history = np.array([np.isfinite(dev["closes"][rows[k] - 200 : rows[k], col]).sum() for k, col in zip(mo, jj)])
    require(not (traded & (mo == 0)).any(), "H06–07 alerte en cohorte initiale")
    audit.evidence_row(
        "H06",
        "Constitution des cohortes H06 et H07",
        "Sur 84 départs, 162 titres admissibles la veille sont sans ouverture utilisable. "
        "149 lignes absentes, cinq sans échange et huit écartées sur contrôle de prix de la journée. "
        f"Parmi ces huit, {int(np.sum(traded & (history >= 180)))} ont 180 clôtures sur les 200 séances "
        "précédentes. Aucun des huit au départ de janvier 2018.",
        PRICES,
    )
    require((j >= 0).all() and active[months, j].all(), "H06–07 conditions initiales")
    same(len(j), sum(active[: 84 - lag].sum() for lag in (0, 12, 36, 60)), "H06–07 couverture des cohortes")
    volumes = np.where(dev["eligible"][rows - 1], dev["liquidity"][rows - 1], np.nan)
    ranks = pd.DataFrame(volumes).rank(axis=1, ascending=False, method="first").to_numpy()
    same(frame.liquidity_rank, ranks[months, j], "H06–07 rang initial")
    last = dev["last"][j]
    gone = np.isfinite(dev["rates"][j, 0]) & (last < b)
    require(np.array_equal(gone, frame.exited) and (last >= a).all(), "H06–07 calendrier de sortie")
    span = days.to_numpy().astype("datetime64[D]").astype("int64")
    same(frame.nominal_years, (span[b] - span[a]) / 365.25, "H06–07 durée demandée")
    same(frame.years, (span[np.where(gone, last, b)] - span[a]) / 365.25, "H06–07 durée réelle")
    opening = dev["opens"][a, j]
    after = dev["op_marks"][b, j] / opening
    fees = (1 - dev["fees"][a, j]) * np.where(gone, 1, 1 - dev["fees"][b, j])
    for k, name in enumerate(("base", "optimistic", "pessimistic")):
        multiple = after.copy()
        q = j[gone]
        multiple[gone] = dev["closes"][last[gone], q] / opening[gone] * (1 + dev["rates"][q, k])
        if not k:
            same(multiple, frame.gross_base, "H06–07 brut conservé")
        same(multiple * fees, frame[name], "H06–07 conservation " + name)
    passive = document(LAB / "analyst_study/summary.json")["portfolio_A3"]["reference_buy_and_hold_tradable_2018"]
    start = frame[(h == -1) & (months == 0)]
    same(len(start), passive["securities"], "H11 titres initiaux")
    for field in ("base", "optimistic", "pessimistic"):
        same(CAPITAL * start[field].mean(), passive[field], "H11 repère d'achat " + field)
    return frame.assign(a=a, b=b, j=j)


def carry_orders(on, off):
    """État de la dernière consigne non vide, à la clôture ou à l'ouverture."""
    t = np.arange(1, len(on) + 1, dtype="int32")[:, None]
    last_buy = np.maximum.accumulate(t * on, axis=0)
    last_sell = np.maximum.accumulate(t * off, axis=0)
    return (last_buy > 0) & (last_buy >= last_sell)


def cohort_states(close, opening):
    """Reprendre les trois seuils publiés et décaler toute exécution d'une séance."""
    prices = pd.DataFrame(close)
    average = prices.rolling(200, min_periods=180).mean().to_numpy()
    ready = np.isfinite(close) & np.isfinite(average)
    rising = close > average
    short = prices.rolling(20, min_periods=20)
    middle, band = short.mean().to_numpy(), short.std(ddof=1).to_numpy()
    extremes = carry_orders(close < middle - 2 * band, close > middle)
    changes = prices.diff()
    gains = changes.clip(lower=0).ewm(alpha=0.5, adjust=False, min_periods=2).mean().to_numpy()
    losses = (-changes.clip(upper=0)).ewm(alpha=0.5, adjust=False, min_periods=2).mean().to_numpy()
    with np.errstate(divide="ignore", invalid="ignore"):
        relative = 100 - 100 / (1 + gains / losses)
    relative[(gains == 0) & (losses == 0)] = 50
    reversion = carry_orders(rising & (relative < 10), (close < average) | (relative > 70))
    allowed = np.isfinite(opening[1:]) & ready[:-1]
    result = {}
    for key, signal in (("sma200", rising), ("bollinger", extremes), ("rsi2", reversion)):
        active = carry_orders(allowed & signal[:-1], allowed & ~signal[:-1])
        result[key] = np.vstack([np.zeros((1, close.shape[1]), dtype=bool), active])
    return ready, result


def sum_between(increments, a, b, j):
    """Somme des mouvements de l'ouverture a à l'ouverture b, vente finale exclue."""
    prefix = np.vstack((np.zeros((1, increments.shape[1])), np.cumsum(increments, axis=0)))
    return prefix[b, j] - prefix[a, j]


def cohort_segments(dev, quotes, groups, columns, a, b, j, active, name):
    """Vérifier tous les horizons par différence de cumuls du même journal."""
    last = dev["last"][columns]
    payouts = dev["rates"][columns]
    terminal = np.where(np.isfinite(payouts[:, 0]), last, len(active))
    t = np.arange(len(active))[:, None]
    held = active & (t <= terminal)
    changes = np.vstack([held[:1], held[1:] != held[:-1]])
    costs = dev["fees"][:, columns]
    marked = dev["op_marks"][:, columns]
    with np.errstate(divide="ignore", invalid="ignore"):
        steps = np.where(held[:-1] & (t[:-1] < terminal), np.log(marked[1:] / marked[:-1]), 0)
    log_fees = np.log1p(-costs)
    # Changement à l'ouverture initiale par rapport à une position nulle,
    # puis seuls les changements strictement postérieurs restent à payer.
    movements = changes & (t <= terminal)
    growth = sum_between(steps, a, b, j) + sum_between(log_fees * movements, a + 1, b, j)
    growth += held[a, j] * log_fees[a, j]
    growth += (held[b - 1, j] & (b <= terminal[j])) * log_fees[b, j]
    held_at_exit = (terminal[j] < b) & held[last[j], j]
    gross = np.exp(growth)
    q = j[held_at_exit]
    gross[held_at_exit] *= quotes[last[q], q] / marked[last[q], q]
    for k, scenario in enumerate(("base", "optimistic", "pessimistic")):
        totals = gross.copy()
        totals[held_at_exit] *= 1 + payouts[q, k]
        same(totals, groups["rule_" + scenario], name + " trajectoires par titre " + scenario, tol=1e-8)
    same(sum_between(held, a, b, j) / (b - a), groups.invested_share, name + " part investie")
    same(sum_between(changes, a + 1, b, j), groups.switches, name + " changements de position")
    return held


def start_books(dev, daily, ids, held, rule):
    """Journal des 2 908 comptes de la cohorte initiale et sensibilités publiées."""
    first = len(dev["days"]) - 1761
    end = len(dev["days"]) - 1
    last = dev["last"][ids]
    delisted = np.isfinite(dev["rates"][ids, 0]) & (last < end)
    stop = np.where(delisted, last, end)
    times = np.arange(first, end)[:, None]
    fees = dev["fees"][first:, ids]
    prices = dev["op_marks"][first:, ids]
    basic = prices[1:] / prices[:-1]
    exits = np.flatnonzero(delisted)
    raw = dev["closes"][last[exits], ids[exits]] / prices[last[exits] - first, exits]
    basic[last[exits] - first, exits] = raw * (1 + dev["rates"][ids[exits], 0])
    active = held & (times <= stop)
    previous = np.vstack([np.zeros((1, len(ids)), dtype=bool), active[:-1]])
    changes = (active != previous) & (times <= stop)
    turnover = changes * fees[:-1]
    final_cost = active[-1] * (~delisted) * fees[-1]
    step = np.where(active, basic, 1)
    costs = 1 - turnover
    costs[-1] *= 1 - final_cost
    result = (step * costs).cumprod(axis=0)
    same(result.mean(axis=1) * CAPITAL, equity(daily[rule]), "H06–07 chaque séance " + rule, tol=1e-6)
    doubled = (step * (1 - 2 * turnover)).prod(axis=0) * (1 - 2 * final_cost)
    unused = dev["bil"][first + 1 :] / dev["bil"][first:-1]
    bills = (np.where(active, basic, unused[:, None]) * costs).prod(axis=0)
    before = np.vstack((np.ones((1, len(ids))), result[:-1]))
    charges = (before * turnover).sum() + (before[-1] * step[-1] * (1 - turnover[-1]) * final_cost).sum()
    fees_paid = CAPITAL * charges / len(ids)
    # L'estimateur de rotation publié peut assimiler la dernière vente normale
    # à un retrait si le titre sort de la cote plus tard, sans rachat intermédiaire.
    last_held = len(active) - 1 - np.argmax(active[::-1], axis=0)
    excluded = delisted & active.any(axis=0) & (last_held + first < last)
    weights = before / before.sum(axis=1, keepdims=True)
    y = np.flatnonzero(excluded)
    ignored_turnover = np.sum(weights[last_held[y] + 1, y])
    recorded_end = np.sum(result[-1] * active[-1] * ~delisted) / result[-1].sum()
    recorded = (np.sum(weights * changes) - ignored_turnover + recorded_end) * 252 / len(active)
    return {
        "base": result[-1],
        "double": doubled,
        "bil": bills,
        "fees": fees_paid,
        "exits": int(np.sum(delisted & active[(stop - first).clip(max=len(active) - 1), np.arange(len(ids))])),
        "omitted": len(y),
        "rotation": ignored_turnover * 252 / len(active),
        "recorded": recorded,
        "exposure": (weights * active).sum() / len(active),
    }


def check_all_cohorts(audit, dev, daily):
    reference = cohort_reference(dev, audit)
    keys = ["start", "horizon", "security_id"]
    labels = {alias: key for key, (code, alias) in UNIVERSE.items() if code in ("H06", "H07")}
    fields = [*keys, "rule_base", "rule_pessimistic", "rule_optimistic", "switches", "invested_share"]
    journals = {
        tag: table(ROOT / "data/per_stock" / (name + ".parquet"), columns=fields).set_index(keys)
        for tag, name in labels.items()
    }
    for f in journals.values():
        require(f.index.equals(journals["sma200"].index), "H06–07 mêmes observations")
    base = reference.set_index(keys)
    sample = base.loc[journals["sma200"].index]
    blocked = np.unique(sample.j)
    index = np.arange(len(sample))
    first = len(dev["days"]) - 1761
    inception = sample[(sample.a == first) & (sample.b == len(dev["days"]) - 1)].sort_values("j")
    chosen = inception.j.to_numpy()
    init_states = {tag: np.zeros((1760, len(chosen)), dtype=bool) for tag in journals}
    n_records = 0
    for origin in range(0, len(dev["stocks"]), 400):
        cols = np.arange(origin, min(origin + 400, len(dev["stocks"])))
        mask = (sample.j >= origin) & (sample.j < origin + len(cols))
        ref = base[(base.j >= origin) & (base.j < origin + len(cols))]
        a, b, j = (sample[k].to_numpy()[mask] for k in ("a", "b", "j"))
        j = j - origin
        quote = dev["closes"][:, cols]
        ready, positions = cohort_states(quote, dev["opens"][:, cols])
        n_records += int(ready[ref.a.to_numpy() - 1, ref.j.to_numpy() - origin].sum())
        require(ready[a - 1, j].all(), "H06–07 historique initial")
        initial = np.flatnonzero((chosen >= origin) & (chosen < origin + len(cols)))
        for tag, frame in journals.items():
            state = cohort_segments(dev, quote, frame.iloc[index[mask]], cols, a, b, j, positions[tag], tag)
            init_states[tag][:, initial] = state[first:-1, chosen[initial] - origin]
    require(n_records == len(sample), "H06–07 effectif réellement admissible")
    passive = start_books(dev, daily, chosen, np.ones((1760, len(chosen)), dtype=bool), "cohort_hold")
    for tag in journals:
        record = document(LAB / "per_stock" / (labels[tag] + "_january2018.json"))
        code = UNIVERSE[labels[tag]][0]
        active = start_books(dev, daily, chosen, init_states[tag], tag)
        for info, key in ((active, "rule"), (passive, "buy_hold")):
            row = record["all"][key]
            same(
                [info["recorded"], info["exposure"]],
                [row["turnover_per_year"], row["exposure"]],
                "H06–07 mesure de rotation et d’exposition " + tag,
            )
        for tier, n in (("all", np.inf), ("top500", 500), ("top1000", 1000)):
            take = inception.liquidity_rank.to_numpy() <= n
            data = record[tier]
            for i, field in ((active, "mean_rule_cost_x2"), (passive, "mean_bh_cost_x2")):
                same(i["double"][take].mean(), data[field], tag + " frais doubles " + tier)
            same(
                [active["bil"][take].mean(), np.median(active["bil"][take])],
                [data["mean_rule_bil"], data["median_rule_bil"]],
                tag + " BIL " + tier,
            )
            same(
                [CAPITAL * active["base"][take].mean(), CAPITAL * passive["base"][take].mean()],
                [data["rule"]["final_capital"], data["buy_hold"]["final_capital"]],
                tag + " janvier " + tier,
            )
        audit.evidence_row(
            code,
            "Confrontation des opérations · " + tag,
            f"{n_records} horizons sur {len(blocked)} titres. 1 760 intervalles sur la cohorte du 2 janvier 2018. "
            f"Frais {usd(active['fees'])}, conservation {usd(passive['fees'])}, "
            f"{active['exits']} retraits en position. Frais doubles et placement en BIL vérifiés.",
            PRICES,
        )
        audit.evidence_row(
            code,
            "Rotation · " + tag,
            f"Dernières ventes normales non comptées dans la rotation avant une disparition ultérieure "
            f"du titre, {active['omitted']} cas, soit {active['rotation'] * 100:.3f} points du capital par an. "
            "Les frais de ces ventes sont bien prélevés.",
            PRICES,
        )


def recover_notes(audit, calendar):
    """Réappliquer les expressions publiées et les deux horloges aux titres originaux."""
    path = NEWS / "news_articles.parquet"
    news = table(
        path,
        columns=["id", "available_at", "headline", "n_stocks", "correction", "late_relay"],
        filters=[("category", "=", "analyst")],
    )
    dates(news.available_at, "2017-12-01")
    reference = document(LAB / "analyst_study/summary.json")["funnel"]
    same(len(news), reference["analyst_articles"], "H11 nouvelles d'analystes")
    lower = news.headline.str.lower()
    agencies = lower.str.contains(
        r"^(?:(?:update|hearing)\s*:?\s*)?(?:moody'?s|fitch|s&p|standard\s*&\s*poor'?s|dbrs|kroll)\b"
    )
    same(agencies.sum(), reference["credit_agency_titles_refused"], "H11 exclusion des agences de crédit")
    rise = lower.str.contains(r"\bupgrades?\b")
    fall = lower.str.contains(r"\bdowngrades?\b")
    change = lower.str.contains(r"^(?:update:\s*)?[\w&.,' -]{2,40}\s(?:maintains|reiterates)\b")
    higher = lower.str.contains(r"\b(?:raises|boosts|increases|lifts)\b.*\bprice target\b")
    lower_price = lower.str.contains(r"\b(?:lowers|cuts|reduces|trims)\b.*\bprice target\b")
    news["kind"] = np.select(
        [rise & ~fall, fall & ~rise, change & higher, change & lower_price],
        ["upgrade", "downgrade", "target_up", "target_down"],
        default="",
    )
    eligible = news.n_stocks.eq(1) & ~news.correction & ~news.late_relay & ~agencies & news.kind.ne("")
    links = table(
        NEWS / "news_links.parquet",
        filters=[("link", "=", "direct"), ("conflict", "=", False)],
        columns=["id", "security_id"],
    )
    names = table(NAMES, columns=["security_id", "security_type"])
    allowed = names.loc[names.security_type.isin(["common", "adr"]), "security_id"]
    matched = links[links.security_id.isin(allowed)].merge(news[eligible], on="id", validate="many_to_one")
    require(matched.kind.value_counts().to_dict() == reference["selected_by_kind"], "H11 mots-clés")
    matched = matched.sort_values(["available_at", "id"])
    time = pd.DatetimeIndex(matched.available_at) + pd.Timedelta(minutes=5)
    matched["entry_idx"] = pd.DatetimeIndex(calendar.open).searchsorted(time)
    matched["decision_idx"] = pd.DatetimeIndex(calendar.close).searchsorted(time)
    matched["family"] = np.where(matched.kind.str.startswith("target"), "target", "rating")
    matched["positive"] = matched.kind.isin(["upgrade", "target_up"])
    matched = matched[matched.entry_idx < len(calendar)]
    for name, key in (("events", "entry_idx"), ("portfolio_signals", "decision_idx")):
        fields = ["security_id", key, "family"]
        known = matched[matched[key] < len(calendar)]
        classes = known.groupby(fields).positive.transform("nunique")
        selected = known[classes.eq(1)].drop_duplicates(fields)
        if name == "portfolio_signals":
            selected = selected[selected.kind.eq("upgrade")]
        path_derived = EVENTS / "analyst_study" / (name + ".parquet")
        verify = ["security_id", key, "id", "available_at", "kind"]
        reported = table(path_derived, columns=verify)
        require(
            len(selected) == len(reported)
            and pd.MultiIndex.from_frame(selected[verify]).isin(pd.MultiIndex.from_frame(reported[verify])).all(),
            "H11 regroupement " + name,
        )
        if name == "events":
            require(
                selected.kind.value_counts().to_dict() == reference["after_same_entry_collapse"],
                "H11 décompte par signe",
            )
            conflict = known[classes.gt(1)].copy()
    audit.evidence_row(
        "H11",
        "Titres de presse",
        f"Reclassement des {len(news)} titres à partir des mots du protocole. Les heures de disponibilité "
        "et le délai de cinq minutes redonnent les notes et les signaux du portefeuille.",
        path,
    )
    return conflict


def inspect_rating_timing(audit, calendar, conflict, samples):
    """Une contradiction postérieure peut-elle supprimer une note à une clôture mensuelle ?"""
    first = calendar.index[~calendar.index.to_period("M").duplicated()]
    closes = pd.DatetimeIndex(calendar.loc[first, "close"])
    starts = conflict.groupby(["entry_idx", "security_id", "family", "positive"]).available_at.min().unstack()
    initial = starts.min(axis=1)
    opposite = starts.max(axis=1)
    current = closes.searchsorted(initial)
    boundary = current != closes.searchsorted(opposite)
    raw = starts.loc[boundary].reset_index()
    raw["date"] = first[current[boundary]]
    used = raw.merge(samples[["date", "security_id", "split"]], on=["date", "security_id"], how="inner")
    retained = table(REMAIN / "H17/selections.csv", parse_dates=["date"])
    keys = ["date", "security_id"]
    held = pd.MultiIndex.from_frame(used[keys]).isin(pd.MultiIndex.from_frame(retained[keys]))
    notes = table(EVENTS / "analyst_study/events.parquet", columns=["available_at", "security_id", "positive"])
    periods = closes.searchsorted(pd.DatetimeIndex(notes.available_at))
    combined = notes.loc[periods < len(closes)].copy()
    combined["date"] = first[periods[periods < len(closes)]]
    grouped = combined.groupby(keys).positive.mean().reindex(pd.MultiIndex.from_frame(used[keys]))
    used["positif"] = used[True] < used[False]
    used["moyenne_distincte"] = used.positif.to_numpy() != grouped.to_numpy()
    used["dans_la_liste"] = held
    test = used.split.eq("test")
    audit.news_issues = [
        {
            "date": str(row["date"].date()),
            "titre": row["security_id"],
            "periode": row["split"],
            "type": row["family"],
            "premier_avis": "hausse" if row["positif"] else "baisse",
            "premiere_heure_utc": str(min(row[False], row[True])),
            "heure_contraire_utc": str(max(row[False], row[True])),
            "moyenne_brute_touchee": int(row["moyenne_distincte"]),
            "dans_la_liste": int(row["dans_la_liste"]),
        }
        for row in used.to_dict("records")
    ]
    audit.evidence_row(
        "H17",
        "Disponibilité des notes d’analystes",
        f"{len(raw)} groupes contradictoires pour une même ouverture franchissent une décision mensuelle. "
        f"{len(used)} concernent un exemple de H17, dont {used.split.eq('test').sum()} en 2023–2024. "
        f"En test, {used.loc[test, 'moyenne_distincte'].sum()} exclusions touchent directement la moyenne brute du titre, "
        f"{held.sum()} titres concernés figurent dans les listes le jour même. Un effet sur les autres rangs est possible.",
        NEWS / "news_articles.parquet",
    )
    return used


def archived_news_by_month(dev, calendar):
    """Réassembler les trois statistiques d'actualité d'après les heures archivées."""
    first = calendar.index[~calendar.index.to_period("M").duplicated()]
    deadlines = pd.DatetimeIndex(calendar.loc[first, "close"])

    def aggregation(frame, field):
        t = pd.DatetimeIndex(frame.available_at)
        i = deadlines.searchsorted(t)
        keep = (i < len(first)) & (t >= deadlines[0] - pd.DateOffset(months=1))
        grouped = (
            frame.loc[keep, ["security_id", field]]
            .assign(bucket=i[keep])
            .groupby(["bucket", "security_id"])[field]
            .mean()
            .unstack()
        )
        return grouped.reindex(index=range(len(first)), columns=dev["stocks"].index).to_numpy(dtype="float32")

    ratings = table(
        EVENTS / "analyst_study/events.parquet", columns=["security_id", "available_at", "family", "positive"]
    )
    ratings = ratings[ratings.family.notna()].copy()
    ratings["direction"] = np.where(ratings.positive, 1.0, -1.0)
    notices = table(
        NEWS / "news_scored.parquet",
        columns=[
            "id",
            "available_at",
            "score",
            "eps",
            "eps_estimate",
            "eps_ok",
            "eps_conflict",
            "period",
            "correction",
            "late_relay",
            "n_stocks",
        ],
    )
    dates(notices.available_at, "2017-12-01")
    links = table(NEWS / "news_links.parquet", columns=["id", "security_id"], filters=[("conflict", "=", False)])
    items = links.drop_duplicates().merge(notices, on="id", validate="many_to_one")
    keep = (
        items.eps_ok
        & ~items.eps_conflict
        & ~items.correction
        & ~items.late_relay
        & items.period.eq("quarter")
        & items.n_stocks.eq(1)
    )
    profits = items.loc[keep].copy()
    profits["direction"] = np.sign(profits.eps - profits.eps_estimate)
    return first, {
        "tone": aggregation(items, "score"),
        "earnings": aggregation(profits, "direction"),
        "rating": aggregation(ratings, "direction"),
    }


def cross_section(values, accepted, columns):
    sample = np.where(accepted & np.isfinite(values), values, np.nan)
    ranks = pd.Series(sample).rank().to_numpy()
    size = int(np.isfinite(sample).sum())
    if size < 2:
        return np.full(len(columns), np.nan, dtype="float32")
    return ((ranks[columns] - 1) / (size - 1)).astype("float32")


def check_monthly_features(audit, dev, calendar):
    archive = ROOT / "data/remaining/monthly"
    samples = table(archive / "samples.parquet")
    labels = document(archive / "features.json")
    require(
        labels
        == [
            "return_21",
            "return_59",
            "volatility_20",
            "distance_sma_50",
            "log_liquidity",
            "ep",
            "growth",
            "tone",
            "earnings",
            "rating",
        ],
        "H17 noms des variables",
    )
    saved = {
        k: np.load(source(archive / (k + ".npy")), allow_pickle=False, mmap_mode="r")
        for k in ("tokens", "features", "target")
    }
    require(all(len(s) == len(samples) for s in saved.values()), "H17–18 lignes des exemples")
    first = np.flatnonzero(~dev["days"].to_period("M").duplicated())
    cuts = dev["days"][first]
    due = dev["days"][first[1:] + 1] < pd.Timestamp("2022-01-01")
    keep = (first >= 59) & (np.r_[due, False] | (cuts.year >= 2023))
    require(np.array_equal(samples.month.unique(), np.flatnonzero(keep)), "H17–18 séparation temporelle")
    rows = first[keep]
    selections = np.stack(
        [dev["eligible"][r] & np.isfinite(dev["closes"][r - 59 : r + 1]).all(axis=0) for r in rows]
    )
    points = np.unique(np.r_[rows, rows[rows >= 252] - 252])
    requested = np.zeros((len(points), len(dev["stocks"])), dtype=bool)
    requested[points.searchsorted(rows)] = selections
    requested[points.searchsorted(rows[rows >= 252] - 252)] |= selections[rows >= 252]
    _, eps, shares, _, impossible, _, _ = earnings_by_date(
        dev, np.array([], dtype=int), points, requested, with_adr=True
    )
    by_day, events = archived_news_by_month(dev, calendar)
    symbols = dev["stocks"].index.to_numpy()
    flags = Counter()
    for loc, (index, frame) in enumerate(samples.groupby("month")):
        row = rows[loc]
        day = dev["days"][row]
        training = day.year < 2022
        require(
            row == first[index]
            and frame.row.eq(row).all()
            and frame.date.eq(day).all()
            and frame.split.eq("train" if training else "test").all(),
            "H17–18 dates des exemples",
        )
        valid = selections[loc]
        ids = np.flatnonzero(valid)

        # Obtenir les mêmes 12 blocs de cinq séances en traitant séparément
        # les quatre prix et le montant réellement échangé.
        def weeks(key, t=row, selected=ids):
            return dev[key][t - 59 : t + 1, selected].T.reshape(len(selected), 12, 5)

        op, close, hi, lo, amount = [weeks(k) for k in ("opens", "closes", "high", "low", "dollars")]
        with np.errstate(divide="ignore", invalid="ignore"):
            stacked = np.stack(
                [
                    np.log(close[:, :, -1] / op[:, :, 0]),
                    np.log(hi.max(axis=2) / op[:, :, 0]),
                    np.log(lo.min(axis=2) / op[:, :, 0]),
                    np.log(close / op).mean(axis=2),
                    np.log(hi / lo).mean(axis=2),
                    np.log1p(amount.mean(axis=2)),
                ],
                axis=2,
            ).astype("float32")
        complete = np.isfinite(stacked).all(axis=(1, 2))
        ids, stacked = ids[complete], stacked[complete]
        if index + 1 < len(first):
            outcome, _ = growth_after_entry(dev, np.full(len(ids), row + 1), ids, first[index + 1] - row)
            returns = np.where(np.isfinite(outcome), outcome, np.nan)
            target = cross_section(returns, np.ones(len(ids), dtype=bool), np.arange(len(ids)))
        else:
            target = np.full(len(ids), np.nan)
        if training:
            ready = np.isfinite(target)
            ids, stacked, target = ids[ready], stacked[ready], target[ready]
        require(
            np.array_equal(ids, frame.col) and np.array_equal(symbols[ids], frame.security_id),
            "H17–18 admissibilité " + str(day.date()),
        )
        entries = frame.index.to_numpy()
        matching_cells(target, saved["target"][entries], "H17–18 cible " + str(day.date()))
        matching_cells(stacked, saved["tokens"][entries], "H18 séquences " + str(day.date()))
        close = dev["closes"][row - 59 : row + 1]
        point = points.searchsorted(row)
        current = eps[point]
        prior = np.full(len(symbols), np.nan)
        exposure = impossible[point].copy()
        if row >= 252:
            past = points.searchsorted(row - 252)
            prior = eps[past] * shares[row - 252] / shares[row]
            exposure |= impossible[past]
        flags["train" if training else "test"] += int(exposure[ids].sum())
        with np.errstate(divide="ignore", invalid="ignore"):
            values = [
                close[-1] / close[-22] - 1,
                close[-1] / close[0] - 1,
                np.log(close[-20:] / close[-21:-1]).std(axis=0),
                close[-1] / close[-50:].mean(axis=0) - 1,
                np.log(dev["liquidity"][row]),
                current / dev["raw"][row],
                (current - prior) / abs(prior),
            ]
        for label in labels[-3:]:
            values.append(events[label][by_day.get_loc(day)] if day in by_day else np.full(len(symbols), np.nan))
        for col, vector in enumerate(values):
            ranks = cross_section(vector, valid, ids)
            matching_cells(ranks, saved["features"][entries, col], "H17 " + str(day.date()) + " " + labels[col])
    audit.evidence_row(
        "H17",
        "Origine des variables",
        f"{len(samples)} exemples, dix variables par exemple. Fenêtres, rangs et cibles retrouvés. "
        f"Dépôt antérieur à la fin de période dans les composantes du bénéfice, "
        f"{flags['train']} exemples d’apprentissage et {flags['test']} de test.",
        archive / "features.npy",
    )
    audit.evidence_row(
        "H18",
        "Origine des séquences",
        f"{len(samples)} exemples, douze blocs de cinq séances et six entrées par bloc. "
        "Séquences, décisions admissibles et cibles retrouvées sur les cotations.",
        archive / "tokens.npy",
    )


def etf_minutes(calendar):
    """Lire les seuls fichiers datés du calendrier 2018–2024."""
    data = np.full((len(calendar), len(ETFS), 390, 5), np.nan)
    minute = 60 * 10**9
    assets = pd.Index(ETFS)
    for i, session in enumerate(calendar.itertuples()):
        path = EVENTS / "index_bars" / f"bars_{session.Index:%Y-%m-%d}.csv.gz"
        rows = table(path, usecols=["requested", "returned", "mode", "t", "o", "h", "l", "c", "v"])
        stamp = pd.DatetimeIndex(pd.to_datetime(rows.t, utc=True))
        good = (
            (stamp >= session.open)
            & (stamp < session.close)
            & rows["mode"].eq("self")
            & rows.requested.isin(assets)
        )
        slots = (stamp[good] - session.open).as_unit("ns").asi8
        selected = rows.loc[good]
        ids = assets.get_indexer(selected.requested)
        values = selected[["o", "h", "l", "c", "v"]].to_numpy(dtype=float)
        require(
            (slots % minute == 0).all()
            and len(set(zip(ids, slots))) == len(ids)
            and np.array_equal(selected.requested, selected.returned),
            "H15–16 et H19 identités à la minute",
        )
        require(
            np.isfinite(values).all()
            and np.all(values[:, :4] > 0)
            and np.all(values[:, 2] <= np.minimum(values[:, 0], values[:, 3]))
            and np.all(values[:, 1] >= np.maximum(values[:, 0], values[:, 3])),
            "H15–16 et H19 fourchette",
        )
        data[i, ids, slots // minute] = values
    return data


def side_cost(entry, exit_price, direction, bp):
    return ((exit_price - entry) * direction - (entry + exit_price) * bp / 10000) / (entry * (1 + bp / 10000))


def confirm_shocks(audit, calendar, bars):
    raw = bars[:, :, :, 3]
    ret = np.full_like(raw, np.nan)
    ret[:, :, 15:] = np.log(raw[:, :, 15:] / raw[:, :, 14:-1])
    daily = np.nanmedian(np.abs(ret), axis=2) * 1.4826
    scale = np.full_like(daily, np.nan)
    scale[5:] = np.median(np.lib.stride_tricks.sliding_window_view(daily[:-1], 5, axis=0), axis=-1)
    scores = ret / np.where(scale > 0, scale, np.nan)[:, :, None]
    design = calendar.index.year < 2022
    for r in table(SHOCKS / "design/shock_counts.csv").itertuples():
        require(r.k in (8, 10, 12, 16), "H15–16 seuil de comptage")
        values = scores[design]
        same(
            [(values >= r.k).sum(), (values <= -r.k).sum(), ((np.abs(values) >= r.k).sum(axis=1) >= 2).sum()],
            [r.up, r.down, r.simultaneous_minutes],
            "H15–16 décomptes de chocs",
        )
    sessions = calendar.index
    duration = ((calendar.close - calendar.open).dt.total_seconds() / 60).to_numpy()
    validation = {}
    for folder in ("design", "validation"):
        path = SHOCKS / folder / "trades.csv.gz"
        orders = table(path, parse_dates=["date"])
        dates(orders.date, "2018-01-01", "2021-12-31") if folder == "design" else dates(orders.date, "2022-01-01")
        for (code, k, h, version), group in orders.groupby(["hypothesis", "k", "h", "version"]):
            require(
                k in (8, 12)
                and h in (5, 15, 30)
                and version in ("symmetric", "long")
                and (folder == "design" or (code, k, h) == ("H15", 12, 15)),
                "H15–16 référence au gel",
            )
            selected = scores if code == "H15" else -scores
            valid = np.abs(selected) >= k if version == "symmetric" else selected >= k
            valid[~design if folder == "design" else design] = False
            # Contrôler l'exhaustivité en expliquant les signaux sans ligne d'ordre.
            recorded = {(sessions.get_loc(r.date), ETFS.index(r.symbol), r.shock_min) for r in group.itertuples()}
            require(len(recorded) == len(group), "H15–16 doublon d'ordre")
            busy = np.full((len(sessions), 3), -1)
            skipped = Counter()
            for day, j, m in np.argwhere(valid):
                e = m + 2
                t = e + h - 1
                if m <= busy[day, j]:
                    skipped["pending"] += 1
                elif t >= duration[day]:
                    skipped["closing"] += 1
                elif not np.isfinite(bars[day, j, e, 0]):
                    skipped["buy"] += 1
                elif not np.isfinite(bars[day, j, t, 3]):
                    skipped["sale"] += 1
                else:
                    require((day, j, m) in recorded, "H15–16 signal admissible sans ordre")
                    recorded.remove((day, j, m))
                    busy[day, j] = t
            require(not recorded, "H15–16 ordre sans signal admissible")
            d = sessions.get_indexer(group.date)
            j = pd.Index(ETFS).get_indexer(group.symbol)
            m = group.shock_min.to_numpy()
            direction = np.sign(selected[d, j, m])
            same(group.direction, direction, "H15–16 sens du choc")
            entry = bars[d, j, m + 2]
            sold = bars[d, j, m + h + 1]
            price, exit_price = entry[:, 0], sold[:, 3]
            fees = np.where(j == 2, 2, 1)
            same(side_cost(price, exit_price, direction, fees), group.net, "H15–16 coût central")
            for bp in (3, 5):
                same(side_cost(price, exit_price, direction, bp), group[f"net_{bp}bp"], "H15–16 frais élevés")
            worst_buy = np.where(direction > 0, entry[:, 1], entry[:, 2])
            worst_sale = np.where(direction > 0, sold[:, 2], sold[:, 1])
            same(
                side_cost(worst_buy, worst_sale, direction, fees), group.net_adverse, "H15–16 extrêmes intrabarre"
            )
            key = (code, folder)
            if key not in validation:
                validation[key] = Counter()
            validation[key].update(skipped)
            validation[key]["trades"] += len(group)
            if folder == "validation" and version == "long":
                confirm_shock_placebo(audit, calendar, bars, scores, group)
    for (code, folder), checks in validation.items():
        period = "2018–2021" if folder == "design" else "2022–2024"
        audit.evidence_row(
            code,
            "Barres par minute · " + period,
            f"{checks['trades']} opérations, variantes symétriques incluses. "
            f"Signaux écartés pour ordre en cours {checks['pending']}, séance trop courte {checks['closing']}, "
            f"entrée sans cotation {checks['buy']}, sortie sans cotation {checks['sale']}. "
            "Les prix défavorables concordent avec les hauts et bas archivés.",
            SHOCKS / folder / "trades.csv.gz",
        )


def confirm_shock_placebo(audit, calendar, bars, scores, orders):
    """Reprendre les mêmes tirages appariés sans modifier ni les dates ni la graine."""
    folder = SHOCKS / "validation"
    stored = table(folder / "placebo.csv")
    require(
        len(stored) == 1000 and stored.hypothesis.eq("H15").all() and len(orders) == 37,
        "H15 références du placebo",
    )
    pools = []
    for order in orders.itertuples():
        j, t = ETFS.index(order.symbol), order.shock_min
        same(order.k, 12, "H15 seuil")
        same(order.h, 15, "H15 durée")
        entry = bars[:, j, t + 2, 0]
        exit_price = bars[:, j, t + 16, 3]
        valid = (
            (calendar.index.year == order.date.year)
            & (np.abs(scores[:, j, t]) < 12)
            & np.isfinite(entry)
            & np.isfinite(exit_price)
        )
        found = np.flatnonzero(valid)
        outcomes = side_cost(entry[found], exit_price[found], 1, 2 if j == 2 else 1)
        pools.append((j, t, found, outcomes))
    rng = np.random.default_rng(20261202)
    for row in stored.itertuples():
        busy = {}
        by_day = {}
        all_trades = []
        for i in rng.permutation(len(pools)):
            j, t, candidates, returns = pools[i]
            overlap = [day for day, stamp in busy.get(j, []) if abs(stamp - t) <= 16]
            eligible = np.flatnonzero(~np.isin(candidates, overlap)) if overlap else np.arange(len(candidates))
            hit = rng.choice(eligible)
            day = candidates[hit]
            busy.setdefault(j, []).append((day, t))
            all_trades.append(returns[hit])
            by_day.setdefault(day, []).append(returns[hit])
        selected = [np.mean(entries) for entries in by_day.values()]
        same(
            np.array([np.mean(all_trades), np.mean(selected)]) * 1e4,
            [row.mean_net_bp, row.mean_session_bp],
            "H15 tirage apparié",
        )
    q = np.abs(scores) >= 12
    q[calendar.index.year < 2022] = False
    day, _, slot = np.where(q)
    signals = pd.DatetimeIndex(calendar.open).as_unit("ns").asi8[day] + (slot + 1) * 60 * 10**9
    notices = table(NEWS / "news_articles.parquet", columns=["available_at"])
    times = np.sort(dates(notices.available_at.dropna(), "2017-12-01").as_unit("ns").asi8)
    reports = document(folder / "news.json")["12"]
    for field, x in (("etf_shocks", signals), ("unique_minutes", np.unique(signals))):
        nearby = times.searchsorted(x + 300 * 10**9) > times.searchsorted(x - 300 * 10**9, side="right")
        same(
            [len(x), nearby.sum()],
            [reports[field]["total"], reports[field]["near"]],
            "H15 proximité d’une nouvelle",
        )
    audit.evidence_row(
        "H15",
        "Tirages appariés et nouvelles",
        f"1 000 tirages sur les mêmes fonds, années et minutes, sans chevauchement. "
        f"{len(signals)} chocs sur {len(np.unique(signals))} minutes. La proximité d’une nouvelle quelconque "
        "ne démontre aucun lien de causalité.",
        folder / "placebo.csv",
    )


def h19_arrays():
    """Lire uniquement les tenseurs numériques d'une archive locale d'empreinte connue.

    Les décalages correspondent aux blocs C contigus repérés après les étiquettes
    mean_, var_, scale_, coefs_ et intercepts_. Aucun objet n'est désérialisé.
    """
    header = source(H19_FROZEN).read_bytes()
    require(
        hashlib.sha256(header).hexdigest() == "8bb24e60d7f73cbff4057cb3d2ca718d3b11b7d5d3e3680c18d2ae643a4d4705",
        "H19 format ou empreinte du réseau inconnu",
    )

    def tensor(offset, shape, fmt="<f4"):
        return np.frombuffer(header, offset=offset, count=math.prod(shape), dtype=fmt).reshape(shape)

    scaler = [tensor(i, (120,), "<f8") for i in (416, 1440, 2464)]
    layers = [
        (tensor(9888, (120, 64)), tensor(49088, (64,))),
        (tensor(40656, (64, 32)), tensor(49392, (32,))),
        (tensor(48896, (32, 1)), tensor(49568, (1,))),
    ]
    return scaler, layers


def confirm_patterns(audit, calendar, bars):
    path = REMAIN / "H19/windows.csv.gz"
    windows = table(path, parse_dates=["date"]).sort_values(["date", "symbol", "minute"])
    archive = document(REMAIN / "H19/summary.json")
    lengths = ((calendar.close - calendar.open).dt.total_seconds() / 60).to_numpy()
    op, hi, lo, cl, vol = np.moveaxis(bars, -1, 0)
    previous = np.concatenate((op[:, :, :1], cl[:, :, :-1]), axis=2)
    features = np.stack([np.log(cl / op), np.log(hi / lo), np.log(cl / previous), np.log1p(vol)], axis=3)
    accepted = []
    training = []
    net = []
    order = []
    missing = Counter()
    for j in np.argsort(ETFS):
        for m in range(30, 390 - 15, 15):
            values = features[:, j, m - 30 : m]
            past = np.isfinite(values).all(axis=(1, 2)) & (m + 15 < lengths)
            known_buy = past & np.isfinite(op[:, j, m + 1])
            chosen = known_buy & np.isfinite(cl[:, j, m + 15])
            missing["entry"] += int(np.sum(past & ~known_buy & (calendar.index.year >= 2022)))
            missing["exit"] += int(np.sum(known_buy & ~chosen & (calendar.index.year >= 2022)))
            x = values[chosen].copy()
            x[:, :, 3] -= x[:, :, 3].mean(axis=1, keepdims=True)
            indices = np.flatnonzero(chosen)
            before = calendar.index.year[indices] < 2022
            x = x.reshape(len(x), 120).astype("float32")
            training.append(x[before])
            accepted.append(x[~before])
            day = indices[~before]
            net.append(side_cost(op[day, j, m + 1], cl[day, j, m + 15], 1, 2 if j == 2 else 1))
            order.extend(zip(calendar.index[day], [ETFS[j]] * len(day), [m] * len(day)))
    entries = pd.MultiIndex.from_tuples(order)
    where = entries.get_indexer(pd.MultiIndex.from_frame(windows[["date", "symbol", "minute"]]))
    require(len(windows) == len(where) == len(entries) and where.min() >= 0, "H19 fenêtres admissibles")
    same(np.concatenate(net)[where], windows.net, "H19 prix et frais de chaque fenêtre")
    x = np.concatenate(accepted)[where]
    trained = np.concatenate(training).astype(float)
    same(len(trained), archive["training_windows"], "H19 fenêtres d’apprentissage")
    (center, variance, scale), network = h19_arrays()
    same(trained.mean(axis=0), center, "H19 centrage")
    same(trained.var(axis=0), variance, "H19 variance")
    same(np.sqrt(variance), scale, "H19 échelle")
    x -= center
    x /= scale
    for weights, b in network[:-1]:
        x = np.maximum(0, x @ weights + b)
    weights, b = network[-1]
    proba = (1 / (1 + np.exp(-(x @ weights + b)))).ravel()
    require(np.array_equal(proba > 0.5, windows.probability > 0.5), "H19 sens de chaque décision")
    same(proba, windows.probability, "H19 probabilités du réseau archivé", tol=2e-6)
    delta = np.max(abs(proba - windows.probability.to_numpy()))
    audit.evidence_row(
        "H19",
        "Barres et coefficients archivés",
        f"Normalisation retrouvée sur {len(trained)} exemples. Prix, frais et {len(windows)} scores "
        f"contrôlés, écart maximal de probabilité {delta:.3g}. Aucune inversion de décision. En test, "
        f"{missing['entry']} fenêtres sans entrée et {missing['exit']} sans sortie après entrée cotée.",
        H19_FROZEN,
    )


MINUTE_NS = 60 * 10**9


def stock_minutes(day):
    """Barres des fichiers de développement désignés par une seule date de séance."""
    require(pd.Timestamp("2018-01-02") <= day <= pd.Timestamp(END), "H10 date des minutes")
    members = {}
    rows = 0
    aliases = 0
    for folder in ("minute_bars", "minute_bars_extra"):
        path = safe_path(EVENTS / folder / f"bars_{day:%Y-%m-%d}.csv.gz")
        if not path.is_file():
            continue
        fields = {
            "requested": pa.string(),
            "returned": pa.string(),
            "mode": pa.string(),
            "t": pa.timestamp("ns", "UTC"),
            "o": pa.float64(),
            "c": pa.float64(),
        }
        data = arrow_csv.read_csv(
            str(source(path)),
            read_options=arrow_csv.ReadOptions(use_threads=False),
            convert_options=arrow_csv.ConvertOptions(include_columns=list(fields), column_types=fields),
        ).to_pandas()
        narrow = data[data["mode"].eq("self")]
        aliases += np.sum(narrow.requested != narrow.returned)
        for ticker, part in narrow.groupby("requested", sort=False, observed=True):
            raw = part.t.array.asi8
            order = np.argsort(raw, kind="stable")
            require(ticker not in members, "H10 lots simultanés " + str(day.date()) + " " + str(ticker))
            members[ticker] = (raw[order], part.o.to_numpy()[order], part.c.to_numpy()[order])
            rows += len(part)
    return members, rows, aliases


def timestamped_bars(parts):
    if not parts:
        return np.empty(0, dtype="int64"), np.empty(0), np.empty(0)
    times = np.concatenate([p[0] for p, _ in parts])
    opening, closing = (np.concatenate([p[k] * factor for p, factor in parts]) for k in (1, 2))
    require((np.diff(times) > 0).all(), "H10 doublons ou désordre de barres")
    return times, opening, closing


def intraday_check(stock, spy, opening, closing, prev_open, prev_close, announcement, consecutive):
    """Contrôler fenêtres, délais et réplication de SPY sur les minutes du titre."""
    times, op, cl = stock
    index, buy, sell = spy
    names = ("h1", "open_30m", "open_60m", "late", "placebo", "extended")
    values = np.full((len(names), 2), np.nan)
    start = np.array([opening, opening, opening, opening + 5 * MINUTE_NS, prev_open, announcement + 5 * MINUTE_NS])
    end = np.array([closing, opening + 30 * MINUTE_NS, opening + 60 * MINUTE_NS, closing, prev_close, opening])
    expires = np.minimum(start + 6 * MINUTE_NS, end)
    expires[-1] = min(announcement + 60 * MINUTE_NS + 1, opening) if consecutive else start[-1]
    incoming = times.searchsorted(start)
    outgoing = times.searchsorted(end) - 1
    outgoing[-1] = incoming[0]
    delay = np.nan
    last = -1
    for k, (a, b, expiry) in enumerate(zip(incoming, outgoing, expires)):
        if a >= len(times) or b < a or b >= len(times) or times[a] >= expiry:
            continue
        if not k:
            delay = (times[a] - opening) / 1e9
            last = times[b]
        if k == len(names) - 1 and times[b] >= expires[0]:
            continue
        values[k, 0] = (op[b] if k == len(names) - 1 else cl[b]) / op[a] - 1
        left, right = index.searchsorted([times[a], times[b]])
        if right < len(index) and index[left] == times[a] and index[right] == times[b]:
            values[k, 1] = (buy[right] if k == len(names) - 1 else sell[right]) / buy[left] - 1
    return values.flatten(), delay, last


def derive_negative_samples(events, calendar, dev):
    """Relire les seules annonces de développement pour H14 et H20."""
    mask = (
        events.surprise.lt(0)
        & events.basis.isin(["gaap", "adjusted"])
        & events.period.eq("quarter")
        & ~events.correction
        & ~events.late_relay
        & ~events.eps_conflict
        & events.n_stocks.eq(1)
        & events.eps_ok
    )
    articles = table(NEWS / "news_articles.parquet", columns=["id", "n_symbols", "verb_conflict"])
    keys = events[mask].merge(articles, on="id", validate="one_to_one")
    candidates = keys[keys.n_symbols.eq(1) & ~keys.verb_conflict]
    j = dev["stocks"].index.get_indexer(candidates.event_security)
    t = dev["days"].get_indexer(calendar.index[candidates.placebo_idx.to_numpy()])
    require((j >= 0).all() and (t >= 0).all(), "H14/H20 liquidité datée")
    liquidity = pd.Series(dev["liquidity"][t, j], index=candidates.id)
    expected = liquidity[liquidity >= 100e6]
    actual = {}
    for code in ("H14", "H20"):
        path = REMAIN / code / "development_events.csv.gz"
        frame = table(path, parse_dates=["session", "entry_utc", "exit_bar_utc"]).set_index("id")
        require(set(expected.index) == set(frame.index), "H14/H20 population exhaustive")
        same(expected.reindex(frame.index), frame.past_liquidity, code + " seuil sur les données antérieures")
        actual[code] = frame
    return actual


def confirm_bad_wire(code, quote, wire, calendar, day_book, scale):
    """Vérifier prix, présence et horodatages à quantités et échantillon inchangés."""
    session = quote.session
    published = wire.available_at.tz_convert("America/New_York").tz_localize(None).normalize()
    dates_used = sorted({published, session} & set(day_book))
    price_events = [(day_book[d][wire.symbol], scale[d]) for d in dates_used if wire.symbol in day_book[d]]
    times, op, cl = timestamped_bars(price_events)
    closing = calendar.at[session, "close"].value
    ready = wire.available_ns + 5 * MINUTE_NS if code == "H14" else calendar.at[session, "open"].value
    a = times.searchsorted(ready)
    b = times.searchsorted(closing) - 1
    quoted = (
        a <= b
        and times[a] <= ready + 5 * MINUTE_NS
        and times[b] >= closing - 5 * MINUTE_NS
        and np.isfinite(op[a])
        and np.isfinite(cl[b])
        and op[a] > 0
        and cl[b] > 0
    )
    require(quoted == quote.priced, code + " entrée et sortie cotées")
    if quoted:
        require(
            times[a] == quote.entry_utc.value and times[b] == quote.exit_bar_utc.value, code + " dates exactes"
        )
        same([op[a], cl[b]], [quote.entry_adj, quote.exit_adj], code + " niveaux exacts")


def verify_raw_minutes(audit, dev, calendar):
    path = NEWS / "earnings_surprise_verified.parquet"
    wire = table(path)
    dates(wire.available_at, "2017-12-01")
    dates(wire.accepted_utc, "2017-12-01")
    require(
        wire.id.is_unique
        and wire.verified.eq(wire.figure_position.eq("current")).all()
        and wire.principal.eq(wire.verified & wire.basis.isin(["adjusted", "gaap"])).all(),
        "H10 appariements vérifiés",
    )
    same(wire.eps - wire.eps_estimate, wire.surprise, "H10 estimation citée")
    t = pd.DatetimeIndex(wire.available_at)
    starts = pd.DatetimeIndex(calendar.open)
    ends = pd.DatetimeIndex(calendar.close)
    i = starts.searchsorted(t + pd.Timedelta(minutes=5))
    k = ends.searchsorted(t, side="right") - 1
    ok = wire.verified & wire.security_active & (i < len(starts)) & (k >= 0)
    eligible = wire[ok].set_index("id")
    events = table(EVENTS / "minute_study/events.parquet").sort_values("entry_idx").reset_index(drop=True)
    require(
        len(events) == len(eligible) and events.id.is_unique and set(events.id) == set(eligible.index),
        "H10 couverture du contrôle des communiqués",
    )
    for field in ("available_at", "accepted_utc", "event_security", "principal", "surprise"):
        require(
            np.array_equal(eligible.loc[events.id, field].to_numpy(), events[field].to_numpy()),
            "H10 appartenance " + field,
        )
    lookup = wire.set_index("id").index.get_indexer(events.id)
    same(i[lookup], events.entry_idx, "H10 séance d'entrée")
    same(k[lookup], events.placebo_idx, "H10 séance de placebo")
    sources = derive_negative_samples(events, calendar, dev)
    column = dev["stocks"].index.get_indexer(events.event_security)
    require(
        (column >= 0).all() and np.array_equal(dev["stocks"].symbol.to_numpy()[column], events.symbol),
        "H10 symboles des minutes",
    )
    spy_index = len(dev["stocks"])
    pre = len(dev["days"]) - len(calendar)
    timings = pd.DatetimeIndex(events.accepted_utc).as_unit("ns").asi8
    negative_ids = set(sources["H14"].index)
    prices = np.empty((len(events), 12))
    waits = np.empty(len(events))
    last_bar = np.empty(len(events), dtype="int64")
    current = {}
    total_rows = aliases = 0
    for row in events.itertuples():
        a, b = row.placebo_idx, row.entry_idx
        require(b - a in (1, 2), "H10 fenêtre intrajournalière")
        for idx in list(current):
            if idx < b - 2:
                del current[idx]
        for idx in range(a, b + 1):
            if idx not in current:
                current[idx], read, switched = stock_minutes(calendar.index[idx])
                total_rows += read
                aliases += switched

        def data(j, ticker, first=a, last=b):
            return timestamped_bars(
                [
                    (current[idx][ticker], dev["announced_factor"][idx + pre, j])
                    for idx in range(first, last + 1)
                    if ticker in current[idx]
                ]
            )

        j = column[row.Index]
        values, lag, finish = intraday_check(
            data(j, row.symbol),
            data(spy_index, "SPY"),
            starts[b].value,
            ends[b].value,
            starts[a].value,
            ends[a].value,
            row.available_ns,
            b == a + 1,
        )
        prices[row.Index], waits[row.Index], last_bar[row.Index] = values, lag, finish
        if row.id in negative_ids:
            books = {calendar.index[t]: bars for t, bars in current.items()}
            scale = {calendar.index[t]: dev["announced_factor"][t + pre, j] for t in current}
            for code, frame in sources.items():
                confirm_bad_wire(code, frame.loc[row.id], row, calendar, books, scale)
    matching_cells(events.entry_delay_s, waits, "H10 début des opérations à la minute")
    for k, key in enumerate(("h1", "open_30m", "open_60m", "late", "placebo", "extended")):
        matching_cells(prices[:, k * 2], events[key], "H10 entrée et sortie " + key)
        matching_cells(prices[:, k * 2 + 1], events[key + "_spy"], "H10 SPY " + key)
    purchased = (events.principal & events.tradable & events.positive & events.h1.notna()).to_numpy()
    opening = starts.as_unit("ns").asi8[events.entry_idx]
    closing = ends.as_unit("ns").asi8[events.entry_idx]
    late = (timings > opening + waits * 1e9) & purchased
    stale = (closing - last_bar > 5 * MINUTE_NS) & purchased
    audit.evidence_row(
        "H10",
        "Relecture des minutes",
        f"{total_rows} barres examinées et {aliases} rattachements de symbole divergents. "
        f"{len(events)} événements contrôlés à la minute pour six fenêtres sur le titre et SPY. "
        f"{late.sum()} achats sur {purchased.sum()} précèdent le 8-K utilisé pour la vérification. "
        f"{stale.sum()} sorties emploient une barre antérieure aux cinq dernières minutes de séance.",
        path,
    )
    timing = events.set_index("id").accepted_utc
    for code, records in sources.items():
        executed = records[records.priced]
        filings = timing.reindex(executed.index)
        before = (filings > executed.entry_utc).sum()
        after = (filings > executed.exit_bar_utc + pd.Timedelta(minutes=1)).sum()
        audit.evidence_row(
            code,
            "Barres et disponibilité du document",
            f"Liquidité, entrée et sortie contrôlées sur {len(records)} annonces. "
            f"{before} entrées cotées sur {len(executed)} avant acceptation du 8-K contrôlé. "
            f"Sur {after} événements, il est postérieur à la fin de la barre de sortie.",
            path,
        )


def dated_posts():
    """Décoder la date directement depuis les identifiants des deux caches bornés."""
    fb = table(FINBERT, columns=["id", "p_positive", "p_negative"])
    jev = table(
        JEV,
        columns=[
            "id",
            "impact_label",
            "impact_p_up",
            "impact_p_down",
            "sent_p_positive",
            "sent_p_negative",
            "relevant_p",
        ],
    )
    posts = fb.merge(jev, on="id", validate="one_to_one").sort_values("id").reset_index(drop=True)
    require(len(posts) == len(fb) == len(jev) == 2894, "H01 appariement des messages")
    stamps = pd.to_datetime((posts.id.to_numpy() >> 22) + 1288834974657, unit="ms", utc=True)
    dates(stamps, "2018-01-01")
    posts["published"] = stamps
    posts["fb_score"] = posts.p_positive - posts.p_negative
    posts["jev_sent_score"] = posts.sent_p_positive - posts.sent_p_negative
    posts["jev_impact_score"] = posts.impact_p_up - posts.impact_p_down
    posts["jev_relevant_p"] = posts.relevant_p
    return posts


def social_inputs(posts, cutoff):
    """Fenêtre ouverte à gauche, fermée à droite, sur les seuls 2 894 messages scorés."""
    stamp = pd.DatetimeIndex(posts.published).as_unit("ns").asi8
    right = stamp.searchsorted(cutoff, side="right")
    left = stamp.searchsorted(cutoff - 60 * MINUTE_NS, side="right")
    count = right - left
    columns = {
        "social_count_60": count,
        "social_count_15": right - stamp.searchsorted(cutoff - 15 * MINUTE_NS, side="right"),
    }
    for label in ("fb_score", "jev_sent_score", "jev_impact_score", "jev_relevant_p"):
        raw = posts[label].to_numpy()
        total = np.r_[0.0, raw.cumsum()]
        columns["social_" + label + "_mean"] = (total[right] - total[left]) / np.maximum(1, count)
        columns["social_" + label + "_last"] = np.where(count > 0, raw[right - 1], 0)
    return columns


def verify_linear_scores(audit, trained, pred):
    coefficients = table(MUSK / "coefficients.csv")
    inputs = list(trained.columns)
    timings = pd.DatetimeIndex(pred.entry_ts)
    peak = 0.0
    for year in (2022, 2023, 2024):
        past = trained.loc[trained.index.year < year]
        test = trained.loc[trained.index.year == year]
        dates_used = timings[timings.year == year]
        require(np.array_equal(test.index.asi8, dates_used.as_unit("ns").asi8), "H01 calendrier du pli")
        medians = past.median()
        missing = [k for k in inputs if past[k].isna().any()]
        a = past.fillna(medians)
        b = test.fillna(medians)
        for k in missing:
            a["missingindicator_" + k] = past[k].isna().astype(float)
            b["missingindicator_" + k] = test[k].isna().astype(float)
        std = a.std(ddof=0).replace(0.0, 1.0)
        standardized = (b - a.mean()) / std
        for model, details in coefficients[coefficients.test_year.eq(year)].groupby("model"):
            weights = details.set_index("feature").standardized_coefficient
            expected = pred.loc[timings.year == year, "prob_" + model].to_numpy()
            require((expected > 0).all() and (expected < 1).all(), "H01 probabilités aux bornes")
            log_odds = np.log(expected / (1 - expected))
            terms = standardized[weights.index].to_numpy() @ weights.to_numpy()
            # L'ordonnée à l'origine n'est pas archivée. La différence de
            # deux prédictions du même pli doit l'éliminer exactement.
            errors = np.abs((terms - terms[0]) - (log_odds - log_odds[0]))
            peak = max(peak, float(errors.max()))
            same(errors, 0, "H01 coefficients " + str(year) + " " + model, tol=2e-7)
    audit.evidence_row(
        "H01",
        "Variables et coefficients",
        f"Prix, horloge et signaux sur {len(pred)} intervalles. Les variations des log-cotes "
        f"concordent avec les coefficients des douze ajustements, écart maximal {peak:.3g}. "
        "Constantes non archivées. Aucune réestimation.",
        MUSK / "coefficients.csv",
    )


def intraday_inputs(audit, pred):
    """Contrôler les entrées de H01 et les 128 barres de contexte de H02."""
    calendar = session_table()
    starts = pd.DatetimeIndex(calendar.open).as_unit("ns").asi8
    stops = pd.DatetimeIndex(calendar.close).as_unit("ns").asi8
    regular = np.concatenate([np.arange(a, b, MINUTE_NS) for a, b in zip(starts, stops)])
    entries = np.concatenate(
        [np.arange(a + 15 * MINUTE_NS, b - 15 * MINUTE_NS, 15 * MINUTE_NS) for a, b in zip(starts, stops)]
    )
    quotes = {}
    basis = {}
    missing = {}
    info = document(FOUNDATION / "input_metadata.json")
    for ticker, sourcefile in (("tsla", TESLA), ("qqq", NASDAQ)):
        raw = table(sourcefile, columns=["ts_utc", "open", "high", "low", "close", "volume"])
        index = dates(raw.ts_utc, "2018-01-01")
        require(index.is_unique, "H01 doublon de minute " + ticker)
        bars = raw.drop(columns=["ts_utc"]).set_axis(index.as_unit("ns").asi8).sort_index()
        quotes[ticker] = bars
        session = bars.reindex(regular)
        absent = session.close.isna()
        missing[ticker] = int(absent.sum())
        session.loc[absent, "volume"] = 0.0
        for key in ("open", "high", "low", "close"):
            session.loc[absent, key] = session.close.ffill()[absent]
        basis[ticker] = session
    require(missing == info["historical_filled_bars"], "H02 remplissage des seules entrées historiques")
    provided = table(FOUNDATION_QUOTES)
    require(np.array_equal(pd.DatetimeIndex(provided.ts_utc).as_unit("ns").asi8, regular), "H02 horloge régulière")
    same(provided[["open", "high", "low", "close", "volume"]], basis["tsla"], "H02 prix de contexte")
    exit_price = quotes["tsla"].open.reindex(entries + 15 * MINUTE_NS).to_numpy()
    opening = quotes["tsla"].open.reindex(entries).to_numpy()
    valid = (opening > 0) & (exit_price > 0)
    test = entries >= pd.Timestamp("2022-01-01", tz="UTC").value
    require(
        np.array_equal(pd.DatetimeIndex(pred.entry_ts).as_unit("ns").asi8, entries[valid & test]),
        "H01 recalage de grille",
    )
    same(pred.entry_price, opening[valid & test], "H01 achats TSLA")
    same(pred.exit_price, exit_price[valid & test], "H01 ventes TSLA")
    posts = dated_posts()
    for hold in table(MUSK / "event_metrics.csv").hold_minutes.unique():
        selected = table(MUSK / f"event_entries_{hold}m.parquet")
        positive = posts[posts.impact_label.eq("up") & posts.published.dt.year.ge(2022)]
        available = pd.DatetimeIndex(positive.published + pd.Timedelta(minutes=1)).ceil("min").as_unit("ns").asi8
        branch = np.maximum(0, starts.searchsorted(available, side="right") - 1)
        possible = (
            (available >= starts[branch])
            & (available + hold * MINUTE_NS < stops[branch])
            & np.isin(available, quotes["tsla"].index)
            & np.isin(available + hold * MINUTE_NS, quotes["tsla"].index)
        )
        busy = 0
        kept = []
        for i in np.flatnonzero(possible):
            if available[i] >= busy:
                kept.append(i)
                busy = available[i] + hold * MINUTE_NS
        require(np.array_equal(positive.id.to_numpy()[kept], selected.post_id), "H01 succession de messages")
        same(quotes["tsla"].open.reindex(available[kept]), selected.entry_price, "H01 achats après publication")
        same(
            quotes["tsla"].open.reindex(available[kept] + hold * MINUTE_NS),
            selected.exit_price,
            "H01 ventes après publication",
        )
    inputs = {}
    reference = entries - 2 * MINUTE_NS
    for ticker, frame in quotes.items():
        current = frame.close.reindex(reference).to_numpy()
        for lag in (1, 5, 15, 60):
            older = frame.close.reindex(reference - lag * MINUTE_NS).to_numpy()
            inputs[f"price_{ticker}_return_{lag}"] = np.log(current / older)
        samples = frame.close.reindex((reference[:, None] - np.arange(15, -1, -1) * MINUTE_NS).ravel())
        matrix = samples.to_numpy().reshape(len(entries), 16)
        movements = np.log(matrix[:, 1:] / matrix[:, :-1])
        count = np.isfinite(movements).sum(axis=1)
        vol = np.full(len(entries), np.nan)
        vol[count >= 10] = np.nanstd(movements[count >= 10], axis=1, ddof=1)
        inputs[f"price_{ticker}_volatility_15"] = vol
    hours = pd.to_datetime(entries, unit="ns", utc=True).tz_convert("America/New_York")
    phase = (hours.hour * 60 + hours.minute).to_numpy() * 2 * np.pi / 1440
    inputs.update(clock_sin=np.sin(phase), clock_cos=np.cos(phase))
    inputs.update(social_inputs(posts, entries - MINUTE_NS))
    for k, item in inputs.items():
        matching_cells(item[valid & test], pred[k], "H01 variable " + k)
    matrix = pd.DataFrame(inputs, index=pd.to_datetime(entries, unit="ns", utc=True))
    verify_linear_scores(audit, matrix[valid], pred)
    social = social_inputs(posts, regular + MINUTE_NS)
    arrays = np.column_stack(
        [basis["tsla"].to_numpy(), basis["qqq"].open, *[social[name] for name in info["columns"][6:]]]
    ).astype("float32")
    last = regular.searchsorted(reference[valid & test])
    require(np.array_equal(regular[last], reference[valid & test]), "H02 dernière barre connue")
    with np.load(source(FOUNDATION_INPUTS), allow_pickle=False) as archive:
        contexts, times = archive["contexts"], archive["timestamps"]
        require(np.array_equal(last, archive["end_indices"]) and (last >= 127).all(), "H02 taille du contexte")
        for low in range(0, len(last), 500):
            idx = last[low : low + 500, None] + np.arange(-127, 1)
            require(np.array_equal(regular[idx], times[low : low + 500]), "H02 historique des 128 barres")
            same(arrays[idx], contexts[low : low + 500], "H02 entrées de prévision")
    audit.evidence_row(
        "H02",
        "Contexte des modèles",
        f"{len(last)} fenêtres de 128 minutes contrôlées. La dernière barre finit une minute avant l’ordre. "
        f"Barres passées complétées à volume nul, TSLA {missing['tsla']}, QQQ {missing['qqq']}.",
        FOUNDATION_INPUTS,
    )
    audit.evidence_row(
        "H01",
        "Disponibilité des prix",
        f"Intervalles planifiés en 2022–2024 sans cours d’achat {np.sum(test & ~(opening > 0))}, "
        f"avec achat et vente non cotée {np.sum(test & (opening > 0) & ~(exit_price > 0))}. "
        "Rapprochement de 2 894 messages par identifiant et horodatage.",
        TESLA,
    )
    active = calendar.index.year >= 2022
    initial = quotes["tsla"].at[starts[active][0], "open"]
    return CAPITAL * quotes["tsla"].close.reindex(stops[active] - MINUTE_NS).to_numpy() / initial


def infer_binary_path(series, returns, fee):
    """Retrouver un témoin 0/1 archivé lorsque chaque état est identifiable."""
    previous = 0
    position = np.empty(len(series), dtype=int)
    for i, net in enumerate(series):
        in_cash = 1 - fee * previous
        in_stock = (1 + returns[i]) * (1 - fee * (1 - previous))
        if i == len(series) - 1:
            in_stock *= 1 - fee
        matches = np.flatnonzero(abs(np.array([in_cash, in_stock]) - net - 1) < 1e-10)
        require(len(matches) == 1, "H03 état du témoin non identifiable")
        previous = position[i] = matches[0]
    return position.astype(bool)


def social_account(stock, cash, weights, fee):
    """Retrouver les mouvements quotidiens à partir des états et du témoin TSLA."""
    w = np.asarray(weights, dtype=float)
    gross = 1 + w * stock + (1 - w) * cash
    drift = w * (1 + stock) / gross
    traded = abs(w - np.r_[0.0, drift[:-1]])
    result = gross * (1 - fee * traded)
    result[-1] *= 1 - fee * drift[-1]
    traded[-1] += drift[-1]
    return result - 1, w.mean(), traded.sum() * 252 / len(traded)


def infer_bill(series, stock):
    """La poche BIL vient du témoin 50/50. Cette série ne prouve pas sa propre source."""
    previous = 0.0
    yield_series = np.empty_like(stock)
    for i, net in enumerate(series):
        growth = (1 + net) / (1 - 0.0005 * abs(0.5 - previous))
        if i == len(series) - 1:
            growth += 0.0005 * 0.5 * (1 + stock[i])
        yield_series[i] = 2 * (growth - 1) - stock[i]
        previous = 0.5 * (1 + stock[i]) / growth
    return yield_series


def bounded_h03_reader(reader, source_path):
    """Réduire strictement la lecture effectuée à l'intérieur de lab.load_panel."""

    def bounded(path):
        require(path == source_path, "H03 cache de développement inattendu")
        allowed = ["date", "symbol", "open", "close", "volume", "high", "low"]
        selected = reader(
            path,
            engine="pyarrow",
            columns=allowed,
            filters=[("date", ">=", pd.Timestamp("2016-01-04")), ("date", "<=", pd.Timestamp(END))],
        )
        require(selected.columns.to_list() == allowed, "H03 champs de développement")
        dates(selected.date, "2016-01-04")
        require((selected.date <= pd.Timestamp(END)).all(), "H03 borne de développement")
        return selected

    return bounded


def h03_inputs(calendar):
    """Le verrou du protocole reste actif et la lecture est bornée en amont.

    Seul lab.load_panel est sollicité. Le chargeur d'origine lit un fichier
    mixte avant de filtrer. Durant cet unique appel, imposer en plus les
    prédicats à Arrow, avant toute remise de lignes à pandas.
    """
    require(
        digest(source(LOADER)) == "d75ffa1b358120ad1c7ff1b1c01a6bd633c31c1602e7ee6908551bf364d33ee6",
        "H03 chargeur changé, vérifier sa procédure avant lecture",
    )
    spec = importlib.util.spec_from_file_location("locked_h03", LOADER)
    lab_loader = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(lab_loader)
    bounded = bounded_h03_reader(pd.read_parquet, source(PRICES_H03))
    with patch.object(pd, "read_parquet", new=bounded):
        panel = lab_loader.load_panel(end=END, allow_holdout=False)
    prices = panel.open
    closing = panel.close
    days = dates(prices.index, "2016-01-04", ordered=True)
    require(
        closing.index.equals(days)
        and closing.columns.equals(prices.columns)
        and days[-len(calendar) :].equals(calendar.index),
        "H03 calendrier commun",
    )
    require((prices > 0).all().all() and (closing > 0).all().all(), "H03 historique incomplet")
    frame = pd.concat({"open": prices, "close": closing}, axis=1)
    filtered_hash[PRICES_H03] = hashlib.sha256(frame.to_csv(lineterminator="\n").encode()).hexdigest()
    return prices, closing


H03_MEGA = ("TSLA", "NVDA", "AAPL", "MSFT", "AMZN", "GOOGL", "META")
H03_SECTORS = ("XLK", "XLF", "XLE", "XLV", "XLI", "XLY", "XLP", "XLU", "XLB")
H03_BASKETS = {
    "gtaa5_trend": ("SPY", "EFA", "IEF", "DBC", "VNQ"),
    "gtaa9_trend": ("SPY", "QQQ", "IWM", "EFA", "EEM", "IEF", "TLT", "GLD", "DBC"),
    "assets_top3_mom": ("SPY", "QQQ", "IWM", "EFA", "EEM", "TLT", "IEF", "GLD", "DBC", "VNQ"),
    "inverse_vol_4": ("SPY", "TLT", "GLD", "DBC"),
}


def h03_banded_signal(target, op, close):
    """Ordres de volatilité à bande de dix points, poids estimé à la clôture."""
    move = close[1:] / close[:-1]
    intraday = close / op
    sent = np.full(len(target), np.nan)
    held = 0.0
    for i, w in enumerate(target):
        if i > 0:
            if np.isfinite(sent[i - 1]):
                gross = intraday[i]
                held = sent[i - 1]
            else:
                gross = move[i - 1]
            held = held * gross / (1 + held * (gross - 1))
        if abs(held - w) >= 0.10 or (not w and held > 0):
            sent[i] = w
    return sent


def h03_rules(symbol, opening, closing):
    """Relecture des quatorze règles par sous-jacent du journal des prix."""
    price = closing[symbol]
    op = opening[symbol].to_numpy()
    logs = np.log(price).diff()
    volatility = logs.rolling(20).std()
    mean = price.rolling(200).mean()
    high = price > mean
    short = price.rolling(20).mean()
    delta = price.diff()
    gains = delta.clip(lower=0).ewm(alpha=0.5, adjust=False, min_periods=2).mean()
    losses = -delta.clip(upper=0).ewm(alpha=0.5, adjust=False, min_periods=2).mean()
    strength = 100 * gains / (gains + losses)
    peak = price.rolling(126).max()
    volatility_target = np.minimum(0.3 / (np.sqrt(252) * volatility), 1).fillna(0.0).to_numpy()

    def held(buy, sell):
        return carry_orders(buy.to_numpy()[:, None], sell.to_numpy()[:, None])[:, 0]

    return {
        "sma200": high,
        "sma200_monthly": high.groupby(price.index.to_period("M")).transform("first"),
        "sma100": price > price.rolling(100).mean(),
        "golden_cross": price.rolling(50).mean() > mean,
        "tsmom_252": price > price.shift(252),
        "tsmom_126": price > price.shift(126),
        "donchian_100_50": held(price > price.shift().rolling(100).max(), price < price.shift().rolling(50).min()),
        "bollinger_reversion": held(price < short - 2 * price.rolling(20).std(), price > short),
        "rsi2_reversion": held((strength < 10) & high, (strength > 70) | (price < mean)),
        "vol_target_30": h03_banded_signal(volatility_target, op, price.to_numpy()),
        "trend_vol_target_30": h03_banded_signal(volatility_target * high, op, price.to_numpy()),
        "vol_regime": volatility < 1.5 * logs.rolling(252).std(),
        "drawdown_stop_25": held((price >= price.rolling(50).max()) & peak.notna(), price < 0.75 * peak),
        "market_filter_qqq": closing.QQQ > closing.QQQ.rolling(200).mean(),
    }


def h03_mega_check(orders, momentum, distance):
    """Contrôler les 85 décisions, y compris celle de décembre 2017."""
    path = LAB / "price/megacap_top1_positions.csv"
    published = table(path)
    require(len(published) == 84, "H03 nombre de signaux mensuels")
    d = orders.index
    loc = np.flatnonzero(~d.to_period("M").duplicated() & (d >= pd.Timestamp("2017-12-01")))
    actual = orders.iloc[loc]
    titles = np.where(actual.sum(axis=1) > 0, actual.idxmax(axis=1), "CASH")
    require(
        len(loc) == 85
        and np.array_equal(titles[1:], published.symbol)
        and np.array_equal(titles[:-1], published.opening_symbol),
        "H03 lignes avant et après décision",
    )
    first = loc[1:]
    leaders = momentum.argmax(axis=1)
    require(np.array_equal(orders.columns[leaders[1:]], published.leader), "H03 mieux classé")
    same(momentum[np.arange(len(loc)), leaders][1:], published.momentum_126, "H03 score en tête", 1e-10)
    same(distance[np.arange(len(loc)), leaders][1:], published.gap_sma200, "H03 distance à la moyenne", 1e-10)
    for col, test in (
        ("prior_signal", d[loc[:-1]]),
        ("signal", d[first]),
        ("execution", d[first + 1]),
        ("realized_at", d[np.r_[first[1:] - 1, len(d) - 1]]),
    ):
        require(pd.DatetimeIndex(published[col]).equals(test), "H03 chronologie " + col)


def h03_monthly(name, close):
    """Retrouver les instructions mensuelles déjà inscrites, paramètre par paramètre."""
    decision = np.flatnonzero(
        ~close.index.to_period("M").duplicated() & (close.index >= pd.Timestamp("2017-12-01"))
    )
    ticker = H03_BASKETS.get(name, H03_MEGA)
    if name.startswith("sector_"):
        ticker = H03_SECTORS
    elif name.startswith(("equal_without_", "robust_mega_top3_without_")):
        ticker = tuple(s for s in H03_MEGA if s != name.split("_")[-1])
        require(len(ticker) == 6, "H03 retrait incorrect de la liste de sept")
    elif name == "dual_momentum":
        ticker = ("SPY", "EFA", "BIL", "IEF")
    elif re.fullmatch("(qqq|spy)_trend_(ief|gld)", name):
        parts = name.upper().split("_")
        ticker = (parts[0], parts[-1])
    selected = close[list(ticker)]
    orders = pd.DataFrame(np.nan, index=close.index, columns=ticker)
    x = selected.to_numpy()
    price = x[decision]
    trend = selected.rolling(200).mean().to_numpy()[decision]
    if name == "dual_momentum":
        gross = price / x[decision - 252]
        best = np.where(gross[:, 0] > gross[:, 2], np.where(gross[:, 0] >= gross[:, 1], 0, 1), 3)
        fill = np.eye(4)[best]
    elif name.startswith("gtaa"):
        fill = (price > trend) / len(ticker)
    elif name == "inverse_vol_4":
        inverse = 1 / np.log(selected).diff().rolling(60).std().to_numpy()[decision]
        fill = inverse / inverse.sum(axis=1, keepdims=True)
    elif len(ticker) == 2:
        hold = price[:, 0] > trend[:, 0]
        fill = np.stack((hold, ~hold), axis=1)
    elif name == "megacap_equal" or name.startswith("equal_without_"):
        fill = 1 / len(ticker)
    else:
        top, lookback = 3, 126
        variant = re.fullmatch(r"robust_mega_top([234])_lb(63|126|252)", name)
        if variant:
            top, lookback = map(int, variant.groups())
        elif name == "megacap_top1_mom":
            top = 1
        elif not name.startswith("robust_mega_top3_without_"):
            require(
                name
                in {
                    "assets_top3_mom",
                    "sector_top3_mom",
                    "sector_top3_mom_nofilter",
                    "megacap_top3_mom",
                    "megacap_top3_mom_nofilter",
                    "megacap_top3_voladj",
                },
                "H03 instruction absente du protocole " + name,
            )
        score = price / x[decision - lookback] - 1
        if name == "megacap_top3_voladj":
            score /= np.log(selected).diff().rolling(lookback).std().to_numpy()[decision]
        order = np.argsort(-score, axis=1, kind="stable")
        chosen = np.argsort(order, axis=1) < top
        eligible = score > 0
        if not name.endswith("_nofilter"):
            eligible &= price > trend
        fill = (chosen & eligible) / top
    orders.iloc[decision] = np.asarray(fill, dtype=float)
    if name == "megacap_top1_mom":
        h03_mega_check(orders, score, price / trend - 1)
    return orders


def h03_executions(orders):
    """Le dernier ordre antérieur sert à l'ouverture du 2 janvier 2018."""
    initial = orders.iloc[:-1761].dropna(how="all")
    scheduled = orders.iloc[-1762:-2].to_numpy(float, copy=True)
    scheduled[0] = initial.iloc[-1] if len(initial) else 0.0
    require(
        len(scheduled) == 1760 and (np.isnan(scheduled).all(axis=1) | np.isfinite(scheduled).all(axis=1)).all(),
        "H03 ordre incomplet",
    )
    return scheduled


def h03_account(prices, trade, fee, treasury):
    """Journal par lots. Les quantités restent constantes entre deux ordres.

    On calcule les valorisations avant ordre et le matin suivant en quantité
    par dollar net investi. La dérive vient de ces deux valorisations.
    """
    available = np.isfinite(trade[:, 0])
    require(
        available[0]
        and len(prices) == len(trade) + 1
        and len(treasury) == len(prices)
        and (trade[available] >= 0).all()
        and (trade[available].sum(axis=1) <= 1 + 1e-12).all(),
        "H03 instruction invalide",
    )
    cohort = np.maximum.accumulate(np.arange(len(trade)) * available)
    allocation = trade[cohort]
    qty = allocation / prices[cohort]
    reserve = (1 - allocation.sum(axis=1)) / treasury[cohort]
    active, after = qty * prices[:-1], qty * prices[1:]
    start = active.sum(axis=1) + reserve * treasury[:-1]
    end = after.sum(axis=1) + reserve * treasury[1:]
    weights = active / start[:, None]
    relative = after / end[:, None]
    previous = np.vstack([np.zeros((1, prices.shape[1])), relative[:-1]])
    traded = abs(weights - previous).sum(axis=1)
    require((traded[~available] < 1e-12).all(), "H03 rotation fictive sans ordre")
    traded[~available] = 0.0
    gains = end / start * (1 - fee * traded)
    last = relative[-1].sum()
    assets = CAPITAL * np.r_[1.0, gains.cumprod()]
    charge = (assets[:-1] @ traded + assets[-1] * last) * fee
    gains[-1] *= 1 - fee * last
    return gains - 1, (traded.sum() + last) * 252 / len(gains), weights.sum(axis=1).mean(), charge


def h03_communications(audit, calendar, features):
    """Horodatages de notes Musk et rapprochement des annonces de TSLA avec deux autres archives."""
    messages = dated_posts()
    indices = calendar.close.searchsorted(messages.published)
    require(indices.max() < len(calendar), "H03 message postérieur au calendrier")
    for label, field in (("fb", "fb_score"), ("jev", "jev_impact_score")):
        groups = messages[field].groupby(calendar.index[indices])
        chunk = groups.agg(["sum", "count"]).reindex(calendar.index, fill_value=0)
        total = chunk.rolling(5, min_periods=1).sum()
        same(total["count"], features.loc[calendar.index, label + "_count5"], "H03 messages notés")
        matching_cells(
            total["sum"] / total["count"],
            features.loc[calendar.index, label + "_score5"],
            "H03 score agrégé des messages",
        )
    audit.evidence_row(
        "H03",
        "Heures des messages notés",
        "Les 2 894 identifiants datés redonnent les effectifs et moyennes glissantes FinBERT et Jev. "
        "La classification des sujets des autres messages reste celle de l’archive.",
        JEV,
    )
    periods = features.loc[calendar.index]
    events = periods.loc[periods.last_earnings_day.notna()]
    published = pd.to_datetime(events.last_earnings_day)
    ix = calendar.index.searchsorted(published, side="right")
    require(
        len(events) == 28 and calendar.index.take(ix).equals(events.index), "H03 première séance après annonce"
    )
    for field, horizon in (("earnings_after3", 3), ("earnings_positive20", 20), ("earnings_negative10", 10)):
        status = np.zeros(len(calendar), bool)
        for t in ix if horizon == 3 else ix[events[field]]:
            status[t : t + horizon] = True
        require(np.array_equal(status, periods[field]), "H03 durée après annonce " + field)
    notices = table(
        SEC_FILINGS,
        filters=[
            ("cik", "=", 1318605),
            ("form", "=", "8-K"),
            ("filing_date", ">=", "2018-01-01"),
            ("filing_date", "<=", END),
        ],
        columns=["items", "filing_date"],
    )
    accepted = notices["items"].str.contains(r"\b2\.02\b", na=False)
    require(
        events.last_earnings_day.isin(notices.filing_date[accepted]).all(),
        "H03 publication non rapprochée d’un 8-K",
    )
    source_path = NEWS / "earnings_surprise_verified.parquet"
    news = table(
        source_path,
        filters=[("event_security", "=", "TSLA#0")],
        columns=["available_at", "eps", "eps_estimate", "principal", "basis"],
    )
    news["date"] = dates(news.available_at, "2018-01-01").tz_convert("America/New_York").strftime("%Y-%m-%d")
    matched = events.merge(news, left_on="last_earnings_day", right_on="date", validate="one_to_one")
    agreement = matched.earnings_positive20.eq(
        matched.eps.gt(matched.eps_estimate)
    ) & matched.earnings_negative10.eq(matched.eps.lt(matched.eps_estimate))
    orphan = matched[~agreement]
    require(
        len(matched) == 24
        and matched.principal.sum() == 12
        and len(orphan) == 1
        and orphan.date.item() == "2018-05-02"
        and not orphan.principal.item()
        and orphan.basis.item() == "unlabeled"
        and orphan.earnings_positive20.item(),
        "H03 surprises de bénéfice et source distincte",
    )
    audit.evidence_row(
        "H03",
        "Dates et surprises de Tesla",
        "28 dates rapprochées de dépôts 8-K, 24 avec dépêche exploitable. Les signes concordent pour les "
        "12 dépêches principales de H10. Le 2 mai 2018, H03 classe la surprise positive et une dépêche hors "
        "sélection principale indique -3,35 contre -3,27 sans base comptable explicite.",
        source_path,
    )


def verify_social(audit, calendar, daily, weights, market):
    folder = LAB / "social"
    features = table(folder / "daily_features.csv", parse_dates=["date"]).set_index("date")
    days = dates(features.index, ordered=True)
    require(days[-1761:].equals(calendar.index), "H03 alignement des variables sociales")
    h03_communications(audit, calendar, features)
    signals = table(folder / "daily_returns.parquet")
    actions = pd.DatetimeIndex(signals.index)
    decision_days = days[-1762:-2]
    require(actions.equals(days[-1761:-1]), "H03 rendement de développement")
    news = table(ROOT / "data/tsla_news.parquet", columns=["id", "created_at", "updated_at", "headline"])
    scored = table(folder / "news_finbert.parquet")
    news["headline_hash"] = [hashlib.sha256(str(x).encode()).hexdigest() for x in news.headline]
    matched = news.merge(scored, on=["id", "headline_hash"], validate="one_to_one")
    require(
        len(news) == len(matched) == len(scored)
        and (matched[["created_at", "updated_at"]].max(axis=1) == matched.available_at).all(),
        "H03 disponibilité effective et empreintes des articles",
    )
    ranks = calendar.close.searchsorted(matched.available_at)
    require(ranks.max() < len(calendar), "H03 dernière nouvelle")
    tone = matched.p_positive - matched.p_negative
    daily_n = pd.Series(np.bincount(ranks, minlength=len(calendar)), index=calendar.index)
    n = daily_n.rolling(5, min_periods=1).sum()
    aggregate = tone.groupby(calendar.index[ranks]).sum().reindex(calendar.index, fill_value=0)
    mean = aggregate.rolling(5, min_periods=1).sum() / n
    for field in ("news5", "news_score_count5"):
        same(n, features.loc[calendar.index, field], "H03 cinq séances de nouvelles")
    matching_cells(mean, features.loc[calendar.index, "news_score5"], "H03 agrégation FinBERT")
    threshold = features.posts5.shift(1).rolling(252, min_periods=126).quantile(0.9)
    matching_cells(threshold, features.posts_threshold, "H03 historique des messages")
    news_cutoff = n.shift(1).rolling(252, min_periods=126).quantile(0.9)
    matching_cells(
        news_cutoff, features.loc[calendar.index, "news_threshold"], "H03 historique des titres de presse"
    )
    last = pd.to_datetime(features.last_earnings_day).ffill()
    matching_cells(
        ((last + pd.Timedelta(days=91)) - days).dt.days, features.calendar_to_proxy, "H03 estimation calendaire"
    )
    f = features.loc[decision_days]
    stocks = daily.TSLA.to_numpy(copy=True) + 1
    stocks[[0, -1]] /= 0.9995
    stock = stocks - 1
    trend = infer_binary_path(signals["control_trend_200__5bps__zero"], stock, 0.0005)
    bil = infer_bill(signals["control_half_tsla__5bps__BIL_proxy"], stock)
    opening, closing = market
    same(stock, opening.TSLA.pct_change().iloc[-1760:], "H03 TSLA hors frais")
    same(bil, opening.BIL.pct_change().iloc[-1760:], "H03 intérêts BIL depuis les prix")
    require(
        np.array_equal(trend, (closing.TSLA > closing.TSLA.rolling(200).mean()).loc[decision_days]),
        "H03 saison de tendance",
    )
    news_bad = (f.news_score5 < -0.10) & (f.news_score_count5 >= 3)
    crowded = f.posts5 > f.posts_threshold
    other = crowded & (f.other_share5 > 0.75)
    rules = {
        "earnings_positive_20": f.earnings_positive20,
        "earnings_negative_exit_10": ~f.earnings_negative10,
        "earnings_exit_3": ~f.earnings_after3,
        "earnings_proxy_drift_10": f.calendar_to_proxy.between(1, 10),
        "earnings_proxy_exit_3": ~f.calendar_to_proxy.between(-3, 3),
        "musk_activity_exit_5": ~crowded,
        "musk_other_exit_5": ~other,
        "musk_finbert_exit_5": ~((f.fb_count5 >= 1) & (f.fb_score5 < -0.1)),
        "musk_jev_exit_5": ~((f.jev_count5 >= 1) & (f.jev_score5 < -0.1)),
        "news_activity_exit_5": ~(f.news5 > f.news_threshold),
        "news_finbert_exit_5": ~news_bad,
        "hybrid_musk_trend_200": trend & ~other,
        "hybrid_news_trend_200": trend & ~news_bad,
        "control_trend_200": trend,
        "control_half_tsla": np.full(len(f), 0.5),
    }
    results = table(folder / "metrics.csv").set_index("name")
    published = table(folder / "corrected_pvalues.csv", index_col=0)
    require(len(results) == 45 and set(results.index) == set(signals), "H03 famille sociale")
    excess = []
    for name, r in results.iterrows():
        fee = r.cost_bps / 10000
        returns, exposure, turnover = social_account(
            stock, bil if r.cash == "BIL_proxy" else 0.0, rules[r.variant], fee
        )
        same(returns, signals[name], "H03 reproduction sociale " + name)
        same([exposure, turnover], [r.exposure, r.turnover_per_year], "H03 rotation sociale " + name)
        reference = stocks.copy()
        reference[[0, -1]] *= 1 - fee
        if np.asarray(rules[r.variant]).min() == 1:
            same(signals[name], reference - 1, "H03 conservation intégrale")
            excess.append(np.zeros(len(reference)))
        else:
            excess.append(np.log1p(signals[name]) - np.log1p(reference - 1))
    gaps = np.stack(excess, axis=1)
    draws = weights @ gaps
    same(gaps.mean(axis=0) * 252, results.annual_log_excess, "H03 écarts des variantes sociales")
    same((draws >= 2 * gaps.mean(axis=0)).mean(axis=0), results.excess_p_one_sided, "H03 probabilités sociales")
    joint = rw_log(gaps, draws)
    same(joint, results.romano_wolf_p, "H03 correction des 45 variantes sociales")
    same(joint, published.loc[results.index, "romano_wolf_p"], "H03 tableau des 45 corrections")
    key = "news_finbert_exit_5__5bps__zero"
    audit.evidence_row(
        "H03",
        "Branche sociale",
        f"{len(news)} titres de presse rapprochés par empreinte. Les 45 séries concordent à partir des états "
        f"et témoins archivés. Romano et Wolf sur les seules variantes sociales, p = {results.at[key, 'romano_wolf_p']:.5f} "
        "pour la variante retenue. Tendance et BIL déduits des témoins puis vérifiés sur les cours.",
        folder / "metrics.csv",
    )
    return {name: np.asarray(rules[row.variant], float) for name, row in results.iterrows()}


def h03_benchmark(name, opening, closing, fee):
    if name in opening.columns:
        p = opening[name].iloc[-1761:].to_numpy()
        gross = p[1:] / p[:-1]
        gross[[0, -1]] *= 1 - fee
        return gross - 1
    require(name == "megacap_equal" or name.startswith("equal_without_"), "H03 comparateur inconnu")
    orders = h03_monthly(name, closing)
    return h03_account(
        opening[orders.columns].iloc[-1761:].to_numpy(), h03_executions(orders), fee, np.ones(1761)
    )[0]


def h03_orderbook(record, params, returns, opening, closing, singles, social):
    """Les règles apprises n’ont pas de fichier de poids. Seuls leurs états sont déduits."""
    name = record.name
    if record.owner == "codex":
        return ["TSLA"], social[name][:, None]
    if record.family == "ml":
        sym = params["symbol"]
        gross = opening[sym].pct_change().iloc[-1760:].to_numpy()
        trade = infer_binary_path(returns, gross, 0.0005).astype(float)
        require(not trade[0], "H03 première prévision ML antérieure au début")
        return [sym], trade[:, None]
    if record.family == "single_rule":
        sym = params["symbol"]
        if sym not in singles:
            singles[sym] = h03_rules(sym, opening, closing)
        require(name == sym + "__" + params["rule"], "H03 étiquette de la règle")
        orders = pd.DataFrame({sym: singles[sym][params["rule"]]}, index=closing.index)
    elif name.startswith("robust_tsla_filter_"):
        symbol, length = name.split("_")[-2:]
        high = closing[symbol] > closing[symbol].rolling(int(length)).mean()
        orders = high.rename("TSLA").to_frame()
    else:
        require(record.family in {"rotation", "robustness"}, "H03 nature de l’essai")
        orders = h03_monthly(name, closing)
    return list(orders), h03_executions(orders)


def h03_read_books(audit, market, social):
    """Les entrées viennent des deux registres et des seules sensibilités publiées."""
    opening, closing = market
    singles = {}
    accounts, benchmarks, ledger = {}, {}, {}
    primary = table(LAB / "price/results.csv").set_index("name")
    robustness = table(LAB / "price/robustness.csv").set_index("name")
    fixed = np.ones(1761)
    bills = opening.BIL.iloc[-1761:].to_numpy()
    refs = {}

    def reference(benchmark, fee):
        key = (benchmark, fee)
        if key not in refs:
            refs[key] = h03_benchmark(benchmark, opening, closing, fee)
        return refs[key]

    for owner in ("claude", "codex"):
        report = table(LAB / f"ledger_{owner}.csv")
        for r in report.itertuples():
            trial = owner + ":" + r.name
            params = json.loads(r.params)
            rate = params.get("cost_bps", 5) / 10000
            path = LAB / "trials" / owner / (r.name + ".parquet")
            archived = table(path)["return"].to_numpy()
            symbols, trade = h03_orderbook(r, params, archived, opening, closing, singles, social)
            prices = opening[symbols].iloc[-1761:].to_numpy()
            cash = bills if params.get("cash") == "BIL_proxy" else fixed
            net, turn, exposure, fees = h03_account(prices, trade, rate, cash)
            same(net, archived, "H03 ordres du compte " + trial, tol=1e-12)
            amount = equity(net)[-1]
            same(amount, r.final_capital, "H03 solde " + trial, tol=1e-6)
            same([turn, exposure], [r.turnover_per_year, r.exposure], "H03 exposition " + trial)
            base = reference(r.benchmark, rate)
            comparator = equity(base)[-1]
            accounts[trial] = archived
            benchmarks[trial] = base
            ledger[trial] = r._asdict()
            high_cost, interest = "", ""
            if owner == "claude" and r.family != "robustness":
                item = primary.loc[r.name]
                high_cost = equity(h03_account(prices, trade, 0.001, fixed)[0])[-1]
                interest = equity(h03_account(prices, trade, rate, bills)[0])[-1]
                same(
                    [comparator, high_cost, interest, equity(reference(r.benchmark, 0.001))[-1]],
                    [
                        item.benchmark_final,
                        item.final_capital_cost10,
                        item.final_capital_bil,
                        item.benchmark_final_cost10,
                    ],
                    "H03 frais doubles et BIL " + r.name,
                    tol=1e-6,
                )
                early = opening.index[-1761:-1] < "2022-01-01"
                dif = np.log1p(net) - np.log1p(base)
                same(
                    [dif[early].sum(), dif[~early].sum()],
                    [item.excess_h1, item.excess_h2],
                    "H03 demi-périodes " + r.name,
                )
            elif owner == "claude":
                item = robustness.loc[params["variant"]]
                require(item.reference == r.benchmark, "H03 référence " + r.name)
                same(
                    [amount, comparator, turn, drawdown(equity(net))],
                    [item.final, item.ref_final, item.turnover, item.max_dd],
                    "H03 robustesse " + r.name,
                    tol=1e-6,
                )
            audit.trial_accounts.append(
                {
                    "essai": trial,
                    "source": relative(path),
                    "methode": "états 0 ou 1 déduits" if r.family == "ml" else "ordres reconstitués",
                    "frais_pb": params.get("cost_bps", 5),
                    "commissions": round(fees, 6),
                    "rotation_annuelle": round(turn, 8),
                    "exposition": round(exposure, 8),
                    "capital": round(amount, 8),
                    "comparateur": r.benchmark,
                    "capital_témoin": round(comparator, 8),
                    "capital_10pb": round(high_cost, 8) if high_cost else "",
                    "capital_bil": round(interest, 8) if interest else "",
                    "ecart_journalier_max": float(np.max(abs(net - archived))),
                }
            )
    require(len(accounts) == 244 and len(primary) == 175 and len(robustness) == 24, "H03 couverture du journal")
    choice = "claude:megacap_top1_mom"
    record = next(r for r in audit.trial_accounts if r["essai"] == choice)
    audit.evidence_row(
        "H03",
        "Rotation d’une seule action",
        f"85 décisions, première le 1er décembre 2017 exécutée le 2 janvier 2018. "
        f"Tous les scores de tête documentés et les 84 couples de positions concordent. "
        f"Solde {usd(record['capital'])}, commissions {usd(record['commissions'])}.",
        LAB / "price/megacap_top1_positions.csv",
    )
    audit.evidence_row(
        "H03",
        "Comptabilité des 244 essais",
        "140 règles simples, 15 rotations, 24 variantes et 45 essais sociaux relus à partir des prix. "
        "Pour 20 modèles sans prédictions publiées, états en espèces ou investis déduits du rendement net. "
        "Doublement des frais et bons du Trésor vérifiés sur les 175 lignes du rapport de prix.",
        PRICES_H03,
    )
    return (
        pd.DataFrame(accounts),
        pd.DataFrame(benchmarks),
        pd.DataFrame.from_dict(ledger, orient="index"),
        primary,
        robustness,
    )


def paired_h03_statistics(series, ref, weights):
    """Calcul par moments pondérés. Les paires ont les mêmes tirages et les mêmes jours."""
    n = len(series)
    sample = np.vstack((np.full(n, 1 / n), weights))
    sm = sample @ series
    bm = sample @ ref
    sv = sample @ (series * series) - sm**2
    bv = sample @ (ref * ref) - bm**2
    cov = sample @ (series * ref) - sm * bm
    require(sv.min() > 1e-15 and bv.min() > 1e-15, "H03 variances positives")
    beta = cov / bv
    diff = np.log1p(series) - np.log1p(ref)
    return {
        "annual_log_excess": 252 * (sample @ diff),
        "sharpe_difference": np.sqrt(252 * (n - 1) / n) * (sm / np.sqrt(sv) - bm / np.sqrt(bv)),
        "annual_alpha": 252 * (sm - beta * bm),
        "beta": beta[0],
    }


def rw_h03_alpha(alpha):
    """Alpha par tirage, divisé par son écart-type dans les tirages appariés."""
    estimate = alpha[0]
    se = alpha[1:].std(axis=0, ddof=1)
    active = se > 1e-12
    require((abs(estimate[~active]) < 1e-15).all(), "H03 alpha constant différent de zéro")
    t = np.divide(estimate, se, where=active, out=np.zeros_like(se))
    centered = np.divide(alpha[1:] - estimate, se, where=active, out=np.zeros_like(alpha[1:]))
    order = np.argsort(t)[::-1]
    maxima = np.maximum.accumulate(centered[:, order[::-1]], axis=1)[:, ::-1]
    raw = (maxima >= t[order]).mean(axis=0)
    return np.maximum.accumulate(raw)[np.argsort(order)]


def check_h03_probabilities(audit, weights, records):
    """Les registres ont 1 000 tirages, les corrections de famille en ont 4 000."""
    accounts, benchmarks, ledger, primary, robustness = records
    require(
        accounts.columns.equals(benchmarks.columns) and accounts.columns.equals(ledger.index),
        "H03 appariement des références",
    )
    x, y = accounts.to_numpy(), benchmarks.to_numpy()
    gaps = np.log1p(x) - np.log1p(y)
    social = table(LAB / "social/metrics.csv").set_index("name")
    ids = ledger.index
    prices = ids.str.startswith("claude:")
    methods = [
        ("annual_log_excess", "excess_p_one_sided", "p_excess"),
        ("sharpe_difference", "sharpe_diff_p_one_sided", None),
        ("annual_alpha", "alpha_p_one_sided", "p_alpha"),
    ]
    comparisons = paired_h03_statistics(x, y, stationary_weights(len(x), 1000))
    same(comparisons["beta"], ledger.beta, "H03 bêtas")
    for metric, prob, _ in methods:
        samples = comparisons[metric]
        same(samples[0], ledger[metric], "H03 " + metric)
        p = (samples[1:] >= 2 * samples[0]).mean(axis=0)
        same(p, ledger[prob], "H03 registre " + prob)
    comparisons = paired_h03_statistics(x, y, weights)
    for metric, prob, robust in methods:
        samples = comparisons[metric]
        p = pd.Series((samples[1:] >= 2 * samples[0]).mean(axis=0), index=ids)
        same(p.loc["codex:" + social.index], social[prob], "H03 social " + prob)
        if robust:
            same(p.loc["claude:robust_" + robustness.index], robustness[robust], "H03 variante " + robust)
    published = table(LAB / "family_pvalues.csv").set_index("trial").loc[ids]
    for n in (int(prices.sum()), len(ids)):
        subset = ids[:n]
        first = gaps[:, :n]
        annual = comparisons["annual_log_excess"]
        log_prob = pd.Series(rw_log(first, annual[1:, :n] / 252), index=subset)
        alpha_prob = pd.Series(rw_h03_alpha(comparisons["annual_alpha"][:, :n]), index=subset)
        if n == len(ids):
            same(log_prob, published.rw_p_excess_all, "H03 Romano-Wolf complet")
            same(alpha_prob, published.rw_p_alpha_all, "H03 Romano-Wolf complet sur l’alpha")
            for entry in audit.trial_accounts:
                key = entry["essai"]
                entry.update(p_exces_244=log_prob.at[key], p_alpha_244=alpha_prob.at[key])
        else:
            for df, prefix, col in ((primary, "claude:", "rw_p_excess"), (robustness, "claude:robust_", "rw_p")):
                same(log_prob.loc[prefix + df.index], df[col], "H03 Romano-Wolf prix")
                same(alpha_prob.loc[prefix + df.index], df.rw_p_alpha, "H03 Romano-Wolf prix sur l’alpha")
        key = "claude:megacap_top1_mom"
        audit.evidence_row(
            "H03",
            f"Correction sur {n} essais",
            f"4 000 tirages par blocs stationnaires de 21 jours en moyenne. Rotation à une seule action, "
            f"p corrigée sur l’écart de croissance {log_prob.at[key]:.5f}, "
            f"sur l’alpha {alpha_prob.at[key]:.5f}. Toutes les corrections archivées du groupe concordent.",
            LAB / ("family_pvalues.csv" if n == len(ids) else "price/results.csv"),
        )


def early_members(audit, code, name, orders, days, labels, age):
    """Repérer les titres effectivement retenus avant leur 20e séance traitée."""
    affected = set()
    short, total = 0, 0
    for row, selected in orders:
        if not len(selected):
            continue
        columns = np.asarray(selected, dtype=int)
        total += len(columns)
        require(columns.min() >= 0 and row >= 0, "Titres trop courts, coordonnées")
        for j in columns[age[row, columns] < 20]:
            short += 1
            affected.add(labels[j])
            known = int(age[row, j])
            twentieth = int(age[:, j].searchsorted(20))
            require(row < twentieth < len(days), "Première vingtième séance")
            audit.eligibility_dates.append(
                {
                    "id": code,
                    "groupe": name,
                    "statut": "retenu",
                    "date_limite": str(days[row].date()),
                    "titre": labels[j],
                    "seances_connues": known,
                    "seances_total": int(age[-1, j]),
                    "vingtieme_seance": str(days[twentieth].date()),
                }
            )
    audit.evidence_row(
        code,
        "Vingtième séance · " + name,
        f"Sur {quantity(total)} lignes des listes, {short} figurent avant la vingtième séance traitée "
        f"de leur série dans le fichier, concernant {len(affected)} identifiants.",
        NAMES,
    )


def night_ages(audit, panel, orders):
    days, labels, age = panel["days"], panel["ids"], panel["age"]
    for code in ("H22a", "H22b", "H23", "H24", "H25"):
        if code in ("H24", "H25"):
            rows = np.arange(len(days) - 754, len(days) - 1)
        else:
            rows = np.flatnonzero(~days.to_period("M").duplicated() & (days >= "2018-01-01"))
        dated = [(t - 1, orders[code][t]) for t in rows]
        early_members(audit, code[:3], code, dated, days, labels, age)


def check_history_filter(audit, dev, rules):
    """Le filtre de vingt séances porte sur toute l'archive, y compris les dates futures.

    On compte les observations touchées. Elles ne servent jamais à modifier
    une décision, un classement, une estimation ou une trajectoire.
    """
    days, age, labels = dev["days"], dev["age"], dev["stocks"].index
    studies = {
        "momentum": "H04",
        "liquid500": "H04",
        "low_pe": "H05",
        "ml_rank": "H08",
        "analysts": "H11",
        "eps_growth": "H12",
        "eligible_eps": "H12",
        "eps_sector": "H13",
        "eligible_sector": "H13",
    }
    for key, order in rules.items():
        dated = [(days.get_loc(d), members) for d, members in order.items()]
        early_members(audit, studies[key], key, dated, days, labels, age)
    m = np.flatnonzero((days >= "2018-01-01") & ~days.to_period("M").duplicated())
    scored = dev["eligible"][m]
    audit.evidence_row(
        "H08",
        "Titres admis dans l’univers à noter",
        f"{int((scored & (age[m] < 20)).sum())} couples date-titre sur {quantity(scored.sum())} notés "
        "avant leur vingtième séance traitée.",
        NAMES,
    )
    members = table(NAMES).set_index("security_id")
    members = members[members.security_type.isin(["common", "adr"])]
    require((members.too_short == members.traded_days.lt(20)).all(), "Filtre historique du fichier")
    excluded = members[members.too_short]
    q = table(
        PRICES,
        filters=[("security_id", "in", excluded.index.tolist())],
        columns=["security_id", "ts_utc", "traded", "close", "volume", "suspect_print"],
    )
    q["day"] = q.ts_utc.dt.tz_convert("America/New_York").dt.tz_localize(None).dt.normalize()
    require(q.day.isin(days).all(), "Cotations sans date du filtre de longueur")
    q["dollars"] = (q.volume * q.close).where(q.traded, 0)

    def wide(key):
        return q.pivot(index="day", columns="security_id", values=key).reindex(index=days, columns=excluded.index)

    close = wide("close").to_numpy(float)
    yes = wide("traded").eq(True).to_numpy()
    alert = wide("suspect_print").eq(True).to_numpy()
    funds = wide("dollars")
    durations = np.cumsum(yes, axis=0)
    require(np.array_equal(durations[-1], excluded.traded_days), "Titres exclus et jours traités")
    for code, key, values, valid, threshold in (
        ("H08", "1 M$", funds.mask(alert), yes & ~alert, 1e6),
        ("H24", "100 M$", funds, yes, 1e8),
    ):
        med = values.rolling(20, min_periods=10).median().to_numpy()
        observed = valid & (close >= 5) & (med >= threshold)
        since = observed[days >= "2018-01-01"]
        first = int(observed[m].sum())
        audit.evidence_row(
            code,
            "Univers rétrospectif · seuil de " + key,
            f"{len(excluded)} titres exclus avant filtrage sur toute la base 2016–2024. "
            f"{int(observed.sum())} couples date-titre satisfont au filtre courant de prix et liquidité, "
            f"dont {int(since.sum())} depuis 2018 sur {int(since.any(axis=0).sum())} titres. "
            f"Le premier jour du mois, {first} {'couple' if first == 1 else 'couples'} depuis 2018.",
            NAMES,
        )
        for i, j in zip(*np.where(observed)):
            audit.eligibility_dates.append(
                {
                    "id": code,
                    "groupe": key,
                    "statut": "exclu par durée",
                    "date_limite": str(days[i].date()),
                    "titre": excluded.index[j],
                    "seances_connues": int(durations[i, j]),
                    "seances_total": int(durations[-1, j]),
                    "vingtieme_seance": "",
                }
            )


def verify_prices(audit, daily, calendar):
    dev = development_assets(calendar)
    prepare_marks(dev)
    rows, rules = development_lists(dev)
    check_scores(dev, rules["ml_rank"])
    rules["analysts"] = notes_weights(audit, dev, calendar)
    rules.update(check_eps_lists(audit, dev, rows))
    check_history_filter(audit, dev, rules)
    del dev["age"]
    check_daily_accounts(audit, daily, dev, rules)
    compare_earnings_cases(audit, dev)
    check_event_windows(audit, dev)
    print("H06–H07. Vérification des opérations individuelles", flush=True)
    check_all_cohorts(audit, dev, daily)
    print("H11 et H17–H18. Relecture des variables et des notes", flush=True)
    conflict = recover_notes(audit, calendar)
    samples = table(ROOT / "data/remaining/monthly/samples.parquet")
    inspect_rating_timing(audit, calendar, conflict, samples)
    check_monthly_features(audit, dev, calendar)
    del dev["op_marks"], dev["cl_marks"], dev["high"], dev["low"], dev["dollars"]
    print("H10, H14 et H20. Vérification des minutes d’exécution", flush=True)
    verify_raw_minutes(audit, dev, calendar)


if __name__ == "__main__":
    main()
