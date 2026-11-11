"""Contre-exemples synthétiques ; imports du moteur réservés à ce fichier."""
import json
from pathlib import Path
import runpy
import sys
from types import SimpleNamespace

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT/'src'))
import night_study as ns
import auction
from universe_data import _neutralize

OUT = Path(__file__).resolve().parent
proofs = {}
dates = pd.bdate_range('2024-01-30', periods=5)
def frame(values):
    return pd.DataFrame(values, index=dates[:len(values)], columns=['A','B'])
def record(name, result, expected=None):
    values = result.to_numpy().tolist() if hasattr(result, 'to_numpy') else result
    proofs[name] = {'actual': values}
    if expected is not None:
        proofs[name]['expected'] = expected
        proofs[name]['matches'] = bool(np.allclose(values, expected, atol=1e-12))

o = frame([[10,10],[np.nan,10],[np.nan,10],[20,12],[20,12]])
c = frame([[10,10],[np.nan,10],[np.nan,12],[20,12],[20,12]])
m = frame([[1,0],[1,0],[0,1],[0,1],[0,1]]).astype(bool)
record('night_month_change_blocked',ns.night_account(o,c,m,slots=1),[0,0,0,1,0])
record('basket_month_change_blocked',ns.basket_account(c,m,slots=1),[0,0,0,1,0])
record('night_month_change_blocked_loss',ns.night_account(o.replace(20,5),c.replace(20,5),m,slots=1),[0,0,0,-.5,0])
record('basket_month_change_blocked_loss',ns.basket_account(c.replace(20,5),m,slots=1),[0,0,0,-.5,0])
record('night_truncated_unresolved',ns.night_account(o.iloc[:3],c.iloc[:3],m.iloc[:3],slots=1),[0,0,0])
record('basket_truncated_unresolved',ns.basket_account(c.iloc[:3],m.iloc[:3],slots=1),[0,0,0])

# Un rachat au soir de la reprise, quand le titre est toujours demandé, doit
# suivre sa vente ; capital placé une seule fois, et non doublé.
same = frame([[1,0]]*5).astype(bool)
o2=o.copy();o2.iloc[4,0]=30
record('night_repurchase_after_release',ns.night_account(o2,c,same,slots=1),[0,0,0,1,.5])
o3=frame([[10,10],[np.nan,11],[10,11]])
c3=frame([[10,10],[np.nan,10],[10,10]])
all3=c3.notna() | True
record('night_cash_slots',ns.night_account(o3,c3,all3,slots=2),[0,.05,.05])
record('night_cash_equal_free',ns.night_account(o3,c3,all3),[0,.05,.55*.1/1.05])
# Avec une seule action achetable, slots=2 garde une moitié en cash.
one=frame([[1,0]]*3).astype(bool)
prices=frame([[10,10],[11,10],[11,10]])
record('night_empty_slot',ns.night_account(prices,prices,one,slots=2),[0,.05,0])
record('night_equal_available',ns.night_account(prices,prices,one),[0,.1,0])
record('basket_empty_slot',ns.basket_account(prices,one,slots=2),[0,.05,0])
record('basket_equal_available',ns.basket_account(prices,one),[0,.1,0])

# Frais à l'achat relevés le lendemain pour la nuit ; achats finaux interdits.
flat=frame([[10,10]]*3)
record('night_equity_time',ns.night_account(flat,flat,one,slots=1,buy_cost=.01,sell_cost=.02),[0,.98/1.01-1,.98/1.01-1])
gone=frame([[10,10],[np.nan,10],[np.nan,10]])
ex=pd.Series({'A':-.4,'B':np.nan})
record('night_exit_no_sale_fee',ns.night_account(gone,gone,one,ex,slots=1,buy_cost=.01,sell_cost=.02),[0,.6/1.01-1,0])
record('basket_exit_no_sale_fee',ns.basket_account(gone,one,ex,slots=1,cost=.01),[1/1.01-1,-.4,0])
record('night_unknown_exit',ns.night_account(gone,gone,one,slots=1,buy_cost=.01,sell_cost=.02),[0,1/1.01-1,0])
record('basket_unknown_exit',ns.basket_account(gone,one,slots=1,cost=.01),[1/1.01-1,0,0])

suspect=frame([[0,0],[1,1],[0,0]]).astype(bool)
buy=frame([[1,1],[0,0],[0,0]]).astype(bool)
sus_o=frame([[10,10],[np.nan,np.nan],[20,5]])
sus_c=frame([[10,10],[np.nan,np.nan],[10,5]])
record('night_suspect_gain_loss',ns.night_account(sus_o,sus_c,buy,suspect=suspect,slots=2),[0,0,-.25])
record('executed_suspect_gain_loss',ns.executed_night(sus_o,sus_c,suspect=suspect).iloc[1], [0,-.5])

# Test de chaîne chargeur -> prix -> position, absent des 35 tests existants.
execution = runpy.run_path(str(ROOT/'reports/run_night_study.py'),run_name='audit2_probes')['execution_prices']
for closing in (5.,20.):
    for opening in ((5.,15.) if closing == 5 else (5.,15.,30.)):
        arr_c=np.array([[10.,10.],[np.nan,np.nan],[closing,closing]])
        arr_o=np.array([[10.,10.],[np.nan,np.nan],[opening,opening]])
        p={'close':arr_c,'open':arr_o,'high':arr_c.copy(),'low':arr_c.copy()}
        _neutralize(p,suspect.to_numpy())
        co,op=frame(p['close']),frame(p['open'])
        result=ns.night_account(op,co,buy,suspect=suspect,slots=2)
        executed=ns.executed_night(op,co,suspect=suspect).iloc[1]
        suffix=f'open_{opening}_close_{closing}'
        record('loader_plus_night_'+suffix,result,[0,0,min(opening/10-1,0)])
        record('loader_plus_executed_'+suffix,executed,[min(opening/10-1,0)]*2)
        data=SimpleNamespace(close=co,open=op,raw_close=frame([[10.,10.],[np.nan,np.nan],[closing,closing]]))
        au=pd.DataFrame({'security_id':['A','B'],'date':[dates[2]]*2,'matched':[True]*2,
                         'open_price':[opening]*2,'close_price':[closing]*2})
        ao,ac,*_=execution(data,au)
        record('loader_auction_night_'+suffix,ns.night_account(ao,ac,buy,suspect=suspect,slots=2),[0,0,min(opening/10-1,0)])

# Une identité économique ne se prouve pas par la seule clôture la plus proche.
date=dates[0]
au=pd.DataFrame({'symbol':['OWN','OLD'],'date':[date]*2,'open_price':[20.,10.], 'close_price':[10.,10.01]})
bars=pd.DataFrame({'security_id':['A'],'date':[date],'bar_open':[10.],'bar_close':[10.]})
candidates=pd.DataFrame({'security_id':['A','A'],'symbol':['OWN','OLD'],'own_symbol':[True,False]})
matched=auction.match_to_bars(au,bars,candidates)
record('closest_close_wrong_open',matched[['symbol','open_price','n_matched']].to_dict('records'))
au.close_price=[13,12];au.open_price=[13,12]
record('unmatched_documented_fallback',auction.match_to_bars(au,bars,candidates)[['symbol','matched']].to_dict('records'))

(OUT/'sondes.json').write_text(json.dumps(proofs,indent=2,ensure_ascii=False))
print(json.dumps(proofs,indent=2,ensure_ascii=False))
