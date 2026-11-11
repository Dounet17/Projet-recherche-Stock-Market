"""Audit indépendant, développement exclusivement ; aucun import du moteur audité.
Reproduit sa convention de fenêtre puis contrôle les achats, les sorties et la décomposition.
"""
import json
from pathlib import Path
import numpy as np
import pandas as pd
import pyarrow.dataset as ds

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent
START, END = pd.Timestamp('2018-01-02'), pd.Timestamp('2024-12-31')
listing = pd.read_csv(ROOT/'reports/lab_2026-11/night/baskets_top10.csv')
listing = listing[listing.hypothese.eq('H23')]
ids = sorted(set(listing.security_id) | {'TSLA#0'})
securities = pd.read_parquet(ROOT/'data/universe_clean/securities_dev.parquet').set_index('security_id')
source = ds.dataset(ROOT/'data/universe_clean/prices_dev.parquet')
# Les seuls fichiers de prix lus sont explicitement les fichiers dev.
all_dates = source.to_table(columns=['ts_utc']).column('ts_utc').unique().to_pandas()
dates = pd.DatetimeIndex(all_dates).tz_convert('America/New_York').tz_localize(None).normalize().sort_values()
assert dates.max() <= END
p = source.to_table(filter=ds.field('security_id').isin(ids)).to_pandas()
p['date'] = p.ts_utc.dt.tz_convert('America/New_York').dt.tz_localize(None).dt.normalize()
assert p.date.max() <= END

def matrix(field):
    return p.pivot(index='date', columns='security_id', values=field).reindex(index=dates, columns=ids)
raw_close = matrix('close')
traded = matrix('traded').fillna(False).astype(bool)
suspect = matrix('suspect_print').fillna(False).astype(bool)
valid = traded & ~suspect
factor = matrix('adj_close') / raw_close
c = matrix('adj_close').where(valid)
o = (matrix('open') * factor).where(valid & (matrix('open')/raw_close >= 1/3) & (matrix('open')/raw_close <= 3))
# Neutralisation indépendante : à la reprise d'un cours suspect, ne garder que les pertes.
neutralisations=[]
for name in ids:
    good = np.flatnonzero(c[name].notna().to_numpy())
    resumes = set()
    for t in np.flatnonzero(suspect[name].to_numpy()):
        k = np.searchsorted(good,t,side='right')
        if 0 < k < len(good): resumes.add((good[k-1],good[k]))
    scale = np.ones(len(dates))
    for prev, nxt in sorted(resumes):
        scale[nxt] = min(1.,c[name].iloc[prev]/c[name].iloc[nxt])
        if scale[nxt] != 1: neutralisations.append({'id':name,'date':str(dates[nxt].date()),'scale':scale[nxt]})
    scale=np.cumprod(scale)
    c[name] *= scale
    o[name] *= scale
# Le facteur inclut la neutralisation, exactement comme les prix chargés du moteur.
factor = c/raw_close
au = pd.read_parquet(ROOT/'data/night/auction_prices.parquet',filters=[('security_id','in',ids)])
assert au.date.max() <= END
au=au[au.matched]
for side in ['open','close']:
    a=au.pivot(index='date',columns='security_id',values=side+'_price').reindex(index=dates,columns=ids)
    ok=(a/raw_close>=1/3)&(a/raw_close<=3)&factor.notna()
    target=o if side=='open' else c
    target[:]=target.where(~ok,a*factor)
# Chaque achat reçoit explicitement son premier prix suivant, pas de bfill partagé avec le moteur.
exit_returns=securities.exit_return_base.copy()
exit_returns[securities.alive_at_end]=np.nan
r=pd.DataFrame(np.nan,index=dates,columns=ids)
delay=pd.DataFrame(0,index=dates,columns=ids)
for name in ids:
    ov,cv=o[name].to_numpy(),c[name].to_numpy()
    for t in range(1,len(dates)):
        if not np.isfinite(cv[t-1]): continue
        sale=np.nan
        for u in range(t,len(dates)):
            if np.isfinite(ov[u]): sale=ov[u]; break
            if np.isfinite(cv[u]): sale=cv[u]; break
        if np.isfinite(sale):
            r.loc[dates[t],name]=sale/cv[t-1]-1
            delay.loc[dates[t],name]=u-t
        else: r.loc[dates[t],name]=exit_returns[name]
window=(dates>=START)&(dates<=END)
cost=1e-4
members=pd.DataFrame(False,index=dates,columns=ids)
for row in listing.itertuples():
    members.loc[dates.to_period('M')==pd.Period(row.mois),row.security_id]=True
held=members.shift(1,fill_value=False)
net=(1+r)*(1-cost)/(1+cost)-1
h23_daily=net.where(held).sum(axis=1)/10
night=10000*np.prod(1+net.loc[window,'TSLA#0'].fillna(0))
conserved=10000*c.loc[END,'TSLA#0']/c.loc[dates[dates<START][-1],'TSLA#0']
h23=10000*np.prod(1+h23_daily.loc[window])
# Contrôle algébrique : nuit x jour = clôture/clôture (prix d'exécution).
n=o/c.shift(1); d=c/o
error=(n*d-c/c.shift(1)).abs().max().max()
# Ces dates sont exactement celles où une vente ultérieure finance potentiellement un autre achat.
blocked=[]
for t,name in zip(*np.where((held & (delay>0)).to_numpy())):
    if START<=dates[t]<=END: blocked.append({'id':ids[name],'return_date':str(dates[t].date()),'sessions_delay':int(delay.iloc[t,name]),'return':r.iloc[t,name]})
missing_close=[]
for t,name in zip(*np.where((members & c.isna()).to_numpy())):
    if START<=dates[t]<=END: missing_close.append({'id':ids[name],'date':str(dates[t].date()),'suspect':bool(suspect.iloc[t,name])})
report={'window':{'start':str(START.date()),'end':str(END.date()),'sessions':int(window.sum()),'convention':'rendements datés de la séance, investissement et poids issus du préchauffage'},
        'capital':{'TSLA_nuit':night,'TSLA_conserve':conserved,'H23_nuit':h23},
        'published':{'TSLA_nuit':77328,'TSLA_conserve':194528,'H23_nuit':25706},
        'relative_errors':{'TSLA_nuit':night/77328-1,'TSLA_conserve':conserved/194528-1,'H23_nuit':h23/25706-1},
        'decomposition_max_abs_error':float(error),'H23_delayed_sales':blocked,'H23_missing_purchase_close':missing_close,'neutralisations':neutralisations}
# Variante : initialisation du capital à la clôture immédiatement avant START et frais d'entrée du conservé.
report['TSLA_conserve_avec_frais_entree']=conserved/(1+cost)
h23_daily.rename('H23_nuit_net').loc[window].to_csv(OUT/'h23_daily_independent.csv')
(OUT/'recalcul.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
print(json.dumps(report,ensure_ascii=False,indent=2))
