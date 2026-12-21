"""H36–H37. Décisions mensuelles, compte net d'ouverture en ouverture."""

from dataclasses import dataclass

import numpy as np
import pandas as pd

INITIAL = 10_000.0
DEFENSIVE = ["XLP", "XLU", "XLV"]
CASH = "cash"
PASSIVES = {"H36": ["QQQ"], "H37": ["QQQ", "DIA", "half"]}
PATCHES = {
    "QQQ": {"2010-06-25": 0.0, "2020-09-21": 0.38824},
    "DIA": {
        "2000-12-15": 0.24599,
        "2001-01-19": 0.0,
        "2007-07-20": 0.28515,
        "2014-10-17": 0.14254,
    },
}


@dataclass(frozen=True)
class Market:
    closes: pd.DataFrame
    opens: pd.DataFrame
    dividends: pd.DataFrame
    rf: pd.Series


def load_market(data, yahoo_only=False):
    """Séries brutes séparées. SPY n'est disponible qu'à partir de janvier 2016."""
    rf = pd.read_parquet(data / "french/factors_data.parquet").RF.loc[
        "1999-03-10":"2024-12-31"
    ]
    if (
        not rf.index.is_unique
        or not rf.index.is_monotonic_increasing
        or rf.isna().any()
    ):
        raise ValueError("Calendrier ou taux manquant")
    traded = ["QQQ", "DIA", "SPY"]
    frames = {}
    for symbol in traded + DEFENSIVE:
        df = pd.read_parquet(data / f"index_rotation/{symbol}.parquet")
        dates = rf.loc["2016":].index if symbol == "SPY" else rf.index
        if not df.index.as_unit("ns").equals(dates.as_unit("ns")):
            raise ValueError(f"{symbol} hors calendrier")
        if not np.isfinite(df).all().all() or (df[["Open", "Close"]] <= 0).any().any():
            raise ValueError(f"Observations invalides sur {symbol}")
        if (df["Capital Gains"] != 0).any():
            raise ValueError("Distribution supplémentaire à vérifier")
        if not yahoo_only:
            for day, rate in PATCHES.get(symbol, {}).items():
                df.loc[pd.Timestamp(day), "Dividends"] = rate
        frames[symbol] = df.reindex(rf.index)

    def wide(field):
        return pd.DataFrame({s: f[field] for s, f in frames.items()})

    opens = wide("Open")[traded]
    if not yahoo_only:
        # Symboles constants, observés sans ambiguïté. Ne pas conditionner
        # une ouverture à la qualité de la barre de clôture de la même séance.
        tape = pd.read_parquet(
            data / "night/auction_prices.parquet",
            columns=[
                "date",
                "symbol",
                "security_id",
                "own_symbol",
                "open_price",
                "open_time",
                "open_size",
            ],
            filters=[("symbol", "in", traded)],
        )
        sessions = (
            pd.to_datetime(tape.open_time, format="mixed", utc=True)
            .dt.tz_convert("America/New_York")
            .dt.tz_localize(None)
            .dt.normalize()
        )
        if not (
            tape.own_symbol
            & tape.security_id.eq(tape.symbol + "#0")
            & tape.open_size.gt(0)
            & tape.date.eq(sessions)
        ).all():
            raise ValueError("Identité, volume ou horodatage d'enchère incorrect")
        auctions = tape.pivot(index="date", columns="symbol", values="open_price")
        auctions = auctions.reindex(index=rf.loc["2016":].index, columns=traded)
        if not np.isfinite(auctions).all().all() or (auctions <= 0).any().any():
            raise ValueError("Couverture des enchères différente du protocole")
        opens.update(auctions)
    return Market(wide("Close"), opens, wide("Dividends"), rf)


def total_return_levels(closes, dividends):
    """Chaque distribution détachée aujourd'hui revient au porteur d'hier."""
    growth = (closes + dividends) / closes.shift()
    return growth.mask(closes.notna() & closes.shift().isna(), 1).cumprod()


def instructions(levels):
    """Cibles à l'ouverture, sur le dernier mois écoulé. Aucune clôture du mois courant."""
    months = levels.index.to_period("M")
    ends = levels.groupby(months).last()
    trend = ends.rolling(10, min_periods=10).mean()
    strength = ends / ends.shift(6)
    bad = ends < trend
    orders = {}
    for symbol in ("QQQ", "DIA", "SPY"):
        if symbol not in ends:
            continue
        lead = strength[DEFENSIVE].gt(strength[symbol], axis=0).sum(axis=1)
        valid = trend[symbol].notna() & strength[DEFENSIVE].notna().all(axis=1)
        name = "H36" if symbol == "QQQ" else "H36_" + symbol
        orders[name] = pd.Series(
            np.where(bad[symbol] & (lead >= 2), CASH, symbol), index=ends.index
        ).where(valid)
    valid = trend[["QQQ", "DIA"]].notna().all(axis=1)
    orders["trend"] = pd.Series(np.where(bad.QQQ, CASH, "QQQ"), index=ends.index).where(
        valid
    )
    winner = pd.Series(
        np.where(strength.QQQ > strength.DIA, "QQQ", "DIA"), index=ends.index
    )
    orders["winner"] = winner.where(valid)
    orders["H37"] = winner.mask(bad.QQQ & bad.DIA, CASH).where(valid)
    for symbol in ("QQQ", "DIA", "SPY"):
        if symbol in ends:
            orders[symbol] = pd.Series(symbol, index=ends.index).where(
                ends[symbol].notna()
            )
    return pd.DataFrame(orders).reindex(months - 1).set_axis(levels.index)


@dataclass(frozen=True)
class Account:
    equity: pd.Series
    fees: pd.Series
    held: pd.Series

    @property
    def returns(self):
        return self.equity / self.equity.shift(fill_value=INITIAL) - 1


def account(assets, gains, bps=5):
    """Une seule position à la fois. gains[t] est le facteur brut réalisé entre t−1 et t."""
    dates = assets.index
    if (
        len(dates) < 2
        or not gains.index.equals(dates)
        or not dates.is_unique
        or not dates.is_monotonic_increasing
    ):
        raise ValueError("Dates incompatibles")
    if not 0 <= bps < 10000:
        raise ValueError("Coût incorrect")
    held = assets.copy()
    held.iloc[-1] = CASH
    before = held.shift(fill_value=CASH)
    locs = gains.columns.get_indexer(before)
    if (locs < 0).any():
        raise ValueError("Cible inconnue ou préchauffage incomplet")
    earned = gains.to_numpy()[np.arange(len(held)), locs]
    earned[0] = 1.0
    if not np.isfinite(earned).all() or (earned <= 0).any():
        raise ValueError("Rendement indisponible")
    change = before != held
    cost = bps / 10_000
    sell = (change & (before != CASH)).astype(float) * cost
    buy = (change & (held != CASH)).astype(float) * cost
    multiplier = (1 - sell) / (1 + buy)
    equity = INITIAL * (earned * multiplier).cumprod()
    fees = equity * (1 / multiplier - 1)
    return Account(equity, fees, held)


def simulate(market, orders, start, end, bps=5, lag=0, interest=False):
    prices = market.opens.loc[start:end].iloc[lag:]
    # Le délai de sensibilité déplace la première entrée et chaque changement, jamais la fin.
    selected = orders.shift(lag).loc[prices.index]
    gains = (
        prices + market.dividends.loc[prices.index, prices.columns]
    ) / prices.shift()
    gains[CASH] = 1 + market.rf.loc[prices.index] if interest else 1.0
    accounts = {}
    for key in selected:
        path = selected[key]
        if key == "SPY":
            if prices.SPY.isna().any():
                continue
            path = pd.Series("SPY", index=prices.index)
        if key == "H36_SPY" and path.isna().any():
            continue
        accounts[key] = account(path, gains, bps)
    # Deux poches de 5 000 qui dérivent librement, sans aucun rééquilibrage.
    a, b = accounts["QQQ"], accounts["DIA"]
    half = pd.Series("half", index=prices.index)
    half.iloc[-1] = CASH
    accounts["half"] = Account((a.equity + b.equity) / 2, (a.fees + b.fees) / 2, half)
    return accounts


def metrics(item, rf, reference):
    dates = item.equity.index
    years = (dates[-1] - dates[0]).days / 365.25
    rate = rf.loc[dates].copy()
    rate.iloc[0] = 0
    r = item.returns
    x = r - rate
    b = reference.returns - rate
    beta = x.cov(b) / b.var() if b.var() else np.nan
    drawdown = item.equity / item.equity.cummax().clip(lower=INITIAL) - 1
    positions = item.held.iloc[:-1]
    return {
        "final": item.equity.iloc[-1],
        "cagr": (item.equity.iloc[-1] / INITIAL) ** (1 / years) - 1,
        "volatility": r.std() * np.sqrt(252),
        "sharpe": x.mean() / x.std() * np.sqrt(252) if x.std() else np.nan,
        "max_drawdown": drawdown.min(),
        "beta": beta,
        "alpha": 252 * (x.mean() - beta * b.mean()),
        "exposure": (positions != CASH).mean(),
        "switches": int(positions.ne(positions.shift()).sum()) - 1,
        "fees": item.fees.sum(),
    }


def bootstrap(diff, length=12, draws=19999, seed=3637):
    """Blocs circulaires appariés. Sortie en unités log annualisées."""
    vals = np.asarray(diff, float)
    n = len(vals)
    if not 1 <= length <= n or not np.isfinite(vals).all():
        raise ValueError("Série ou bloc invalide")
    rng = np.random.default_rng(seed)
    mean = vals.mean()
    samples = np.empty(draws)
    for offset in range(0, draws, 1000):
        m = min(1000, draws - offset)
        starts = rng.integers(n, size=(m, (n + length - 1) // length))
        idx = (starts[:, :, None] + np.arange(length)).reshape(m, -1)[:, :n] % n
        samples[offset : offset + m] = vals[idx].mean(axis=1)
    low, high = 12 * np.quantile(samples, [0.025, 0.975])
    p = (1 + (samples - mean >= mean).sum()) / (1 + draws)
    return {"excess_log": 12 * mean, "low": low, "high": high, "p": p}


def holm(values):
    p = pd.Series(values, dtype=float).sort_values()
    if not p.between(0, 1).all():
        raise ValueError("Probabilité incorrecte")
    return (p * np.arange(len(p), 0, -1)).cummax().clip(upper=1)
