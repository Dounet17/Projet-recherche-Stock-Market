"""Lancement unique de l'étude figée dans `reports/lab_2026-11/PROTOCOLE_PORTAGE_NUIT.md` (H21, H22, H23).

Vérifie d'abord les empreintes des données du gel. Avec `--dry-run`, s'arrête après les paniers : seuls les filtres,
les scores et les effectifs sont calculés, aucun rendement de stratégie. Le lancement complet exige que les trois
hypothèses aient le statut `protocole_fige` au registre.

Écrit `reports/lab_2026-11/night/summary.json` et, à blanc, `baskets_top10.csv`.

Depuis la racine : venv/bin/python reports/run_night_study.py [--dry-run]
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
import night_study as ns
import registry
from events import holm
from universe_data import load_universe

EXPECTED = {           # chemin relatif -> SHA-256 au gel du protocole
    "data/universe_clean/prices_dev.parquet": "c5aedca65969b2867935fd2a6fe328f00462afd45a052f6383b3713cf3d5be15",
    "data/universe_clean/securities_dev.parquet": "d2f01bd582c3687e8f5c67e4721e0fe478edf85215979cd6bf14dd38129f3161",
    "data/night/auction_prices.parquet": "99be412194ceb6554823443e76c959f11c5f4d038b07790e7f88f3faf7d1b383",
    "data/news/news_scored.parquet": "c0edb81e0d1750aed370f40267cb4c368fd8b3ee2f1528faab6107a12e357285",
    "data/news/news_links.parquet": "4d7fe4152650453164a641ee2ebb0f190319857578a0b5ca78e600fd3c80f161",
    "data/calendar.parquet": "87d0bbb94b61e3f5d48d45bf5065ba921f45c5506bf2b03ebf683bf80cc76f03",
    "data/french/factors_data.parquet": "d5d5175d471a9b430cafa471a7fc7333704fc70c2354919a597cd8c2b974b0fe",
}
HYPOTHESES = ("H21", "H22", "H23")
OUT = ROOT / "reports" / "lab_2026-11" / "night"
START, END = "2018-01-02", "2024-12-31"            # fenêtre du capital, comme les autres études
LAST_OF_FIRST_HALF, SPLIT = "2019-12-31", "2020-01-01"   # deux moitiés : jusqu'à fin 2019, puis 2020-2024
REFERENCES = ("TSLA", "QQQ", "SPY", "DIA")
COSTS = {"plancher": (0.0, 0.3e-4), "central": (1e-4, 1e-4), "2pb": (2e-4, 2e-4), "5pb": (5e-4, 5e-4)}   # achat, vente
THRESHOLD_BPS = 4.0                                # deux fois l'aller-retour central
SCORES = {"H22a": "attention (rangs de la volatilité et du nombre de news)", "H22b": "volatilité sur 60 séances",
          "H23": "rendement de nuit des 20 dernières séances"}


def execution_prices(data, auctions):
    """Ouverture et clôture d'exécution ajustées : prix des enchères rattachées au titre, sinon prix de la barre.

    Renvoie aussi, par séance et par titre, si les deux prix viennent des enchères.
    """
    factor = data.close / data.raw_close                    # ajustement du jour ; manquant si la séance n'est pas valide
    kept = auctions[auctions.matched]
    out, known = {}, {}
    for side, bar in (("open", data.open), ("close", data.close)):
        raw = kept.pivot(index="date", columns="security_id", values=f"{side}_price")
        raw = raw.reindex(index=data.close.index, columns=data.close.columns)
        ratio = raw / data.raw_close
        raw = raw.where((ratio >= 1 / 3) & (ratio <= 3))    # même garde-fou que pour les barres
        known[side] = raw.notna() & factor.notna()
        out[side] = (raw * factor).where(known[side], bar)
    return out["open"], out["close"], known["open"] & known["close"]


def session_closes(dates):
    calendar = pd.read_parquet(ROOT / "data" / "calendar.parquet")
    closes = calendar.close.dt.tz_localize("America/New_York").dt.tz_convert("UTC")
    return pd.DatetimeIndex(closes[calendar.date.isin(dates)])


def halves(series):
    return {"tout": ns.mean_test(series), "jusqu_a_2019": ns.mean_test(series.loc[:LAST_OF_FIRST_HALF]),
            "2020_2024": ns.mean_test(series.loc[SPLIT:]),
            "par_annee": {str(year): ns.mean_test(part) for year, part in series.groupby(series.index.year)}}


def trim(members, *frames):
    """Ne garde que les colonnes d'un panier : mêmes résultats, calcul plus court."""
    columns = members.columns[members.any()]
    return [members[columns], *[frame[columns] for frame in frames]]


def portfolios(members, slots, executed, day, total, purchasable, risk_free, exits_alt=None):
    """Portefeuille de nuit, panier conservé et jambe de jour sur le même panier ; capital sur 2018-2024."""
    members, executed, day, total, purchasable = trim(members, executed, day, total, purchasable)
    out = {"nuit_seule": {}}
    for name, (buy, sell) in COSTS.items():
        out["nuit_seule"][name] = ns.performance(ns.leg_returns(executed, members, slots, buy, sell), risk_free, START, END)
    buy, sell = COSTS["central"]
    held = ns.buy_and_hold(total, members, purchasable, slots, buy)
    out["panier_conserve"] = ns.performance(held, risk_free, START, END)
    out["jour_seul_placebo"] = ns.performance(ns.leg_returns(day, members, slots, buy, sell), risk_free, START, END)
    wealth = out["panier_conserve"]["capital_final"] / ns.CAPITAL
    out["cout_d_equilibre_pb"] = {"contre_panier_conserve": 1e4 * ns.break_even_cost(executed, members, slots, wealth, START, END),
                                  "contre_zero": 1e4 * ns.break_even_cost(executed, members, slots, 1.0, START, END)}
    night_central = ns.leg_returns(executed, members, slots, buy, sell)
    out["nuit_moins_panier_par_seance"] = ns.mean_test((night_central - held).loc[START:END])
    for label, (alt_executed, alt_total) in (exits_alt or {}).items():
        _, alt_executed, alt_total = trim(members, alt_executed, alt_total)
        out[f"sorties_{label}"] = {
            "nuit_seule": ns.performance(ns.leg_returns(alt_executed, members, slots, buy, sell), risk_free, START, END)["capital_final"],
            "panier_conserve": ns.performance(ns.buy_and_hold(alt_total, members, purchasable, slots, buy), risk_free, START, END)["capital_final"]}
    return out


def verdict(spread_tests, top_gap_bps, book):
    both = spread_tests["jusqu_a_2019"]["moyenne_pb"] > 0 and spread_tests["2020_2024"]["moyenne_pb"] > 0
    existence = bool(both and spread_tests["tout"]["t"] >= 2)
    threshold = bool(top_gap_bps >= THRESHOLD_BPS)
    beats = bool(book["nuit_seule"]["central"]["capital_final"] > book["panier_conserve"]["capital_final"])
    return {"existence": existence, "seuil_de_4_pb": threshold, "bat_le_panier_conserve": beats,
            "passe_en_validation": existence and threshold and beats}


def prepare(market, auctions, articles, links, close_utc):
    """Prix d'exécution, rendements, scores et paniers : tout ce qui est connu avant de regarder un rendement de stratégie."""
    data = market.data
    open_, close, from_auction = execution_prices(data, auctions)
    night, day = ns.night_day(open_, close)
    eligible = data.tradable
    volatility = ns.volatility_score(data.close)
    news = ns.news_score(ns.news_counts(articles, links, close_utc, data.close.index, data.close.columns))
    scores = {"H22a": ns.attention_score(volatility, news, eligible), "H22b": volatility, "H23": ns.past_night_score(night)}
    groups = {key: {"haut": ns.monthly_members(score, eligible, ns.quantile(1 - ns.QUINTILE, 1.0)),
                    "bas": ns.monthly_members(score, eligible, ns.quantile(0.0, ns.QUINTILE)),
                    "top10": ns.monthly_members(score, eligible, ns.top_n(ns.TOP_N))} for key, score in scores.items()}
    everyone = ns.monthly_members(eligible.astype(float), eligible, lambda values: list(values.index))
    return {"data": data, "open": open_, "close": close, "from_auction": from_auction, "night": night, "day": day,
            "eligible": eligible, "scores": scores, "groups": groups, "everyone": everyone}


def describe(prep, auctions, symbols):
    """Effectifs et liste des paniers, sans aucun rendement de stratégie."""
    data, eligible, from_auction = prep["data"], prep["eligible"], prep["from_auction"]
    suspect = data.traded & data.close.isna()               # séance échangée mais écartée : cours suspect
    sized = auctions[auctions.matched].assign(usd=lambda table: table.open_price * table.open_size)
    auction_usd = sized.pivot(index="date", columns="security_id", values="usd").reindex(index=data.close.index, columns=data.close.columns)
    month_starts = ~pd.Series(data.close.index.to_period("M"), index=data.close.index).duplicated()
    funnel = {"seances": int(len(data.close)), "premiere": str(data.close.index.min().date()), "derniere": str(data.close.index.max().date()),
              "admissibles_par_mois": prep["everyone"][month_starts].sum(axis=1).describe()[["min", "50%", "max"]].to_dict(), "paniers": {}}
    listing = []
    for key, parts in prep["groups"].items():
        first = parts["top10"].any(axis=1).idxmax()
        held = parts["top10"].shift(1, fill_value=False)
        sizes = auction_usd.where(held).stack()
        funnel["paniers"][key] = {
            "score": SCORES[key], "premier_achat": str(first.date()),
            "taille_quintile_haut": parts["haut"][month_starts].sum(axis=1).loc[first:].describe()[["min", "50%", "max"]].to_dict(),
            "titres_distincts_top10": int(parts["top10"].any().sum()),
            "achats_top10_ecartes_par_un_cours_suspect": int((parts["top10"] & suspect).sum().sum()),
            "part_des_nuits_top10_au_prix_d_enchere": float(from_auction.where(held).sum().sum() / max(held.sum().sum(), 1)),
            "enchere_d_ouverture_usd_top10": {"mediane": float(sizes.median()), "p5": float(sizes.quantile(0.05)),
                                              "p1": float(sizes.quantile(0.01))}}
        monthly = parts["top10"][month_starts]
        listing += [{"hypothese": key, "mois": str(date.to_period("M")), "security_id": name, "symbol": symbols[name]}
                    for date, row in monthly.iterrows() for name in row.index[row]]
    funnel["part_des_seances_admissibles_au_prix_d_enchere"] = float(from_auction.where(eligible).sum().sum() / eligible.sum().sum())
    return funnel, pd.DataFrame(listing, columns=["hypothese", "mois", "security_id", "symbol"])


def analyze(prep, exits, security_type, risk_free):
    """Tests d'existence et portefeuilles des trois scores, puis de tout l'univers admissible."""
    data, open_, close, night, day = prep["data"], prep["open"], prep["close"], prep["night"], prep["day"]
    eligible, everyone = prep["eligible"], prep["everyone"]
    purchasable = close.notna()
    legs = {name: (ns.executed_night(open_, close, exits[name]), ns.close_to_close(close, exits[name]))
            for name in ("base", "optimistic", "pessimistic")}
    executed, total = legs["base"]
    alternatives = {"optimistes": legs["optimistic"], "pessimistes": legs["pessimistic"]}
    bar_night, bar_day = ns.night_day(data.open, data.close)
    bar_executed = ns.executed_night(data.open, data.close, exits["base"])
    common_only = eligible.copy()            # analyse secondaire : sans les titres étrangers (ADR)
    common_only.loc[:, (security_type != "common").reindex(eligible.columns).to_numpy()] = False

    hypotheses, p_values = {}, {}
    for key, parts in prep["groups"].items():
        common_top = ns.monthly_members(prep["scores"][key], common_only, ns.quantile(1 - ns.QUINTILE, 1.0))
        common_bottom = ns.monthly_members(prep["scores"][key], common_only, ns.quantile(0.0, ns.QUINTILE))
        top_gap = ns.group_mean(night - day, parts["haut"])
        book = portfolios(parts["top10"], ns.TOP_N, executed, day, total, purchasable, risk_free, alternatives)
        bar_members, bar_leg = trim(parts["top10"], bar_executed)
        tests = halves(ns.group_spread(night - day, parts["haut"], parts["bas"]))
        p_values[key] = tests["tout"]["p"]
        hypotheses[key] = {
            "score": SCORES[key], "ecart_haut_moins_bas": tests,
            "ecart_nuit_seule": halves(ns.group_spread(night, parts["haut"], parts["bas"])),
            "ecart_jour_seul": halves(ns.group_spread(day, parts["haut"], parts["bas"])),
            "ecart_avec_les_barres": ns.mean_test(ns.group_spread(bar_night - bar_day, parts["haut"], parts["bas"])),
            "ecart_actions_ordinaires_seules": ns.mean_test(ns.group_spread(night - day, common_top, common_bottom)),
            "nuit_moins_jour_du_quintile_haut": halves(top_gap),
            "portefeuille_top10": book,
            "nuit_seule_aux_prix_des_barres": ns.performance(ns.leg_returns(bar_leg, bar_members, ns.TOP_N, *COSTS["central"]),
                                                             risk_free, START, END)["capital_final"],
            "verdict": verdict(tests, ns.mean_test(top_gap)["moyenne_pb"], book)}
    for key, value in zip(p_values, holm(list(p_values.values()))):
        hypotheses[key]["ecart_haut_moins_bas"]["p_holm"] = float(value)
    universe = {"nuit_moins_jour": halves(ns.group_mean(night - day, everyone)),
                "portefeuille": portfolios(everyone, None, executed, day, total, purchasable, risk_free)}
    return hypotheses, universe


def single_names(refs, auctions, names, risk_free):
    """Chaque titre de référence seul : TSLA (H21) et les trois indices cotés."""
    open_, close, from_auction = execution_prices(refs, auctions)
    night, day = ns.night_day(open_, close)
    executed, total = ns.executed_night(open_, close), ns.close_to_close(close)
    out = {}
    for column, symbol in names.items():
        alone = pd.DataFrame(True, index=close.index, columns=[column])
        gap = (night - day)[column]
        book = portfolios(alone, 1, executed, day, total, close.notna(), risk_free)
        out[symbol] = {"nuit_moins_jour": halves(gap), "nuit": halves(night[column]), "jour": halves(day[column]),
                       "part_au_prix_d_enchere": float(from_auction[column].loc[START:END].mean()), "portefeuille": book}
        if symbol == "TSLA":
            out[symbol]["verdict"] = verdict(halves(gap), ns.mean_test(gap)["moyenne_pb"], book)
    return out


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    if not args.dry_run:
        for hypothesis in HYPOTHESES:
            registry.require(hypothesis)
    ms.check_hashes(EXPECTED, ROOT)
    print("Empreintes conformes au gel.", flush=True)

    market = load_universe(min_price=ns.MIN_PRICE, min_dollar_volume=ns.MIN_DOLLAR_VOLUME)
    assert market.data.close.index.max() <= pd.Timestamp(END)
    auctions = pd.read_parquet(ROOT / "data" / "night" / "auction_prices.parquet")
    links = pd.read_parquet(ROOT / "data" / "news" / "news_links.parquet")
    articles = pd.read_parquet(ROOT / "data" / "news" / "news_scored.parquet", columns=["id", "available_at"])
    prep = prepare(market, auctions, articles, links, session_closes(market.data.close.index))
    funnel, listing = describe(prep, auctions, market.securities.symbol)
    OUT.mkdir(parents=True, exist_ok=True)
    listing.to_csv(OUT / "baskets_top10.csv", index=False)
    print(json.dumps(funnel, indent=1, default=float, ensure_ascii=False), flush=True)
    if args.dry_run:
        print("Essai à blanc : arrêt avant tout rendement de stratégie.")
        return funnel

    risk_free = pd.read_parquet(ROOT / "data" / "french" / "factors_data.parquet").RF
    hypotheses, universe = analyze(prep, market.exits, market.securities.security_type, risk_free)
    refs = load_universe(types=("common", "adr", "fund"), symbols=list(REFERENCES), min_price=0.0, min_dollar_volume=0.0).data
    symbols = pd.read_parquet(ROOT / "data" / "universe_clean" / "securities_dev.parquet", columns=["security_id", "symbol"])
    names = symbols.set_index("security_id").symbol.reindex(refs.close.columns)
    summary = {"effectifs": funnel, "hypotheses": hypotheses, "univers_admissible": universe,
               "titres_seuls": single_names(refs, auctions, names, risk_free)}
    (OUT / "summary.json").write_text(json.dumps(summary, indent=1, default=float, ensure_ascii=False))
    print(json.dumps({key: value["verdict"] for key, value in hypotheses.items()}, indent=1, ensure_ascii=False))
    print(json.dumps(summary["titres_seuls"]["TSLA"]["verdict"], ensure_ascii=False))
    return summary


if __name__ == "__main__":
    main()
