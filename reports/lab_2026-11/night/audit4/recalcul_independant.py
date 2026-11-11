"""Audit 4 : reconstruction autonome H23, sans import du code de l'étude.

Sources autorisées explicites, toutes de conception. Le JSON publié et le CSV
ne sont ouverts qu'après reconstruction des scores et des groupes.
"""
import garde
from pathlib import Path
import hashlib
import json
import numpy as np
import pandas as pd
from scipy.stats import t as student_t

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def test(series):
    x = series.dropna().to_numpy()
    n = len(x)
    mean = x.mean()
    residual = x - mean
    # Estimateur HAC de la variance de la somme, noyau de Bartlett, 5 retards.
    cov_sum = np.sum(residual ** 2)
    for k in range(1, 6):
        cov_sum += 2 * (1 - k / 6) * np.sum(residual[k:] * residual[:-k])
    stat = mean / (np.sqrt(cov_sum) / n)
    return dict(n=n, moyenne_pb=mean * 10000, t=stat,
                p=float(2 * student_t.sf(abs(stat), n - 1)))


def groups(score, eligibility):
    """Listes d'achats, appliquées au mois suivant la date de formation."""
    rows = []
    for period in dates.to_period('M').unique()[:-1]:
        formation = dates[dates.to_period('M') == period][-1]
        values = score.loc[formation, eligibility.loc[formation]].dropna()
        ranks = values.rank(method='average') / len(values)
        choices = {'haut': values.index[ranks > .8],
                   'bas': values.index[ranks <= .2],
                   'top10': sorted(values.index, key=lambda name: (-values[name], name))[:10]}
        for side, names in choices.items():
            rows.extend((str(period + 1), formation, side, name, values[name],
                         np.expm1(values[name])) for name in names)
    return pd.DataFrame(rows, columns=['mois', 'formation', 'groupe', 'security_id',
                                       'score_log', 'score_cumule'])


def memberships(table):
    out = {}
    for side in ['haut', 'bas', 'top10']:
        frame = pd.DataFrame(False, index=dates, columns=columns)
        for month, subset in table[table.groupe.eq(side)].groupby('mois'):
            frame.loc[dates.to_period('M') == pd.Period(month), subset.security_id] = True
        out[side] = frame
    return out


def series_for(gap, membership):
    legs = {}
    for side in ['haut', 'bas']:
        held = membership[side].shift(1, fill_value=False)
        legs[side] = gap.where(held).mean(axis=1)
    return legs['haut'] - legs['bas'], legs


def change_counts(a, b):
    out = {}
    for side in ['haut', 'bas', 'top10']:
        added = b[side] & ~a[side]
        removed = a[side] & ~b[side]
        out[side] = {'ajouts_seances_titres': int(added.to_numpy().sum()),
                     'retraits_seances_titres': int(removed.to_numpy().sum()),
                     'difference_symetrique': int((added | removed).to_numpy().sum())}
    return out


def main():
    global dates, columns
    paths = {key: ROOT / value for key, value in {
        'prices': 'data/universe_clean/prices_dev.parquet',
        'securities': 'data/universe_clean/securities_dev.parquet',
        'auctions': 'data/night/auction_prices.parquet'}.items()}
    hashes = {key: digest(path) for key, path in paths.items()}
    securities = pd.read_parquet(paths['securities'])
    securities = securities[securities.security_type.isin(['common', 'adr']) & ~securities.too_short]
    columns = pd.Index(sorted(securities.security_id), name='security_id')
    prices = pd.read_parquet(paths['prices'], columns=['security_id', 'ts_utc', 'open', 'close',
                              'volume', 'adj_close', 'ret_adj', 'traded', 'suspect_print'])
    dates = pd.DatetimeIndex(sorted(prices.ts_utc.unique())).tz_convert('America/New_York').tz_localize(None).normalize()
    dates.name = 'date'
    assert dates.min() >= pd.Timestamp('2016-01-01') and dates.max() <= pd.Timestamp('2024-12-31')
    prices = prices[prices.security_id.isin(columns)].copy()
    prices['date'] = prices.ts_utc.dt.tz_convert('America/New_York').dt.tz_localize(None).dt.normalize()
    assert not prices.duplicated(['date', 'security_id']).any()
    def wide(name):
        return prices.pivot(index='date', columns='security_id', values=name).reindex(index=dates, columns=columns)
    traded = wide('traded').eq(True)
    alert = wide('suspect_print').eq(True)
    raw_close = wide('close').where(traded)
    factor = wide('adj_close') / raw_close
    raw_return = raw_close.div(raw_close.ffill().shift(1)).sub(1)
    doubtful = alert & raw_return.sub(wide('ret_adj')).abs().gt(.5)
    raw_open = wide('open')
    ratio = raw_open / raw_close
    open_ = raw_open.mul(factor).where(traded & ratio.ge(1 / 3) & ratio.le(3))
    close = raw_close * factor
    dollars = wide('close').mul(wide('volume')).where(traded, 0.0).where(wide('traded').notna())
    liquidity = dollars.rolling(20, min_periods=10).median()
    eligible = traded & raw_close.ge(5) & liquidity.ge(100e6)
    del prices, raw_open, ratio
    auctions = pd.read_parquet(paths['auctions'], columns=['security_id', 'date', 'matched', 'open_price', 'close_price'])
    assert auctions.date.max() <= pd.Timestamp('2024-12-31')
    auctions = auctions[auctions.matched & auctions.security_id.isin(columns)]
    for side, matrix in [('open', open_), ('close', close)]:
        price = auctions.pivot(index='date', columns='security_id', values=side + '_price').reindex(index=dates, columns=columns)
        valid = price.gt(0) & np.isfinite(price) & np.isfinite(factor)
        matrix[valid] = (price * factor)[valid]
    del auctions, price, valid, factor
    night_unmasked = open_ / close.shift(1) - 1
    night = night_unmasked.mask(doubtful)
    day = close / open_ - 1
    # Produit des rendements bruts ; passage en log pour comparer aussi à la représentation publiée.
    score = np.log1p(night_unmasked).rolling(20, min_periods=15).sum()
    # Une deuxième implémentation explicite du produit sur les seules dates de formation.
    product_errors = []
    for formation in pd.Series(dates, index=dates).groupby(dates.to_period('M')).last():
        history = night_unmasked.loc[:formation].tail(20)
        direct = (1 + history).prod().where(history.count() >= 15) - 1
        delta = (np.expm1(score.loc[formation]) - direct).abs()
        product_errors.append(float(delta.max()))
    listing = groups(score, eligible)
    listing.to_csv(OUT / 'groupes_h23_independants.csv', index=False)
    membership = memberships(listing)
    gap = night - day
    prudent_gap = gap.mask(alert | alert.shift(1, fill_value=False))
    spread, legs = series_for(gap, membership)
    prudent, prudent_legs = series_for(prudent_gap, membership)
    daily = pd.DataFrame({'ecart_principal': spread, 'ecart_prudent': prudent,
                          'haut_principal': legs['haut'], 'bas_principal': legs['bas'],
                          'haut_prudent': prudent_legs['haut'], 'bas_prudent': prudent_legs['bas']})
    daily.to_csv(OUT / 'h23_quotidien_independant.csv', index_label='date')
    formation_rows = dates[~dates.to_period('M').duplicated(keep='last')]
    pd.concat({'score_log': score.loc[formation_rows].stack(),
               'admissible': eligible.loc[formation_rows].stack(),
               'mediane_montant_20': liquidity.loc[formation_rows].stack()}, axis=1).to_parquet(OUT / 'formations_h23.parquet')
    old_score = np.log1p(night).rolling(20, min_periods=15).sum()
    old_members = memberships(groups(old_score, eligible))
    old_unmasked_spread, _ = series_for(night_unmasked - day, old_members)
    old_spread, _ = series_for(gap, old_members)
    strict = traded & raw_close.ge(5) & dollars.rolling(20, min_periods=20).median().ge(100e6)
    strict_members = memberships(groups(score, strict))
    strict_spread, _ = series_for(gap, strict_members)
    excluded = []
    for side in ['haut', 'bas']:
        held = membership[side].shift(1, fill_value=False)
        affected = held & (alert | alert.shift(1, fill_value=False)) & gap.notna()
        for i, j in zip(*np.where(affected)):
            excluded.append({'groupe': side, 'date': str(dates[i].date()), 'security_id': columns[j],
                             'ecart_pb': float(gap.iloc[i, j] * 10000)})
    pd.DataFrame(excluded).to_csv(OUT / 'observations_prudentes_retirees.csv', index=False)
    # Comparaisons finales seulement : aucune liste publiée n'a alimenté le calcul.
    published = json.loads((ROOT / 'reports/lab_2026-11/night/summary_causal2.json').read_text())
    published_h23 = published['hypotheses']['H23']
    baskets = pd.read_csv(ROOT / 'reports/lab_2026-11/night/baskets_top10_causal2.csv')
    actual = set(listing.loc[listing.groupe.eq('top10'), ['mois', 'security_id']].itertuples(index=False, name=None))
    expected = set(baskets.loc[baskets.hypothese.eq('H23'), ['mois', 'security_id']].itertuples(index=False, name=None))
    result = {'hashes': hashes, 'dates': [str(dates.min().date()), str(dates.max().date())],
              'seances': len(dates), 'titres': len(columns),
              'score_ecart_max_produit_direct': max(product_errors),
              'admissibilite': {'seances_titres': int(eligible.to_numpy().sum()),
                  'alerte': int((eligible & alert).to_numpy().sum()),
                  'ajustement_douteux': int((eligible & doubtful).to_numpy().sum()),
                  'douteux_total': int(doubtful.to_numpy().sum())},
              'principal': test(spread), 'prudent': test(prudent),
              'haut_principal': test(legs['haut']), 'haut_prudent': test(prudent_legs['haut']),
              'moities': {name: {'principal': test(spread.loc[a:b]), 'prudent': test(prudent.loc[a:b])}
                         for name, a, b in [('avant2020', '2016', '2019-12-31'), ('depuis2020', '2020', '2024-12-31')]},
              'paniers': {'lignes': len(actual), 'mois': listing[listing.groupe.eq('top10')].mois.nunique(),
                         'absentes': sorted(expected - actual), 'supplementaires': sorted(actual - expected)},
              'observations_prudentes_retirees': excluded,
              'effet_masque': {'changements': change_counts(old_members, membership),
                  'ancien_score_mesure_non_masquee': test(old_unmasked_spread),
                  'ancien_score_masque': test(old_spread)},
              'mediane_20_exigeant_20': {'admissibilite_differente': int((strict ^ eligible).to_numpy().sum()),
                  'changements': change_counts(membership, strict_members), 'test': test(strict_spread)},
              'published': {'principal': published_h23['ecart_haut_moins_bas']['tout'],
                            'prudent': published_h23['ecart_mesure_prudente']['tout']}}
    for key in ['principal', 'prudent']:
        result[key]['ecart_relatif_moyenne_pct'] = 100 * (result[key]['moyenne_pb'] / result['published'][key]['moyenne_pb'] - 1)
        result[key]['ecart_relatif_t_pct'] = 100 * (result[key]['t'] / result['published'][key]['t'] - 1)
    (OUT / 'recalcul.json').write_text(json.dumps(result, indent=2, ensure_ascii=False))
    pd.concat({'open': open_.loc[:, membership['top10'].any()], 'close': close.loc[:, membership['top10'].any()],
               'members': membership['top10'].loc[:, membership['top10'].any()],
               'alert': alert.loc[:, membership['top10'].any()],
               'doubtful': doubtful.loc[:, membership['top10'].any()]}, axis=1).to_parquet(OUT / 'entrees_compte_h23.parquet')
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
