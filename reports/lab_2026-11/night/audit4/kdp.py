"""Décomposition locale KDP juillet 2018, sans import d'un module du projet.

103,75 USD est contrôlé dans les facteurs et les news locales de 2018,
sans consulter de communiqué externe ni une API.
"""
import garde
from pathlib import Path
import json
import gzip
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent

def main():
    bars = pd.read_parquet(ROOT / 'data/universe_clean/prices_dev.parquet', filters=[('security_id', '==', 'KDP#0')])
    bars['date'] = bars.ts_utc.dt.tz_convert('America/New_York').dt.tz_localize(None).dt.normalize()
    assert bars.date.max() <= pd.Timestamp('2024-12-31')
    bars = bars.set_index('date').sort_index()
    factor = bars.adj_close / bars.close
    bars['factor'] = factor
    bars['factor_ratio'] = factor / factor.shift(1)
    auctions = pd.read_parquet(ROOT / 'data/night/auction_prices.parquet', filters=[('security_id', '==', 'KDP#0')])
    assert auctions.date.max() <= pd.Timestamp('2024-12-31')
    auctions = auctions.set_index('date')
    prices = bars[['open', 'close']].copy()
    for side in ('open', 'close'):
        replacements = auctions.loc[auctions.matched & auctions[side + '_price'].gt(0), side + '_price']
        prices.loc[replacements.index, side] = replacements
    bars['execution_open'] = prices.open
    bars['execution_close'] = prices.close
    bars['night_raw'] = prices.open / prices.close.shift(1) - 1
    bars['night_adjusted'] = prices.open * factor / (prices.close * factor).shift(1) - 1
    bars['implied_dividend'] = prices.close.shift(1) * (1 - 1 / bars.factor_ratio)
    around = bars.loc['2018-06-29':'2018-07-31']
    around.to_csv(OUT / 'kdp_juillet2018.csv')
    date = pd.Timestamp('2018-07-10')
    previous = prices.close.loc[:date].iloc[-2]
    opening = prices.open.loc[date]
    row = bars.loc[date]
    # Sensibilité économique : argent récupéré / capital réellement investi.
    economic_return = (opening + 103.75) / previous - 1
    history = bars.night_adjusted.loc[:'2018-07-31'].tail(20)
    economic_history = history.copy()
    economic_history.loc[date] = economic_return
    formations = pd.read_parquet(OUT / 'formations_h23.parquet').loc['2018-07-31']
    values = formations.loc[formations.admissible, 'score_log'].dropna()
    ranking = values.rank(ascending=False, method='min')
    corrected_score = np.log1p(economic_history).sum()
    adjusted_values = values.copy()
    adjusted_values.loc['KDP#0'] = corrected_score
    no_mask = set(values.sort_index().sort_values(ascending=False, kind='mergesort').head(10).index)
    corrected = set(adjusted_values.sort_index().sort_values(ascending=False, kind='mergesort').head(10).index)
    masked_score = np.log1p(history.drop(date)).sum()
    result = dict(date=str(date.date()), old_symbol=str(auctions.loc['2018-07-09', 'symbol']),
                  new_symbol=str(auctions.loc[date, 'symbol']), previous_raw_close=previous,
                  raw_auction_open=opening, factor_previous=float(factor.loc['2018-07-09']),
                  factor_ex_date=float(factor.loc[date]), factor_ratio=float(row.factor_ratio),
                  implied_dividend=float(row.implied_dividend),
                  dividend_hypothesis=103.75, night_adjusted=float(row.night_adjusted),
                  night_raw=float(row.night_raw), economic_night=float(economic_return),
                  score_KDP=float(np.expm1(values.loc['KDP#0'])), rank_KDP=int(ranking.loc['KDP#0']),
                  score_EDU=float(np.expm1(values.loc['EDU#0'])), rank_EDU=int(ranking.loc['EDU#0']),
                  score_KDP_without_night=float(np.expm1(masked_score)),
                  score_KDP_economic=float(np.expm1(corrected_score)),
                  rank_KDP_economic=int(adjusted_values.rank(ascending=False).loc['KDP#0']),
                  counterfactual_top10_added=sorted(corrected - no_mask),
                  counterfactual_top10_removed=sorted(no_mask - corrected),
                  alert=bool(row.suspect_print),
                  undetermined=bool(row.suspect_print and abs(bars.close.pct_change().loc[date] - row.ret_adj) > .5))
    # Le fichier d'opérations autorisé contient-il une attestation indépendante en 2018 ?
    symbols = ('symbol', 'old_symbol', 'new_symbol', 'acquirer_symbol', 'acquiree_symbol', 'source_symbol')
    filters = [[(field, 'in', ['KDP', 'DPS']), (date_field, '>=', '2018-01-01'), (date_field, '<=', '2018-12-31')]
               for field in symbols for date_field in ('ex_date', 'effective_date')]
    actions = pd.read_parquet(ROOT / 'data/universe/corporate_actions_dev.parquet', filters=filters)
    result['operations_KDP_DPS_2018_archivees'] = len(actions)
    archived = []
    for month in ('01', '06', '07'):
        with gzip.open(ROOT / f'data/news/news_2018-{month}.jsonl.gz', 'rt') as stream:
            for line in stream:
                article = json.loads(line)
                if article['id'] in (11092548, 11938860, 11996821):
                    archived.append({key: article.get(key) for key in ('id', 'created_at', 'url', 'headline', 'symbols')})
    result['annonces_archivees_2018'] = archived
    (OUT / 'kdp.json').write_text(json.dumps(result, ensure_ascii=False, indent=2))
    print(json.dumps(result, ensure_ascii=False, indent=2))

if __name__ == '__main__':
    main()
