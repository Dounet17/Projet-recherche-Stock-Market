"""Statistiques de H34 et H35. Aucune sélection de règle ou de fenêtre après calcul."""

from __future__ import annotations

import numpy as np
import pandas as pd

from global_factors import CASH, LOSERS, WINNERS

DRAWS = 49_999
SEED = 3435
BLOCK = 12


def summarize(path: pd.DataFrame, rf: pd.Series) -> dict:
    """Rendement, risque, exposition aux frais et variation depuis le précédent sommet."""
    if not path.index.equals(rf.index) or rf.isna().any():
        raise ValueError("Taux sans risque absent ou calendrier incompatible")
    returns = path.net
    excess = returns - rf
    nav = np.r_[CASH, path.nav.to_numpy()]
    years = len(path) / 12
    return {
        "months": len(path),
        "final": nav[-1],
        "cagr": (nav[-1] / CASH) ** (1 / years) - 1,
        "max_drawdown": float((nav / np.maximum.accumulate(nav) - 1).min()),
        "volatility": returns.std() * np.sqrt(12),
        "sharpe": excess.mean() / excess.std() * np.sqrt(12) if excess.std() > 0 else np.nan,
        "orders_usd": path.traded.sum(),
        "order_cost_usd": path.order_cost.sum(),
        "internal_cost_usd": path.internal_cost.sum(),
        "rotation_both_sides_annual": path.rotation.sum() / years,
    }


def _ols_hac(y: np.ndarray, x: np.ndarray, lags: int = 6):
    """Moindres carrés avec covariance de Newey–West, noyau de Bartlett."""
    if len(y) <= max(lags, x.shape[1]) or np.linalg.matrix_rank(x) < x.shape[1]:
        raise ValueError("Régression insuffisamment identifiée")
    beta = np.linalg.lstsq(x, y, rcond=None)[0]
    residual = y - x @ beta
    score = residual[:, None] * x
    meat = score.T @ score
    for lag in range(1, lags + 1):
        block = score[lag:].T @ score[:-lag]
        meat += (1 - lag / (lags + 1)) * (block + block.T)
    bread = np.linalg.inv(x.T @ x)
    covariance = bread @ meat @ bread
    return beta, np.sqrt(np.maximum(0, covariance.diagonal()))


def attribution(net: pd.Series, panel: pd.DataFrame, with_styles: bool) -> dict:
    """Estime le rendement inexpliqué par le marché et, en option, cinq styles."""
    if not panel.index.equals(net.index):
        raise ValueError("Calendrier de l'attribution incorrect")
    frame = panel[["Mkt-RF", "SMB", "HML", "RMW", "CMA"]].copy()
    frame["WML"] = panel[list(WINNERS)].mean(axis=1) - panel[list(LOSERS)].mean(axis=1)
    if not with_styles:
        frame = frame[["Mkt-RF"]]
    frame.insert(0, "alpha", 1.0)
    frame = frame.dropna()
    y = (net - panel.RF).loc[frame.index].to_numpy()
    beta, stderr = _ols_hac(y, frame.to_numpy())
    return {
        "months": len(frame), "first": str(frame.index[0]),
        "alpha_monthly": beta[0], "se_hac": stderr[0],
        "alpha_t": beta[0] / stderr[0] if stderr[0] > 0 else np.nan,
        **dict(zip(frame.columns[1:], beta[1:], strict=True)),
    }


def paired_blocks(
    differences: pd.DataFrame, length: int = BLOCK, draws: int = DRAWS, seed: int = SEED,
) -> pd.DataFrame:
    """Échantillonne les mêmes blocs de mois pour toutes les paires et tous les marchés.

    Les sommes cumulées donnent les sommes de blocs sans allouer un tableau
    de taille (tirages × mois × paires). Les p et intervalles portent sur les
    écarts des taux de croissance logarithmiques annuels.
    """
    series = differences.to_numpy(dtype=float)
    n, k = series.shape
    if not 1 <= length <= n or draws < 1 or not np.isfinite(series).all():
        raise ValueError("Tirages, longueur de bloc ou écarts invalides")
    observed = series.mean(axis=0) * 12
    # Bouclage depuis le dernier mois vers le premier.
    prefix = np.vstack([np.zeros(k), np.cumsum(np.vstack([series, series[:length - 1]]), axis=0)])
    sums = prefix[length:] - prefix[:-length]
    count, fragment = divmod(n, length)
    if fragment:
        tail = prefix[fragment:fragment + n] - prefix[:n]
    rng = np.random.default_rng(seed)
    simulated = np.empty((draws, k))
    for start in range(0, draws, 512):
        size = min(512, draws - start)
        starts = rng.integers(0, n, size=(size, count + int(fragment > 0)))
        sample = sums[starts[:, :count]].sum(axis=1)
        if fragment:
            sample += tail[starts[:, -1]]
        simulated[start:start + size] = sample * (12 / n)

    centred = simulated - observed
    pvalue = (1 + (centred >= observed).sum(axis=0)) / (draws + 1)
    lo, hi = np.quantile(simulated, [0.025, 0.975], axis=0)
    return pd.DataFrame({
        "block": length, "draws": draws, "seed": seed, "log_gap_annual": observed,
        "low_95": lo, "high_95": hi, "p": pvalue,
    }, index=differences.columns)


def holm(p: pd.Series) -> pd.Series:
    """Correction de Holm sans hypothèse d'indépendance."""
    if p.empty or not p.between(0, 1).all() or p.index.has_duplicates:
        raise ValueError("Probabilités invalides")
    ordered = p.sort_values(kind="stable")
    adjusted = (ordered * np.arange(len(ordered), 0, -1)).cummax().clip(upper=1)
    return adjusted.reindex(p.index)


def aggregate(tests: pd.DataFrame) -> pd.DataFrame:
    """Le succès exige toutes les paires dans chaque zone, puis la correction de famille."""
    primary = tests.loc[tests.block == BLOCK]
    if primary.duplicated(["region", "candidate", "benchmark"]).any():
        raise ValueError("Comparaison répétée")
    actual = set(primary[["region", "candidate", "benchmark"]].itertuples(index=False, name=None))
    expected = {
        (region, candidate, benchmark)
        for region in ("us", "ex_us")
        for candidate in ("H34", "H35")
        for benchmark in ("passive", "market", "H34")
        if candidate != benchmark
    }
    if expected != actual or not primary.p.between(0, 1).all():
        raise ValueError("Famille de tests incomplète ou incorrecte")
    joint = primary.groupby("candidate").p.max()
    return pd.DataFrame({"p_joint": joint, "p_holm_pair": holm(joint)})
