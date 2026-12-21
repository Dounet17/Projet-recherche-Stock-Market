"""Inférence sur les écarts logarithmiques mensuels avant 2018."""

import numpy as np


def bootstrap(log_difference, block=12, draws=49_999, seed=4750):
    """Blocs circulaires contigus. La fin du dernier bloc est tronquée."""
    diff = np.asarray(log_difference, dtype=float)
    n = len(diff)
    if diff.ndim != 1 or not np.isfinite(diff).all() or n < block or block < 1:
        raise ValueError("Écarts ou taille de bloc incorrects")
    mean = diff.mean()
    rng = np.random.default_rng(seed)
    simulated = np.empty(draws)
    for first in range(0, draws, 1000):
        m = min(draws - first, 1000)
        starts = rng.integers(n, size=(m, (n + block - 1) // block))
        idx = (starts[:, :, None] + np.arange(block)).reshape(m, -1)[:, :n] % n
        simulated[first : first + m] = diff[idx].mean(axis=1)
    p = (1 + np.sum(simulated - mean >= mean)) / (1 + draws)
    lower, upper = np.quantile(simulated * 12, [0.025, 0.975])
    return {
        "n": n,
        "block": block,
        "log_gap": float(mean * 12),
        "lower": float(lower),
        "upper": float(upper),
        "p": float(p),
    }


def holm(values):
    p = np.asarray(values, dtype=float)
    if p.ndim != 1 or not ((p >= 0) & (p <= 1)).all():
        raise ValueError("Probabilités invalides")
    order = np.argsort(p)
    result = np.empty_like(p)
    result[order] = np.minimum(
        1, np.maximum.accumulate(p[order] * np.arange(len(p), 0, -1))
    )
    return result
