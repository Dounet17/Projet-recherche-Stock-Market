"""Départage indépendant des 286 ambiguïtés depuis les lots locaux, sans API."""
from pathlib import Path
import json
import pandas as pd
import pyarrow.dataset as ds

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent
a = pd.read_parquet(ROOT/'data/night/auction_prices.parquet')
assert a.date.max() <= pd.Timestamp('2024-12-31')
ambiguous = a[a.n_matched > 1]
sec = pd.read_parquet(ROOT/'data/universe_clean/securities_dev.parquet').set_index('security_id')
candidates = []
for name in ambiguous.security_id.unique():
    row = sec.loc[name]
    for symbol in dict.fromkeys([row.symbol, *row.alias_symbols]):
        candidates.append({'security_id':name,'symbol':symbol,'own':symbol==row.symbol})
candidates = pd.DataFrame(candidates)
paths = sorted((ROOT/'data/night/auctions_raw').glob('batch_*.parquet'))
raw = ds.dataset([str(p) for p in paths]).to_table(filter=ds.field('symbol').isin(candidates.symbol.unique())).to_pandas()
assert raw.date.max() <= pd.Timestamp('2024-12-31')
table = candidates.merge(raw,on='symbol').merge(ambiguous[['security_id','date','bar_open','bar_close']],on=['security_id','date'])
table['distance'] = (table.close_price/table.bar_close-1).abs().fillna((table.open_price/table.bar_open-1).abs())
table['valid'] = ((table.close_price/table.bar_close-1).abs() <= .02) | (table.close_price.isna() & ((table.open_price/table.bar_open-1).abs() <= .02))
table = table[table.valid]
old = table.sort_values(['own'],ascending=False,kind='stable').drop_duplicates(['security_id','date'])
new = table.sort_values(['distance','own'],ascending=[True,False],kind='stable').drop_duplicates(['security_id','date'])
check = new.merge(ambiguous[['security_id','date','symbol']],on=['security_id','date'],suffixes=('_new','_stored'))
assert check.symbol_new.eq(check.symbol_stored).all()
compare = old[['security_id','date','symbol']].merge(new,on=['security_id','date'],suffixes=('_old','_new'))
table.to_csv(OUT/'auction_candidates.csv',index=False)
compare.to_csv(OUT/'auction_changes.csv',index=False)
report = {'ambiguous_sessions':len(ambiguous), 'by_security':ambiguous.groupby('security_id').size().to_dict(),
          'actually_changed':int(compare.symbol_old.ne(compare.symbol_new).sum()),
          'chosen_identical_to_file':True, 'selected_close_distance_max':float(new.distance.max()),
          'chosen_open_distance_max':float((new.open_price/new.bar_open-1).abs().max())}
(OUT/'auction_check.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
