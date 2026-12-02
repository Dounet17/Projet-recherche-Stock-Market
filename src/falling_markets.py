"""Fenêtres de baisse de SPY et attribution descriptive de rendements d'ouverture à ouverture."""

import numpy as np
import pandas as pd


def peak_to_trough(opens, threshold=0.10):
    """Excursions distinctes sous un sommet. La dernière peut rester sans reprise."""
    if not opens.index.is_unique or not opens.index.is_monotonic_increasing:
        raise ValueError("Dates des ouvertures invalides")
    values = opens.to_numpy()
    if not len(values) or not np.isfinite(values).all() or (values <= 0).any() or not 0 < threshold < 1:
        raise ValueError("Ouvertures ou seuil invalides")
    episodes = []
    peak = trough = 0

    def record(recovery):
        loss = values[trough] / values[peak] - 1
        if loss <= -threshold + 1e-12:
            episodes.append((opens.index[peak], opens.index[trough], recovery, loss))

    for i, price in enumerate(values[1:], 1):
        if price >= values[peak]:
            record(opens.index[i])
            peak = trough = i
        elif price < values[trough]:
            trough = i
    record(pd.NaT)
    return episodes


def prior_below_average(closes, window=200):
    """Pour l'ouverture t, n'utiliser que les clôtures disponibles en t-1."""
    mean = closes.rolling(window, min_periods=window).mean()
    return closes.lt(mean).astype("boolean").where(mean.notna()).shift()


def performance(returns):
    """Rendement composé et pire chute, depuis un capital initial de 1."""
    values = returns.to_numpy()
    if not np.isfinite(values).all() or (values < -1).any():
        raise ValueError("Rendements manquants ou inférieurs à -100 %")
    wealth = np.r_[1.0, np.cumprod(1.0 + values)]
    return wealth[-1] - 1, (wealth / np.maximum.accumulate(wealth) - 1).min()


def describe_period(daily, references, sample):
    """Les dates de ligne désignent le début des intervalles, même au sommet et au creux."""
    dates = daily.index
    if not (dates[1:] == daily.end_date.iloc[:-1].to_numpy()).all() or daily.end_date.iloc[-1] <= dates[-1]:
        raise ValueError("Les intervalles doivent former une suite d'ouvertures")
    np.testing.assert_allclose(daily.spy_next_open.iloc[:-1], daily.spy_open.iloc[1:])
    opens = pd.concat([daily.spy_open, pd.Series([daily.spy_next_open.iloc[-1]], index=[daily.end_date.iloc[-1]])])
    periods = peak_to_trough(opens)
    bear = pd.Series(False, index=dates)
    windows = []
    for i, (peak, trough, recovery, loss) in enumerate(periods, 1):
        mask = (dates >= peak) & (dates < trough)
        bear |= mask
        windows.append((f"episode_{i}", mask, peak, trough, recovery, loss))
    weak = daily.below_ma200
    if weak.isna().any() or not pd.api.types.is_bool_dtype(weak):
        raise ValueError("Régime causal manquant ou invalide")
    for name, mask in [("all_declines", bear), ("outside_declines", ~bear),
                       ("below_ma200_prior", weak), ("whole_sample", np.ones(len(dates), dtype=bool))]:
        windows.append((name, mask, pd.NaT, pd.NaT, pd.NaT, np.nan))
    rows = []
    for name, mask, peak, trough, recovery, market_loss in windows:
        for strategy, reference in references.items():
            r, dd = performance(daily.loc[mask, strategy])
            ref, ref_dd = performance(daily.loc[mask, reference])
            spy, _ = performance(daily.loc[mask, "SPY"])
            qqq, _ = performance(daily.loc[mask, "QQQ"])
            rows.append(dict(sample=sample, window=name, peak=peak, trough=trough, recovery=recovery,
                             intervals=int(np.sum(mask)), spy_price_change=market_loss,
                             strategy=strategy, reference=reference, net_return=r, reference_return=ref,
                             difference_pp=100 * (r - ref), spy_return=spy, qqq_return=qqq,
                             max_drawdown=dd if pd.notna(peak) or name == "whole_sample" else np.nan,
                             reference_drawdown=ref_dd if pd.notna(peak) or name == "whole_sample" else np.nan))
    return pd.DataFrame(rows)
