"""Trois règles préenregistrées. Les fonctions de sélection n'ont accès à aucune sortie future."""

import numpy as np
import pandas as pd
from scipy.sparse.csgraph import minimum_spanning_tree

ETF = {"SPY": "SPY#0", "IEF": "IEF#0", "QQQ": "QQQ#0"}
MODELS = {
    "H27": ("SPY", "calendar_only"),
    "H28": ("SPY", "initial_50", "sharpe_ten"),
    "H29": ("SPY", "initial_500", "fresh_filings"),
}
STARTS = {"historical": "2018-01-02", "primary": "2023-04-03"}
END = "2024-12-31"


def calendar_flags(dates):
    """Le calendrier entier est connu avant les signaux ; les cours ne le déterminent pas."""
    index = pd.DatetimeIndex(dates)
    serial = pd.Series(np.arange(len(index)), index=index)
    month = index.to_period("M")
    week = index.to_period("W-FRI")
    rank_from_end = serial.groupby(month).transform("max") - serial + 1
    return pd.DataFrame(
        {
            "last_month": rank_from_end.eq(1),
            "last_week": serial.eq(serial.groupby(week).transform("max")),
            "pressure_days": rank_from_end.between(2, 5),
        },
        index=index,
    )


def bond_signals(closes, flags):
    """Le dernier ordre détermine le portefeuille jusqu'au changement suivant."""
    months = closes.index.to_period("M")
    month_end = closes.loc[flags.last_month, [ETF["SPY"], ETF["IEF"]]].copy()
    month_end.index = month_end.index.to_period("M")
    anchors = month_end.reindex(months - 1).set_axis(closes.index)
    factors = closes[[ETF["SPY"], ETF["IEF"]]] / anchors
    # w > 0.6 pour des facteurs positifs équivaut exactement à g_actions > g_obligations.
    if factors.loc[flags.pressure_days & (months != months[0])].isna().any().any():
        raise ValueError("Clôture ou ancrage ETF absent")
    condition = flags.pressure_days & factors[ETF["SPY"]].gt(factors[ETF["IEF"]])
    return pd.DataFrame({"H27": condition, "calendar_only": flags.pressure_days}, index=closes.index)


def tree_edges(correlation):
    """Kruskal avec priorité lexicographique en cas d'égalité, sans arêtes implicites à zéro."""
    n = len(correlation)
    i, j = np.triu_indices(n, k=1)
    # Donner aux poids un rang strict permet d'utiliser le MST de SciPy même si rho = 1.
    order = np.lexsort((j, i, -correlation[i, j]))
    ranked = np.zeros((n, n))
    ranked[i[order], j[order]] = np.arange(1, len(order) + 1)
    edges = minimum_spanning_tree(ranked).tocoo()
    if edges.nnz != n - 1:
        raise ValueError("Arbre non connexe")
    adjacency = np.zeros_like(correlation, dtype=float)
    a, b = edges.row, edges.col
    adjacency[a, b] = adjacency[b, a] = (1 + np.clip(correlation[a, b], -1, 1)) / 2
    return adjacency


def periphery_order(adjacency, sharpe):
    """Ratio d'entrée de chaque nœud (équation 5), puis tri des zéros par Sharpe passé."""
    n = len(sharpe)
    degrees = adjacency.sum(axis=1)
    chosen = int(np.argmin(degrees))
    inside = np.zeros(n, dtype=bool)
    inside[chosen] = True
    scores = np.zeros(n)
    links_to_inside = adjacency[chosen].copy()
    internal, degree_sum = 0.0, degrees[chosen]
    for _ in range(1, n):
        denom = degree_sum + degrees
        values = np.divide(internal + 2 * links_to_inside, denom, out=np.zeros(n), where=denom > 0)
        values[inside] = np.inf
        chosen = int(np.argmin(values))
        scores[chosen] = values[chosen]
        internal += 2 * links_to_inside[chosen]
        degree_sum += degrees[chosen]
        inside[chosen] = True
        links_to_inside += adjacency[chosen]
    return np.lexsort((np.arange(n), np.where(scores == 0, -sharpe, 0), scores))


def network_choices(history, liquid, issuers):
    """Les colonnes sont classées par liquidité avant sélection, puis par identifiant avant le graphe."""
    if len(history) != 126:
        raise ValueError("Historique réseau incomplet")
    values = history[liquid].to_numpy()
    with np.errstate(divide="ignore", invalid="ignore"):
        daily = values[1:] / values[:-1]
        logs = np.log(daily)
    valid = (
        np.isfinite(logs).all(axis=0)
        & (daily >= 0.5).all(axis=0)
        & (daily <= 2).all(axis=0)
        & (np.nan_to_num(logs).std(axis=0) > 0)
    )
    admissible = pd.Series(np.flatnonzero(valid), index=np.asarray(liquid)[valid])
    first_class = ~issuers.reindex(admissible.index).duplicated()
    keep = admissible[first_class].iloc[:50].to_numpy()
    if len(keep) != 50:
        raise ValueError("Moins de 50 titres admissibles pour le réseau")
    keep = keep[np.argsort(np.asarray(liquid)[keep], kind="stable")]
    names = np.asarray(liquid)[keep]
    log_returns = logs[:, keep]
    sharpe = log_returns.mean(axis=0) / log_returns.std(axis=0, ddof=1)
    adjacency = tree_edges(np.corrcoef(log_returns, rowvar=False))
    peripheral = names[periphery_order(adjacency, sharpe)[:10]].tolist()
    only_sharpe = names[np.argsort(-sharpe, kind="stable")[:10]].tolist()
    return names.tolist(), peripheral, only_sharpe


def prepare_annual(annual):
    """Le premier original de l'exercice fixe son âge. Deux premiers dépôts contradictoires invalident le chiffre."""
    a = annual.loc[
        annual.status.eq("ok") & annual.growth.notna() & annual.current_end.le(annual.available)
    ].sort_values(["available", "accession"], kind="stable")
    keys = ["cik", "current_end"]
    first = a.loc[a.available.eq(a.groupby(keys).available.transform("min"))].copy()
    discrepancies = (
        first.groupby(keys)[["assets", "previous_assets", "previous_end"]].transform("nunique").gt(1)
    )
    first = first.loc[~discrepancies.any(axis=1)]
    return first.drop_duplicates(keys).sort_values(["cik", "current_end"], kind="stable")


def current_proof(table, day):
    # La table est triée par date de dépôt. Slicing évite une lecture ultérieure pour chaque décision.
    stamps = table["filed"].to_numpy(dtype="datetime64[ns]")
    start = stamps.searchsorted((day - pd.Timedelta(days=550)).to_datetime64())
    end = stamps.searchsorted(day.to_datetime64())
    recent = table.iloc[start:end]
    unique = recent.groupby("symbol_key", sort=False).cik.nunique().eq(1)
    latest = recent.drop_duplicates("symbol_key", keep="last").set_index("symbol_key")
    if "allowed" in latest:
        unique = unique & latest.allowed
    return latest.loc[unique, "cik"]


def issuer_map(proofs, symbols, day):
    prefix = current_proof(proofs, day)
    named = current_proof(symbols, day)
    return prefix[prefix.eq(named.reindex(prefix.index))]


def liquid_companies(raw, liquidity, symbol_keys, dated_issuers):
    candidates = pd.DataFrame({"liquidity": liquidity, "raw": raw, "cik": symbol_keys.map(dated_issuers)})
    candidates = candidates[candidates.raw.ge(5) & candidates.liquidity.ge(10e6)].dropna()
    return candidates.sort_index().sort_values("liquidity", ascending=False, kind="stable")


def latest_assets(annual, day):
    known = annual[annual.available.lt(day)]
    # Après un dépôt rétroactif, l'exercice fiscal le plus récent reste le courant.
    current = known.drop_duplicates("cik", keep="last").set_index("cik")
    return current.loc[current.available.ge(day - pd.Timedelta(days=550)) & current.growth.notna()]


def asset_choices(eligible, current, calendar, decision_index):
    pool = eligible.iloc[:500].join(current[["growth", "available", "accession"]], on="cik", how="left")
    ranked = pool.dropna(subset="growth").sort_index().sort_values("growth", kind="stable")
    usable = calendar.searchsorted(pd.DatetimeIndex(ranked.available), side="right")
    fresh = ranked.iloc[np.flatnonzero((usable <= decision_index) & (usable > decision_index - 21))]
    decile = ranked.iloc[: (len(ranked) + 9) // 10]
    selected = decile[decile.index.isin(fresh.index)]
    return pool.index.tolist(), selected, fresh


def allocated(names, share=1.0, complement=None):
    if not len(names) and share > 0:
        raise ValueError("Allocation positive à un panier vide")
    result = {name: share / len(names) for name in names} if len(names) and share else {}
    if complement is not None and share < 1:
        result[complement] = 1.0 - share
    return result
