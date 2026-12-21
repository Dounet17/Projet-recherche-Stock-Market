"""H40–H41. Séparer le classement sur le passé et la comptabilité aux clôtures."""

from dataclasses import dataclass

import numpy as np
import pandas as pd

CAPITAL = 10_000.0
SCENARIOS = {
    "central": (1.0, 0.10),
    "double": (2.0, 0.10),
    "free": (0.0, 0.10),
    "optimistic": (1.0, 0.0),
    "loss": (1.0, 1.0),
}
BOOKS = ("H40", "H41", "monthly", "initial")


@dataclass(frozen=True)
class Tape:
    dates: pd.DatetimeIndex
    names: pd.Index
    member: np.ndarray
    price: np.ndarray
    valid: np.ndarray


def tape(dates, intervals, prices):
    """Les champs price et valid n'utilisent ni le volume ni le statut final du titre."""
    if not dates.is_unique or not dates.is_monotonic_increasing:
        raise ValueError("Calendrier incorrect")
    names = pd.Index(sorted(intervals.ticker.unique()))
    member = np.zeros((len(dates), len(names)), bool)
    for row in intervals.itertuples():
        member[
            dates.searchsorted(row.start) : dates.searchsorted(row.end),
            names.get_loc(row.ticker),
        ] = True
    a = dates.get_indexer(prices.date)
    b = names.get_indexer(prices.ticker)
    use = (a >= 0) & (b >= 0) & prices.source.ne("carried-patch").to_numpy()
    if prices.duplicated(["date", "ticker"]).any():
        raise ValueError("Deux prix pour une date")
    observed = np.full(member.shape, np.nan)
    observed[a[use], b[use]] = prices.adj_close.to_numpy()[use]
    if np.any(observed <= 0) or np.any(np.isinf(observed)):
        raise ValueError("Prix ajusté incorrect")
    return Tape(dates, names, member, observed, np.isfinite(observed))


def rank(t, asof):
    if asof < 251:
        raise ValueError("Historique insuffisant")
    history = slice(asof - 251, asof + 1)
    ids = np.flatnonzero((t.valid[history] & t.member[history]).all(axis=0))
    p = t.price[history][:, ids]
    ratio = p[1:] / p[:-1]
    daily = np.log(ratio[-125:]).round(12)
    risk = daily.std(axis=0, ddof=1)
    valid = (risk > 0) & ((ratio > 0.5) & (ratio < 2)).all(axis=0)
    score = daily.mean(axis=0)[valid] / risk[valid]
    # Les étiquettes du fournisseur peuvent révéler une date de disparition.
    # Départager exclusivement par les variations, de la dernière à la première.
    if len(np.unique(score)) == len(score):
        return ids[valid][np.argsort(-score)]
    rows = daily[:, valid]
    order = np.lexsort((*(-rows), -score))
    twins = (np.diff(score[order]) == 0) & np.all(
        np.diff(rows[:, order], axis=1) == 0, axis=0
    )
    return ids[valid][order[~(np.r_[twins, False] | np.r_[False, twins])]]


def plans(ranking, previous):
    n = (len(ranking) + 4) // 5
    if n == 0:
        raise ValueError("Univers vide")
    pool = ranking[: (2 * len(ranking) + 4) // 5]
    keep = pool[np.isin(pool, previous)][:n]
    add = ranking[~np.isin(ranking, keep)][: n - len(keep)]
    return {"H40": ranking[:n], "H41": np.r_[keep, add], "monthly": ranking}


def month_ends(dates):
    return np.flatnonzero(~dates.to_period("M").duplicated(keep="last"))


def schedule(t, first, last):
    """Dates d'exécution. La clôture d'exécution n'intervient dans aucun score."""
    out = {}
    previous = np.array([], int)
    for i in month_ends(t.dates):
        if first <= i < last:
            out[i] = plans(rank(t, i - 1), previous)
            previous = out[i]["H41"]
            if i == first:
                out[i]["initial"] = out[i]["monthly"]
    if first not in out:
        raise ValueError("La fenêtre ne commence pas en fin de mois")
    return out


def rebalance(positions, cash, eligible, ids, fee):
    """Financement simultané des cibles et des frais. Les lignes indisponibles restent bloquées."""
    total = positions.sum() + cash
    locked = positions[~eligible].sum()
    allowed = ids[eligible[ids]]
    old = positions[eligible]
    count = len(ids)
    if count == 0:
        raise ValueError("Aucune cible")

    # Si une ligne est bloquée, n'investir que la part effectivement disponible.
    def allocation(fees):
        available = total - locked - fees
        unit = max(0.0, min((total - fees) / count, available / max(1, len(allowed))))
        positions[eligible] = 0.0
        positions[allowed] = unit
        return float(np.abs(positions[eligible] - old).sum())

    cost = 0.0
    for _ in range(20):
        turnover = allocation(cost)
        new_cost = turnover * fee
        if abs(new_cost - cost) <= 1e-13 * total:
            residual = total - positions.sum() - new_cost
            if residual < -1e-11 * total:
                raise ArithmeticError("Dette non permise")
            return max(0.0, residual), new_cost, turnover
        cost = new_cost
    raise ArithmeticError("Échec du calcul des frais")


def marked_growth(t):
    """Variation entre deux prix observés, sans aucun remplissage depuis le futur."""
    marks = pd.DataFrame(t.price).ffill().to_numpy()
    gains = np.ones_like(marks)
    np.divide(marks[1:], marks[:-1], out=gains[1:], where=np.isfinite(marks[:-1]))
    return gains


def simulate(t, returns, events, first, last, book, scale, haircut):
    """Sorties de l'indice à la première séance hors indice, avant tout nouvel achat."""
    cash = CAPITAL
    pos = np.zeros(len(t.names))
    rows = []
    exits = []
    for i in range(first, last + 1):
        day = t.dates[i]
        fee = (0.005 if day.year <= 2000 else 0.001) * scale
        fees = turn = 0.0
        pos *= returns[i]
        removed = (pos > 0) & ~t.member[i]
        leaving = (pos > 0) if i == last else removed
        if leaving.any():
            for j in np.flatnonzero(leaving):
                missing = not t.valid[i, j]
                if missing or removed[j]:
                    exits.append(
                        {
                            "date": day,
                            "ticker": t.names[j],
                            "stale": missing,
                            "value": pos[j],
                            "loss": pos[j] * haircut * missing,
                        }
                    )
            liquidation = pos[leaving] * np.where(t.valid[i, leaving], 1.0, 1 - haircut)
            turn = liquidation.sum()
            fees = turn * fee
            pos[leaving] = 0.0
            cash += turn - fees
        if i in events and book in events[i]:
            if i == last:
                raise ValueError("Ordre au terme")
            cash, cost, traded = rebalance(
                pos, cash, t.valid[i] & t.member[i], events[i][book], fee
            )
            fees += cost
            turn += traded
        nav = cash + pos.sum()
        rows.append((nav, fees, turn, cash))
    path = pd.DataFrame(
        rows, index=t.dates[first : last + 1], columns=["nav", "fees", "traded", "cash"]
    )
    if (
        (path.cash < 0).any()
        or (path.nav <= 0).any()
        or not np.isfinite(path).all().all()
    ):
        raise ValueError("Compte invalide")
    path["net"] = path.nav / path.nav.shift(fill_value=CAPITAL) - 1
    return path, exits


def stats(path, rf, market):
    years = path.index[-1].year - path.index[0].year
    n = (len(path) - 1) / years
    x = path.net - rf
    b = market - rf
    beta = x.cov(b) / b.var() if b.var() > 0 else np.nan
    return {
        "final": path.nav.iloc[-1],
        "cagr": (path.nav.iloc[-1] / CAPITAL) ** (1 / years) - 1,
        "max_drawdown": (path.nav / path.nav.cummax().clip(lower=CAPITAL) - 1).min(),
        "sharpe": x.mean() / x.std() * np.sqrt(n) if x.std() > 0 else np.nan,
        "alpha": n * (x.mean() - beta * b.mean()),
        "beta": beta,
        "volatility": path.net.std() * np.sqrt(n),
        "fees": path.fees.sum(),
        "cash_share": (path.cash / path.nav).iloc[:-1].mean(),
        "turnover": (path.traded / path.nav.shift(fill_value=CAPITAL)).sum() / years,
    }


def inference(years):
    rng = np.random.default_rng(4041)
    n = len(years)
    if n != 45:
        raise ValueError("Années manquantes")
    idx = (rng.integers(n, size=(49999, 15, 1)) + np.arange(3)) % n
    results = []
    for key in ["H40", "H41"]:
        for ref in ["sp500", "market"] if key == "H40" else ["sp500", "market", "H40"]:
            d = (np.log1p(years[key]) - np.log1p(years[ref])).to_numpy()
            if not np.isfinite(d).all():
                raise ValueError("Écart absent")
            mean = d.mean()
            dist = d[idx].mean(axis=(1, 2))
            lo, hi = np.quantile(dist, [0.025, 0.975])
            results.append(
                {
                    "rule": key,
                    "ref": ref,
                    "log_gap": mean,
                    "low": lo,
                    "high": hi,
                    "p": (1 + (dist - mean >= mean).sum()) / 50000,
                }
            )
    return pd.DataFrame(results)
