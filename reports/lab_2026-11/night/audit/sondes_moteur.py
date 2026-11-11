"""Contre-exemples synthétiques ; aucun fichier de cours lu."""
import sys,json
from pathlib import Path
import pandas as pd
import numpy as np
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'src'))
import night_study as ns

def frame(x): return pd.DataFrame(x,index=pd.bdate_range('2024-01-02',periods=len(x)),columns=['A','B'])
# A reste bloquée jusqu'à t=3 ; le moteur date son doublement t=1 et peut le réinvestir sur B à t=2.
o=frame([[10,10],[np.nan,10],[np.nan,10],[20,10]])
c=frame([[10,10],[np.nan,10],[np.nan,10],[20,10]])
m=frame([[1,0],[0,1],[0,1],[0,1]]).astype(bool)
r=ns.executed_night(o,c)
# Le détenteur de A ne peut la vendre t=1 car aucune clôture n'est disponible.
held=ns.buy_and_hold(ns.close_to_close(c),m,c.notna(),slots=1)
# Plus grosse ouverture neutralisée par la clôture : nouvelle hausse artificielle à l'ouverture.
# C0=10, jour suspect, reprise O=20 C=10 : neutralisation close-to-close ne fait rien,
# mais executed_night donne +100% à travers le jour suspect.
suspect_c=frame([[10,10],[np.nan,10],[10,10]])
suspect_o=frame([[10,10],[np.nan,10],[20,10]])
# Vérifier aussi le comportement de Newey-West sur une très courte série.
try:
    short=ns.mean_test(pd.Series([.01,.02,.03])); nw_error=None
except Exception as e: short=None; nw_error=repr(e)
result={'delayed_return_dated_t1':float(r.iloc[1,0]),
 'buy_and_hold_missing_sale_returns':held.tolist(),
 'gain_across_suspect_night':float(ns.executed_night(suspect_o,suspect_c).iloc[1,0]),
 'mean_test_three_observations':short,'mean_test_three_error':nw_error,
 'drawdown_first_loss':ns.performance(pd.Series([-.5,0.,0.],index=c.index[:3]),pd.Series(0.,index=c.index[:3]),c.index[0],c.index[2])['pire_chute']}
print(json.dumps(result,indent=2,ensure_ascii=False))
(Path(__file__).parent/'sondes.json').write_text(json.dumps(result,indent=2,ensure_ascii=False))
