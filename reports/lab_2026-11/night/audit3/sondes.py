"""Contre-exemples synthétiques : indépendants du recalcul des données réelles."""
from pathlib import Path
import json
import sys
import types
import runpy
import tempfile
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'src'))
sys.path.insert(0, str(ROOT / 'reports'))

# auction importe collect : empêcher son chargement et donc tout accès implicite à .env.
collect_stub = types.ModuleType('collect')
collect_stub.ALPACA_DATA_URL = 'disabled'
def forbidden(*args, **kwargs):
    raise RuntimeError('API interdite dans cet audit')
collect_stub._alpaca_get = forbidden
sys.modules['collect'] = collect_stub

def guard(event, args):
    if event == 'open' and isinstance(args[0], (str, bytes)):
        path = str(args[0]).lower()
        if Path(path).name.startswith('.env') or 'holdout' in path or ('/data/' in path and ('2025' in path or '2026' in path)):
            raise RuntimeError('Source interdite : ' + path)
    if event in ('socket.connect', 'socket.getaddrinfo'):
        raise RuntimeError('Réseau interdit dans cet audit')
sys.addaudithook(guard)

import night_study as ns
import night_data as nd
import auction
import run_night_study as launcher


def frame(values, columns=('A',)):
    return pd.DataFrame(values, index=pd.bdate_range('2024-01-02', periods=len(values)), columns=list(columns), dtype=float)


def main():
    out = {}
    # Même panier, même passé de prix ; le flag du jour de vente est connu après sa clôture.
    # La fonction trace les achats via les montants déduits de la vente suivante.
    opens = frame([[10, 10], [20, 10], [20, 20], [20, 20]], ('A', 'B'))
    closes = frame([[10, 10], [20, 10], [20, 20], [20, 20]], ('A', 'B'))
    members = pd.DataFrame([[True, False], [False, True], [False, False], [False, False]], index=opens.index, columns=opens.columns)
    alert = pd.DataFrame(False, index=opens.index, columns=opens.columns)
    alert.iloc[1, 0] = True
    principal = ns.night_account(opens, closes, members, slots=1)
    prudent = ns.night_account(opens, closes, members, alert=alert, slots=1)
    out['montants_prudents_dependant_flag_futur'] = {
        'equity_principal': (1 + principal).cumprod().tolist(),
        'equity_prudent': (1 + prudent).cumprod().tolist(),
        'achat_B_principal': 2.0, 'achat_B_prudent': 1.0,
        'note': 'Le flag de la vente A le jour 1 change le montant de B acheté ce même soir.'}

    # La vente à la clôture change aussi le montant du nouvel ordre du même fixing.
    missing = float('nan')
    open_a = frame([[10, 10], [missing, 10], [20, 20]], ('A', 'B'))
    close_a = frame([[10, 10], [20, 10], [20, 20]], ('A', 'B'))
    close_b = close_a.copy()
    close_b.iloc[1, 0] = 30
    wanted = members.iloc[:3]
    ra = ns.night_account(open_a, close_a, wanted, slots=1)
    rb = ns.night_account(open_a, close_b, wanted, slots=1)
    out['montant_dependant_cloture_du_meme_fixing'] = {
        'vente_A_a_20_equity': (1 + ra).cumprod().tolist(),
        'vente_A_a_30_equity': (1 + rb).cumprod().tolist(),
        'achat_B_avec_cloture20': 2.0, 'achat_B_avec_cloture30': 3.0}

    # Une sortie positive n'est pas plafonnée dans la branche gone.
    op = frame([[10], [missing], [missing]])
    cl = op.copy()
    mem = pd.DataFrame(True, index=op.index, columns=op.columns)
    flags = pd.DataFrame(True, index=op.index, columns=op.columns)
    returns = ns.night_account(op, cl, mem, pd.Series({'A': .5}), flags, 1)
    out['sortie_positive_touchee_non_plafonnee'] = {
        'equity_observee': (1 + returns).cumprod().tolist(), 'equity_prudente_attendue': [1, 1, 1]}

    # La règle annoncée sous les deux mesures reçoit uniquement le seuil primaire.
    good = {'tout': {'t': 3.0}, 'jusqu_a_2019': {'moyenne_pb': 1.0}, '2020_2024': {'moyenne_pb': 1.0}}
    book = {'panier_conserve': {'capital_final': 100}, 'nuit_seule': {'central': {'capital_final': 120}},
            'nuit_seule_prudente': {'capital_final': 110}, 'nuit_seule_si_ces_nuits_perdent_tout': 105,
            'nuits_a_ajustement_douteux': 0}
    out['seuil_prudent_non_transmis'] = launcher.verdict(good, good, 4.1, book)

    # Le compteur ignore la position A bloquée car le panier précédent ne la demande plus.
    op = frame([[10, 10], [missing, 10], [20, 10], [20, 10]], ('A', 'B'))
    cl = frame([[10, 10], [missing, 10], [20, 10], [20, 10]], ('A', 'B'))
    undetermined = pd.DataFrame(False, index=op.index, columns=op.columns)
    undetermined.iloc[2, 0] = True
    panel = types.SimpleNamespace(open=op, close=cl, alert=undetermined & False, undetermined=undetermined)
    day = cl / op - 1
    summary = launcher.portfolios(members, 1, panel, day, None, pd.Series(0., index=op.index))
    out['ajustement_douteux_position_differee_oubliee'] = {
        'compteur': summary['nuits_a_ajustement_douteux'],
        'capital_normal': summary['nuit_seule']['central']['capital_final'],
        'capital_suppose_perte_totale': summary['nuit_seule_si_ces_nuits_perdent_tout']}

    # Le nouveau départage : ouverture en seconde clé, symbole propre pour les refusés.
    day = pd.Timestamp('2024-01-02')
    a = pd.DataFrame({'symbol': ['OWN', 'OLD'], 'date': day, 'open_price': [11., 10.], 'close_price': [10., 10.]})
    bars = pd.DataFrame({'security_id': ['X'], 'date': [day], 'bar_open': [10.], 'bar_close': [10.]})
    candidates = pd.DataFrame({'security_id': ['X', 'X'], 'symbol': ['OWN', 'OLD'], 'own_symbol': [True, False]})
    tied = auction.match_to_bars(a, bars, candidates).iloc[0]
    a.close_price = [13., 12.]
    refused = auction.match_to_bars(a, bars, candidates).iloc[0]
    out['departage_encheres'] = {'egalite_cloture': str(tied.symbol), 'tous_refuses': str(refused.symbol),
                                'refuse_matched': bool(refused.matched)}

    # Vérifier aussi le chargeur sur une hausse véritable marquée, aucun rabaissement.
    with tempfile.TemporaryDirectory() as temporary:
        folder = Path(temporary)
        dates = pd.bdate_range('2024-01-02', periods=21)
        raw = np.r_[np.full(20, 10.), 40.]
        pd.DataFrame({'security_id': 'X', 'ts_utc': dates.tz_localize('America/New_York').tz_convert('UTC'),
                      'open': raw, 'close': raw, 'volume': 20_000_000, 'adj_close': raw,
                      'ret_adj': np.r_[np.nan, np.zeros(19), 3.], 'traded': True,
                      'suspect_print': np.r_[np.zeros(20, dtype=bool), True]}).to_parquet(folder / 'p.parquet')
        pd.DataFrame({'security_id': ['X'], 'symbol': ['X'], 'security_type': ['common'], 'too_short': [False],
                      'alive_at_end': [True], 'exit_return_base': [np.nan], 'exit_return_optimistic': [np.nan],
                      'exit_return_pessimistic': [np.nan]}).to_parquet(folder / 's.parquet')
        pd.DataFrame({'security_id': 'X', 'date': dates, 'open_price': raw, 'close_price': raw,
                      'open_size': 10000, 'matched': True}).to_parquet(folder / 'a.parquet')
        panel = nd.load_panel(folder / 'p.parquet', folder / 's.parquet', folder / 'a.parquet', end='2024-12-31')
        out['chargeur_hausse_marquee_non_neutralisee'] = {
            'close': panel.close.X.iloc[-1], 'open': panel.open.X.iloc[-1],
            'eligible': bool(panel.eligible.X.iloc[-1]), 'douteux': bool(panel.undetermined.X.iloc[-1])}
    (OUT / 'sondes.json').write_text(json.dumps(out, indent=2, ensure_ascii=False))
    print(json.dumps(out, indent=2, ensure_ascii=False))


if __name__ == '__main__':
    main()
