"""H46. Listes de sept et signaux de clôture, sans accès aux cours d'exécution."""

import numpy as np
import pandas as pd

ORIGINAL = ("TSLA#0", "NVDA#0", "AAPL#0", "MSFT#0", "AMZN#0", "GOOGL#0", "META#0")
LOOKBACK = 126
AVERAGE = 200
SIZE = len(ORIGINAL)


def _calendar(index):
    """Dates des décisions, lignes des signaux et dernières séances des mois précédents."""
    if (
        not isinstance(index, pd.DatetimeIndex)
        or not index.is_unique
        or not index.is_monotonic_increasing
        or index.tz is not None
        or index.empty
        or index[-1] > pd.Timestamp("2024-12-31")
    ):
        raise ValueError("Calendrier de développement incorrect")
    periods = index.to_period("M")
    wanted = pd.period_range("2017-12", "2024-12", freq="M")
    signal = np.flatnonzero(~periods.duplicated() & periods.isin(wanted))
    if (
        not periods[signal].equals(wanted)
        or signal[0] < AVERAGE - 1
        or index[signal[0]] != pd.Timestamp("2017-12-01")
        or index[signal[1]] != pd.Timestamp("2018-01-02")
        or index[signal[1] - 1] != pd.Timestamp("2017-12-29")
    ):
        raise ValueError("Dates de décision absentes ou historique trop court")
    previous = signal[1:] - 1
    dates = index[np.r_[previous[0], signal[1:]]]
    return dates, signal, previous


def _positions(columns, ids):
    positions = columns.get_indexer(ids)
    if (positions < 0).any():
        missing = np.asarray(ids)[positions < 0]
        raise ValueError(f"Identifiants absents du panel H46 : {missing.tolist()}")
    return positions


def _change(now, before):
    valid = np.isfinite(now) & np.isfinite(before) & (now > 0) & (before > 0)
    ratios = np.full(now.shape, -np.inf)
    np.divide(now, before, where=valid, out=ratios)
    return ratios - 1


def _signals(close, signal):
    """Reprendre la moyenne mobile de H03 par lots pour borner la mémoire."""
    current = close.iloc[signal].to_numpy(dtype=float)
    score = _change(current, close.iloc[signal - LOOKBACK].to_numpy(dtype=float))
    ok = score > 0
    for j in range(0, close.shape[1], 512):
        part = slice(j, j + 512)
        history = close.iloc[: signal[-1] + 1, part]
        mean = history.rolling(AVERAGE, min_periods=AVERAGE).mean().iloc[signal]
        ok[:, part] &= current[:, part] > mean.to_numpy()
    return score, ok


def _broad_pool(data, day, columns):
    """La matrice dollar_volume contient déjà la médiane des vingt séances."""
    history = data.close.iloc[day - AVERAGE + 1 : day + 1].to_numpy(dtype=float)
    price = data.raw_close.loc[data.close.index[day]].reindex(columns)
    liquidity = data.dollar_volume.loc[data.close.index[day]].reindex(columns)
    eligible = (np.isfinite(history) & (history > 0)).all(axis=0)
    valid = (
        eligible
        & price.ge(5)
        & np.isfinite(price)
        & liquidity.ge(1e6)
        & np.isfinite(liquidity)
    )
    # En cas d'égalité, utiliser l'identifiant du titre, sans dépendre de l'ordre des colonnes.
    ranked = liquidity[valid].sort_index().sort_values(ascending=False, kind="stable")
    if len(ranked) < 500:
        raise ValueError("Moins de 500 titres admissibles au départ")
    return _positions(columns, sorted(ranked.index[:500]))


def _snapshots(frame, decisions, cap=False):
    fields = ["decision", "security_id", "liquidity", "symbol", "cik"]
    if cap:
        fields.append("capitalization")
    selected = frame.loc[frame.decision.isin(decisions), fields]
    if (
        selected.isna().any().any()
        or selected.duplicated(["decision", "security_id"]).any()
        or selected.duplicated(["decision", "cik"]).any()
        or not np.isfinite(selected.liquidity).all()
        or (cap and not np.isfinite(selected.capitalization).all())
    ):
        raise ValueError("Identités ou données de classement H32/H44 invalides")
    groups = dict(tuple(selected.groupby("decision", sort=False)))
    if set(groups) != set(decisions):
        raise ValueError("Clôture mensuelle manquante dans les classements H32/H44")
    for date, group in groups.items():
        expected = 168 if cap and date == decisions[0] else None if cap else 50
        if len(group) < SIZE or (expected is not None and len(group) != expected):
            raise ValueError(f"Effectif initial ou mensuel incohérent au {date.date()}")
    return groups


def _rank(columns, snapshot, criterion):
    order = ["liquidity", "symbol", "cik"]
    if criterion != "liquidity":
        order.insert(0, criterion)
    ranked = snapshot.sort_values(
        order, ascending=[False] * (len(order) - 2) + [True, True]
    )
    return _positions(columns, ranked.security_id.iloc[:SIZE])


def prepare(data, h32, h44):
    """Construire les univers fixes, listes mensuelles, scores et filtre de H46.

    Les indices entiers désignent les colonnes de data.close. La ligne initiale
    décide le 29 décembre 2017 avec le signal du 1er décembre. Le 2 janvier
    reprend la même liste de titres mais emploie la clôture du 2 janvier.
    """
    close = data.close
    columns = close.columns
    if not columns.is_unique:
        raise ValueError("Identifiants répétés")
    dates, signal, previous = _calendar(close.index)
    decisions = close.index[previous]
    liquid = _snapshots(h32, decisions)
    sec = _snapshots(h44, decisions, cap=True)
    pools = {
        "liquid50": _positions(columns, sorted(liquid[decisions[0]].security_id)),
        "sec168": _positions(columns, sorted(sec[decisions[0]].security_id)),
        "broad500": _broad_pool(data, previous[0], columns),
    }
    lists = {
        k: np.empty((len(dates), SIZE), dtype=np.intp)
        for k in ("liquidity", "momentum", "cap")
    }
    lists["original"] = np.tile(_positions(columns, ORIGINAL), (len(dates), 1))
    for i, day in enumerate(previous, 1):
        stamp = close.index[day]
        stocks = liquid[stamp]
        ids = _positions(columns, stocks.security_id)
        momentum = _change(
            close.iloc[day, ids].to_numpy(dtype=float),
            close.iloc[day - LOOKBACK, ids].to_numpy(dtype=float),
        )
        if np.isfinite(momentum).sum() < SIZE:
            raise ValueError(f"Moins de sept rendements disponibles au {stamp.date()}")
        lists["liquidity"][i] = _rank(columns, stocks, "liquidity")
        lists["momentum"][i] = _rank(
            columns, stocks.assign(momentum=momentum), "momentum"
        )
        lists["cap"][i] = _rank(columns, sec[stamp], "capitalization")
    for ranks in lists.values():
        ranks[0] = ranks[1]
    score, ok = _signals(close, signal)
    return {"dates": dates, "score": score, "ok": ok, "pools": pools, "lists": lists}


def winner(score, ok, ranks):
    """Titre gagnant par ligne de sept, ou −1 pour les espèces sans second choix."""
    chosen = np.take_along_axis(score, ranks, axis=1).argmax(axis=1)
    rows = np.arange(len(chosen))
    position = ranks[rows, chosen]
    return np.where(ok[rows, position], position, -1)
