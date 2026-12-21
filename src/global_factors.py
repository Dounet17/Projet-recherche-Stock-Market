"""H34–H35. Sélection, apprentissage et comptes sur les paniers mensuels de French."""

from __future__ import annotations

import hashlib
import io
import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

CASH = 10_000.0
END = "2024-12"
STARTS = {"us": "1963-07", "ex_us": "1990-12", "em": "1991-07"}
TESTS = {"us": "1991-01", "ex_us": "1991-01", "em": "1992-01"}
FACTORS = ("Mkt-RF", "SMB", "HML", "RMW", "CMA", "RF")
MOMENTUM = tuple(f"ME{i} PRIOR{j}" for i in (1, 2) for j in (1, 2, 3))
WINNERS = ("ME1 PRIOR3", "ME2 PRIOR3")
LOSERS = ("ME1 PRIOR1", "ME2 PRIOR1")
FUNDAMENTALS = tuple(
    f"ME{i} BM{j} OP{k}" for i in (1, 2) for j in (1, 2, 3, 4) for k in (1, 2, 3, 4)
)
QUALITY = tuple(f"ME{i} BM{j} OP{k}" for i in (1, 2) for j in (3, 4) for k in (3, 4))
EM_FUNDAMENTALS = ("LoBM_LoOP", "LoBM_HiOP", "HiBM_LoOP", "HiBM_HiOP")
BASE_COST = 0.001
LAG = 3
PENALTY = 120.0
BENCHMARKS = {"H34": ("passive", "market"), "H35": ("passive", "market", "H34")}


def _canonical(name: str) -> str:
    """Normalise les deux conventions d'étiquetage américaines et internationales."""
    labels = {
        "SMALL": "ME1", "BIG": "ME2", "LoBM": "BM1", "HiBM": "BM4",
        "LoOP": "OP1", "HiOP": "OP4", "LoPRIOR": "PRIOR1", "HiPRIOR": "PRIOR3",
    }
    return " ".join(labels.get(token, token) for token in name.split())


def _check_calendar(index: pd.PeriodIndex, start: str, end: str) -> None:
    if not index.equals(pd.period_range(start, end, freq="M")):
        raise ValueError(f"Calendrier mensuel incorrect, plage attendue {start} à {end}")


def load_panel(region: str, folder: Path, manifest_file: Path) -> pd.DataFrame:
    """Contrôle intégrité, section, dates et manquants de la photographie archivée."""
    manifest = json.loads(manifest_file.read_text())
    schema = {
        "factors": FACTORS, "momentum": MOMENTUM,
        "fundamentals": EM_FUNDAMENTALS if region == "em" else FUNDAMENTALS,
    }
    tables = []
    for key, columns in schema.items():
        name = f"{region}_{key}.csv"
        data = (folder / name).read_bytes()
        meta = manifest[name]
        if hashlib.sha256(data).hexdigest() != meta["csv_sha256"]:
            raise ValueError(f"{name} – empreinte différente de la photographie de référence")
        frame = pd.read_csv(io.BytesIO(data), dtype={"month": str})
        frame.index = pd.PeriodIndex(frame.pop("month"), freq="M", name="month")
        _check_calendar(frame.index, meta["first"], END)
        frame = frame.rename(columns=_canonical)
        if tuple(frame.columns) != columns:
            raise ValueError(f"{name} – colonnes non conformes")
        frame = frame.loc[STARTS[region]:].astype(float)
        _check_calendar(frame.index, STARTS[region], END)
        masked = frame.isin([-99.99, -999.0]) | ~np.isfinite(frame)
        permitted = pd.DataFrame(False, index=frame.index, columns=frame.columns)
        if region == "em" and key == "factors":
            permitted.loc[:"1992-06", "CMA"] = True
        if not masked.equals(permitted):
            raise ValueError(f"{name} – valeurs manquantes inattendues")
        tables.append(frame.mask(masked) / 100.0)
    panel = pd.concat(tables, axis=1)
    panel["market"] = panel["Mkt-RF"] + panel["RF"]
    if (assets(panel) <= -1).any().any():
        raise ValueError("Perte de 100 % ou plus dans une case de rendement")
    return panel


def assets(panel: pd.DataFrame) -> pd.DataFrame:
    """Part de marché et parts des deux familles. RF et les styles sont exclus."""
    return panel.drop(columns=list(FACTORS))


def _quality_names(panel: pd.DataFrame) -> tuple[str, ...]:
    return ("HiBM_HiOP",) if "HiBM_HiOP" in panel else QUALITY


def model_inputs(panel: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series]:
    """La cible est contemporaine, les prédicteurs s'arrêtent à t−3."""
    _check_calendar(panel.index, str(panel.index[0]), str(panel.index[-1]))
    winner = panel[list(WINNERS)].mean(axis=1, skipna=False)
    value = panel[list(_quality_names(panel))].mean(axis=1, skipna=False)
    spread = np.log1p(winner) - np.log1p(value)
    market = np.log1p(panel["market"])
    trend = market.rolling(24).sum()
    vol = market.rolling(6).std()
    features = pd.DataFrame({
        "market_24": trend, "risk_6": vol, "panic": (trend < 0) * vol,
        "gap_12": spread.rolling(12).sum(), "gap_risk_6": spread.rolling(6).std(),
    })
    return features.shift(LAG), spread


@dataclass(frozen=True)
class Fit:
    """Une seule calibration américaine par année, partagée entre les régions."""

    n: int
    end: pd.Period
    mean: pd.Series
    scale: pd.Series
    beta: pd.Series

    def predict(self, rows: pd.DataFrame) -> pd.Series:
        standardized = ((rows - self.mean) / self.scale).clip(-3, 3)
        return standardized @ self.beta


def train_models(us: pd.DataFrame, years) -> dict[int, Fit]:
    """En janvier, le dernier résultat d'apprentissage disponible est octobre."""
    features, target = model_inputs(us)
    fits = {}
    for year in years:
        cutoff = pd.Period(f"{year}-01", freq="M") - LAG
        train = features.loc[:cutoff].dropna()
        if len(train) < 120 or train.index[-1] != cutoff:
            raise ValueError("Historique américain insuffisant ou incomplet")
        mean = train.mean()
        scale = train.std().replace(0.0, 1.0)
        x = ((train - mean) / scale).clip(-3, 3).to_numpy()
        y = target.loc[train.index].to_numpy()
        coefs = np.linalg.solve(x.T @ x + PENALTY * np.eye(x.shape[1]), x.T @ (y - y.mean()))
        fits[year] = Fit(len(train), cutoff, mean, scale, pd.Series(coefs, index=train.columns))
    return fits


def forecast(panel: pd.DataFrame, models: dict[int, Fit], start: str) -> pd.DataFrame:
    """Applique les calibrations datées aux caractéristiques locales disponibles."""
    features, _ = model_inputs(panel)
    rows = features.loc[start:]
    result = []
    for year, block in rows.groupby(rows.index.year):
        fit = models[year]
        if fit.end != pd.Period(f"{year}-01", freq="M") - LAG:
            raise ValueError(f"Échéance d'apprentissage invalide en {year}")
        pred = fit.predict(block)
        warmup = block.isna().any(axis=1)
        if not pred.isna().equals(warmup):
            raise ValueError("Prévision manquante malgré des variables renseignées")
        result.append(pd.DataFrame({
            "last_signal_month": block.index - LAG,
            "last_fit_month": fit.end, "fit_months": fit.n,
            "warmup": warmup, "forecast": pred,
            "weight": (0.5 + 50 * pred.fillna(0)).clip(0.25, 0.75),
        }, index=block.index))
    return pd.concat(result)


def allocations(panel: pd.DataFrame, weight: pd.Series) -> dict[str, pd.DataFrame]:
    """Une ligne représente l'achat initial seul. N lignes impliquent un rééquilibrage."""
    if not panel.index.equals(weight.index):
        raise ValueError("Les décisions et les rendements ont des dates différentes")
    names = assets(panel).columns
    quality = _quality_names(panel)
    full_value = EM_FUNDAMENTALS if "HiBM_HiOP" in names else FUNDAMENTALS

    def equal(group):
        if not set(group) <= set(names):
            raise ValueError("Panier absent de l'univers")
        return names.isin(group).astype(float) / len(group)

    def repeated(portfolio):
        return pd.DataFrame(np.tile(portfolio, (len(panel), 1)), index=panel.index, columns=names)

    fixed = repeated(0.5 * (equal(WINNERS) + equal(quality)))
    adaptive = pd.DataFrame(
        np.outer(weight, equal(WINNERS)) + np.outer(1 - weight, equal(quality)),
        index=panel.index, columns=names,
    )
    neutral = repeated(0.5 * (equal(MOMENTUM) + equal(full_value)))
    plans = {
        "H34": fixed, "H35": adaptive, "passive": neutral.iloc[:1],
        "market": repeated(equal(["market"])).iloc[:1], "neutral": neutral,
        "winners": repeated(equal(WINNERS)), "value_profit": repeated(equal(quality)),
        "initial_H34": fixed.iloc[:1], "initial_H35": adaptive.iloc[:1],
    }
    if quality == QUALITY:
        plans["large_H34"] = repeated(
            0.5 * (equal(["ME2 PRIOR3"]) + equal([c for c in quality if c.startswith("ME2 ")]))
        )
    return plans


def monthly_drag(names: pd.Index, scale: float) -> np.ndarray:
    """Provision interne annuelle de 1 % ou 0,5 %. Le marché reste sans frais internes."""
    rates = np.where(names.isin(MOMENTUM), 0.01, np.where(names == "market", 0.0, 0.005))
    return np.power(1.0 - rates * scale, 1 / 12)


def trade_ratio(old: np.ndarray, new: np.ndarray, fee: float) -> tuple[float, float]:
    """Résout q = 1 − frais × somme(|q × cible − portefeuille précédent|)."""
    ratio = 1.0
    for _ in range(16):
        traded = float(np.abs(ratio * new - old).sum())
        updated = 1 - fee * traded
        if abs(updated - ratio) < 1e-14:
            return updated, traded
        ratio = updated
    raise ArithmeticError("Échec du financement des frais")


def account(returns: pd.DataFrame, targets: pd.DataFrame, scale: float = 1.0) -> pd.DataFrame:
    """Compte autofinancé. La dernière valeur est liquidée au dernier jour du dernier mois."""
    if not 0 <= scale <= 2:
        raise ValueError("Coûts hors plage")
    if len(returns) == 0 or len(targets) not in {1, len(returns)}:
        raise ValueError("Longueur de calendrier invalide")
    if not targets.columns.equals(returns.columns) or not targets.index.equals(returns.index[:len(targets)]):
        raise ValueError("Ordre des cases ou date de cible incorrect")
    gross = 1.0 + returns.to_numpy(dtype=float)
    plan = targets.to_numpy(dtype=float)
    if not np.isfinite(gross).all() or (gross <= 0).any():
        raise ValueError("Rendements manquants ou perte totale")
    if (plan < 0).any() or not np.allclose(plan.sum(axis=1), 1.0, atol=1e-12, rtol=0):
        raise ValueError("Poids négatifs, non financés ou manquants")

    cost = BASE_COST * scale
    drag = monthly_drag(returns.columns, scale)
    old = np.zeros(gross.shape[1])
    nav = CASH
    history = []
    for i, factors in enumerate(gross):
        if i < len(plan):
            current = plan[i]
            ratio, traded = trade_ratio(old, current, cost)
        else:
            current, ratio, traded = old, 1.0, 0.0

        gross_positions = factors * current
        net_positions = gross_positions * drag
        growth = float(net_positions.sum())
        old = net_positions / growth
        before_sale = nav * ratio * growth
        sale = before_sale if i == len(gross) - 1 else 0.0
        terminal = before_sale - sale * cost
        history.append({
            "nav": terminal, "net": terminal / nav - 1, "growth": growth,
            "trade_ratio": ratio, "traded": nav * traded + sale, "order_cost": (nav * traded + sale) * cost,
            "internal_cost": nav * ratio * float((gross_positions - net_positions).sum()),
            "rotation": traded if i > 0 else 0.0,
        })
        nav = terminal
    return pd.DataFrame(history, index=returns.index)


def rolling_capital(
    returns: pd.DataFrame, targets: pd.DataFrame, path: pd.DataFrame, horizon: int = 60,
    scale: float = 1.0,
) -> pd.Series:
    """Comptes glissants remis à 10 000, frais d'entrée et de sortie pour chaque départ."""
    if not 1 <= horizon <= len(path) or not path.index.equals(returns.index):
        raise ValueError("Fenêtre glissante ou dates incorrectes")
    fee = BASE_COST * scale
    if len(targets) == 1:
        # Les parts achetées au début de chaque fenêtre ne sont plus arbitrées.
        increments = np.log((1 + returns.to_numpy()) * monthly_drag(returns.columns, scale))
        cumulative = np.vstack([np.zeros(returns.shape[1]), increments.cumsum(axis=0)])
        multiple = np.exp(cumulative[horizon:] - cumulative[:-horizon]) @ targets.iloc[0].to_numpy()
    else:
        # Pour une stratégie reciblée, seul le coût d'arbitrage du premier mois doit être remplacé.
        q = path["trade_ratio"].to_numpy()
        growth = path["growth"].to_numpy()
        cumulative = np.r_[0.0, np.cumsum(np.log(growth * q))]
        multiple = np.exp(cumulative[horizon:] - cumulative[:-horizon]) / q[:len(q) - horizon + 1]
    return pd.Series(CASH * multiple * (1 - fee) / (1 + fee), index=returns.index[horizon - 1:])
