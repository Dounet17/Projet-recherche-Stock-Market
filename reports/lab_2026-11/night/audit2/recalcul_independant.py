"""Deux comptes chronologiques indépendants, données 2016-2024 exclusivement.

Aucun import des sources du projet. Quantités d'actions ajustées et liquidités,
résolution des frais du panier par dichotomie. La fenêtre de rendement hérite
des comptes préchauffés depuis les premiers paniers (convention publiée).
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.dataset as ds

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent
COST = .0001
START, END = pd.Timestamp('2018-01-02'), pd.Timestamp('2024-12-31')


def inputs():
    basket = pd.read_csv(ROOT / 'reports/lab_2026-11/night/baskets_top10.csv')
    basket = basket[basket.hypothese.eq('H23')]
    names = sorted(basket.security_id.unique())
    source = ds.dataset(ROOT / 'data/universe_clean/prices_dev.parquet')
    stamps = source.to_table(columns=['ts_utc']).column(0).unique().to_pandas()
    dates = pd.DatetimeIndex(stamps).tz_convert('America/New_York').tz_localize(None).normalize().sort_values()
    assert dates.max() <= END
    p = source.to_table(columns=['security_id', 'ts_utc', 'open', 'close', 'adj_close', 'traded', 'suspect_print'],
                        filter=ds.field('security_id').isin(names)).to_pandas()
    p['date'] = p.ts_utc.dt.tz_convert('America/New_York').dt.tz_localize(None).dt.normalize()
    assert p.date.max() <= END
    def wide(field):
        return p.pivot(index='date', columns='security_id', values=field).reindex(index=dates, columns=names)
    raw = wide('close')
    bad = wide('suspect_print').fillna(False).astype(bool)
    traded = wide('traded').fillna(False).astype(bool)
    valid = traded & ~bad
    c = wide('adj_close').where(valid)
    raw_open = wide('open')
    o = (raw_open * wide('adj_close') / raw).where(valid & (raw_open / raw >= 1/3) & (raw_open / raw <= 3))
    neutralized = []
    cn, on, bn = c.to_numpy(copy=True), o.to_numpy(copy=True), bad.to_numpy()
    # Reconstruire le traitement des données, séparément du traitement par position.
    for j, name in enumerate(names):
        last = None
        crossed = False
        factor = 1.
        for i in range(len(dates)):
            crossed |= bool(bn[i, j])
            mark = cn[i, j]
            if np.isfinite(mark):
                if crossed and last is not None:
                    reduction = min(1., last / mark)
                    factor *= reduction
                    if reduction < 1:
                        neutralized.append({'id': name, 'date': str(dates[i].date()), 'scale': reduction})
                last, crossed = mark, False
            cn[i, j] *= factor
            on[i, j] *= factor
    c = pd.DataFrame(cn, index=dates, columns=names)
    o = pd.DataFrame(on, index=dates, columns=names)
    adjusted = c / raw
    a = pd.read_parquet(ROOT / 'data/night/auction_prices.parquet', filters=[('security_id', 'in', names)])
    assert a.date.max() <= END
    a = a[a.matched]
    for side, target in [('open', o), ('close', c)]:
        quotes = a.pivot(index='date', columns='security_id', values=side+'_price').reindex(index=dates, columns=names)
        usable = (quotes / raw >= 1/3) & (quotes / raw <= 3) & adjusted.notna()
        target[:] = target.where(~usable, quotes * adjusted)
    securities = pd.read_parquet(ROOT / 'data/universe_clean/securities_dev.parquet').set_index('security_id')
    exits = securities.loc[names, 'exit_return_base'].where(~securities.loc[names, 'alive_at_end'])
    choices = {month: set(group.security_id) for month, group in basket.groupby('mois')}
    return dates, names, o.to_numpy(), c.to_numpy(), bad.to_numpy(), exits.to_dict(), choices, neutralized


def night_book(dates, names, opens, closes, flags, exits, choices):
    cash, positions, curve, events = 10000., {}, [], []
    final_step = {}
    for j, name in enumerate(names):
        observed = [(2*i+k) for i in range(len(dates)) for k, arr in enumerate((opens, closes)) if np.isfinite(arr[i, j])]
        final_step[name] = max(observed, default=-1)
    for i, date in enumerate(dates):
        for k, prices in enumerate((opens[i], closes[i])):
            for j in list(positions):
                lot = positions[j]
                if np.isfinite(prices[j]):
                    sale = lot['units'] * prices[j]
                    if lot['suspect']:
                        sale = min(sale, lot['principal'])
                    cash += sale * (1-COST)
                    if i > lot['day']+1:
                        events.append({'kind': 'delayed', 'id': names[j], 'buy': str(dates[lot['day']].date()),
                                       'sale': str(date.date()), 'step': k})
                    del positions[j]
        for j in list(positions):
            lot, exit_r = positions[j], exits[names[j]]
            if final_step[names[j]] < 2*i and np.isfinite(exit_r):
                cash += lot['principal'] * (1+exit_r)
                events.append({'kind': 'exit', 'id': names[j], 'date': str(date.date()), 'return': exit_r})
                del positions[j]
        for j, lot in positions.items():
            lot['suspect'] |= bool(flags[i, j])
        equity = cash + sum(lot['principal'] for lot in positions.values())
        curve.append(equity)  # après ventes, avant achats, comme annoncé au protocole
        wanted = choices.get(str(date.to_period('M')), set())
        selected = [j for j, name in enumerate(names) if name in wanted and np.isfinite(closes[i, j]) and j not in positions]
        if selected and i+1 < len(dates):
            budget = min(equity / 10, cash / len(selected))
            for j in selected:
                principal = budget / (1+COST)
                cash -= budget
                positions[j] = {'units': principal/closes[i, j], 'principal': principal, 'suspect': False, 'day': i}
        assert cash >= -1e-7
    return np.array(curve), events


def basket_book(dates, names, closes, exits, choices):
    cash, quantities, marks, pending = 10000., np.zeros(len(names)), np.ones(len(names)), set()
    last = {j: max(np.flatnonzero(np.isfinite(closes[:, j])), default=-1) for j in range(len(names))}
    previous, curve, events = set(), [], []
    for i, date in enumerate(dates):
        valid = np.isfinite(closes[i])
        marks[valid] = closes[i, valid]
        for j in range(len(names)):
            if quantities[j] and i == last[j]+1 and np.isfinite(exits[names[j]]):
                cash += quantities[j] * marks[j] * (1+exits[names[j]])
                quantities[j] = 0
                pending.discard(j)
        for j in list(pending):
            if valid[j]:
                cash += quantities[j] * marks[j] * (1-COST)
                quantities[j] = 0
                pending.remove(j)
                events.append({'kind': 'delayed', 'id': names[j], 'date': str(date.date())})
        wanted = choices.get(str(date.to_period('M')), set())
        if wanted != previous:
            current = quantities * marks
            wealth = cash + current.sum()
            frozen = (~valid) & (quantities > 0)
            selected = np.array([name in wanted for name in names]) & valid
            target = current.copy()
            def candidate(scale):
                proposal = np.where(selected, wealth / 10 * scale, np.where(frozen, current, 0.))
                fees = COST * np.abs(proposal-current).sum()
                return proposal, wealth-proposal.sum()-fees
            target, remainder = candidate(1.)
            if remainder < 0:
                low, high = 0., 1.
                for _ in range(70):
                    middle = (low+high)/2
                    if candidate(middle)[1] >= 0:
                        low = middle
                    else:
                        high = middle
                target, remainder = candidate(low)
            cash = remainder
            quantities = target / marks
            pending = {j for j in range(len(names)) if frozen[j] and names[j] not in wanted}
            previous = wanted
        curve.append(cash + (quantities*marks).sum())
        assert cash >= -1e-7
    return np.array(curve), events


if __name__ == '__main__':
    dates, names, opens, closes, flags, exits, choices, neutralized = inputs()
    night, night_events = night_book(dates, names, opens, closes, flags, exits, choices)
    held, held_events = basket_book(dates, names, closes, exits, choices)
    before = np.flatnonzero(dates < START)[-1]
    end = np.flatnonzero(dates <= END)[-1]
    capital = {'night': 10000*night[end]/night[before], 'basket': 10000*held[end]/held[before]}
    report = {'capital': capital, 'published': {'night': 25987, 'basket': 21430},
              'relative_difference_pct': {'night': 100*(capital['night']/25987-1), 'basket': 100*(capital['basket']/21430-1)},
              'sessions': int(((dates >= START) & (dates <= END)).sum()), 'names': len(names),
              'night_events': night_events, 'basket_events': held_events, 'neutralizations': neutralized,
              'convention': 'comptes préchauffés 2016-2024, rendements datés 2018-2024 ; nuit relevée avant achats du soir'}
    pd.DataFrame({'date': dates, 'night_equity': night, 'basket_equity': held}).to_csv(OUT/'equity_independent.csv', index=False)
    (OUT/'recalcul.json').write_text(json.dumps(report, indent=2, ensure_ascii=False))
    print(json.dumps(report, indent=2, ensure_ascii=False))
