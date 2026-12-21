"""H42. Sélection de terciles par pays, sans arbitrage entre pays."""

import hashlib
import io
import json
from pathlib import Path

import numpy as np
import pandas as pd

from global_factors import BASE_COST, CASH, trade_ratio
from global_factors_inference import paired_blocks

CORE = (
    "aus",
    "aut",
    "bel",
    "can",
    "che",
    "deu",
    "dnk",
    "esp",
    "fin",
    "fra",
    "gbr",
    "hkg",
    "ita",
    "jpn",
    "nld",
    "nor",
    "sgp",
    "swe",
)
OTHERS = ("grc", "irl", "nzl", "prt", "usa")
FACTORS = ("ret_12_1", "ope_be", "be_me")
BASKETS = [f"{factor}_{j}" for factor in FACTORS for j in (1, 2, 3)] + ["mkt_0"]
ACCOUNTS = ["H42", "market", "neutral", "hold"]
REFS = ["market", "neutral"]
CALENDAR = pd.period_range("1991-01", "2024-12", freq="M", name="month")


def longest(frame):
    """Segment continu, première plage en cas d'égalité. Aucune interpolation."""
    if not frame.index.is_unique or not frame.index.is_monotonic_increasing:
        raise ValueError("Série désordonnée")
    if not len(frame):
        raise ValueError("Aucune observation")
    starts = np.r_[0, np.flatnonzero(np.diff(frame.index.asi8) != 1) + 1, len(frame)]
    i = np.diff(starts).argmax()
    return frame.iloc[starts[i] : starts[i + 1]]


def build_panels(frame, rf):
    if set(frame.location) != set(CORE + OTHERS):
        raise ValueError("Liste de pays incomplète")
    if not rf.index.equals(CALENDAR) or not np.isfinite(rf).all():
        raise ValueError("Taux ou calendrier incomplet")
    frame = frame.copy()
    frame["month"] = pd.PeriodIndex(frame.month, freq="M")
    frame["basket"] = frame.name + "_" + frame.pf.astype(str)
    if set(frame.basket) != set(BASKETS) or not frame.month.isin(CALENDAR).all():
        raise ValueError("Série ou date inattendue")
    if not frame.n.gt(0).all() or not np.isfinite(frame.ret).all():
        raise ValueError("Observation manquante")
    panels = {}
    for code, sub in frame.groupby("location"):
        wide = sub.pivot(index="month", columns="basket", values="ret").reindex(
            index=CALENDAR, columns=BASKETS
        )
        complete = wide.dropna()
        if code in CORE + ("usa",):
            if not complete.index.equals(CALENDAR):
                raise ValueError(f"{code} : mois absent du panel équilibré")
        else:
            complete = longest(complete)
        total = complete.add(rf.loc[complete.index], axis=0)
        if (total <= -1).any().any():
            raise ValueError("Perte de 100 % ou anomalie")
        panels[code] = total
    return panels


def load(root: Path, manifest: Path):
    meta = json.loads(manifest.read_text())

    def read(file, key):
        data = (root / file).read_bytes()
        if hashlib.sha256(data).hexdigest() != meta[key]:
            raise ValueError(f"Empreinte invalide {file}")
        return pd.read_csv(io.BytesIO(data), float_precision="round_trip")

    rf = read("global_factors/us_factors.csv", "us_factors_sha256")
    rf.index = pd.PeriodIndex(rf.month.astype(str), freq="M")
    return build_panels(
        read("country_styles/terciles.csv", "slice_sha256"), rf.RF.loc[CALENDAR] / 100
    )


def simulate(panel, scale):
    """Comptes nationaux. Toutes les valeurs sont nettes, vente le dernier mois uniquement."""
    if not 0 <= scale <= 2 or list(panel.columns) != BASKETS or not len(panel):
        raise ValueError("Paramètres ou paniers absents")
    if (np.diff(panel.index.asi8) != 1).any() or panel.index.freqstr != "M":
        raise ValueError("Calendrier mensuel incomplet")
    gross = 1 + panel.to_numpy(dtype=float)
    if (gross <= 0).any() or not np.isfinite(gross).all():
        raise ValueError("Rendements invalides")
    rate = BASE_COST * scale
    drag = (1 - scale * np.array([0.01] * 3 + [0.005] * 6 + [0])) ** (1 / 12)
    net = gross * drag
    weights = np.array([0.5, 0.25, 0.25])
    chosen = np.r_[np.kron(weights, [0.0, 0.0, 1.0]), 0.0]
    neutral = np.r_[np.repeat(weights / 3, 3), 0.0]
    market = np.r_[np.zeros(9), 1.0]
    initial = CASH / (1 + rate)
    values = np.empty((len(panel), 4))
    values[:, 1:] = initial * (
        np.cumprod(net, axis=0) @ np.column_stack([market, neutral, chosen])
    )
    prior = np.zeros(10)
    capital = CASH
    for i, factors in enumerate(net):
        ratio, _ = trade_ratio(prior, chosen, rate)
        ending = chosen * factors
        capital *= ratio * ending.sum()
        values[i, 0] = capital
        prior = ending / ending.sum()
    values[-1, :] *= 1 - rate
    return pd.DataFrame(values, index=panel.index, columns=ACCOUNTS)


def log_spreads(path):
    growth = np.log(path / CASH).diff()
    growth.iloc[0] = np.log(path.iloc[0] / CASH)
    return growth.H42.to_numpy()[:, None] - growth[REFS].to_numpy()


def tests(paths, draws=49999):
    """La moyenne des différences préserve les chocs simultanés entre pays."""
    if set(paths) != set(CORE) or not all(
        p.index.equals(CALENDAR) for p in paths.values()
    ):
        raise ValueError("Pays ou dates non alignés")
    differences = pd.DataFrame(
        np.mean([log_spreads(paths[c]) for c in CORE], axis=0),
        index=CALENDAR,
        columns=pd.Index(REFS, name="ref"),
    )
    return pd.concat(
        [
            paired_blocks(
                differences, length=length, draws=draws, seed=4242
            ).reset_index()
            for length in (6, 12, 24)
        ],
        ignore_index=True,
    )


def decision(results, statistics):
    group = results.query("country == 'group'").set_index(["window", "scale"])
    margin = group.H42 - group[REFS].max(axis=1)
    economic = bool(margin.loc["full", 1] > 0)
    robust = all(
        margin.loc[key] > 0 for key in [("full", 2), ("first", 1), ("second", 1)]
    )
    main = (
        results.query("window=='full' and scale==1")
        .set_index("country")
        .loc[list(CORE)]
    )
    wins = int((main.H42 > main[REFS].max(axis=1)).sum())
    central = statistics.query("block==12").set_index("ref").p
    if (
        len(central) != 2
        or set(central.index) != set(REFS)
        or not central.between(0, 1).all()
    ):
        raise ValueError("Tests manquants")
    joint = float(central.max())
    corrected = min(1.0, 11 * joint)
    status = (
        "echec"
        if not economic
        else ("reussie" if robust and wins >= 12 and corrected < 0.05 else "nulle")
    )
    return pd.DataFrame(
        [
            {
                "economic": economic,
                "robust": robust,
                "wins": wins,
                "p_joint": joint,
                "bonferroni11": corrected,
                "status": status,
            }
        ]
    )
