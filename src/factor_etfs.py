"""H38. Comptes en parts d'ETF avec décisions causales et distributions à date de paiement."""

from __future__ import annotations

import hashlib
import io
import json
from dataclasses import dataclass

import numpy as np
import pandas as pd

CASH = 10_000.0
STYLES = {"us": ("MTUM", "QUAL", "VLUE"), "ex_us": ("IMTM", "IQLT", "IVLU")}
INDICES = {"us": ("ITOT", "SPY"), "ex_us": ("IDEV", "IEFA")}
WEIGHTS = (0.50, 0.25, 0.25)
FUNDS = {s for family in (STYLES, INDICES) for zone in family.values() for s in zone}
EPS = 1e-9


@dataclass(frozen=True)
class Friction:
    fee: float = 0.001
    maximum: float = 0.10
    whole: bool = False

    def __post_init__(self):
        if not (0 <= self.fee < 1 and 0 < self.maximum <= 1):
            raise ValueError("Coût ou participation non admissible")


SCENARIOS = {
    "central": Friction(), "double": Friction(fee=0.002), "free": Friction(fee=0),
    "less_volume": Friction(maximum=0.01), "whole": Friction(whole=True),
}


def strategies(region):
    targets = dict(zip(STYLES[region], WEIGHTS, strict=True))
    return {"H38": targets, "hold": targets, **{name: {name: 1.0} for name in INDICES[region]}}


def schedule(dates):
    return dates[~dates.to_period("M").duplicated()].union(dates[-1:])


@dataclass
class Market:
    closes: pd.DataFrame
    windows: pd.DataFrame
    payments: pd.DataFrame
    rf: pd.Series

    def validate(self):
        dates = self.closes.index
        names = self.closes.columns
        if (len(dates) < 2 or not dates.is_unique or not dates.is_monotonic_increasing
                or not names.is_unique or not np.isfinite(self.closes).all().all()
                or not self.closes.gt(0).all().all()):
            raise ValueError("Dates et clôtures non conformes")
        expected = pd.MultiIndex.from_product([schedule(dates), ("all", "sell", "buy"), names])
        if not self.windows.index.is_unique or not expected.sort_values().equals(self.windows.index.sort_values()):
            raise ValueError("Séances d'exécution ou symboles absents")
        price, volume = self.windows.price, self.windows.volume
        if (not np.isfinite(volume).all() or (volume < 0).any() or not volume.eq(0).equals(price.isna())
                or not price.dropna().gt(0).all() or not np.isfinite(price.dropna()).all()):
            raise ValueError("Prix et volumes incompatibles")
        events = self.payments
        if (not events.symbol.isin(names).all() or not events.ex_date.isin(dates).all()
                or events.duplicated(["symbol", "ex_date"]).any() or not np.isfinite(events.rate).all()
                or not events.rate.gt(0).all() or not events.payable_date.gt(events.ex_date).all()):
            raise ValueError("Dates ou montants des distributions invalides")
        if not self.rf.index.equals(dates.to_period("M").unique()) or not np.isfinite(self.rf).all():
            raise ValueError("Taux mensuel absent")


def load_market(cache, manifest):
    expected = json.loads(manifest.read_text())

    def get(key, **kwargs):
        raw = (cache / f"{key}.csv").read_bytes()
        if hashlib.sha256(raw).hexdigest() != expected["sha256"][key]:
            raise ValueError(f"{key} – photographie différente de la référence")
        return pd.read_csv(io.BytesIO(raw), **kwargs)

    marks = get("closes", parse_dates=["date"]).set_index("date")
    quotes = get("windows", parse_dates=["date"]).set_index(["date", "phase", "symbol"]).sort_index()
    dividends = get("distributions", parse_dates=["ex_date", "payable_date"])
    rates = get("rates", dtype={"month": str})
    rf = pd.Series(rates.RF.to_numpy() / 100, index=pd.PeriodIndex(rates.month, freq="M"))
    if (str(marks.index[0].date()) != "2018-01-02" or str(marks.index[-1].date()) != "2024-12-31"
            or len(marks) != 1761 or set(marks.columns) != FUNDS or len(rf) != 84):
        raise ValueError("Périmètre H38 incorrect")
    market = Market(marks, quotes, dividends, rf)
    market.validate()
    return market


def run_account(market: Market, target: dict[str, float], active: bool, friction: Friction):
    """Les quantités vendues sont fixées avant 10 h et les budgets d'achat avant 11 h 15.

    Le premier achat utilise les budgets initiaux et la fenêtre entière.
    Une position de fin de période non liquidée demeure signalée dans le compte.
    """
    names = list(target)
    weights = np.array(list(target.values()), dtype=float)
    if (not set(names) <= set(market.closes.columns) or np.any(weights <= 0)
            or not np.isclose(weights.sum(), 1, atol=1e-12, rtol=0)):
        raise ValueError("Allocation invalide")
    marks = market.closes[names].to_numpy()
    dates = market.closes.index
    first, last = dates[0], dates[-1]
    trading = set(schedule(dates))
    events = {}
    for row in market.payments.itertuples(index=False):
        if row.symbol in target:
            events.setdefault(row.ex_date, []).append((names.index(row.symbol), row.rate, row.payable_date))

    units = np.zeros(len(names))
    cash = CASH * weights
    pending = []
    ledger, history = [], []

    def execute(day, side, phase, requests):
        """Chaque achat est exprimé en USD frais inclus, chaque vente en parts."""
        for j, requested in enumerate(requests):
            if requested <= EPS:
                continue
            row = market.windows.loc[(day, phase, names[j])]
            volume, price = float(row.volume), float(row.price)
            reason = "filled"
            if volume == 0:
                quantity = notional = 0.0
                reason = "unavailable"
            else:
                wanted = requested if side == "sell" else requested / (price * (1 + friction.fee))
                if side == "sell":
                    wanted = min(units[j], wanted)
                limit = friction.maximum * volume
                if wanted > limit + EPS:
                    reason = "limited"
                quantity = min(wanted, limit)
                if friction.whole:
                    quantity = np.floor(quantity)
                    if quantity == 0 and reason == "filled":
                        reason = "below_one_share"
                notional = quantity * price
            cost = notional * friction.fee
            if side == "sell":
                cash[j] += notional - cost
                units[j] -= quantity
            else:
                cash[j] -= notional + cost
                units[j] += quantity
            if min(cash[j], units[j]) < -EPS:
                raise ArithmeticError("Emprunt ou découvert constaté")
            cash[j] = max(cash[j], 0.0)
            units[j] = max(units[j], 0.0)
            ledger.append({
                "date": day, "symbol": names[j], "phase": phase, "side": side,
                "requested_usd" if side == "buy" else "requested_shares": requested,
                "filled_shares": quantity, "volume": volume, "participation": quantity / volume if volume else 0,
                "price": price, "notional": notional, "fee": cost, "status": reason,
            })

    for i, day in enumerate(dates):
        # Les créances sont dues aux parts détenues avant la séance de détachement.
        earned = paid = 0.0
        for j, rate, payable in events.get(day, ()):
            amount = units[j] * rate
            earned += amount
            pending.append((j, amount, payable))
        for j, amount, payable in pending:
            if payable < day:
                cash[j] += amount
                paid += amount
        pending = [entry for entry in pending if entry[2] >= day]

        if day == first:
            execute(day, "buy", "all", cash.copy())
        elif day == last:
            execute(day, "sell", "all", units.copy())
        elif day in trading:
            if active:
                previous = marks[i - 1]
                holdings = units * previous
                gap = weights * (holdings.sum() + cash.sum()) - holdings
                quantities = np.maximum(0, -gap) / previous
                execute(day, "sell", "sell", quantities)
                # Seules les ventes effectivement réalisées financent les achats.
                need = np.maximum(0, gap)
                if need.sum() > EPS:
                    cash[:] = cash.sum() * need / need.sum()
            # Les témoins conservent une poche d'espèces distincte pour chaque ETF.
            execute(day, "buy", "buy", cash.copy())

        accrued = sum(entry[1] for entry in pending)
        invested = float(units @ marks[i])
        history.append({
            "date": day, "nav": invested + cash.sum() + accrued, "cash": cash.sum(),
            "holdings": invested, "receivable": accrued, "earned": earned, "paid": paid,
        })
    return pd.DataFrame(history).set_index("date"), pd.DataFrame(ledger)


def monthly_returns(history):
    marks = history.nav.groupby(history.index.to_period("M")).last()
    return marks / marks.shift(fill_value=CASH) - 1


def summarize(history, ledger, rf):
    nav = np.r_[CASH, history.nav.to_numpy()]
    returns = monthly_returns(history)
    if not returns.index.equals(rf.index):
        raise ValueError("Taux sans risque incompatible avec la période")
    excess = returns - rf
    final = history.iloc[-1]
    terminal = ledger[ledger.date == history.index[-1]]
    return {
        "final": final.nav, "cash": final.cash, "receivable": final.receivable,
        "unliquidated": final.holdings, "cagr": (final.nav / CASH) ** (12 / len(returns)) - 1,
        "max_drawdown": (nav / np.maximum.accumulate(nav) - 1).min(),
        "volatility": returns.std() * np.sqrt(12),
        "sharpe": excess.mean() / excess.std() * np.sqrt(12) if excess.std() > 0 else np.nan,
        "fees": ledger.fee.sum(), "traded": ledger.notional.sum(),
        "dividends": history.earned.sum(), "orders_filled": ledger.filled_shares.gt(0).sum(),
        "missing_market": ledger.status.eq("unavailable").sum(),
        "limited_volume": ledger.status.eq("limited").sum(),
        "below_one_share": ledger.status.eq("below_one_share").sum(),
        "max_participation": ledger.participation.max(),
        "liquidation_participation": terminal.participation.max() if len(terminal) else 0.0,
    }
