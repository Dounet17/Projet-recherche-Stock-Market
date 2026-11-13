"""Sondes synthétiques de l'audit 5, sans données réelles ni modification de production."""
import importlib.util
import json
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "src"))
import night_study as ns

spec = importlib.util.spec_from_file_location("night_tests", ROOT / "tests/test_night_study.py")
fixture = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fixture)
import night_data as nd

def f(values):
    return pd.DataFrame(values, index=pd.bdate_range("2024-01-29", periods=len(values)), columns=["A"], dtype=float)

out = {}
open_, close = f([10, np.nan, 9, 9]), f([10, np.nan, 9, 9])
cash, members = f([0, 0, 1, 0]), f([1, 0, 0, 0]).astype(bool)
book = ns.night_account(open_, close, members, cash=cash)
out["dividende_pendant_vente_differee"] = {
    "compte": float((1 + book.returns).prod()),
    "sensibilite_executed_night": float(1 + ns.executed_night(open_, close, cash=cash).iloc[1, 0]),
    "attendu": 1.0,
}
assert np.isclose(out["dividende_pendant_vente_differee"]["compte"], 1)
assert np.isclose(out["dividende_pendant_vente_differee"]["sensibilite_executed_night"], .9)

open_, close = f([10, 11, 11]), f([10, 11, 11])
members, jump = f([1, 0, 0]).astype(bool), f([1, 0, 0]).astype(bool)
book = ns.night_account(open_, close, members, alert=jump)
out["operation_avant_achat"] = {
    "capital_principal": float((1 + book.returns).prod()),
    "capital_prudent": float(book.prudent.iloc[-1]),
    "prudent_attendu_sans_exposition_a_operation": 1.1,
}
assert np.isclose(book.prudent.iloc[-1], 1)

# Dividende acquis avant une vente différée, frais appliqués seulement au prix de vente.
open_, close = f([10, np.nan, 9, 9]), f([10, np.nan, 9, 9])
cash = f([0, .4, .6, 0])
book = ns.night_account(open_, close, members=f([1, 0, 0, 0]).astype(bool), cash=cash, buy_cost=.001, sell_cost=.002)
expected = (.9 * .998 + .1) / 1.001
assert np.isclose((1 + book.returns).prod(), expected)
alert = f([0, 1, 0, 0]).astype(bool)
flagged = ns.night_account(open_, close, f([1, 0, 0, 0]).astype(bool), cash=cash, alert=alert, buy_cost=.001, sell_cost=.002)
assert np.isclose(flagged.prudent.iloc[-1], .998 / 1.001)
out["compte_frais_et_prudent"] = {"capital": float((1 + book.returns).prod()), "attendu": expected,
                                    "prudent": float(flagged.prudent.iloc[-1])}

# Détachement sur un titre non détenu, puis achat au prix ex-dividende : aucun crédit.
open_, close, cash = f([10, 9, 9]), f([10, 9, 9]), f([0, 1, 0])
members = f([0, 1, 0]).astype(bool)
assert np.isclose((1 + ns.night_account(open_, close, members, cash=cash).returns).prod(), 1)
assert np.isclose((1 + ns.basket_account(close, members, cash=cash)).prod(), 1)
out["dividende_non_detenu"] = "aucun crédit dans les deux comptes"

# Droit acquis sur un lot ensuite réglé à sa sortie de cote.
open_, close, cash = f([10, np.nan, np.nan]), f([10, np.nan, np.nan]), f([0, 1, 0])
book = ns.night_account(open_, close, f([1, 0, 0]).astype(bool), pd.Series({"A": -.5}), cash=cash)
assert np.isclose((1 + book.returns).prod(), .6)
out["dividende_et_sortie_de_cote_interface"] = float((1 + book.returns).prod())

# Un retrait futur doit remettre à l'échelle prix ET dividendes historiques ensemble.
with tempfile.TemporaryDirectory() as folder:
    dates = pd.bdate_range("2024-01-02", periods=70)
    raw = pd.DataFrame({"A#0": 100.0}, index=dates)
    raw.iloc[15:40] = 99
    raw.iloc[40:] = 79
    factor = raw * 0 + 1
    factor.iloc[:15] = .99 * (79 / 99)
    factor.iloc[15:40] = 79 / 99
    prices, securities, auctions = fixture.write_market(folder, raw, raw, factor=factor)
    table = pd.read_parquet(securities)
    table["alias_symbols"] = [np.array(["OLD"])]
    table.to_parquet(securities, index=False)
    dividends = Path(folder) / "dividends.parquet"
    actions = Path(folder) / "actions.parquet"
    pd.DataFrame({"kind": ["name_changes"], "symbol": ["A"], "ex_date": [str(dates[40].date())]}).to_parquet(actions)
    records = pd.DataFrame({"symbol": ["OLD", "A"], "ex_date": [dates[15], dates[40]], "rate": [1., 20.]})
    panels = []
    for count in (1, 2):
        records.iloc[:count].to_parquet(dividends)
        panels.append(nd.load_panel(prices, securities, auctions, dividends_path=dividends, actions_path=actions))
    nights = [ns.night_day(p.open, p.close, cash=p.cash)[0] for p in panels]
    vols = [ns.volatility_score(p.close, p.factor_jump, p.cash) for p in panels]
    np.testing.assert_allclose(nights[0].iloc[:40], nights[1].iloc[:40], atol=1e-14, equal_nan=True)
    np.testing.assert_allclose(vols[0].iloc[:40], vols[1].iloc[:40], atol=1e-14, equal_nan=True)
    for choose in (ns.top_n(1), ns.quantile(.8, 1)):
        memberships = [ns.monthly_members(ns.past_night_score(n), p.eligible, choose) for n, p in zip(nights, panels)]
        pd.testing.assert_frame_equal(memberships[0].iloc[:40], memberships[1].iloc[:40])
    out["retrait_futur"] = {
        "rapport_echelle_historique": float(panels[1].close.iloc[20, 0] / panels[0].close.iloc[20, 0]),
        "rapport_echelle_dividende_passe": float(panels[1].cash.iloc[15, 0] / panels[0].cash.iloc[15, 0]),
        "nuits_volatilite_paniers_passes": "identiques à 1e-14 près",
    }

    # Deux symboles le même jour et alias partagé : ne pas résoudre.
    records = pd.DataFrame({"symbol": ["OLD", "A"], "ex_date": [dates[40], dates[40]], "rate": [20., 20.]})
    records.to_parquet(dividends)
    panel = nd.load_panel(prices, securities, auctions, dividends_path=dividends, actions_path=actions)
    assert pd.isna(panel.cash.iloc[40, 0]) and panel.factor_jump.iloc[40, 0]
    owners = nd._symbol_owners(pd.DataFrame({"security_id": ["A", "B"], "symbol": ["NEW", "OTHER"],
                                           "alias_symbols": [["OLD"], ["OLD"]]}))
    assert "OLD" not in owners.symbol.to_list()
    out["symboles_ambigus"] = "deux symboles même jour et alias partagé non résolus"

case = fixture.Data()
case.setUp()
try:
    step = 123.66 / (123.66 - 103.75)
    tolerance_results = []
    for error in (.0049, .0051):
        amount = 123.66 * (1 - (1 + error) / step)
        panel = case.kdp(amount)
        tolerance_results.append(bool(pd.notna(panel.cash.iloc[20, 0])))
    assert tolerance_results == [True, False]
    out["tolerance_relative_facteur"] = {"erreurs": [.0049, .0051], "resolu": tolerance_results}
    case.kdp(103.75)
    folder = Path(case.folder.name)
    source = pd.read_parquet(folder / "prices.parquet")
    source.loc[20, "suspect_print"] = True
    source.to_parquet(folder / "prices.parquet", index=False)
    panel = nd.load_panel(folder / "prices.parquet", folder / "securities.parquet", folder / "auctions.parquet",
                          dividends_path=folder / "div.parquet", actions_path=folder / "actions.parquet")
    raw_night, _ = ns.night_day(panel.open, panel.close, cash=panel.cash)
    measured_night, _ = ns.night_day(panel.open, panel.close, panel.undetermined, panel.cash)
    assert pd.notna(panel.cash.iloc[20, 0]) and panel.undetermined.iloc[20, 0]
    assert pd.isna(measured_night.iloc[20, 0])
    out["dividende_confirme_reste_douteux"] = {"cash": float(panel.cash.iloc[20, 0]),
        "factor_jump": bool(panel.factor_jump.iloc[20, 0]), "undetermined": bool(panel.undetermined.iloc[20, 0]),
        "rendement_economique": float(raw_night.iloc[20, 0]), "rendement_test": "NaN"}
    members = pd.DataFrame(False, index=panel.close.index, columns=panel.close.columns)
    members.iloc[19] = True
    book = ns.night_account(panel.open, panel.close, members, alert=panel.alert | panel.factor_jump,
                            doubtful=panel.undetermined, cash=panel.cash)
    out["dividende_confirme_reste_douteux"].update({"prudent": float(book.prudent.iloc[-1]),
        "nuits_douteuses_perdues": float(book.doubtful_lost.iloc[-1]), "lots_douteux": book.doubtful_lots})
finally:
    case.doCleanups()

# Frais du réinvestissement dans le panier conservé : D est acquis sans frais,
# mais son achat d'actions au même coût que les autres achats n'est pas facturé.
close, cash, members = f([100, 100, 100]), f([0, 10, 0]), f([1, 1, 1]).astype(bool)
actual = float((1 + ns.basket_account(close, members, cost=.01, cash=cash)).prod())
expected_with_buy_fee = (1 + .1 / 1.01) / 1.01
assert np.isclose(actual, 1.1 / 1.01)
out["frais_reinvestissement_panier"] = {"capital_code": actual, "capital_si_achat_dividende_facture": expected_with_buy_fee,
                                         "cout_par_cote_exemple": .01}

path = Path(__file__).with_name("probes.json")
path.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n")
print(path.read_text())
