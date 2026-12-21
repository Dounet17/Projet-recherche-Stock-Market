"""Contrôle H46. Un titre, ou des espèces, avec renouvellement mensuel de la décision.

Les indices de colonnes désignent les titres. La dernière colonne ajoutée dans
Book est un compte d'espèces à rendement nul. Le sélecteur n'accède à aucun
règlement de sortie ni aux cours des séances d'exécution.
"""

import numpy as np
import pandas as pd

CASH = 10_000.0
DRAWS = 20_000
SEEDS = {"liquid50": 4601, "sec168": 4602, "broad500": 4603}
CASES = {
    "base": ("base", 1, False),
    "fees_x2": ("base", 2, False),
    "pessimistic": ("pessimistic", 1, False),
    "optimistic": ("optimistic", 1, False),
    "cash_first": ("base", 1, True),
}


def sample(pool, seed, size=DRAWS):
    """Le tirage est indépendant d'une liste à l'autre, sans remise dans une liste."""
    if len(pool) < 7 or len(np.unique(pool)) != len(pool):
        raise ValueError("Échantillon incomplet ou doublons")
    rng = np.random.Generator(np.random.PCG64(seed))
    return np.stack([rng.choice(pool, 7, replace=False) for _ in range(size)])


def choices(scores, allowed, groups):
    """Listes fixes (tirages × 7), ou renouvelées (dates × tirages × 7)."""
    scores, allowed, groups = map(np.asarray, (scores, allowed, groups))
    count, cash = scores.shape
    if groups.ndim == 2:
        groups = np.broadcast_to(groups, (count, *groups.shape))
    if (
        groups.ndim != 3
        or groups.shape[0] != count
        or groups.shape[-1] != 7
        or allowed.shape != scores.shape
        or np.isnan(scores).any()
        or groups.min() < 0
        or groups.max() >= cash
    ):
        raise ValueError("Listes ou indicateurs incorrects")
    winners = np.empty(groups.shape[:2], dtype=int)
    for t, picks in enumerate(groups):
        ranks = scores[t, picks].argmax(axis=1)
        selected = picks[np.arange(len(picks)), ranks]
        winners[t] = np.where(
            allowed[t, selected] & (scores[t, selected] > 0), selected, cash
        )
    return winners


class Book:
    """Capital d'ouverture à ouverture par intervalles entre ordres.

    L'absence de levier et la concentration sur une seule action permettent
    de composer exactement les variations entre les dates d'exécution.
    """

    def __init__(self, opens, closes, fees, exits, decisions, end):
        for other in (closes, fees):
            if not other.index.equals(opens.index) or not other.columns.equals(
                opens.columns
            ):
                raise ValueError("Prix et frais non alignés")
        if (
            not opens.columns.is_unique
            or not opens.index.is_unique
            or not opens.index.is_monotonic_increasing
        ):
            raise ValueError("Indices de prix non ordonnés ou non uniques")
        self.days = opens.index
        self.names = opens.columns
        self.cash = len(self.names)
        self.start = self.days.get_indexer(decisions) + 1
        self.end = self.days.get_loc(pd.Timestamp(end))
        self.stop = np.r_[self.start[1:], self.end]
        if (self.start < 1).any() or (self.stop <= self.start).any():
            raise ValueError("Calendrier d'ordres incorrect")
        # La première séance reprend l'ordre de décembre. Chaque mois
        # est marqué à sa dernière ouverture, avant le prochain ordre.
        self.month_ends = np.array(
            [
                self.days.searchsorted(day + pd.offsets.MonthEnd(0), side="right") - 1
                for day in decisions[1:]
            ],
            dtype=int,
        )
        if (
            not (
                (self.start[1:] <= self.month_ends) & (self.month_ends <= self.stop[1:])
            ).all()
            or self.month_ends[-1] != self.end
        ):
            raise ValueError("Mois de valorisation incohérents")
        self.exits = exits.loc[self.names]
        known = np.isfinite(closes.to_numpy())
        last = len(known) - 1 - np.argmax(known[::-1], axis=0)
        cols = np.arange(self.cash)
        self.last = np.r_[np.where(known.any(axis=0), last, -1), -1]
        self.final_price = np.r_[closes.to_numpy()[last, cols], 1.0]
        self.mark = opens.ffill().to_numpy()
        self.valid = np.column_stack(
            [
                np.isfinite(opens.to_numpy()[self.start]),
                np.ones(len(self.start), dtype=bool),
            ]
        )
        self.fees = np.column_stack(
            [
                fees.to_numpy()[np.r_[self.start, self.end]] / 10000.0,
                np.zeros(len(self.start) + 1),
            ]
        )
        if not np.all(np.isfinite(self.fees) & (self.fees >= 0) & (self.fees < 0.5)):
            raise ValueError("Frais invalides")
        self._cache = {}

    def factor(self, left, right, scenario):
        """Une sortie à la clôture L est réalisée à l'ouverture L+1."""
        left, right = np.asarray(left)[:, None], np.asarray(right)[:, None]
        exits = np.r_[self.exits[scenario].to_numpy(dtype=float), np.nan]
        gone = (self.last >= left) & (self.last < right) & np.isfinite(exits)
        start = np.column_stack([self.mark[left[:, 0]], np.ones(len(left))])
        end = np.column_stack([self.mark[right[:, 0]], np.ones(len(right))])
        settled = self.final_price * (1 + exits)
        end = np.where(gone, settled, end)
        # Zéro historique avant une introduction. Aucune position ne peut y être ouverte.
        gross = np.divide(
            end, start, out=np.ones_like(end), where=np.isfinite(start) & (start > 0)
        )
        if not np.isfinite(gross).all() or (gross < 0).any():
            raise ValueError("Facteur de capital invalide")
        return gross, gone

    def _ratios(self, scenario):
        if scenario not in self._cache:
            full, gone = self.factor(self.start, self.stop, scenario)
            monthly, _ = self.factor(self.start[1:], self.month_ends, scenario)
            self._cache[scenario] = full, gone, monthly
        return self._cache[scenario]

    def rotate(self, targets, case="base", *, paths=False):
        """Un ordre par décision. Un ordre bloqué est annulé et jamais reporté."""
        scenario, scale, skip = CASES[case]
        full, gone, monthly = self._ratios(scenario)
        n = targets.shape[1]
        if (
            targets.shape[0] != len(self.start)
            or targets.max() > self.cash
            or targets.min() < 0
        ):
            raise ValueError("Cibles hors bornes")
        nav = np.full(n, CASH)
        previous = np.full(n, self.cash, dtype=int)
        snapshot = np.empty((len(self.month_ends), n)) if paths else None
        retired = np.zeros(n, dtype=int)
        blocked = np.zeros(n, dtype=int)
        for t, wanted in enumerate(targets):
            if skip and t == 0:
                wanted = np.full_like(wanted, self.cash)
            can_sell = self.valid[t, previous]
            can_buy = self.valid[t, wanted]
            current = np.where(can_sell, np.where(can_buy, wanted, self.cash), previous)
            blocked += (wanted != current) & (nav > 0)
            changed = current != previous
            nav *= 1.0 - scale * changed * (
                self.fees[t, previous] + self.fees[t, current]
            )
            if paths and t > 0:
                snapshot[t - 1] = nav * monthly[t - 1, current]
            retired += gone[t, current] & (nav > 0)
            nav *= full[t, current]
            previous = np.where(gone[t, current], self.cash, current)
        nav *= 1.0 - scale * self.fees[-1, previous]
        if paths:
            snapshot[-1] = nav
        return nav, snapshot, retired, blocked

    def hold(self, groups, case="base", *, paths=False):
        """Achat unique à poids égaux. Même financement des frais que lab.backtest."""
        scenario, scale, _ = CASES[case]
        n = len(groups)
        bought = np.where(self.valid[0, groups], groups, self.cash)
        amount = (CASH / 7) * (1 - scale * self.fees[0, bought].mean(axis=1))
        dates = self.month_ends if paths else np.array([self.end])
        gross, gone = self.factor(np.repeat(self.start[0], len(dates)), dates, scenario)
        # Les titres déjà réglés ne sont pas revendus une seconde fois.
        gross[-1] *= 1 - scale * self.fees[-1] * (~gone[-1])
        values = np.empty((len(dates), n))
        for t, f in enumerate(gross):
            values[t] = amount * f[bought].sum(axis=1)
        return values[-1], values if paths else None


def summarize(active, passive, sp, spy, record):
    active = np.asarray(active)
    passive = np.asarray(passive)
    if (
        not len(active)
        or len(passive) != len(active)
        or not np.isfinite([active, passive]).all()
    ):
        raise ValueError("Distribution non comparable")
    return {
        "n": len(active),
        "mean_usd": active.mean(),
        "p10": np.quantile(active, 0.10),
        "median": np.median(active),
        "p90": np.quantile(active, 0.90),
        "p99": np.quantile(active, 0.99),
        "hold_median": np.median(passive),
        "median_paired_gap": np.median(active - passive),
        "wins_hold": int((active > passive).sum()),
        "wins_sp": int((active > sp).sum()),
        "wins_spy": int((active > spy).sum()),
        "wins_both": int(((active > sp) & (active > passive)).sum()),
        "wins_h03": int((active > record).sum()),
        "losses": int((active < CASH).sum()),
    }
