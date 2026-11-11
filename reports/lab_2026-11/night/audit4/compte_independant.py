"""Compte H23 indépendant, lots explicites et quantités ; aucun import du projet.

Les entrées proviennent exclusivement de recalcul_independant.py. Les mesures
secondaires soustraient les produits/gains réalisés sans financer aucun ordre.
"""
import garde
from pathlib import Path
import json
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent

def account(source, exits, buy_fee=1e-4, sell_fee=1e-4):
    lots, cash, equities, orders, sales = {}, 1., [], [], []
    removed_gain = removed_product = 0.
    count_doubt = 0
    dates = source.index
    last_dates = {}
    for name in source['members'].columns:
        valid = source['open'][name].notna() | source['close'][name].notna()
        last_dates[name] = dates[valid][-1] if valid.any() else dates[0] - pd.Timedelta(days=1)

    def dispose(name, date, price, fee, kind):
        nonlocal cash, removed_gain, removed_product
        lot = lots.pop(name)
        before_fee = lot['basis'] * (1 + exits[name]) if kind == 'sortie' else lot['qty'] * price
        proceeds = before_fee * (1 - fee)
        gain_removed = max(before_fee - lot['basis'], 0.) * (1 - fee) if lot['touched'] else 0.
        cash += proceeds
        removed_gain += gain_removed
        removed_product += proceeds if lot['doubt'] else 0.
        sales.append(dict(date=date, security_id=name, kind=kind, proceeds=proceeds,
                          touched=lot['touched'], doubtful=lot['doubt'], gain_removed=gain_removed,
                          delay=int(dates.get_loc(date) - lot['bought_pos'])))

    for pos, date in enumerate(dates):
        today = source.loc[date]
        for name, lot in list(lots.items()):
            lot['touched'] |= bool(today['alert'][name])
            if today['doubtful'][name] and not lot['doubt']:
                lot['doubt'] = True
                count_doubt += 1
            opening = today['open'][name]
            if np.isfinite(opening):
                dispose(name, date, opening, sell_fee, 'ouverture')
            elif date > last_dates[name] and np.isfinite(exits[name]):
                dispose(name, date, None, 0., 'sortie')
        budget = cash + sum(lot['basis'] for lot in lots.values())
        # Figer les montants avant de créditer les ventes du soir.
        choices = [name for name in today['members'].index
                   if today['members'][name] and name not in lots and np.isfinite(today['close'][name])]
        spend = min(budget / 10, cash / len(choices)) if choices and pos + 1 < len(dates) else 0.
        for name in list(lots):
            if np.isfinite(today['close'][name]):
                dispose(name, date, today['close'][name], sell_fee, 'cloture')
        capital = cash + sum(lot['basis'] for lot in lots.values())
        equities.append((capital, capital - removed_gain, capital - removed_product))
        if spend > 0:
            for name in choices:
                cash -= spend
                basis = spend / (1 + buy_fee)
                qty = basis / today['close'][name]
                lots[name] = dict(qty=qty, basis=basis, touched=bool(today['alert'][name]), doubt=False, bought_pos=pos)
                orders.append((date, name, spend, qty))
    eq = pd.DataFrame(equities, index=dates, columns=['principal', 'prudent', 'nuits_douteuses_perdues'])
    capital = 10000 * eq.iloc[-1] / eq.loc[:'2018-01-01'].iloc[-1]
    return capital.to_dict(), eq, orders, sales, count_doubt

def main():
    source = pd.read_parquet(OUT / 'entrees_compte_h23.parquet')
    assert source.index.max() <= pd.Timestamp('2024-12-31')
    securities = pd.read_parquet(ROOT / 'data/universe_clean/securities_dev.parquet').set_index('security_id')
    exits = securities.exit_return_base.where(~securities.alive_at_end)
    capitals, eq, orders, sales, count = account(source, exits)
    order_rows = pd.DataFrame(orders, columns=['date', 'security_id', 'montant', 'quantite'])
    sale_rows = pd.DataFrame(sales)
    order_rows.to_csv(OUT / 'ordres_h23_independants.csv', index=False)
    sale_rows.to_csv(OUT / 'ventes_h23_independantes.csv', index=False)
    eq.to_csv(OUT / 'equity_h23_independante.csv')
    published = json.loads((ROOT / 'reports/lab_2026-11/night/summary_causal2.json').read_text())['hypotheses']['H23']['portefeuille_top10']
    result = dict(capital=capitals, lots_douteux=count, achats=len(orders), ventes=len(sales),
                  ventes_touchees=int(sale_rows.touched.sum()), ventes_douteuses=int(sale_rows.doubtful.sum()),
                  ventes_par_type=sale_rows.kind.value_counts().to_dict(),
                  ventes_marche_differees=int((sale_rows.kind.ne('sortie') & sale_rows.delay.gt(1)).sum()),
                  equity_ecart_prudent_max=float((eq.principal - eq.prudent).abs().max()),
                  publie=dict(principal=published['nuit_seule']['central']['capital_final'],
                              prudent=published['nuit_seule_prudente']['capital_final'],
                              nuits_douteuses_perdues=published['nuit_seule_si_ces_nuits_perdent_tout']))
    result['ecarts_USD'] = {k: capitals[k] - result['publie'][k] for k in capitals}
    (OUT / 'compte.json').write_text(json.dumps(result, indent=2, ensure_ascii=False))
    print(json.dumps(result, indent=2, ensure_ascii=False))

if __name__ == '__main__':
    main()
