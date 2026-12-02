"""Portage de nuit (H21 à H23) : rendements de nuit et de jour, paniers mensuels, portefeuilles et tests.

Protocole : `reports/lab_2026-11/PROTOCOLE_PORTAGE_NUIT.md`.

Vocabulaire. La **nuit** d'une séance t va de la clôture de la séance précédente à l'ouverture de t ; le **jour** va de
l'ouverture à la clôture de t. Un achat à l'enchère de clôture doit être envoyé avant 15 h 50 : un panier n'utilise
donc que des données d'une séance terminée. Les matrices sont indexées par séance (lignes) et par titre (colonnes),
en cours ajustés, manquants quand le prix n'est pas valide. `cash` donne, à la séance de détachement, le dividende
documenté versé au détenteur de la clôture précédente, dans les unités des prix (manquant sans dividende).
"""

from dataclasses import dataclass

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

def _paid(cash, like):
    return 0.0 if cash is None else cash.reindex_like(like).fillna(0.0)


def night_day(open_, close, undetermined=None, cash=None):
    """Rendements de nuit et de jour ; manquants si un des deux prix manque ou si la veille n'a pas de clôture.

    `undetermined` : séances dont l'ajustement est douteux. La nuit qui y mène est alors inconnue ; le jour, calculé
    entre deux prix de la même séance, reste connu.
    """
    night = (open_ + _paid(cash, open_)) / close.shift(1) - 1
    return (night if undetermined is None else night.mask(undetermined)), close / open_ - 1


def executed_night(open_, close, exit_return=None, cash=None):
    """Rendement d'un achat à chaque clôture jusqu'à sa vente, daté de la séance suivante.

    Ne sert qu'à une analyse de sensibilité du test d'existence : un portefeuille passe par `night_account`, qui
    immobilise l'argent jusqu'à la vente réelle. La vente se fait à l'ouverture suivante ; sans ouverture valide, au
    premier prix valide ultérieur. Si le titre ne cote plus jamais, l'achat reçoit son rendement de sortie.
    """
    opens, closes = open_.to_numpy(dtype=float), close.to_numpy(dtype=float)
    steps = np.empty((2 * len(opens), opens.shape[1]))
    steps[0::2], steps[1::2] = opens, closes
    later = pd.DataFrame(steps).bfill().to_numpy()       # premier prix valide à partir de chaque instant
    sale = later[2::2]                                    # à partir de l'ouverture qui suit chaque clôture
    out = np.full(opens.shape, np.nan)
    # Dividendes acquis entre l'achat (clôture t) et la vente : séances t + 1 à celle de la vente, comprise.
    n = len(opens)
    paid = np.zeros(opens.shape) if cash is None else _paid(cash, close).to_numpy(dtype=float)
    accrued = np.vstack([np.zeros((1, opens.shape[1])), np.cumsum(paid, axis=0)])   # accrued[s] : séances < s
    rank = np.where(np.isfinite(steps), np.arange(2 * n)[:, None], 2 * n)
    first = np.minimum.accumulate(rank[::-1], axis=0)[::-1]                          # premier prix valide dès l'instant
    session = np.where(first[2::2] < 2 * n, first[2::2] // 2, n - 1)                  # vente après la clôture t (ou dernière séance)
    upto = np.take_along_axis(accrued, session + 1, axis=0)                           # jusqu'à cette séance comprise
    dividends = (upto - accrued[1:n]) / closes[:-1]          # ligne t : achat à la clôture t
    out[1:] = sale / closes[:-1] - 1 + dividends
    if exit_return is not None:
        gone = np.isnan(sale) & np.isfinite(closes[:-1])
        fallback = np.broadcast_to(exit_return.reindex(close.columns).to_numpy(dtype=float), gone.shape)
        out[1:][gone] = fallback[gone] + dividends[gone]
    return pd.DataFrame(out, index=close.index, columns=close.columns)


def close_to_close(close, exit_return=None, cash=None):
    """Rendement par séance d'un détenteur permanent ; le rendement de sortie tombe à la séance qui suit la dernière cote."""
    filled = close.ffill()
    total = ((filled + _paid(cash, close)) / filled.shift(1) - 1).to_numpy(dtype=float, copy=True)
    if exit_return is not None:
        valid = close.notna().to_numpy()
        last = len(close) - 1 - valid[::-1].argmax(axis=0)
        exits = exit_return.reindex(close.columns).to_numpy(dtype=float)
        for column in np.flatnonzero(np.isfinite(exits) & valid.any(axis=0) & (last + 1 < len(close))):
            total[last[column] + 1, column] = exits[column]
    return pd.DataFrame(total, index=close.index, columns=close.columns)


# --- Scores, connus à la clôture de la séance ---------------------------------------------------------------------

def volatility_score(close, exclude=None, cash=None):
    """Écart-type des rendements de clôture à clôture sur 60 séances ; `exclude` retire certaines séances du calcul."""
    returns = (close + _paid(cash, close)) / close.shift(1) - 1
    if exclude is not None:
        returns = returns.mask(exclude)
    return returns.rolling(VOLATILITY_WINDOW, min_periods=VOLATILITY_MIN).std()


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


def _last_valid_step(opens, closes):
    """Rang du dernier prix valide de chaque titre (ouverture 2t, clôture 2t + 1) ; -1 sans aucun prix."""
    steps = np.empty((2 * len(opens), opens.shape[1]), dtype=bool)
    steps[0::2], steps[1::2] = np.isfinite(opens), np.isfinite(closes)
    return np.where(steps.any(axis=0), len(steps) - 1 - steps[::-1].argmax(axis=0), -1)


@dataclass(frozen=True)
class NightBook:
    """Résultat de `night_account` : rendements quotidiens des trois mesures d'un même journal d'ordres."""

    returns: pd.Series          # rendements quotidiens aux prix tels quels : le compte qui décide
    prudent: pd.Series          # niveau du capital (départ 1) : mêmes ordres, gain retiré pour un lot qui touche une alerte
    doubtful_lost: pd.Series    # niveau du capital : mêmes ordres, lot qui traverse un ajustement douteux supposé perdu
    doubtful_lots: int          # lots effectivement détenus pendant une nuit à ajustement douteux


def night_account(open_, close, members, exit_return=None, alert=None, doubtful=None, slots=None,
                  buy_cost=0.0, sell_cost=0.0, cash=None, operation=None, settlements=None):
    """Compte du portage de nuit, séance par séance, en argent.

    **Ordres, décidés avant 15 h 50 sans aucune information tardive.** Chaque soir, un achat pour chaque titre du
    panier qui n'est pas déjà détenu ; il est exécuté si la clôture a un prix. Le budget se calcule avant la clôture :
    liquidités après les ventes du matin et les sorties de cote, plus les positions encore détenues à leur prix
    d'achat. Chaque titre reçoit 1/`slots` de ce capital (ou des parts égales sans `slots`), dans la limite des
    liquidités. Chaque position est vendue à l'ouverture suivante ; sans ouverture valide, à la clôture (dont le
    produit n'arrive qu'après les achats du soir), puis au premier prix valide. **Tant qu'elle n'est pas vendue, son
    argent reste immobilisé.** Un titre qui ne cote plus jamais est soldé à la séance suivante à son rendement de
    sortie, sans frais de vente ; sans rendement de sortie connu, il reste immobilisé. Un dividende documenté (`cash`)
    est acquis par la position détenue à l'ouverture de la séance de détachement et encaissé, sans frais, avec le
    produit de sa vente (convention : la date de paiement réelle, souvent quelques semaines plus tard, est ignorée).
    Un règlement daté (`settlements`, montant par action dans l'unité des prix) remplace le rendement de
    sortie forfaitaire du titre. Le compte reçoit le paiement après le dimensionnement des achats de ce soir-là.

    **Mesures, appliquées au même journal d'ordres** (mêmes titres, mêmes montants) :
    - prix tels quels : le compte lui-même ;
    - prudente : pour un lot qui touche une séance d'`alert` (achat, vente ou entre les deux), ou qui est détenu
      pendant une nuit d'`operation` (opération sur titres non résolue, qui porte sur la nuit menant à la séance et
      non sur un achat fait à sa clôture), le gain réalisé, sortie de cote et dividendes compris, est retiré du
      capital ; une perte est gardée ;
    - nuits douteuses perdues : un lot détenu à l'ouverture d'une séance `doubtful` est supposé perdre sa mise.

    Le montant de chaque ordre se fixe sur les ordres envoyés, pas sur ceux qui seront exécutés : la part d'un ordre
    sans prix au fixing reste en liquidités. Les deux mesures sont rendues en niveaux de capital (départ 1), car elles
    peuvent atteindre zéro. Le capital est relevé chaque jour après toutes les ventes et avant les achats du soir :
    les frais d'achat tombent dans le rendement du lendemain. Aucun achat à la dernière séance.
    """
    columns = members.columns[members.any()]
    opens, closes = open_[columns].to_numpy(dtype=float), close[columns].to_numpy(dtype=float)
    wanted = members[columns].to_numpy()
    paid = np.zeros(opens.shape) if cash is None else _paid(cash, open_)[columns].to_numpy(dtype=float)
    zero = np.zeros(opens.shape, dtype=bool)
    flagged = zero if alert is None else alert[columns].to_numpy()
    overnight = zero if operation is None else operation[columns].to_numpy()
    doubt = zero if doubtful is None else doubtful[columns].to_numpy()
    exits = np.full(len(columns), np.nan) if exit_return is None else exit_return.reindex(columns).to_numpy(dtype=float)
    settlement = None
    if settlements is not None:
        settlement = settlements.reindex(index=close.index, columns=columns).to_numpy(dtype=float)
        exits = np.where(np.isfinite(settlement).any(axis=0), np.nan, exits)
    last_step = _last_valid_step(opens, closes)
    cash, basis = 1.0, np.zeros(len(columns))          # argent placé dans chaque position, à son prix d'achat
    entry = np.ones(len(columns))
    received = np.zeros(len(columns))                  # dividendes acquis, par unité de mise
    touched, crossed = np.zeros(len(columns), dtype=bool), np.zeros(len(columns), dtype=bool)
    removed_prudent = removed_doubt = 0.0
    lots = 0
    equity, prudent, lost = (np.ones(len(opens)) for _ in range(3))

    def sell(sold, gross, fee):
        nonlocal cash, removed_prudent, removed_doubt
        per_unit = gross * (1 - fee) + received          # produit de la vente et dividendes acquis, par unité de mise
        proceeds = basis * per_unit
        cash += float(proceeds[sold].sum())
        removed_prudent += float((basis * np.maximum(per_unit - (1 - fee), 0.0))[sold & touched].sum())
        removed_doubt += float(proceeds[sold & crossed].sum())
        basis[sold], received[sold] = 0.0, 0.0

    for t in range(len(opens)):
        held = basis > 0
        new_cross = held & doubt[t] & ~crossed
        lots += int(new_cross.sum())
        crossed |= new_cross
        touched |= held & (flagged[t] | overnight[t])
        received[held] += paid[t][held] / entry[held]
        sold = held & np.isfinite(opens[t])
        sell(sold, np.where(sold, opens[t] / entry, 1.0), sell_cost)
        gone = (basis > 0) & (last_step < 2 * t) & np.isfinite(exits)
        sell(gone, np.where(gone, 1 + exits, 1.0), 0.0)
        budget = cash + basis.sum()                      # connu avant la clôture
        at_close = (basis > 0) & np.isfinite(closes[t])  # vendues à la clôture : produit après les achats
        ordered = wanted[t] & (basis == 0) & (t < len(opens) - 1)       # ordres envoyés : pas de rachat d'un titre détenu
        buyable = ordered & np.isfinite(closes[t])                        # ordres exécutés au fixing
        spend = 0.0
        if ordered.any():                                                 # montant fixé sur les ordres, pas les exécutions
            target = budget / (slots if slots else int(ordered.sum()))
            spend = min(target, cash / int(ordered.sum()))
        sell(at_close, np.where(at_close, closes[t] / entry, 1.0), sell_cost)
        if settlement is not None:
            redeemed = (basis > 0) & np.isfinite(settlement[t])
            sell(redeemed, np.where(redeemed, settlement[t] / entry, 1.0), 0.0)
        equity[t] = cash + basis.sum()
        prudent[t] = equity[t] - removed_prudent
        lost[t] = equity[t] - removed_doubt
        if spend > 0:
            cash -= spend * int(buyable.sum())
            basis[buyable], entry[buyable] = spend / (1 + buy_cost), closes[t][buyable]
            touched[buyable], crossed[buyable] = flagged[t][buyable], False

    def daily(values):
        return pd.Series(values / np.r_[1.0, values[:-1]] - 1, index=close.index)   # capital de départ : 1

    def level(values):
        return pd.Series(values, index=close.index)
    return NightBook(daily(equity), level(prudent), level(lost), lots)


def basket_account(close, members, exit_return=None, slots=None, cost=0.0, cash=None, settlements=None):
    """Compte du panier conservé, en argent : rendement quotidien.

    À la clôture de chaque changement de panier, les titres voulus qui ont une clôture valide sont ramenés à des
    parts égales (1/`slots` du capital, ou parts égales entre eux), frais payés sur les montants échangés. **Un titre
    sans clôture valide ne peut être ni acheté ni vendu ce jour-là** : une position à sortir est gardée, puis vendue
    à sa première clôture valide, le produit restant en liquidités jusqu'au changement suivant. Un titre qui ne cote
    plus jamais est soldé à la séance suivante à son rendement de sortie, sans frais. Un dividende documenté (`cash`)
    est réinvesti dans le titre le jour du détachement.
    Un règlement daté remplace le rendement de sortie forfaitaire de ce titre. Les actions restantes sont
    remboursées après les ordres du soir, au montant documenté par action dans l'unité des clôtures.
    """
    columns = members.columns[members.any()]
    closes = close[columns].to_numpy(dtype=float)
    growth = 1 + close_to_close(close[columns], cash=None if cash is None else cash[columns]).fillna(0.0).to_numpy()
    wanted, valid = members[columns].to_numpy(), np.isfinite(closes)
    exits = np.full(len(columns), np.nan) if exit_return is None else exit_return.reindex(columns).to_numpy(dtype=float)
    settlement = None
    if settlements is not None:
        settlement = settlements.reindex(index=close.index, columns=columns).to_numpy(dtype=float)
        exits = np.where(np.isfinite(settlement).any(axis=0), np.nan, exits)
        last_mark = close[columns].ffill().to_numpy(dtype=float)
    last = np.where(valid.any(axis=0), len(closes) - 1 - valid[::-1].argmax(axis=0), -1)
    cash, value = 1.0, np.zeros(len(columns))
    leaving, previous = np.zeros(len(columns), dtype=bool), np.zeros(len(columns), dtype=bool)
    equity = np.ones(len(closes))
    for t in range(len(closes)):
        value = value * growth[t]
        gone = (value > 0) & (last == t - 1) & np.isfinite(exits)
        cash += float((value * (1 + exits))[gone].sum())
        value[gone] = 0.0
        late = leaving & valid[t]                         # sortie restée en attente d'un prix
        cash += float(value[late].sum()) * (1 - cost)
        value[late], leaving[late] = 0.0, False
        if not np.array_equal(wanted[t], previous):
            total = cash + value.sum()
            frozen = (value > 0) & ~valid[t]
            buyable = wanted[t] & valid[t]
            share = total / (slots if slots else max(int(buyable.sum()), 1))
            free = total - value[frozen].sum()
            aimed = share * int(buyable.sum())            # montant visé avant frais
            ceiling = min(1.0, free / aimed) if aimed > 0 else 0.0
            scale = ceiling
            for _ in range(100):                          # parts réduites jusqu'à financer exactement les frais
                target = np.where(buyable, share * scale, np.where(frozen, value, 0.0))
                fees = cost * np.abs(target - value).sum()
                refined = min(ceiling, (free - fees) / aimed) if aimed > 0 else 0.0
                if abs(refined - scale) < 1e-15:
                    break
                scale = refined
            cash = total - target.sum() - fees
            value, leaving, previous = target, frozen & ~wanted[t], wanted[t].copy()
        if settlement is not None:
            redeemed = (value > 0) & np.isfinite(settlement[t])
            cash += float((value[redeemed] / last_mark[t, redeemed] * settlement[t, redeemed]).sum())
            value[redeemed], leaving[redeemed] = 0.0, False
        equity[t] = cash + value.sum()
    return pd.Series(equity / np.r_[1.0, equity[:-1]] - 1, index=close.index)   # capital de départ : 1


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


def window_capital(level, start, end):
    """Capital final de 10 000 USD d'une mesure donnée en niveaux : rapport entre la fin et la veille de la fenêtre."""
    before, inside = level.loc[:start].iloc[:-1], level.loc[start:end]
    base = before.iloc[-1] if len(before) else 1.0
    return float(CAPITAL * inside.iloc[-1] / base) if base > 0 else float("nan")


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
            "pire_chute": float(min((wealth / wealth.cummax().clip(lower=1.0) - 1).min(), 0.0)),
            "seances": int(len(window))}


def break_even_cost(wealth_at, target_wealth, upper=0.01):
    """Coût par côté pour lequel le portefeuille de nuit finit au niveau de `target_wealth` (capital final / initial).

    `wealth_at(cost)` rend ce rapport pour un coût donné, identique à l'achat et à la vente. Renvoie 0 si le
    portefeuille est déjà dessous sans frais, `upper` s'il reste dessus à ce coût.
    """
    if wealth_at(0.0) <= target_wealth:
        return 0.0
    if wealth_at(upper) >= target_wealth:
        return upper
    low, high = 0.0, upper
    for _ in range(25):                                   # précision de 3e-10, soit bien moins de 0,01 pb
        middle = (low + high) / 2
        low, high = (middle, high) if wealth_at(middle) > target_wealth else (low, middle)
    return (low + high) / 2
