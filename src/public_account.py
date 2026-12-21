"""Comptes en dollars de H47–H50. Le calendrier des décisions est une entrée fixe."""

from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class Scenario:
    cost: float = 1.0
    delay: int = 1
    haircut: float = 0.1
    separate: bool = False

    def __post_init__(self):
        if self.delay < 1 or self.cost < 0 or not 0 <= self.haircut <= 1:
            raise ValueError("Scénario d'exécution incorrect")


BASE = Scenario()


def rate(year):
    return 0.0025 if year <= 2000 else 0.001 if year <= 2010 else 0.0005


def solve(held, cash, weights, tradable, fee):
    """Résoudre capital net = capital brut − frais de transaction des seuls titres négociables."""
    frozen = float(held[~tradable].sum())
    wanted = np.where(tradable, weights, 0)
    requested = float(wanted.sum())
    gross = float(held.sum()) + cash
    nav = gross
    for _ in range(16):
        budget = min(nav, max(0, nav - frozen) / requested) if requested else 0
        target = np.where(tradable, wanted * budget, held)
        updated = gross - fee * float(np.abs(target - held).sum())
        if abs(nav - updated) < 1e-13 * max(gross, 1):
            return target
        nav = updated
    raise ArithmeticError("Budget non convergent")


@dataclass
class Account:
    days: pd.DatetimeIndex
    equity: np.ndarray
    funds: np.ndarray
    fees: float
    exchanged: float
    orders: int
    blocked: int
    forced: int
    loss: float
    journal: list

    def stats(self):
        drawdown = self.equity / np.maximum.accumulate(self.equity) - 1
        worst = int(np.argmin(drawdown))
        best = int(np.argmax(self.equity[: worst + 1]))
        years = int(self.days[-1].year - self.days[0].year)
        return {
            "net": self.equity[-1],
            "cagr": (self.equity[-1] / self.equity[0]) ** (1 / years) - 1,
            "drawdown": drawdown[worst],
            "peak": self.days[best].date().isoformat(),
            "trough": self.days[worst].date().isoformat(),
            "fees": self.fees,
            "orders": self.orders,
            "turnover": self.exchanged / years,
            "exposed": (self.equity[:-1] > self.funds[:-1] + 1e-7).mean(),
            "days_invested": int((self.equity[:-1] > self.funds[:-1] + 1e-7).sum()),
            "blocked": self.blocked,
            "exits": self.forced,
            "loss": self.loss,
        }

    def monthly(self):
        return (
            pd.Series(self.equity, index=self.days.to_period("M"))
            .groupby(level=0)
            .last()
        )


def account(market, targets, start, end, scenario=BASE, record=False, deposit=10_000.0):
    """Prix ajustés en unités de calcul. Aucune quantité future ne fixe l'admissibilité."""
    first, stop = market.interval(start, end)
    days = market.days[first : stop + 1]
    last = len(days) - 1
    ids = sorted({k for row in targets.values() for k in row})
    reverse = {j: k for k, j in enumerate(ids)}
    names = [market.names[j] for j in ids]
    price = market.price[first : stop + 1, ids]
    members = market.member[first : stop + 1, ids]
    fresh = np.isfinite(price)
    # Une suspension immobilise la ligne à sa dernière marque. Un prix futur n'est jamais propagé vers le passé.
    marks = (
        pd.DataFrame(price).ffill().fillna(0).to_numpy() if not fresh.all() else price
    )
    events = {last}
    orders = {}
    for i, alloc in targets.items():
        t = i - first + scenario.delay
        if (
            not first < i < stop
            or not t > 0
            or any(not np.isfinite(w) or w < 0 for w in alloc.values())
            or sum(alloc.values()) > 1 + 1e-10
        ):
            raise ValueError("Décision, date ou poids invalide")
        if t >= last:
            continue
        events.add(t)
        if scenario.separate and t + 1 < last:
            if t + 1 in orders or t - 1 in orders:
                raise ValueError("Ordres en deux étapes incompatibles")
            events.add(t + 1)
        orders[t] = alloc
    # Matérialiser les transitions permet de valoriser d'un bloc les jours sans ordre.
    # Le jour de sortie se constate à la clôture du jour et n'influence aucune décision.
    changes = np.flatnonzero(np.any(members[:-1] & ~members[1:], axis=1)) + 1
    events.update(changes.tolist())
    equity = np.full(last + 1, deposit, float)
    funds = equity.copy()
    units = np.zeros(len(ids))
    journal = []
    fees = turnover = lost = 0.0
    count = exits = missed = 0
    cash = float(deposit)
    pending = None
    previous = 0

    def log(t, k, kind, amount, commission, deduction=0.0):
        if record:
            journal.append(
                (
                    days[t].date().isoformat(),
                    names[k],
                    kind,
                    float(amount),
                    float(commission),
                    float(deduction),
                )
            )

    for t in sorted(events):
        if t > previous + 1:
            position = slice(previous + 1, t)
            equity[position] = cash + np.sum(marks[position] * units, axis=1)
            funds[position] = cash
        previous = t
        held = marks[t] * units
        prior = cash + float(held.sum())
        fee = rate(days[t].year) * scenario.cost
        gone = (~members[t]) & (units > 0)
        final = t == last
        liquidate = (units > 0) if final else gone
        for k in np.flatnonzero(liquidate):
            deduction = 0 if fresh[t, k] else held[k] * scenario.haircut
            amount = held[k] - deduction
            commission = amount * fee
            lost += deduction
            fees += commission
            count += 1
            exits += int(gone[k])
            turnover += amount / max(prior, 1e-12)
            cash += amount - commission
            units[k] = held[k] = 0
            log(t, k, "exit" if gone[k] else "final", -amount, commission, deduction)
        tradable = fresh[t] & members[t]
        if t in orders or (pending is not None and not final):
            if pending is None:
                weights = np.zeros(len(ids))
                for key, w in orders[t].items():
                    weights[reverse[key]] = w
                continuous = members[t - scenario.delay : t + 1].all(axis=0)
                impossible = ((~tradable) & (held > 0)) | (
                    (~tradable | ~continuous) & (weights > 0)
                )
                weights[~continuous] = 0
                change = solve(held, cash, weights, tradable, fee) - held
                change[np.abs(change) < 1e-12 * max(prior, 1.0)] = 0
                if scenario.separate:
                    pending = (t + 1, np.maximum(change, 0.0))
                    change = np.minimum(change, 0.0)
            else:
                when, budget = pending
                if when != t or t in orders:
                    raise RuntimeError("Ordre d'achat décalé à une date incorrecte")
                impossible = (budget > 0) & ~tradable
                change = np.where(tradable, budget, 0.0)
                pending = None
            missed += int(impossible.sum())
            for k in np.flatnonzero(impossible):
                log(t, k, "blocked", 0, 0)
            sales = np.maximum(-change, 0)
            buys = np.maximum(change, 0)
            proceeds = cash + float(sales.sum()) * (1 - fee)
            demand = float(buys.sum()) * (1 + fee)
            if demand > proceeds:
                buys *= max(0.0, proceeds) / demand
            change = buys - sales
            if scenario.separate and pending is not None:
                next_budget = pending[1]
                next_cost = rate(days[t + 1].year) * scenario.cost
                required = float(next_budget.sum()) * (1 + next_cost)
                if required > proceeds:
                    next_budget *= max(0.0, proceeds) / required
            cost = float(np.abs(change).sum()) * fee
            fees += cost
            cash -= float(change.sum()) + cost
            turnover += float(np.abs(change).sum()) / max(prior, 1e-12)
            count += int(np.count_nonzero(change))
            if record:
                for k in np.flatnonzero(change):
                    log(
                        t,
                        k,
                        "buy" if change[k] > 0 else "sell",
                        change[k],
                        abs(change[k]) * fee,
                    )
            held += change
            units[tradable] = held[tradable] / marks[t, tradable]
        if cash < -1e-9 * max(prior, 1.0) or (held < 0).any():
            raise ArithmeticError("Découvert ou vente à découvert")
        cash = 0.0 if cash < 1e-12 * max(prior, 1.0) else cash
        funds[t] = cash
        equity[t] = cash + held.sum()
    if not np.isfinite(equity).all() or equity.min() < 0 or np.any(units):
        raise RuntimeError("Trajectoire ou liquidation incorrecte")
    return Account(
        days, equity, funds, fees, turnover, count, missed, exits, lost, journal
    )
