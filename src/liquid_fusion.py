"""H32 et H33. Les fonctions de sélection n'acceptent ni sorties ni données de survie."""

import numpy as np
import pandas as pd

from events import holm
from literature_portfolios import ETF, allocated, issuer_map

MODELS = ("H32", "H33")
PASSIVE = ("SPY", "initial_50")
DIAGNOSTIC = ("QQQ", "trend", "monthly_50")
STARTS = {"primary": "2018-01-02", "recent": "2023-01-03"}
SEED = 3233


def event_score(logs, events):
    """Réaction cumulée sur les seules fenêtres complètes, sans double comptage."""
    centers = logs.index.searchsorted(pd.DatetimeIndex(events.filed))
    complete = (centers > 0) & (centers + 1 < len(logs))
    if not complete.any():
        return np.nan, 0, ""
    days = np.unique(centers[complete, None] + np.array([-1, 0, 1]))
    return (
        float(logs.iloc[days].sum().round(12)),
        len(days),
        "|".join(events.loc[complete, "accession"]),
    )


def rank_events(scores):
    count = int(scores.notna().sum())
    neutral = (len(scores) + 1) / 2
    if count < 2:
        return pd.Series(neutral, index=scores.index)
    ranks = 1 + (scores.rank() - 1) * (len(scores) - 1) / (count - 1)
    return ranks.fillna(neutral)


def snapshot(day, closes, raw, liquidity, symbols, prefix, explicit, events):
    """Les filtres d'admission s'appliquent avant la sélection d'une classe par émetteur."""
    history = closes.loc[:day].tail(252)
    if len(history) != 252 or history.index[-1] != day:
        raise ValueError("Historique de clôtures incomplet")
    names = symbols.loc[symbols.date.eq(day), ["security_id", "symbol", "symbol_key"]].set_index(
        "security_id"
    )
    names["cik"] = names.symbol_key.map(issuer_map(prefix, explicit, day))
    names["liquidity"] = liquidity.loc[day]
    names["price"] = raw.loc[day]
    names = names.loc[names.cik.notna() & names.liquidity.ge(100e6) & names.price.ge(5)].copy()
    names["cik"] = names.cik.astype(int)
    prices = history[names.index]
    gross = prices.iloc[1:].div(prices.shift(1).iloc[1:])
    valid = prices.gt(0).all() & gross.gt(0.5).all() & gross.lt(2).all()
    changes = np.log(gross.loc[:, valid].tail(125)).round(12)
    risk = changes.std(ddof=1)
    admissible = names.loc[risk.index[risk.gt(1e-12)]]
    pool = (
        admissible.sort_values(["liquidity", "symbol", "cik"], ascending=[False, True, True])
        .drop_duplicates("cik")
        .head(50)
        .copy()
    )
    if len(pool) != 50:
        raise ValueError(f"{day.date()} : {len(pool)} émetteurs disponibles sur les 50 requis")
    changes = changes[pool.index]
    pool["trend"] = changes.mean() / risk[pool.index]
    pool["regularity"] = np.sign(changes).sum()
    pool["near_high"] = (prices.loc[day, pool.index] / prices[pool.index].max()).round(12)

    spy = history[ETF["SPY"]].tail(126)
    if not spy.gt(0).all():
        raise ValueError("Historique de SPY incomplet")
    spy_changes = np.log(spy / spy.shift(1)).iloc[1:].round(12)
    known = events.loc[events.cik.isin(pool.cik) & events.filed.lt(day) & events.filed.gt(changes.index[0])]
    event_info = [
        event_score(changes[sid] - spy_changes, known.loc[known.cik.eq(cik)]) for sid, cik in pool.cik.items()
    ]
    pool[["reaction", "event_days", "accessions"]] = pd.DataFrame(event_info, index=pool.index)
    t = pool.trend.rank()
    pool["H32"] = t / 2 + pool.regularity.rank() / 4 + pool.near_high.rank() / 4
    pool["H33"] = t / 2 + rank_events(pool.reaction) / 2
    for name in (*MODELS, "trend"):
        order = ["trend", "liquidity", "symbol", "cik"]
        if name != "trend":
            order.insert(0, name)
        sorted_pool = pool.sort_values(order, ascending=[False] * (len(order) - 2) + [True, True])
        pool[f"pick_{name}"] = pool.index.isin(sorted_pool.index[:10])
    return pool.rename_axis("security_id").assign(decision=day).reset_index()


def targets(scores, first):
    """Le passif conserve ses positions d'origine. Le portefeuille mensuel suit les entrants."""
    instructions = {
        "SPY": {first: {ETF["SPY"]: 1.0}},
        "QQQ": {first: {ETF["QQQ"]: 1.0}},
        "initial_50": {},
        "monthly_50": {},
        "trend": {},
        **{name: {} for name in MODELS},
    }
    for day, frame in scores.loc[scores.decision.ge(first)].groupby("decision"):
        names = frame.security_id
        if names.nunique() != 50 or len(names) != 50:
            raise ValueError("Panier mensuel incorrect")
        instructions["monthly_50"][day] = allocated(names)
        for name in (*MODELS, "trend"):
            selected = names[frame[f"pick_{name}"]]
            if len(selected) != 10:
                raise ValueError("Nombre de titres retenus incorrect")
            instructions[name][day] = allocated(selected)
    instructions["initial_50"][first] = instructions["monthly_50"][first]
    return instructions


def risk_metrics(returns, market, rf):
    """Alpha du modèle à un facteur et erreur-type de Newey-West à 21 retards."""
    x = np.column_stack([np.ones(len(rf)), market - rf])
    y = returns - rf
    gram = np.linalg.inv(x.T @ x)
    alpha, beta = coef = gram @ (x.T @ y)
    scores = x * (y - x @ coef)[:, None]
    meat = scores.T @ scores
    for lag in range(1, 22):
        cross = scores[lag:].T @ scores[:-lag]
        meat += (1 - lag / 22) * (cross + cross.T)
    se = float(np.sqrt(max(0, (gram @ meat @ gram)[0, 0])))
    return {
        "volatility": returns.std(ddof=1) * np.sqrt(252),
        "sharpe_rf": y.mean() / y.std(ddof=1) * np.sqrt(252) if y.std(ddof=1) else np.nan,
        "beta_spy": beta,
        "alpha_annual": 252 * alpha,
        "alpha_low95": 252 * (alpha - 1.96 * se),
        "alpha_high95": 252 * (alpha + 1.96 * se),
    }


def summaries(daily):
    rows = []
    for (period, spec), panel in daily.groupby(["period", "spec"]):
        spy = panel.loc[panel.portfolio.eq("SPY")].set_index("realization").ret
        for portfolio, group in panel.groupby("portfolio"):
            if not np.array_equal(group.realization, spy.index) or group.realization.duplicated().any():
                raise ValueError("Comptes désalignés")
            equity = np.r_[10_000.0, group.equity]
            returns = group.ret.to_numpy()
            np.testing.assert_allclose(10_000 * np.cumprod(1 + returns), equity[1:], rtol=2e-12)
            years = (group.realization.iloc[-1] - group.entry.iloc[0]).days / 365.25
            rows.append(
                {
                    "period": period,
                    "spec": spec,
                    "portfolio": portfolio,
                    "n": len(returns),
                    "final_usd": equity[-1],
                    "cagr": (equity[-1] / equity[0]) ** (1 / years) - 1,
                    "max_drawdown": (equity / np.maximum.accumulate(equity) - 1).min(),
                    "fees_usd": group.fees.sum(),
                    "turnover_per_year": group.turnover.sum() / years,
                    "exposure": group.exposure.mean(),
                    "blocked": group.blocked.sum(),
                    "delisted": group.delisted.sum(),
                    "terminal_mark": group.terminal_mark.sum(),
                    "receivable_end": group.receivable.iloc[-1],
                    **risk_metrics(returns, spy.to_numpy(), group.rf.to_numpy()),
                }
            )
    return pd.DataFrame(rows)


def block_test(delta, block, draws=19_999):
    """Test unilatéral centré. Les tirages sont appariés par mois entre les portefeuilles."""
    delta = np.asarray(delta, dtype=float)
    n = len(delta)
    if not n or not np.isfinite(delta).all():
        raise ValueError("Série mensuelle incomplète")
    starts = np.random.default_rng(SEED).integers(n, size=(draws, (n + block - 1) // block))
    indices = ((starts[:, :, None] + np.arange(block)) % n).reshape(draws, -1)[:, :n]
    samples = delta[indices].mean(axis=1)
    mean = delta.mean()
    p = (1 + ((samples - mean) >= mean).sum()) / (1 + draws)
    low, high = np.quantile(samples, [0.025, 0.975])
    return {
        "block_months": block,
        "n_months": n,
        "monthly_log_bps": mean * 10_000,
        "low95_bps": low * 10_000,
        "high95_bps": high * 10_000,
        "p_one_sided": p,
    }


def comparisons(daily):
    central = daily.loc[daily.period.eq("primary") & daily.spec.eq("central")]
    panel = central.pivot(index="realization", columns="portfolio", values="ret").sort_index()
    monthly = np.log1p(panel).groupby(panel.index.to_period("M")).sum(min_count=1)
    if panel.isna().any().any() or len(monthly) != 84:
        raise ValueError("Données mensuelles incomplètes")
    return pd.DataFrame(
        [
            {
                "hypothesis": name,
                "control": other,
                **block_test(monthly[name] - monthly[other], block),
            }
            for name in MODELS
            for other in (*PASSIVE, *DIAGNOSTIC)
            for block in (3, 6, 12)
        ]
    )


def verdicts(accounts, tests):
    main = tests.loc[tests.control.isin(PASSIVE) & tests.block_months.eq(3)]
    p = main.groupby("hypothesis").p_one_sided.max().reindex(MODELS)
    if len(main) != 4 or p.isna().any():
        raise ValueError("Comparaisons primaires absentes")
    capital = accounts.set_index(["period", "spec", "portfolio"]).final_usd
    records = []

    def wins(name, period, spec):
        return all(capital.loc[period, spec, name] > capital.loc[period, spec, other] for other in PASSIVE)

    for name, local_p in zip(MODELS, holm(p), strict=True):
        central = wins(name, "primary", "central")
        robust = (
            central
            and wins(name, "recent", "central")
            and all(
                wins(name, "primary", spec)
                for spec in (
                    "double_cost",
                    "pessimistic_exit",
                    "deferred_exit",
                    "no_alert",
                )
            )
        )
        records.append(
            {
                "hypothesis": name,
                "p_joint": p[name],
                "p_holm_2": local_p,
                "beats_both": central,
                "economic_gate": robust,
                "status_before_global_holm": "echec"
                if not central
                else ("pending_holm_6" if robust and local_p < 0.05 else "nulle"),
            }
        )
    return pd.DataFrame(records)
