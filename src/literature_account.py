"""Comptabilité sans emprunt : ordres à l'ouverture suivante et poids qui dérivent entre ordres."""

import numpy as np
import pandas as pd

from lab import _executable_target
from literature_portfolios import ETF


def transact(holdings, cash, target, executable, costs):
    """Résoudre les frais sur les montants réellement échangés sans vendre de position bloquée."""
    total = float(cash + holdings.sum())
    if total == 0 and not holdings.any():
        return holdings.copy(), 0.0, 0.0, 0.0, 0
    if not total > 0:
        raise ValueError("Capital non positif")
    if target.min() < 0 or target.sum() > 1 + 1e-10:
        raise ValueError("Ordre découvert ou à levier")
    blocked = int((~executable & (abs(target - holdings / total) > 1e-10)).sum())
    after = total
    gone = np.zeros(len(target), dtype=bool)
    for _ in range(20):
        wanted = _executable_target(target, holdings / after, executable, gone, 1.0) * after
        wanted[~executable] = holdings[~executable]
        trades = np.abs(wanted - holdings)
        fee = float(costs @ trades)
        new_after = total - fee
        if abs(new_after - after) <= 1e-12 * total:
            break
        after = new_after
    remainder = total - fee - wanted.sum()
    if remainder < -1e-9 * total:
        raise ValueError("Espèces négatives après règlement")
    return wanted, max(0.0, remainder), fee, float(trades.sum() / total), blocked


class AccountPrices:
    def __init__(self, opens, closes, liquidity, exits):
        self.dates = opens.index
        self.names = opens.columns
        self.open = opens.to_numpy()
        marks = opens.ffill().to_numpy()
        with np.errstate(invalid="ignore", divide="ignore"):
            self.factors = marks[1:] / marks[:-1]
        self.factors[~np.isfinite(self.factors)] = 1.0
        self.executable = np.isfinite(self.open) & (self.open > 0)
        liquid = liquidity.shift(1).to_numpy()
        self.costs = (
            np.select([liquid >= 100e6, liquid >= 10e6, liquid >= 1e6], [5.0, 15.0, 40.0], default=100.0)
            / 10000
        )
        self.costs[:, self.names.isin(ETF.values())] = 0.0005
        closing = closes.to_numpy()
        valid = np.isfinite(closing) & (closing > 0)
        self.last = len(self.dates) - 1 - np.argmax(valid[::-1], axis=0)
        self.last[~valid.any(axis=0)] = -1
        columns = np.arange(len(self.names))
        with np.errstate(divide="ignore", invalid="ignore"):
            self.settlement_scale = closing[self.last, columns] / marks[self.last, columns]
        self.exits = exits.reindex(self.names)

    def simulate(self, decisions, start, end, *, scenario="base", cost_factor=1, defer=False):
        a, b = self.dates.get_indexer(pd.to_datetime([start, end]))
        if a < 1 or b <= a:
            raise ValueError("Bornes du compte absentes du calendrier")
        orders = {}
        initial = None
        for day, weights in sorted(decisions.items()):
            k = self.dates.get_loc(day) + 1
            if k <= a:
                initial = weights
            if a < k < b:
                orders[k] = weights
        if initial is None:
            raise ValueError("Aucune décision antérieure à l'entrée")
        orders[a] = initial
        positions = np.zeros(len(self.names))
        cash = 10_000.0
        receivable = 0.0
        bond = self.names.get_indexer([ETF["IEF"]])[0]
        exit_values = self.exits[scenario].to_numpy(dtype=float)
        closing_factor = self.settlement_scale * (1 + exit_values)
        leaving = np.isfinite(exit_values)
        records, exceptional = [], []
        for k in range(a, b):
            before = cash + positions.sum() + receivable
            fees = turnover = 0.0
            blocked = exited = 0
            if k in orders:
                allocations = orders[k]
                target = np.zeros(len(positions))
                ids = self.names.get_indexer(list(allocations))
                if (ids < 0).any():
                    raise ValueError("Ordre sur titre absent")
                target[ids] = list(allocations.values())
                positions, cash, fees, turnover, blocked = transact(
                    positions, cash, target, self.executable[k], self.costs[k] * cost_factor
                )
            marked = cash + positions.sum() + receivable
            exposure = positions.sum() / marked if marked else 0.0
            bond_weight = positions[bond] / marked if bond >= 0 and marked else 0.0
            retire = leaving & (self.last == k) & (positions > 0)
            factors = self.factors[k]
            jumps = (positions > 0) & ~retire & ((factors > 3) | (factors < 1 / 3))
            for col in np.flatnonzero(jumps):
                exceptional.append((self.dates[k], self.names[col], factors[col], positions[col] / before))
            delist_weight = positions[retire].sum() / marked if marked else 0.0
            if retire.any():
                if not np.isfinite(closing_factor[retire]).all():
                    raise ValueError("Règlement sans valeur")
                proceeds = positions[retire] @ closing_factor[retire]
                if defer:
                    receivable += proceeds
                else:
                    cash += proceeds
                exited = int(retire.sum())
                positions[retire] = 0.0
            positions *= factors
            terminal_mark = 0.0
            if k == b - 1:
                terminal_mark = float(positions[~self.executable[b]].sum())
                positions, cash, fee, final_turn, final_blocked = transact(
                    positions, cash, np.zeros(len(positions)), self.executable[b], self.costs[b] * cost_factor
                )
                fees += fee
                turnover += final_turn
                blocked += final_blocked
            after = cash + positions.sum() + receivable
            records.append(
                (
                    self.dates[k],
                    self.dates[k + 1],
                    after / before - 1 if before else 0.0,
                    after,
                    fees,
                    turnover,
                    exposure,
                    blocked,
                    exited,
                    terminal_mark,
                    delist_weight,
                    receivable,
                    bond_weight,
                )
            )
        return pd.DataFrame(
            records,
            columns=[
                "entry",
                "realization",
                "ret",
                "equity",
                "fees",
                "turnover",
                "exposure",
                "blocked",
                "delisted",
                "terminal_mark",
                "delisted_weight",
                "receivable",
                "ief_weight",
            ],
        ), exceptional
