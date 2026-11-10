"""Portage de nuit (H21 à H23) : rendements de nuit et de jour, paniers mensuels, portefeuilles et tests.

Protocole : `reports/lab_2026-11/PROTOCOLE_PORTAGE_NUIT.md`.

Vocabulaire. La **nuit** d'une séance t va de la clôture de la séance précédente à l'ouverture de t ; le **jour** va de
l'ouverture à la clôture de t. Un achat à l'enchère de clôture doit être envoyé avant 15 h 50 : un panier n'utilise
donc que des données d'une séance terminée. Les matrices sont indexées par séance (lignes) et par titre (colonnes),
en cours ajustés, manquants quand le prix n'est pas valide.
"""

import numpy as np
import pandas as pd

import events

MIN_PRICE, MIN_DOLLAR_VOLUME = 5.0, 100e6
VOLATILITY_WINDOW, VOLATILITY_MIN = 60, 40
NEWS_WINDOW = 20
NIGHT_WINDOW, NIGHT_MIN = 20, 15
TOP_N = 10
QUINTILE = 0.2
NEWEY_WEST_LAGS = 5
CAPITAL = 10_000.0


# --- Rendements ---------------------------------------------------------------------------------------------------

def night_day(open_, close):
    """Rendements de nuit et de jour ; manquants si un des deux prix manque ou si la veille n'a pas de clôture."""
    return open_ / close.shift(1) - 1, close / open_ - 1


def executed_night(open_, close, exit_return=None):
    """Rendement réalisé par un achat à chaque clôture, daté de la séance suivante.

    La vente se fait à l'ouverture suivante. Sans ouverture valide, elle se fait au premier prix valide ultérieur
    (clôture du jour, puis ouvertures et clôtures suivantes). Si le titre ne cote plus jamais, l'achat reçoit le
    rendement de sortie du titre ; sans rendement de sortie (fin de l'échantillon), l'achat n'est pas compté.
    """
    opens, closes = open_.to_numpy(dtype=float), close.to_numpy(dtype=float)
    steps = np.empty((2 * len(opens), opens.shape[1]))
    steps[0::2], steps[1::2] = opens, closes
    later = pd.DataFrame(steps).bfill().to_numpy()       # premier prix valide à partir de chaque instant
    sale = later[2::2]                                    # à partir de l'ouverture qui suit chaque clôture
    out = np.full(opens.shape, np.nan)
    out[1:] = sale / closes[:-1] - 1
    if exit_return is not None:
        gone = np.isnan(sale) & np.isfinite(closes[:-1])
        fallback = np.broadcast_to(exit_return.reindex(close.columns).to_numpy(dtype=float), gone.shape)
        out[1:][gone] = fallback[gone]
    return pd.DataFrame(out, index=close.index, columns=close.columns)


def close_to_close(close, exit_return=None):
    """Rendement par séance d'un détenteur permanent ; le rendement de sortie tombe à la séance qui suit la dernière cote."""
    filled = close.ffill()
    total = (filled / filled.shift(1) - 1).to_numpy(dtype=float, copy=True)
    if exit_return is not None:
        valid = close.notna().to_numpy()
        last = len(close) - 1 - valid[::-1].argmax(axis=0)
        exits = exit_return.reindex(close.columns).to_numpy(dtype=float)
        for column in np.flatnonzero(np.isfinite(exits) & valid.any(axis=0) & (last + 1 < len(close))):
            total[last[column] + 1, column] = exits[column]
    return pd.DataFrame(total, index=close.index, columns=close.columns)


# --- Scores, connus à la clôture de la séance ---------------------------------------------------------------------

def volatility_score(close):
    """Écart-type des rendements de clôture à clôture sur 60 séances."""
    return (close / close.shift(1) - 1).rolling(VOLATILITY_WINDOW, min_periods=VOLATILITY_MIN).std()


def past_night_score(night):
    """Rendement de nuit cumulé sur 20 séances."""
    return np.log1p(night).rolling(NIGHT_WINDOW, min_periods=NIGHT_MIN).sum()


def news_counts(articles, links, session_close_utc, dates, columns):
    """Nombre d'articles par séance et par titre.

    Un article compte pour la première séance dont la clôture suit `available_at`. `session_close_utc` donne l'heure
    de clôture des séances couvertes par les news ; les séances antérieures restent manquantes, les autres valent 0.
    """
    closes = pd.DatetimeIndex(session_close_utc).sort_values()
    table = links.loc[~links.conflict, ["id", "security_id"]].drop_duplicates()
    table = table.merge(articles[["id", "available_at"]], on="id")
    position = closes.searchsorted(table.available_at.dt.tz_convert("UTC"), side="left")
    table = table[position < len(closes)].assign(date=closes[position[position < len(closes)]]
                                                 .tz_convert("America/New_York").tz_localize(None).normalize())
    table = table[table.security_id.isin(columns) & table.date.isin(dates)]
    counts = table.groupby(["date", "security_id"]).size().unstack(fill_value=0)
    counts = counts.reindex(index=dates, columns=columns, fill_value=0).astype(float)
    covered = closes.tz_convert("America/New_York").tz_localize(None).normalize()
    counts[~dates.isin(covered)] = np.nan
    return counts


def news_score(counts):
    """Nombre d'articles sur 20 séances, toutes couvertes par les news."""
    return counts.rolling(NEWS_WINDOW, min_periods=NEWS_WINDOW).sum()


def attention_score(volatility, news, eligible):
    """Moyenne des rangs (en part des titres admissibles du jour) de la volatilité et du nombre de news."""
    return (volatility.where(eligible).rank(axis=1, pct=True) + news.where(eligible).rank(axis=1, pct=True)) / 2


# --- Paniers mensuels ---------------------------------------------------------------------------------------------

def top_n(n=TOP_N):
    """Les n meilleurs scores ; à égalité, ordre alphabétique des identifiants."""
    def select(values):
        ordered = values.sort_index().sort_values(ascending=False, kind="mergesort")
        return list(ordered.index[:n])
    return select


def quantile(low, high):
    """Titres dont le rang (part des titres classés) est dans ]low, high]."""
    def select(values):
        rank = values.rank(pct=True)
        return list(values.index[(rank > low) & (rank <= high)])
    return select


def monthly_members(score, eligible, select):
    """Panier de chaque séance d'achat : formé à la dernière séance du mois précédent, tenu tout le mois.

    Le panier du mois m s'achète aux clôtures des séances de m, de la première à la dernière. Il ne lit que les scores
    et l'admissibilité de la dernière séance du mois m - 1, connue une séance entière avant le premier achat.
    """
    dates = score.index
    month = dates.to_period("M")
    formations = pd.Series(dates, index=dates).groupby(month).last()
    members = pd.DataFrame(False, index=dates, columns=score.columns)
    for period, formation in formations.items():
        rows = month == period + 1
        chosen = select(score.loc[formation].where(eligible.loc[formation]).dropna()) if rows.any() else []
        if chosen:
            members.loc[rows, chosen] = True
    return members


# --- Portefeuilles ------------------------------------------------------------------------------------------------

def _net(gross, buy_cost, sell_cost):
    return (1 + gross) * (1 - sell_cost) / (1 + buy_cost) - 1


def leg_returns(leg, members, slots=None, buy_cost=0.0, sell_cost=0.0):
    """Rendement quotidien d'un portefeuille qui prend chaque séance une jambe (nuit ou jour) sur son panier.

    `members` est indexé par la séance d'achat du soir : la jambe datée t utilise le panier de t - 1. Avec `slots`,
    chaque titre reçoit 1/slots du capital et une place sans prix reste en liquidités ; sinon parts égales entre les
    titres disponibles.
    """
    held = members.shift(1, fill_value=False) & leg.notna()
    total = _net(leg, buy_cost, sell_cost).where(held).sum(axis=1)
    size = held.sum(axis=1) if slots is None else slots
    return (total / size).where(held.any(axis=1), 0.0)


def buy_and_hold(total, members, purchasable, slots=None, cost=0.0):
    """Panier conservé : parts égales à la clôture de chaque changement de panier, puis les poids dérivent.

    Les frais portent sur les montants échangés au changement. Un titre sans clôture valide ce jour-là n'est pas acheté.
    """
    columns = members.columns[members.any()]
    returns = total[columns].fillna(0.0).to_numpy()
    wanted, can = members[columns].to_numpy(), purchasable[columns].to_numpy()
    weights, previous = np.zeros(len(columns)), np.zeros(len(columns), dtype=bool)
    out = np.zeros(len(total))
    for t in range(len(total)):
        growth = float(weights @ returns[t])
        weights = weights * (1 + returns[t]) / (1 + growth)
        if not np.array_equal(wanted[t], previous):
            buyable = wanted[t] & can[t]
            target = buyable / (slots if slots else max(int(buyable.sum()), 1))
            growth = (1 + growth) * (1 - cost * np.abs(target - weights).sum()) - 1
            weights, previous = target.astype(float), wanted[t].copy()
        out[t] = growth
    return pd.Series(out, index=total.index)


def group_mean(leg, members):
    """Moyenne quotidienne de `leg` sur le panier de la veille ; manquante sans titre disponible."""
    held = members.shift(1, fill_value=False) & leg.notna()
    return leg.where(held).sum(axis=1) / held.sum(axis=1).where(lambda count: count > 0)


def group_spread(leg, top, bottom):
    """Moyenne quotidienne de `leg` dans le groupe du haut, moins celle du groupe du bas."""
    return group_mean(leg, top) - group_mean(leg, bottom)


# --- Mesures ------------------------------------------------------------------------------------------------------

def mean_test(series):
    """Moyenne d'une série quotidienne, en points de base, avec son t de Newey-West et sa p bilatérale."""
    values = series.dropna().to_numpy(dtype=float)
    t_value = events.newey_west_t(values, NEWEY_WEST_LAGS)
    return {"n": int(len(values)), "moyenne_pb": float(values.mean() * 1e4) if len(values) else float("nan"),
            "t": t_value, "p": events.two_sided_p(t_value, len(values)) if len(values) > 2 else float("nan")}


def performance(returns, risk_free, start, end):
    """Capital final de 10 000 USD, rendement annuel, volatilité, Sharpe au-delà du taux sans risque, pire chute."""
    window = returns.loc[start:end].fillna(0.0)
    wealth = (1 + window).cumprod()
    excess = window - risk_free.reindex(window.index).fillna(0.0)
    years = (window.index[-1] - window.index[0]).days / 365.25
    return {"capital_final": float(CAPITAL * wealth.iloc[-1]),
            "rendement_annuel": float(wealth.iloc[-1] ** (1 / years) - 1),
            "volatilite_annuelle": float(window.std() * np.sqrt(252)),
            "sharpe": float(excess.mean() / excess.std() * np.sqrt(252)) if excess.std() > 0 else float("nan"),
            "pire_chute": float((wealth / wealth.cummax() - 1).min()),
            "seances": int(len(window))}


def break_even_cost(leg, members, slots, target_wealth, start, end, upper=0.01):
    """Coût par côté pour lequel le portefeuille de nuit finit au niveau de `target_wealth` (capital final / initial).

    Renvoie 0 si le portefeuille est déjà dessous sans frais, `upper` s'il reste dessus à ce coût.
    """
    def wealth(cost):
        return float((1 + leg_returns(leg, members, slots, cost, cost).loc[start:end]).prod())
    if wealth(0.0) <= target_wealth:
        return 0.0
    if wealth(upper) >= target_wealth:
        return upper
    low, high = 0.0, upper
    for _ in range(40):
        middle = (low + high) / 2
        low, high = (middle, high) if wealth(middle) > target_wealth else (low, middle)
    return (low + high) / 2
