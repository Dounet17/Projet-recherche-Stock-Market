"""Audit4 : reprises des sondes audit3 et contre-exemples supplémentaires.

Ces sondes importent le code audité ; elles ne servent pas au recalcul indépendant.
La trace lit les variables des achats, sans changer le code ni ses décisions.
"""
import garde
from pathlib import Path
import json
import sys
import types
import inspect
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'reports')]
stub = types.ModuleType('collect')
stub.ALPACA_DATA_URL = 'disabled'
def forbidden(*args, **kwargs):
    raise RuntimeError('API interdite')
stub._alpaca_get = forbidden
sys.modules['collect'] = stub
import night_study as ns
import night_data as nd
import run_night_study as launcher

def frame(values, columns=('A',)):
    return pd.DataFrame(values, index=pd.bdate_range('2024-01-02', periods=len(values)), columns=list(columns), dtype=float)

def curve(returns):
    return (1 + returns).cumprod().tolist()

def recorded(*args, **kwargs):
    orders = []
    lines, first = inspect.getsourcelines(ns.night_account)
    buy_line = first + next(i for i, line in enumerate(lines) if 'cash -= spend' in line)
    def trace(f, event, arg):
        if f.f_code is ns.night_account.__code__ and event == 'line' and f.f_lineno == buy_line:
            d = f.f_locals
            for j in np.flatnonzero(d['buyable']):
                orders.append(dict(t=int(d['t']), security_id=str(d['columns'][j]),
                                   spend=float(d['spend']), qty=float(d['spend'] / (1 + d['buy_cost']) / d['closes'][d['t'], j])))
        return trace
    sys.settrace(trace)
    try:
        book = ns.night_account(*args, **kwargs)
    finally:
        sys.settrace(None)
    return book, orders

def main():
    out = {}
    op = frame([[10, 10], [20, 10], [20, 20], [20, 20]], ('A', 'B'))
    cl = op.copy()
    mem = pd.DataFrame([[1, 0], [0, 1], [0, 0], [0, 0]], index=op.index, columns=op.columns, dtype=bool)
    flags = mem & False
    flags.iloc[1, 0] = True
    primary, orders = recorded(op, cl, mem, slots=1)
    flagged, orders_flagged = recorded(op, cl, mem, alert=flags, slots=1)
    doubted, orders_doubted = recorded(op, cl, mem, doubtful=flags, slots=1)
    out['B2'] = dict(primary=curve(primary.returns), prudent=curve(flagged.prudent),
                     orders=orders, same_orders=orders == orders_flagged,
                     same_primary=primary.returns.equals(flagged.returns),
                     same_doubtful_orders=orders == orders_doubted,
                     same_doubtful_primary=primary.returns.equals(doubted.returns))
    # Même sonde I6 que l'audit3, maintenant montants réellement lus dans le moteur.
    missing = float('nan')
    results = []
    for cash_slots in (1, 2):
        for price in (20., 30.):
            op = frame([[10, 10], [missing, 10], [20, 20]], ('A', 'B'))
            cl = frame([[10, 10], [price, 10], [20, 20]], ('A', 'B'))
            b, trace = recorded(op, cl, mem.iloc[:3], slots=cash_slots)
            results.append(dict(slots=cash_slots, close_A=price, orders=trace, equity=curve(b.returns)))
    out['I6'] = results
    held_wanted = mem.iloc[:3].copy()
    held_wanted.iloc[1, 0] = True
    _, held_orders = recorded(op, cl, held_wanted, slots=2)
    out['pas_rachat_titre_vendu_cloture'] = held_orders
    # Gain de sortie positive plafonné, frais conservés.
    op = frame([[10], [missing], [missing]])
    mm = pd.DataFrame(True, index=op.index, columns=op.columns)
    b = ns.night_account(op, op, mm, pd.Series({'A': .5}), mm, slots=1)
    out['I3'] = dict(primary=curve(b.returns), prudent=curve(b.prudent))
    # Le lot bloqué doit être compté malgré le changement de panier.
    op = frame([[10, 10], [missing, 10], [20, 10], [20, 10]], ('A', 'B'))
    mm = mem.copy()
    doubtful = mm & False
    doubtful.iloc[2, 0] = True
    b, trace = recorded(op, op, mm, doubtful=doubtful, slots=1)
    out['I2'] = dict(lots=b.doubtful_lots, primary=curve(b.returns), lost=curve(b.doubtful_lost), orders=trace)
    # Même lot à travers deux nuits douteuses : une seule unité dans le compteur.
    op2 = op.copy(); op2.iloc[2, 0] = missing
    doubtful.iloc[1:3, 0] = True
    b = ns.night_account(op2, op2, mm, doubtful=doubtful, slots=1)
    out['compteur_meme_lot_deux_nuits'] = b.doubtful_lots
    # Deux lots successifs du même titre : deux unités.
    op3 = frame([[10], [10], [10], [10]])
    mm3 = pd.DataFrame([[True], [True], [False], [False]], index=op3.index, columns=op3.columns)
    dd3 = pd.DataFrame([[False], [True], [True], [False]], index=op3.index, columns=op3.columns)
    out['compteur_deux_lots'] = ns.night_account(op3, op3, mm3, doubtful=dd3).doubtful_lots
    # Pas de prix d'achat => aucun lot, même si le panier le demandait.
    op4 = frame([[missing], [10], [10]])
    mm4 = pd.DataFrame([[True], [False], [False]], index=op4.index, columns=op4.columns)
    out['compteur_achat_non_execute'] = ns.night_account(op4, op4, mm4, doubtful=~mm4).doubtful_lots
    good = {'tout': {'t': 3.}, 'jusqu_a_2019': {'moyenne_pb': 1.}, '2020_2024': {'moyenne_pb': 1.}}
    book = {'panier_conserve': {'capital_final': 100}, 'nuit_seule': {'central': {'capital_final': 120}},
            'nuit_seule_prudente': {'capital_final': 110}, 'nuit_seule_si_ces_nuits_perdent_tout': 105,
            'nuits_a_ajustement_douteux': 0}
    out['I1'] = launcher.verdict(good, good, 4.1, 3.9, book)
    # Diagnostics variés, prix et passé identiques => scores et membres identiques.
    dates = pd.bdate_range('2024-01-02', periods=70)
    prices = pd.DataFrame(np.exp(np.random.default_rng(42).normal(0, .01, (70, 5)).cumsum(axis=0)) * 10,
                          index=dates, columns=list('ABCDE'))
    all_true = prices.notna()
    securities = pd.DataFrame({'security_type': ['common'] * 5}, index=prices.columns)
    # prepare ne lit ici que ces attributs.
    panel = types.SimpleNamespace(open=prices, close=prices, eligible=all_true, undetermined=~all_true,
                                  securities=securities)
    articles = pd.DataFrame({'id': pd.Series(dtype=int), 'available_at': pd.Series(dtype='datetime64[ns, UTC]')})
    links = pd.DataFrame({'id': pd.Series(dtype=int), 'security_id': pd.Series(dtype=str), 'conflict': pd.Series(dtype=bool)})
    clocks = dates.tz_localize('UTC') + pd.Timedelta(hours=21)
    a = launcher.prepare(panel, articles, links, clocks)
    panel.undetermined = all_true
    z = launcher.prepare(panel, articles, links, clocks)
    out['B1'] = {key: dict(score_identique=a['scores'][key].equals(z['scores'][key]),
                           paniers_identiques=all(a['groups'][key][side].equals(z['groups'][key][side]) for side in a['groups'][key]))
                 for key in a['scores']}
    # Nouvelle sonde : prix de C manquant ou non au fixing, avec du cash immobilisé en A.
    alloc = []
    for missing_c in (False, True):
        op = frame([[10, 10, 10], [missing, 10, 10], [missing, 20, 10], [10, 20, 10]], ('A', 'B', 'C'))
        cl = op.copy()
        if missing_c:
            cl.iloc[1, 2] = missing
        mm = pd.DataFrame([[1, 0, 0], [0, 1, 1], [0, 0, 0], [0, 0, 0]], index=op.index, columns=op.columns, dtype=bool)
        b, trace = recorded(op, cl, mm, slots=2)
        alloc.append(dict(C_sans_cloture=missing_c, orders=trace, equity=curve(b.returns)))
    out['nouveau_allocation_selon_executions_futures'] = alloc
    # Un capital mesuré nul suivi d'une séance plate : 0 / 0 n'est pas un rendement.
    op = frame([[10], [20], [20], [20]])
    mm = pd.DataFrame([[True], [False], [False], [False]], index=op.index, columns=op.columns)
    dd = pd.DataFrame([[False], [True], [False], [False]], index=op.index, columns=op.columns)
    b = ns.night_account(op, op, mm, doubtful=dd, slots=1)
    out['nouveau_capital_nul'] = dict(lost_returns=b.doubtful_lost.tolist(), lost_curve=curve(b.doubtful_lost))
    # Après une perte totale mesurée, le compte de décision poursuit ses achats : la mesure peut redevenir positive.
    op = frame([[10, 10], [20, 10], [20, 20], [20, 20]], ('A', 'B'))
    b = ns.night_account(op, op, mem, doubtful=flags, slots=1)
    out['nouveau_capital_nul_puis_gain'] = dict(returns=b.doubtful_lost.tolist(), curve=curve(b.doubtful_lost),
                                               capital_via_performance=ns.performance(b.doubtful_lost, pd.Series(0., index=op.index), str(op.index[0].date()), str(op.index[-1].date()))['capital_final'])
    invalid_book = {**book, 'nuit_seule_si_ces_nuits_perdent_tout': out['nouveau_capital_nul_puis_gain']['capital_via_performance']}
    out['nouveau_verdict_accepte_capital_NaN'] = launcher.verdict(good, good, 4.1, 4.1, invalid_book)
    (OUT / 'sondes.json').write_text(json.dumps(out, indent=2, ensure_ascii=False))
    print(json.dumps(out, indent=2, ensure_ascii=False))

if __name__ == '__main__':
    main()
