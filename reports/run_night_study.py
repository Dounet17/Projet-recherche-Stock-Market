"""Lancement unique de l'étude figée dans `reports/lab_2026-11/PROTOCOLE_PORTAGE_NUIT.md` (H21, H22, H23).

Vérifie d'abord les empreintes des données du gel. Avec `--dry-run`, s'arrête après les paniers : seuls les filtres,
les scores et les effectifs sont calculés, aucun rendement de stratégie. Le lancement complet exige que les trois
hypothèses aient le statut `protocole_fige` au registre.

Écrit `reports/lab_2026-11/night/summary.json` et, à blanc, `baskets_top10.csv`. Après le lancement unique, une
correction annoncée au protocole se relance avec `--correction NOM`, qui écrit `summary_NOM.json` à côté.

Depuis la racine : venv/bin/python reports/run_night_study.py [--dry-run | --correction NOM]
"""

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import minute_study as ms
import night_data as nd
import night_study as ns
import registry
from events import holm

EXPECTED = {           # chemin relatif -> SHA-256 au gel du protocole
    "data/universe_clean/prices_dev.parquet": "c5aedca65969b2867935fd2a6fe328f00462afd45a052f6383b3713cf3d5be15",
    "data/universe_clean/securities_dev.parquet": "d2f01bd582c3687e8f5c67e4721e0fe478edf85215979cd6bf14dd38129f3161",
    "data/night/auction_prices.parquet": "a2e0f3edd7930318478b162564796ca4bdb074e40b53a466f7515e226a0739c2",
    "data/news/news_scored.parquet": "c0edb81e0d1750aed370f40267cb4c368fd8b3ee2f1528faab6107a12e357285",
    "data/news/news_links.parquet": "4d7fe4152650453164a641ee2ebb0f190319857578a0b5ca78e600fd3c80f161",
    "data/calendar.parquet": "87d0bbb94b61e3f5d48d45bf5065ba921f45c5506bf2b03ebf683bf80cc76f03",
    "data/french/factors_data.parquet": "d5d5175d471a9b430cafa471a7fc7333704fc70c2354919a597cd8c2b974b0fe",
    "data/universe/corporate_actions_dev.parquet": "e5a2238bfaf59f7ce2f420d4add4b4b77ebeb86b92981c04f95a3c23bd672a35",
    "data/universe/cash_dividends_dev.parquet": "0ab5b2a613c251ffd8cb85923fefd079cbad4d9d5e0dd863f7dd6a748a4b773d",
}
PRICES = ROOT / "data" / "universe_clean" / "prices_dev.parquet"
SECURITIES = ROOT / "data" / "universe_clean" / "securities_dev.parquet"
AUCTIONS = ROOT / "data" / "night" / "auction_prices.parquet"
DIVIDENDS = ROOT / "data" / "universe" / "cash_dividends_dev.parquet"      # quatrième amendement
ACTIONS = ROOT / "data" / "universe" / "corporate_actions_dev.parquet"
HYPOTHESES = ("H21", "H22", "H23")
OUT = ROOT / "reports" / "lab_2026-11" / "night"
START, END = "2018-01-02", "2024-12-31"            # fenêtre du capital, comme les autres études
LAST_OF_FIRST_HALF, SPLIT = "2019-12-31", "2020-01-01"   # deux moitiés : jusqu'à fin 2019, puis 2020-2024
REFERENCES = ("TSLA", "QQQ", "SPY", "DIA")
COSTS = {"plancher": (0.0, 0.3e-4), "central": (1e-4, 1e-4), "2pb": (2e-4, 2e-4), "5pb": (5e-4, 5e-4)}   # achat, vente
THRESHOLD_BPS = 4.0                                # deux fois l'aller-retour central
MAX_UNDETERMINED = 5                               # au-delà, nuits à ajustement douteux trop nombreuses pour conclure
SCORES = {"H22a": "attention (rangs de la volatilité et du nombre de news)", "H22b": "volatilité sur 60 séances",
          "H23": "rendement de nuit des 20 dernières séances"}


def session_closes(dates):
    calendar = pd.read_parquet(ROOT / "data" / "calendar.parquet")
    closes = calendar.close.dt.tz_localize("America/New_York").dt.tz_convert("UTC")
    return pd.DatetimeIndex(closes[calendar.date.isin(dates)])


def halves(series):
    return {"tout": ns.mean_test(series), "jusqu_a_2019": ns.mean_test(series.loc[:LAST_OF_FIRST_HALF]),
            "2020_2024": ns.mean_test(series.loc[SPLIT:]),
            "par_annee": {str(year): ns.mean_test(part) for year, part in series.groupby(series.index.year)}}


def portfolios(members, slots, panel, day, exits, risk_free, alternatives=None):
    """Compte de nuit, panier conservé et jambe de jour sur le même panier ; capital sur 2018-2024.

    Trois mesures du même journal d'ordres de nuit : prix tels quels, prudente, nuits douteuses perdues. Le coût
    d'équilibre contre le panier conservé compare la nuit, à un coût variable, au panier facturé 1 pb.
    """
    columns = members.columns[members.any()]            # mêmes résultats, calcul plus court
    members, open_, close, day = (frame[columns] for frame in (members, panel.open, panel.close, day))
    alert, doubtful, operation = panel.alert[columns], panel.undetermined[columns], panel.factor_jump[columns]
    cash = panel.cash[columns]

    def night(buy, sell, exit_return=exits):
        return ns.night_account(open_, close, members, exit_return, alert, doubtful, slots, buy, sell, cash, operation)

    def measure(returns):
        return ns.performance(returns, risk_free, START, END)

    books = {name: night(buy, sell) for name, (buy, sell) in COSTS.items()}
    out = {"nuit_seule": {name: measure(book.returns) for name, book in books.items()}}
    buy, sell = COSTS["central"]
    central = books["central"]
    held = ns.basket_account(close, members, exits, slots, buy, cash)
    out["panier_conserve"] = measure(held)
    out["jour_seul_placebo"] = measure(ns.leg_returns(day, members, slots, buy, sell))
    out["nuit_seule_prudente"] = {"capital_final": ns.window_capital(central.prudent, START, END)}
    out["nuits_a_ajustement_douteux"] = central.doubtful_lots
    out["nuit_seule_si_ces_nuits_perdent_tout"] = ns.window_capital(central.doubtful_lost, START, END)

    def wealth_at(cost):
        return float((1 + night(cost, cost).returns.loc[START:END]).prod())
    out["cout_d_equilibre_pb"] = {
        "contre_panier_conserve": 1e4 * ns.break_even_cost(wealth_at, out["panier_conserve"]["capital_final"] / ns.CAPITAL),
        "contre_zero": 1e4 * ns.break_even_cost(wealth_at, 1.0)}
    out["nuit_moins_panier_par_seance"] = ns.mean_test((central.returns - held).loc[START:END])
    for label, alternative in (alternatives or {}).items():
        out[f"sorties_{label}"] = {"nuit_seule": measure(night(buy, sell, alternative).returns)["capital_final"],
                                   "panier_conserve": measure(ns.basket_account(close, members, alternative, slots, buy, cash))["capital_final"]}
    return out


def verdict(tests, prudent, top_gap_bps, prudent_top_gap_bps, book):
    """Règle de passage, exigée sous les deux mesures : prix tels quels et mesure prudente."""
    def exists(result):
        both = result["jusqu_a_2019"]["moyenne_pb"] > 0 and result["2020_2024"]["moyenne_pb"] > 0
        return bool(both and result["tout"]["t"] >= 2)            # une valeur NaN rend chaque comparaison fausse
    basket = book["panier_conserve"]["capital_final"]
    existence = exists(tests) and exists(prudent)
    gaps = np.array([top_gap_bps, prudent_top_gap_bps], dtype=float)
    threshold = bool(np.isfinite(gaps).all() and (gaps >= THRESHOLD_BPS).all())        # une valeur non finie échoue
    capitals = np.array([book["nuit_seule"]["central"]["capital_final"], book["nuit_seule_prudente"]["capital_final"],
                         book["nuit_seule_si_ces_nuits_perdent_tout"]], dtype=float)
    beats = bool(np.isfinite(capitals).all() and np.isfinite(basket) and (capitals > basket).all())
    enough = bool(book["nuits_a_ajustement_douteux"] <= MAX_UNDETERMINED)
    return {"existence": existence, "seuil_de_4_pb": threshold, "bat_le_panier_conserve": beats,
            "donnees_suffisantes": enough, "passe_en_validation": existence and threshold and beats and enough}


def prepare(panel, articles, links, close_utc):
    """Rendements, scores et paniers : tout ce qui est connu avant de regarder un rendement de stratégie.

    Aucune décision ne lit un diagnostic du nettoyage. Les scores écartent seulement les nuits d'opération sur titres,
    connues à leur date d'effet ; une nuit de dividende documenté y entre avec le rendement de l'actionnaire. Les nuits à ajustement douteux ne sortent que des mesures (`night` et `day` rendus
    ici servent au test d'existence).
    """
    signal_night, _ = ns.night_day(panel.open, panel.close, panel.factor_jump, panel.cash)
    night, day = ns.night_day(panel.open, panel.close, panel.undetermined, panel.cash)
    eligible = panel.eligible
    volatility = ns.volatility_score(panel.close, panel.factor_jump, panel.cash)
    news = ns.news_score(ns.news_counts(articles, links, close_utc, panel.close.index, panel.close.columns))
    scores = {"H22a": ns.attention_score(volatility, news, eligible), "H22b": volatility, "H23": ns.past_night_score(signal_night)}
    groups = {key: {"haut": ns.monthly_members(score, eligible, ns.quantile(1 - ns.QUINTILE, 1.0)),
                    "bas": ns.monthly_members(score, eligible, ns.quantile(0.0, ns.QUINTILE)),
                    "top10": ns.monthly_members(score, eligible, ns.top_n(ns.TOP_N))} for key, score in scores.items()}
    everyone = ns.monthly_members(eligible.astype(float), eligible, lambda values: list(values.index))
    return {"panel": panel, "night": night, "day": day, "eligible": eligible, "scores": scores, "groups": groups,
            "everyone": everyone}


def describe(prep):
    """Effectifs et liste des paniers, sans aucun rendement de stratégie."""
    panel, eligible = prep["panel"], prep["eligible"]
    dates, symbols = panel.close.index, panel.securities.symbol
    night_at_auction = panel.auction_close.shift(1, fill_value=False) & panel.auction_open   # achat la veille, vente ce matin
    month_starts = ~pd.Series(dates.to_period("M"), index=dates).duplicated()
    funnel = {"seances": int(len(dates)), "premiere": str(dates.min().date()), "derniere": str(dates.max().date()),
              "admissibles_par_mois": prep["everyone"][month_starts].sum(axis=1).describe()[["min", "50%", "max"]].to_dict(),
              "seances_d_alerte_admissibles": int((panel.alert & eligible).sum().sum()),
              "seances_a_ajustement_douteux_admissibles": int((panel.undetermined & eligible).sum().sum()),
              "nuits_d_operation_admissibles": int((panel.factor_jump & eligible.shift(1, fill_value=False)).sum().sum()),
              "nuits_de_dividende_documente_admissibles": int((panel.cash.notna() & eligible.shift(1, fill_value=False)).sum().sum()),
              "dont_dividende_de_plus_de_2_pourcents": int(((panel.cash / panel.close.shift(1) > 0.02)
                                                            & eligible.shift(1, fill_value=False)).sum().sum()),
              "paniers": {}}
    listing = []
    for key, parts in prep["groups"].items():
        first = parts["top10"].any(axis=1).idxmax()
        held = parts["top10"].shift(1, fill_value=False)
        sizes = panel.auction_usd.where(held).stack()
        funnel["paniers"][key] = {
            "score": SCORES[key], "premier_achat": str(first.date()),
            "taille_quintile_haut": parts["haut"][month_starts].sum(axis=1).loc[first:].describe()[["min", "50%", "max"]].to_dict(),
            "titres_distincts_top10": int(parts["top10"].any().sum()),
            "achats_top10_un_jour_d_alerte": int((parts["top10"] & panel.alert & panel.close.notna()).sum().sum()),
            "nuits_top10_a_ajustement_douteux": int((held & panel.undetermined).sum().sum()),
            "part_des_nuits_top10_au_prix_d_enchere": float(night_at_auction.where(held).sum().sum() / max(held.sum().sum(), 1)),
            "enchere_d_ouverture_usd_top10": {"mediane": float(sizes.median()), "p5": float(sizes.quantile(0.05)),
                                              "p1": float(sizes.quantile(0.01))}}
        monthly = parts["top10"][month_starts]
        listing += [{"hypothese": key, "mois": str(date.to_period("M")), "security_id": name, "symbol": symbols[name]}
                    for date, row in monthly.iterrows() for name in row.index[row]]
    both = panel.auction_open & panel.auction_close
    funnel["part_des_seances_admissibles_au_prix_d_enchere"] = float(both.where(eligible).sum().sum() / eligible.sum().sum())
    return funnel, pd.DataFrame(listing, columns=["hypothese", "mois", "security_id", "symbol"])


def analyze(prep, risk_free):
    """Tests d'existence et portefeuilles des trois scores, puis de tout l'univers admissible."""
    panel, night, day = prep["panel"], prep["night"], prep["day"]
    eligible, everyone, exits = prep["eligible"], prep["everyone"], panel.exits
    alternatives = {"optimistes": exits["optimistic"], "pessimistes": exits["pessimistic"]}
    gap = night - day
    touching = panel.alert | panel.alert.shift(1, fill_value=False) | panel.factor_jump   # la nuit part de la veille
    prudent_gap = gap.mask(touching)
    bar_night, bar_day = ns.night_day(panel.bar_open, panel.bar_close, panel.undetermined, panel.cash)
    # Sensibilité du test : la nuit va jusqu'à la vente réelle (ou la sortie de cote) quand l'ouverture manque.
    deferred_gap = (ns.executed_night(panel.open, panel.close, exits["base"], panel.cash) - day.fillna(0.0)).mask(panel.undetermined)
    common_only = eligible.copy()            # analyse secondaire : sans les titres étrangers (ADR)
    common_only.loc[:, (panel.securities.security_type != "common").reindex(eligible.columns).to_numpy()] = False

    hypotheses, p_values = {}, {}
    for key, parts in prep["groups"].items():
        common_top = ns.monthly_members(prep["scores"][key], common_only, ns.quantile(1 - ns.QUINTILE, 1.0))
        common_bottom = ns.monthly_members(prep["scores"][key], common_only, ns.quantile(0.0, ns.QUINTILE))
        top_gap = ns.group_mean(gap, parts["haut"])
        top_prudent = ns.group_mean(prudent_gap, parts["haut"])
        book = portfolios(parts["top10"], ns.TOP_N, panel, day, exits["base"], risk_free, alternatives)
        bars = ns.night_account(panel.bar_open, panel.bar_close, parts["top10"], exits["base"], None, None, ns.TOP_N,
                                *COSTS["central"], panel.cash).returns
        tests = halves(ns.group_spread(gap, parts["haut"], parts["bas"]))
        prudent = halves(ns.group_spread(prudent_gap, parts["haut"], parts["bas"]))
        p_values[key] = tests["tout"]["p"]
        held = {side: parts[side].shift(1, fill_value=False) for side in ("haut", "bas")}
        hypotheses[key] = {
            "score": SCORES[key], "ecart_haut_moins_bas": tests, "ecart_mesure_prudente": prudent,
            "ecart_nuit_seule": halves(ns.group_spread(night, parts["haut"], parts["bas"])),
            "ecart_jour_seul": halves(ns.group_spread(day, parts["haut"], parts["bas"])),
            "ecart_avec_les_barres": ns.mean_test(ns.group_spread(bar_night - bar_day, parts["haut"], parts["bas"])),
            "ecart_actions_ordinaires_seules": ns.mean_test(ns.group_spread(gap, common_top, common_bottom)),
            "ecart_avec_ventes_differees": ns.mean_test(ns.group_spread(deferred_gap, parts["haut"], parts["bas"])),
            "seances_titres_hors_test": {side: int((held[side] & gap.isna()).sum().sum()) for side in held},
            "seances_titres_touchant_une_alerte": {side: int((held[side] & touching & gap.notna()).sum().sum()) for side in held},
            "nuit_moins_jour_du_quintile_haut": halves(top_gap),
            "portefeuille_top10": book,
            "nuit_seule_aux_prix_des_barres": ns.performance(bars, risk_free, START, END)["capital_final"],
            "nuit_moins_jour_du_quintile_haut_prudente": ns.mean_test(top_prudent),
            "verdict": verdict(tests, prudent, ns.mean_test(top_gap)["moyenne_pb"], ns.mean_test(top_prudent)["moyenne_pb"], book)}
    for key, value in zip(p_values, holm(list(p_values.values()))):
        hypotheses[key]["ecart_haut_moins_bas"]["p_holm"] = float(value)
    universe = {"nuit_moins_jour": halves(ns.group_mean(gap, everyone)),
                "portefeuille": portfolios(everyone, None, panel, day, exits["base"], risk_free)}
    return hypotheses, universe


def single_names(panel, risk_free):
    """Chaque titre de référence seul : TSLA (H21) et les trois indices cotés."""
    night_at_auction = panel.auction_close.shift(1, fill_value=False) & panel.auction_open
    night, day = ns.night_day(panel.open, panel.close, panel.undetermined, panel.cash)
    touching = panel.alert | panel.alert.shift(1, fill_value=False) | panel.factor_jump
    out = {}
    for column, symbol in panel.securities.symbol.items():
        alone = pd.DataFrame(True, index=panel.close.index, columns=[column])
        gap = (night - day)[column]
        book = portfolios(alone, 1, panel, day, None, risk_free)
        out[symbol] = {"nuit_moins_jour": halves(gap), "nuit": halves(night[column]), "jour": halves(day[column]),
                       "part_au_prix_d_enchere": float(night_at_auction[column].loc[START:END].mean()), "portefeuille": book}
        if symbol == "TSLA":
            prudent_gap = gap.mask(touching[column])
            out[symbol]["verdict"] = verdict(halves(gap), halves(prudent_gap), ns.mean_test(gap)["moyenne_pb"],
                                             ns.mean_test(prudent_gap)["moyenne_pb"], book)
    return out


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--correction", metavar="NOM", help="relance après une correction annoncée au protocole ; "
                        "écrit summary_NOM.json sans toucher aux résultats du lancement d'origine")
    args = parser.parse_args(argv)
    if args.correction:
        if (OUT / f"summary_{args.correction}.json").exists():
            raise RuntimeError(f"La correction {args.correction!r} a déjà ses résultats : choisir un autre nom")
        launched = registry.load().set_index("id").statut.reindex(list(HYPOTHESES))
        if not launched.isin(["lancee", "echec", "nulle", "reussie"]).all():
            raise RuntimeError("Une relance de correction suppose que le lancement d'origine a eu lieu")
    elif not args.dry_run:
        for hypothesis in HYPOTHESES:
            registry.require(hypothesis)
    ms.check_hashes(EXPECTED, ROOT)
    print("Empreintes conformes au gel.", flush=True)

    panel = nd.load_panel(PRICES, SECURITIES, AUCTIONS, min_price=ns.MIN_PRICE, min_dollar_volume=ns.MIN_DOLLAR_VOLUME, end=END,
                          dividends_path=DIVIDENDS, actions_path=ACTIONS)
    links = pd.read_parquet(ROOT / "data" / "news" / "news_links.parquet")
    articles = pd.read_parquet(ROOT / "data" / "news" / "news_scored.parquet", columns=["id", "available_at"])
    prep = prepare(panel, articles, links, session_closes(panel.close.index))
    funnel, listing = describe(prep)
    OUT.mkdir(parents=True, exist_ok=True)
    listing.to_csv(OUT / "baskets_top10.csv", index=False)
    if args.correction:                                   # paniers de cette version, gardés avec ses résultats
        listing.to_csv(OUT / f"baskets_top10_{args.correction}.csv", index=False)
    print(json.dumps(funnel, indent=1, default=float, ensure_ascii=False), flush=True)
    if args.dry_run:
        print("Essai à blanc : arrêt avant tout rendement de stratégie.")
        return funnel

    risk_free = pd.read_parquet(ROOT / "data" / "french" / "factors_data.parquet").RF
    hypotheses, universe = analyze(prep, risk_free)
    refs = nd.load_panel(PRICES, SECURITIES, AUCTIONS, types=("common", "adr", "fund"), symbols=list(REFERENCES),
                         min_price=0.0, min_dollar_volume=0.0, end=END, dividends_path=DIVIDENDS, actions_path=ACTIONS)
    summary = {"effectifs": funnel, "hypotheses": hypotheses, "univers_admissible": universe,
               "titres_seuls": single_names(refs, risk_free)}
    name = f"summary_{args.correction}.json" if args.correction else "summary.json"
    (OUT / name).write_text(json.dumps(summary, indent=1, default=float, ensure_ascii=False))
    print(json.dumps({key: value["verdict"] for key, value in hypotheses.items()}, indent=1, ensure_ascii=False))
    print(json.dumps(summary["titres_seuls"]["TSLA"]["verdict"], ensure_ascii=False))
    return summary


if __name__ == "__main__":
    main()
