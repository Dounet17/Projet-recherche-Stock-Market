"""Repérage des flags dépendant du lendemain, sans import du moteur."""
import json
from pathlib import Path
import pandas as pd
import pyarrow.dataset as ds
ROOT=Path(__file__).resolve().parents[4]
d=ds.dataset(ROOT/'data/universe_clean/prices_dev.parquet')
s=d.to_table(filter=ds.field('suspect_print')==True,columns=['security_id']).column('security_id').unique().to_pylist()
p=d.to_table(filter=ds.field('security_id').isin(s),columns=['security_id','ts_utc','ret_adj','suspect_print','close','volume']).to_pandas().sort_values(['security_id','ts_utc'])
p['date']=p.ts_utc.dt.tz_convert('America/New_York').dt.tz_localize(None).dt.normalize()
assert p.date.max()<=pd.Timestamp('2024-12-31')
p['next_ret']=p.groupby('security_id').ret_adj.shift(-1)
p['next_date']=p.groupby('security_id').date.shift(-1)
r=p.ret_adj;n=p.next_ret
forward=p.suspect_print & (((r>=1)&(n<=-.5))|((r<=-.5)&(n>=1))) & ~(r>=3) & ~(r<=-.9)
# Dernière séance globale de chaque mois, sans importer un calendrier de validation.
a=d.to_table(columns=['ts_utc']).column('ts_utc').unique().to_pandas()
a=pd.DatetimeIndex(a).tz_convert('America/New_York').tz_localize(None).normalize()
ends=pd.Series(a).groupby(a.to_period('M')).max()
selected=p[forward & p.date.isin(ends)].copy()
sec=pd.read_parquet(ROOT/'data/universe_clean/securities_dev.parquet').set_index('security_id')
selected['type']=selected.security_id.map(sec.security_type)
result={'forward_only_flags':int(forward.sum()),'forward_only_common_adr_flags':int((forward & p.security_id.map(sec.security_type).isin(['common','adr'])).sum()),'month_end_forward_flags':selected[['security_id','date','next_date','ret_adj','next_ret','close','volume','type']].astype(str).to_dict('records')}
(Path(__file__).parent/'suspects.json').write_text(json.dumps(result,indent=2,ensure_ascii=False))
print(json.dumps(result,indent=2,ensure_ascii=False))
