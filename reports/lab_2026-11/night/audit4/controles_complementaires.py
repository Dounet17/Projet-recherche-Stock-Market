"""Contrôles de métadonnées, de l'exclusion too_short et des 286 départages."""
import garde
from pathlib import Path
import json
import pandas as pd
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent

def main():
    s = pd.read_parquet(ROOT / 'data/universe_clean/securities_dev.parquet')
    short = s[s.security_type.isin(['common', 'adr']) & s.too_short]
    p = pd.read_parquet(ROOT / 'data/universe_clean/prices_dev.parquet',
                        columns=['security_id', 'ts_utc', 'close', 'volume', 'traded'],
                        filters=[('security_id', 'in', list(short.security_id))])
    assert p.ts_utc.max().year <= 2024
    p = p.sort_values(['security_id', 'ts_utc'])
    p['dollars'] = (p.close * p.volume).where(p.traded, 0.)
    p['median'] = p.groupby('security_id').dollars.transform(lambda x: x.rolling(20, min_periods=10).median())
    p['eligible'] = p.traded & p.close.ge(5) & p['median'].ge(100e6)
    result = {'titres_common_adr_too_short': len(short), 'jours_admissibles_sans_too_short': int(p.eligible.sum()),
              'titres_admissibles': list(p.loc[p.eligible, 'security_id'].unique()),
              'max_traded_days': int(short.traded_days.max())}
    (OUT / 'too_short.json').write_text(json.dumps(result, indent=2))

    # Ces candidats locaux archivés lors de l'audit 2 n'incluent aucune validation.
    a = pd.read_csv(ROOT / 'reports/lab_2026-11/night/audit2/auction_candidates.csv', parse_dates=['date'])
    a['match'] = (a.close_price / a.bar_close - 1).abs().le(.02) | (a.close_price.isna() & (a.open_price / a.bar_open - 1).abs().le(.02))
    a['distance'] = (a.close_price / a.bar_close - 1).abs().fillna((a.open_price / a.bar_open - 1).abs()).where(a.match)
    a['open_distance'] = (a.open_price / a.bar_open - 1).abs().where(a.match)
    keys = ['security_id', 'date']
    chosen = a.sort_values(keys + ['match', 'distance', 'open_distance', 'own'],
                           ascending=[True, True, False, True, True, False]).drop_duplicates(keys)
    actual = pd.read_parquet(ROOT / 'data/night/auction_prices.parquet', columns=keys + ['symbol', 'matched', 'n_matched'])
    assert actual.date.max() <= pd.Timestamp('2024-12-31')
    merged = chosen.merge(actual, on=keys, suffixes=('_audit', '_stored'))
    result = {'candidats_relus': len(a), 'ambiguities_relues': len(merged),
              'symboles_differents': int((merged.symbol_audit != merged.symbol_stored).sum()),
              'all_actual_ambiguities': int((actual.n_matched > 1).sum())}
    (OUT / 'departage.json').write_text(json.dumps(result, indent=2))
    published = pd.read_csv(ROOT / 'reports/lab_2026-11/night/baskets_top10_causal2.csv')
    dry = pd.read_csv(OUT / 'dry_run/baskets_top10.csv')
    result['csv_dry_run_identique'] = published.equals(dry)
    bounds = {}
    for name, column in [('data/news/news_scored.parquet', 'available_at'),
                         ('data/calendar.parquet', 'date'), ('data/french/factors_data.parquet', 'date')]:
        parquet = pq.ParquetFile(ROOT / name)
        ix = parquet.schema.names.index(column)
        stats = [parquet.metadata.row_group(i).column(ix).statistics for i in range(parquet.metadata.num_row_groups)]
        bounds[name] = {'min': str(min(stat.min for stat in stats)), 'max': str(max(stat.max for stat in stats))}
    result['bornes_parquet'] = bounds
    (OUT / 'controles.json').write_text(json.dumps(result, indent=2))
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
