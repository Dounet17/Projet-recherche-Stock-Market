"""Compte H23 par lots et quantités, à partir des entrées reconstruites par audit3.

N'importe aucun module de l'étude. Contrôle complémentaire des montants et
des alertes rencontrées ; les paniers proviennent du recalcul indépendant.
"""
from pathlib import Path
import json
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent


def account(source, exits, prudent=False):
    lots, cash, equities, orders = {}, 1., [], []
    touched_sales = delayed_sales = delistings = 0
    date_index = source.index
    for pos, date in enumerate(date_index):
        today = source.loc[date]
        for name, lot in list(lots.items()):
            lot['touched'] |= bool(today['alert'][name])
            price = today['open'][name]
            if not np.isfinite(price):
                price = today['close'][name]
            if np.isfinite(price):
                proceeds = lot['qty'] * price
                if prudent and lot['touched']:
                    proceeds = min(proceeds, lot['basis'])
                    touched_sales += 1
                cash += proceeds * .9999
                delayed_sales += int(pos > lot['bought_pos'] + 1)
                del lots[name]
            elif not source.loc[date:, [('open', name), ('close', name)]].notna().any().any() and np.isfinite(exits[name]):
                proceeds = lot['basis'] * (1 + exits[name])
                if prudent and lot['touched']:
                    proceeds = min(proceeds, lot['basis'])
                    touched_sales += 1
                cash += proceeds
                delistings += 1
                del lots[name]
        equity = cash + sum(lot['basis'] for lot in lots.values())
        equities.append(equity)
        choices = [name for name in today['members'].index
                   if bool(today['members'][name]) and name not in lots and np.isfinite(today['close'][name])]
        if choices and pos + 1 < len(date_index):
            spend = min(equity / 10, cash / len(choices))
            for name in choices:
                cash -= spend
                price = today['close'][name]
                basis = spend / 1.0001
                lots[name] = dict(qty=basis / price, basis=basis, touched=bool(today['alert'][name]), bought_pos=pos)
                orders.append((date, name, spend, basis / price))
    series = pd.Series(equities, index=date_index)
    capital = 10000 * series.loc['2024-12-31'] / series.loc[:'2018-01-01'].iloc[-1]
    return {'capital_final': capital, 'ventes_touchees': touched_sales,
            'ventes_differees_au_dela_de_la_seance_suivante': delayed_sales, 'sorties_definitives': delistings}, series, orders


def main():
    source = pd.read_parquet(OUT / 'entrees_compte_h23.parquet')
    assert source.index.max() <= pd.Timestamp('2024-12-31')
    securities = pd.read_parquet(ROOT / 'data/universe_clean/securities_dev.parquet').set_index('security_id')
    exits = securities.exit_return_base.where(~securities.alive_at_end)
    primary, eq1, orders1 = account(source, exits)
    prudent, eq2, orders2 = account(source, exits, True)
    source_order = pd.DataFrame(orders1, columns=['date', 'security_id', 'montant_principal', 'quantite_principale'])
    source_order['montant_prudent'] = [order[2] for order in orders2]
    source_order['quantite_prudente'] = [order[3] for order in orders2]
    source_order.to_csv(OUT / 'ordres_h23_independants.csv', index=False)
    next_rows = source.index.get_indexer(source_order.date) + 1
    next_cols = source['open'].columns.get_indexer(source_order.security_id)
    next_opens = source['open'].to_numpy()[next_rows, next_cols]
    next_closes = source['close'].to_numpy()[next_rows, next_cols]
    sales = {'ventes_cloture_suivante_faute_ouverture': int((~np.isfinite(next_opens) & np.isfinite(next_closes)).sum()),
             'achats_sans_prix_le_lendemain': int((~np.isfinite(next_opens) & ~np.isfinite(next_closes)).sum())}
    (OUT / 'ventes_h23.json').write_text(json.dumps(sales, indent=2))
    pd.DataFrame({'principal': eq1, 'prudent': eq2}).to_csv(OUT / 'equity_h23_independante.csv')
    published = json.loads((ROOT / 'reports/lab_2026-11/night/summary_causal.json').read_text())['hypotheses']['H23']['portefeuille_top10']
    result = {'principal': primary, 'prudent': prudent,
              'montants_differents': int((source_order.montant_principal != source_order.montant_prudent).sum()),
              'ordres': len(source_order),
              'publie_principal': published['nuit_seule']['central']['capital_final'],
              'publie_prudent': published['nuit_seule_prudente']['capital_final']}
    (OUT / 'compte.json').write_text(json.dumps(result, indent=2, ensure_ascii=False))
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == '__main__':
    main()
