"""Chocs sur les ETF à la minute, hypothèses H15/H16. Les barres sont datées par leur début."""

from dataclasses import dataclass
from itertools import product

import numpy as np
import pandas as pd
from scipy import stats

from minute_study import LAST_DAY, MINUTE

SYMBOLS = ("SPY", "QQQ", "DIA")
FEE_BPS = {"SPY": 1, "QQQ": 1, "DIA": 2}
GRID = tuple(product((8, 12), (5, 15, 30)))
SIGN = {"H15": 1, "H16": -1}
FIELDS = ("o", "h", "l", "c")
DELAY = 2
START_MINUTE = 15
HISTORY = 5


@dataclass
class Panel:
    dates: pd.DatetimeIndex
    # Matrices séance × ETF × minute depuis l'ouverture. Les trous et heures hors séance restent à NaN.
    open: np.ndarray
    high: np.ndarray
    low: np.ndarray
    close: np.ndarray


def read_sessions(calendar, folder):
    if calendar.empty or calendar.date.max() > LAST_DAY or not calendar.date.is_monotonic_increasing or calendar.date.duplicated().any():
        raise ValueError("Calendrier de l'étude invalide")
    lengths = ((calendar.close_ns - calendar.open_ns) // MINUTE).to_numpy()
    if (lengths <= START_MINUTE).any() or (lengths > 390).any():
        raise ValueError("Longueur de séance invalide")
    shape = (len(calendar), len(SYMBOLS), int(lengths.max()))
    prices = [np.full(shape, np.nan) for _ in FIELDS]
    symbols = pd.Index(SYMBOLS)
    for day, session in enumerate(calendar.itertuples(index=False)):
        path = folder / f"bars_{session.date:%Y-%m-%d}.csv.gz"
        rows = pd.read_csv(path, usecols=["requested", "returned", "mode", "t", *FIELDS])
        rows = rows.loc[rows["mode"].eq("self") & rows.requested.isin(SYMBOLS)]
        if (rows.requested != rows.returned).any():
            raise ValueError(f"{path.name} : symbole renvoyé différent")
        times = pd.to_datetime(rows.t, utc=True).dt.as_unit("ns").astype("int64")
        inside = (times >= session.open_ns) & (times < session.close_ns)
        rows = rows.loc[inside]
        offsets = (times[inside] - session.open_ns).to_numpy()
        if (offsets % MINUTE).any() or rows.duplicated(["requested", "t"]).any():
            raise ValueError(f"{path.name} : barre décalée ou en double")
        cols = symbols.get_indexer(rows.requested)
        minutes = offsets // MINUTE
        values = rows[list(FIELDS)].to_numpy()
        if not np.isfinite(values).all() or (values <= 0).any():
            raise ValueError(f"{path.name} : cours manquant ou non positif dans une barre présente")
        if (rows.l > rows[["o", "c"]].min(axis=1)).any() or (rows.h < rows[["o", "c"]].max(axis=1)).any():
            raise ValueError(f"{path.name} : cours hors de la fourchette de la barre")
        for i, dest in enumerate(prices):
            dest[day, cols, minutes] = values[:, i]
    return Panel(pd.DatetimeIndex(calendar.date), *prices)


def shock_scores(panel):
    """Médiane de |r| × 1,4826 par séance, puis médiane des cinq séances strictement précédentes."""
    if not panel.dates.is_unique or not panel.dates.is_monotonic_increasing:
        raise ValueError("Le calcul de l'échelle exige des séances distinctes en ordre chronologique")
    moves = np.full_like(panel.close, np.nan)
    moves[:, :, 1:] = np.log(panel.close[:, :, 1:] / panel.close[:, :, :-1])
    moves[:, :, :START_MINUTE] = np.nan
    daily = 1.4826 * np.nanmedian(np.abs(moves), axis=2)
    through_close = pd.DataFrame(daily, index=panel.dates).rolling(HISTORY, min_periods=HISTORY).median()
    # La ligne i a pour dernière source la séance i-1. Garder la date source jusqu'au contrôle.
    scale = through_close.iloc[:-1].copy()
    effective = panel.dates[1:]
    if (scale.index >= effective).any():
        raise RuntimeError("Échelle de choc utilisant la séance en cours ou une séance future")
    scale.index = effective
    scale = scale.reindex(panel.dates)
    return moves / scale.where(scale > 0).to_numpy()[:, :, None]


def net_return(entry, exit_price, direction, fee_bps):
    """Notionnel à l'entrée = capital / (1 + frais). Frais de sortie sur le prix réellement échangé."""
    ratio = exit_price / entry
    fee = fee_bps / 10_000
    return (direction * (ratio - 1) - fee * (1 + ratio)) / (1 + fee)


def execute(panel, scores, hypothesis, k, h, start, symmetric=False):
    """Ignore les signaux pendant un ordre en attente ou une tenue, pour cet ETF et cette hypothèse."""
    wanted = SIGN[hypothesis]
    mask = np.abs(scores) >= k if symmetric else wanted * scores >= k
    mask &= (panel.dates >= start)[:, None, None]
    last_exit = np.full(scores.shape[:2], -1, dtype=int)
    rows = []
    for day, asset, minute in np.argwhere(mask):
        entry_minute = minute + DELAY
        exit_minute = entry_minute + h - 1
        if minute <= last_exit[day, asset] or exit_minute >= scores.shape[2]:
            continue
        entry = panel.open[day, asset, entry_minute]
        exit_price = panel.close[day, asset, exit_minute]
        if not np.isfinite(entry) or not np.isfinite(exit_price):
            continue
        last_exit[day, asset] = exit_minute
        direction = int(np.sign(scores[day, asset, minute])) * wanted
        if direction == 1:
            worst_entry, worst_exit = panel.high[day, asset, entry_minute], panel.low[day, asset, exit_minute]
        else:
            worst_entry, worst_exit = panel.low[day, asset, entry_minute], panel.high[day, asset, exit_minute]
        symbol = SYMBOLS[asset]
        fees = FEE_BPS[symbol]
        rows.append((panel.dates[day], symbol, minute, entry_minute, exit_minute, direction,
                     net_return(entry, exit_price, direction, fees), net_return(entry, exit_price, direction, 3),
                     net_return(entry, exit_price, direction, 5), net_return(worst_entry, worst_exit, direction, fees)))
    trades = pd.DataFrame(rows, columns=["date", "symbol", "shock_min", "entry_min", "exit_min", "direction",
                                         "net", "net_3bp", "net_5bp", "net_adverse"])
    if not trades.empty and ((trades.entry_min < trades.shock_min + DELAY).any() or trades.date.max() > LAST_DAY):
        raise RuntimeError("Ordre avant le délai ou après la fin des données")
    return trades


def summarize(trades):
    daily = trades.groupby("date").net.mean().astype(float)
    n = len(daily)
    mean = daily.mean()
    stderr = daily.std(ddof=1) / np.sqrt(n) if n >= 2 else np.nan
    t = mean / stderr if stderr > 0 else np.nan
    out = {"trades": len(trades), "active_days": n, "shorts": int((trades.direction == -1).sum()),
           "mean_session_bp": mean * 1e4, "t": t, "p_two_sided": 2 * stats.t.sf(abs(t), n - 1)}
    for col in ("net", "net_3bp", "net_5bp", "net_adverse"):
        out["mean_" + col + "_bp"] = trades[col].mean() * 1e4 if len(trades) else np.nan
    return out


def select_variant(design):
    """Le meilleur t des achats seuls est choisi avant d'examiner son gain moyen par opération."""
    main = design.loc[design["version"] == "long"].sort_values(["k", "h"])
    if not main.t.notna().any():
        raise ValueError("Aucune variante avec une statistique t définie")
    best = main.loc[main.t.idxmax()]
    return {"k": int(best.k), "h": int(best.h), "t": float(best.t),
            "mean_net_bp": float(best.mean_net_bp), "passes": bool(best.mean_net_bp > 0)}


def portfolio(trades, dates):
    """Un tiers du capital initial par ETF. Chaque poche compose ses propres opérations."""
    factors = (1 + trades.net).groupby([trades.date, trades.symbol]).prod().unstack()
    factors = factors.reindex(index=dates, columns=SYMBOLS).fillna(1.0)
    equity = factors.cumprod() * (10_000 / len(SYMBOLS))
    equity["total"] = equity.sum(axis=1)
    return equity


def placebo(panel, scores, trades, k, h, draws=1000, seed=20261202):
    """Échantillons appariés par ETF, année et minute, sans réutiliser une tenue sur le même ETF."""
    if trades.empty:
        raise ValueError("Placebo sans opération")
    rng = np.random.default_rng(seed)
    years = panel.dates.year.to_numpy()
    # Une liste de séances et de rendements pour chaque opération (les strates peuvent se répéter).
    pools = {}
    strata = []
    for row in trades.itertuples(index=False):
        asset, minute = SYMBOLS.index(row.symbol), row.shock_min
        key = (asset, row.date.year, minute)
        if key not in pools:
            z = scores[:, asset, minute]
            entry = panel.open[:, asset, minute + DELAY]
            leave = panel.close[:, asset, minute + DELAY + h - 1]
            eligible = (years == row.date.year) & (np.abs(z) < k) & np.isfinite(entry) & np.isfinite(leave)
            days = np.flatnonzero(eligible)
            if not len(days):
                raise ValueError(f"Aucune minute témoin pour {key}")
            pools[key] = (days, net_return(entry[days], leave[days], 1, FEE_BPS[row.symbol]))
        strata.append(key)
    results = []
    # Un intervalle interdit va du signal à la sortie incluse, comme pour les vrais ordres.
    for _ in range(draws):
        occupied = np.zeros_like(scores, dtype=bool)
        days_drawn, returns = [], []
        for i in rng.permutation(len(strata)):
            key = strata[i]
            asset, _, minute = key
            candidates, net = pools[key]
            window = slice(minute, minute + DELAY + h)
            available = np.flatnonzero(~occupied[candidates, asset, window].any(axis=1))
            if not len(available):
                raise ValueError(f"Strate placebo saturée : {key}")
            j = rng.choice(available)
            day = candidates[j]
            occupied[day, asset, window] = True
            days_drawn.append(day)
            returns.append(net[j])
        sums = np.bincount(days_drawn, weights=returns)
        counts = np.bincount(days_drawn)
        used = counts > 0
        results.append((np.mean(returns) * 1e4, np.mean(sums[used] / counts[used]) * 1e4))
    return pd.DataFrame(results, columns=["mean_net_bp", "mean_session_bp"])
