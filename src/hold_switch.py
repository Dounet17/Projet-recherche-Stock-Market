"""H56. Une régression sur les écarts de rang et un compte à position propre.

Le classement ne voit que la fenêtre terminée à la décision. Les étiquettes
d'entraînement, le compte en actions entières et la prévision sont séparés.
"""

import itertools
from dataclasses import dataclass
from math import log

import numpy as np
import pandas as pd
from scipy.stats import rankdata
from sklearn.linear_model import Ridge

import retail

FEATURES = ("constant", "momentum126", "volatility63", "momentum21")
COST = 0.0005


def check(ok, text):
    if not ok:
        raise ValueError(text)


@dataclass(frozen=True)
class Ranked:
    pick: retail.Pick
    # Matrice des rangs dans l'ordre de pick.passes, vide quand le choix est forcé.
    ranks: np.ndarray

    def contrast(self, other):
        p = self.pick
        first = self.ranks[p.passes.index(p.choice)]
        return np.r_[1.0, first - self.ranks[p.passes.index(other)]]


def rank(tape, day, candidates):
    pick = retail.choose(tape, day, candidates)
    n = len(pick.passes)
    if n < 2 or pick.choice == tape.flat:
        return Ranked(pick, np.empty((0, 3)))
    raw = []
    for j in pick.passes:
        # Les divisions postérieures à chaque cours de la fenêtre et déjà effectives à J.
        prices = tape.marks[day - 63 : day + 1, j]
        factors = tape.splits[day - 62 : day + 1, j]
        hist = prices / np.r_[np.cumprod(factors[::-1])[::-1], 1]
        vol = np.std(np.diff(np.log(hist)))
        raw.append([pick.scores[pick.eligible.index(j)], vol, hist[-1] / hist[-22] - 1])
    ranks = (rankdata(raw, method="average", axis=0) - 1) / (n - 1) - 0.5
    check(np.isfinite(ranks).all(), "Rang invalide")
    return Ranked(pick, ranks)


def schedule(tape, docs):
    out = []
    for day, (doc, names) in sorted(docs.items()):
        cutoff = tape.days[day].to_period("M").start_time
        check(
            doc.as_of < doc.filed < cutoff and doc.filed >= cutoff - pd.DateOffset(months=18),
            "Dépôt trop ancien ou futur",
        )
        check(len(names) == 7, "Sept lignes requises")
        out.append(rank(tape, day, tuple(tape.names.index(n) for n in names)))
    return out


@dataclass(frozen=True)
class TrainingPrices:
    close: np.ndarray
    units: np.ndarray
    cash: np.ndarray

    def growth(self, j, begin, end):
        """Une unité à la clôture de début. Les distributions restent en espèces."""
        check(0 <= begin < end < len(self.close), "Horizon")
        interval = slice(begin + 1, end + 1)
        quantities = np.cumprod(self.units[interval, j])
        distributions = quantities @ self.cash[interval, j]
        g = (self.close[end, j] * quantities[-1] + distributions) / self.close[begin, j]
        check(np.isfinite(g) and g > 0, "Facteur de croissance")
        return float(g)


def examples(tape, dates, terms, cutoff):
    """Le dernier jour de l'étiquette doit précéder strictement la coupure."""
    stop = tape.days.searchsorted(pd.Timestamp(cutoff))
    records = []
    for now, later in itertools.pairwise(dates):
        p = now.pick
        j = p.day
        end = later.pick.day + 1
        if end >= stop:
            break
        if p.choice == tape.flat or len(p.passes) < 2:
            continue
        check(j + 4 < end, "Horizon trop court")
        new = terms.growth(p.choice, j + 4, end)
        for k in p.passes:
            if k == p.choice:
                continue
            old = terms.growth(k, j + 1, end)
            records.append(
                dict(
                    decision=tape.date(j),
                    sale=tape.date(j + 1),
                    buy=tape.date(j + 4),
                    end=tape.date(end),
                    leader=tape.names[p.choice],
                    other=tape.names[k],
                    **dict(zip(FEATURES, now.contrast(k), strict=True)),
                    weight=1 / (len(p.passes) - 1),
                    change_factor=new,
                    keep_factor=old,
                    y=log((1 - COST) / (1 + COST)) + log(new) - log(old),
                )
            )
    return pd.DataFrame(records)


def fit(frame):
    check(
        not frame.empty and not frame.duplicated(["decision", "other"]).any(),
        "Exemples vides ou en double",
    )
    np.testing.assert_allclose(frame.groupby("decision").weight.sum(), 1, rtol=0, atol=1e-14)
    x = frame[list(FEATURES)].to_numpy(float)
    y = frame.y.to_numpy(float)
    w = frame.weight.to_numpy(float)
    model = Ridge(alpha=12.0, fit_intercept=False, solver="svd")
    beta = model.fit(x, y, sample_weight=w).coef_
    check(np.isfinite(beta).all(), "Coefficients non finis")
    direct = np.linalg.solve((x.T * w) @ x + 12 * np.eye(4), (x.T * w) @ y)
    np.testing.assert_allclose(beta, direct, rtol=0, atol=1e-14)
    beta.flags.writeable = False
    return beta


def decision(signal, held, rule, beta):
    p = signal.pick
    if held == p.choice:
        return p.choice, "unchanged", None
    if held not in p.passes or p.choice not in p.passes:
        return p.choice, "forced", None
    if rule == "base":
        return p.choice, "follow", None
    if rule == "inertia":
        return held, "keep", None
    check(rule == "ridge", "Règle inconnue")
    value = float(signal.contrast(held) @ beta)
    check(np.isfinite(value), "Score non fini")
    return (p.choice, "follow", value) if value >= 0 else (held, "keep", value)


def simulate(tape, signals, rule, beta=None):
    """Construire les ordres dans l'ordre du temps et contrôler via le moteur H51 intact.

    Le calcul scalaire décide sur le titre réellement détenu (y compris après un
    refus). La seconde comptabilité rejoue la liste de cibles avec retail.simulate.
    Elle ne fournit aucune entrée au premier calcul.
    """
    check(rule in ("base", "inertia", "ridge", "spy"), "Règle inconnue")
    if rule == "spy":
        signals = signals[:1]
    mapping = {s.pick.day: s for s in signals}
    dates = list(mapping)
    check(dates == sorted(dates) and len(dates) == len(signals), "Calendrier")
    start, end = dates[0] - 1, len(tape.days) - 1
    flat = tape.flat
    held = goal = flat
    cash = retail.INITIAL
    shares = income = fees = 0
    due = clear = -1
    trace = []
    orders = []
    controls = []
    goals = []
    for i in range(start, end + 1):
        split = int(tape.splits[i, held])
        income += (shares * int(tape.dividends[i, held]) + 5000) // 10000
        shares *= split
        if i == end or (i > start and tape.members[i - 1, held] and not tape.members[i, held]):
            goal = flat
            due = i
        if not tape.members[i, goal]:
            goal = flat
        if i == due and held != goal:
            sale = held != flat
            k = held if sale else goal
            limit = int(tape.marks[i - 1, k]) * 105 // 10000
            qty = shares if sale else (cash * 10000 // (limit * 10005) if limit else 0)
            price = int(tape.auction[i, k])
            filled = (
                qty > 0
                and price > 0
                and int(tape.sizes[i, k]) >= qty
                and (sale or (tape.splits[i, k] == 1 and price < limit * 100))
            )
            orders.append((tape.date(i), tape.symbol(k, i), qty, filled))
            due = -1
            if filled:
                amount = (qty * price + 50) // 100
                fee = (amount + 1999) // 2000
                fees += fee
                if sale:
                    cash += amount - fee
                    held = flat
                    shares = 0
                    clear = i + 3
                    if goal != flat:
                        due = clear
                else:
                    check(i >= clear, "Rachat anticipé")
                    cash -= amount + fee
                    held = goal
                    shares = qty
                check(cash >= 0, "Découvert")
        if i in mapping:
            signal = mapping[i]
            p = signal.pick
            if rule == "spy":
                goal, action, score = tape.names.index("SPY"), "passive", None
            else:
                goal, action, score = decision(signal, held, rule, beta)
            row = {
                "date": tape.date(i),
                "held": tape.symbol(held, i),
                "base": tape.symbol(p.choice, i),
                "target": tape.symbol(goal, i),
                "reason": action,
                "can_keep": (action in ("follow", "keep")),
                "forecast": score,
                "differs": goal != p.choice if rule != "spy" else False,
            }
            if row["can_keep"]:
                row.update(dict(zip(FEATURES, signal.contrast(held), strict=True)))
            trace.append(row)
            goals.append(goal)
            due = max(i + 1, clear) if held != goal else -1
        mark = int(tape.marks[i, held])
        check(held == flat or mark > 0, "Cours de valorisation absent")
        controls.append(
            (
                tape.symbol(held, i),
                shares,
                cash,
                income,
                fees,
                cash + income + (shares * mark + 50) // 100,
            )
        )

    ledger = retail.simulate(tape, dates, np.array([goals]), start, end, retail.BASE, True)
    check(
        orders
        == [
            (e["date"], e["symbol"], e["quantity"], e["outcome"] == "filled") for e in ledger.events
        ],
        "Désaccord sur les ordres",
    )
    keys = ("symbol", "shares", "cash", "income", "fees", "net")
    check(
        controls == [tuple(d[k] for k in keys) for d in ledger.daily],
        "Désaccord sur les comptes quotidiens",
    )
    check(held == flat, "Position résiduelle en fin de fenêtre")
    return ledger, pd.DataFrame(trace)
