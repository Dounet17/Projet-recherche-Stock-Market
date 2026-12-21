"""H51. Choix mensuels et compte en actions entières, sans accès aux fichiers.

Les tableaux de prix sont en dix-millièmes de dollar. Les taux de dividende
sont en millionièmes de dollar. Comptes, limites et frais sont en centimes.
Le dernier indice de chaque ligne représente les espèces.
"""

from dataclasses import dataclass

import numpy as np
import pandas as pd

INITIAL = 1_000_000


@dataclass(frozen=True)
class Tape:
    days: pd.DatetimeIndex
    names: tuple[str, ...]
    marks: np.ndarray
    auction: np.ndarray
    sizes: np.ndarray
    splits: np.ndarray
    dividends: np.ndarray
    members: np.ndarray

    @property
    def flat(self):
        return len(self.names) - 1

    def symbol(self, j, i):
        if self.names[j] == "META" and self.days[i] < pd.Timestamp("2022-06-09"):
            return "FB"
        return self.names[j]

    def date(self, i):
        return self.days[i].date().isoformat()


@dataclass(frozen=True)
class Pick:
    day: int
    eligible: tuple[int, ...]
    scores: tuple[float, ...]
    above: tuple[bool, ...]
    passes: tuple[int, ...]
    choice: int


def choose(tape, day, candidates, exclude=()):
    """Comparer sur les unités de la séance du signal, sans ajustement futur."""
    if day < 199 or len(candidates) != len(set(candidates)):
        raise ValueError("Historique court ou identifiants en double")
    eligible, scores, above, passes = [], [], [], []
    for j in candidates:
        if j in exclude or not tape.members[day, j]:
            continue
        prices = tape.marks[day - 199 : day + 1, j]
        if (prices <= 0).any():
            continue
        # Le prix du jour d’une division est déjà en unités nouvelles.
        split = tape.splits[day - 198 : day + 1, j]
        divisors = np.r_[np.cumprod(split[::-1])[::-1], 1]
        history = prices / divisors
        change = round(float(history[-1] / history[-127] - 1), 10)
        rising = round(float(history[-1] / history.mean() - 1), 10) > 0
        eligible.append(j)
        scores.append(change)
        above.append(rising)
        if change > 0 and rising:
            passes.append(j)
    best = eligible[np.argmax(scores)] if scores else tape.flat
    return Pick(
        day,
        tuple(eligible),
        tuple(scores),
        tuple(above),
        tuple(passes),
        best if best in passes else tape.flat,
    )


def random_choices(picks, flat, rng, count, same_activity):
    draws = rng.random((count, len(picks)))
    choices = np.full(draws.shape, flat, dtype=np.int64)
    for k, pick in enumerate(picks):
        if same_activity and pick.choice == flat:
            continue
        pool = pick.passes if same_activity else pick.eligible
        if pool:
            labels = np.array([j if j in pick.passes else flat for j in pool])
            choices[:, k] = labels[(draws[:, k] * len(pool)).astype(np.int64)]
    return choices


@dataclass(frozen=True)
class Costs:
    bps: int = 5
    fixed: int = 0
    delay: int = 0

    def fee(self, cents):
        return (cents * self.bps + 9999) // 10_000 + self.fixed

    def order(self, cents, last):
        """Borne en centimes et quantité entière finançable, frais compris."""
        limit = (last * 105) // 10_000
        shares = (
            np.maximum(0, cents - self.fixed)
            * 10_000
            // (np.maximum(1, limit) * (10_000 + self.bps))
        )
        return limit, np.where(limit > 0, shares, 0)


@dataclass
class Ledger:
    net: np.ndarray
    fees: np.ndarray
    income: np.ndarray
    orders: np.ndarray
    failures: np.ndarray
    daily: list
    events: list


BASE = Costs()


def simulate(tape, decisions, targets, start, end, costs=BASE, detail=False):
    """Un ou plusieurs comptes suivent le même calendrier, avec leurs propres ordres."""
    n, m = targets.shape
    if (
        m != len(decisions)
        or not n
        or not 0 <= start < end < len(tape.days)
        or any(i <= start or i >= end for i in decisions)
        or sorted(set(decisions)) != list(decisions)
        or (targets < 0).any()
        or (targets > tape.flat).any()
        or (detail and n != 1)
    ):
        raise ValueError("Calendrier ou cibles du compte")
    signals = {i: k for k, i in enumerate(decisions)}
    flat = tape.flat
    cash = np.full(n, INITIAL, dtype=np.int64)
    shares, income, fees, orders, failures = np.zeros((5, n), dtype=np.int64)
    held = np.full(n, flat, dtype=np.int64)
    goal = held.copy()
    due = np.full(n, -1, dtype=np.int64)
    clear = due.copy()
    signal = start
    daily, events = [], []
    valuation = np.zeros(len(tape.names), dtype=np.int64)
    for i in range(start, end + 1):
        # Une marque de secours ne sert jamais aux ordres ni aux signaux.
        split = tape.splits[i]
        valuation = np.where(
            tape.marks[i] > 0, tape.marks[i], (valuation + split // 2) // split
        )
        # Droits acquis avant la clôture, conservés en dehors du budget.
        payment = (shares * tape.dividends[i, held] + 5000) // 10_000
        income += payment
        factor = tape.splits[i, held]
        shares *= factor
        if i == end:
            goal.fill(flat)
            due[:] = i
        else:
            outside = (
                (tape.members[i - 1, held] & ~tape.members[i, held])
                if i > start
                else np.zeros(n, dtype=bool)
            )
            due[outside] = i
            goal[outside] = flat
            goal[~tape.members[i, goal]] = flat

        active = np.flatnonzero((due == i) & (held != goal))
        due[due == i] = -1
        if len(active):
            selling = held[active] != flat
            j = np.where(selling, held[active], goal[active])
            limits, quantity = costs.order(cash[active], tape.marks[i - 1, j])
            quantity = np.where(selling, shares[active], quantity)
            price = tape.auction[i, j]
            sizes = tape.sizes[i, j]
            why = np.select(
                [
                    ~selling & (tape.splits[i, j] != 1),
                    quantity <= 0,
                    price <= 0,
                    sizes < quantity,
                    ~selling & (price >= limits * 100),
                ],
                [1, 2, 3, 4, 5],
                default=0,
            )
            ok = why == 0
            nominal = (price * quantity + 50) // 100
            charge = np.where(ok, costs.fee(nominal), 0)
            impact = np.where(ok, np.where(selling, nominal, -nominal) - charge, 0)
            if detail:
                events.append(
                    {
                        "signal": tape.date(signal) if i < end else "",
                        "prepared": tape.date(i - 1),
                        "date": tape.date(i),
                        "side": "sale" if selling[0] else "buy",
                        "goal": tape.symbol(goal[0], i),
                        "symbol": tape.symbol(j[0], i),
                        "budget": int(cash[0]),
                        "last": int(tape.marks[i - 1, j[0]]),
                        "limit": 0 if selling[0] else int(limits[0]),
                        "quantity": int(quantity[0]),
                        "price": int(price[0]),
                        "size": int(sizes[0]),
                        "fee": int(charge[0]),
                        "flow": int(impact[0]),
                        "outcome": (
                            "filled",
                            "split",
                            "quantity",
                            "missing",
                            "size",
                            "limit",
                        )[why[0]],
                    }
                )
            cash[active] += impact
            fees[active] += charge
            orders[active] += ok
            failures[active] += ~ok
            sold = active[ok & selling]
            bought = active[ok & ~selling]
            held[sold] = flat
            shares[sold] = 0
            clear[sold] = i + 3
            due[sold] = np.where(goal[sold] == flat, -1, clear[sold])
            held[bought] = goal[bought]
            shares[bought] = quantity[ok & ~selling]
            if (cash < 0).any() or (clear[bought] > i).any():
                raise ArithmeticError("Budget non disponible")
        if i in signals:
            signal = i
            goal = targets[:, signals[i]].copy()
            due[:] = np.where(held != goal, np.maximum(i + 1 + costs.delay, clear), -1)
        if detail or i == end:
            mark = valuation[held]
            if ((held != flat) & (mark <= 0)).any():
                raise ValueError("Valorisation manquante")
            net = cash + income + (mark * shares + 50) // 100
            if detail:
                daily.append(
                    {
                        "date": tape.date(i),
                        "symbol": tape.symbol(held[0], i),
                        "shares": int(shares[0]),
                        "mark": int(mark[0]),
                        "cash": int(cash[0]),
                        "distribution": int(payment[0]),
                        "income": int(income[0]),
                        "factor": int(factor[0]),
                        "fees": int(fees[0]),
                        "net": int(net[0]),
                    }
                )
    return Ledger(net, fees, income, orders, failures, daily, events)
