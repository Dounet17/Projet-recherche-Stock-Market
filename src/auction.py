"""Prix des enchères d'ouverture et de clôture, lus dans l'historique des enchères d'Alpaca.

Un ordre « au marché à l'ouverture » ou « à la clôture » est exécuté au prix unique de l'enchère de la bourse de
cotation. Ce prix est publié comme une impression marquée `O` (ouverture) ou `6` (clôture). La barre quotidienne
d'Alpaca ne le reprend pas toujours : son ouverture peut être une petite transaction d'une autre bourse.
"""

import pandas as pd

from collect import ALPACA_DATA_URL, _alpaca_get

OPEN_FLAG, CLOSE_FLAG = "O", "6"
COLUMNS = ("symbol", "date", "open_price", "open_size", "open_time", "open_exchange",
           "close_price", "close_size", "close_time", "close_exchange")


def largest(prints, flag):
    """Plus grosse impression portant `flag` : l'enchère de la bourse de cotation pèse bien plus que les autres."""
    kept = [p for p in prints or [] if p.get("c") == flag]
    return min(kept, key=lambda p: (-p["s"], p["t"], p["x"])) if kept else None   # à taille égale : la première


def parse_auction_day(symbol, day):
    """Ligne (symbole, date, prix, taille, heure et bourse des deux enchères) d'une séance de l'historique Alpaca."""
    row = {"symbol": symbol, "date": pd.Timestamp(day["d"])}
    for side, key, flag in (("open", "o", OPEN_FLAG), ("close", "c", CLOSE_FLAG)):
        best = largest(day.get(key), flag)
        row[f"{side}_price"] = best["p"] if best else None
        row[f"{side}_size"] = best["s"] if best else None
        row[f"{side}_time"] = best["t"] if best else None
        row[f"{side}_exchange"] = best["x"] if best else None
    return row


def fetch_auctions(symbols, start, end, asof="-", get=_alpaca_get):
    """Enchères quotidiennes de plusieurs symboles. Avec `asof="-"`, chaque symbole répond pour lui-même."""
    rows, token = [], None
    while True:
        params = {"symbols": ",".join(symbols), "start": start, "end": end, "limit": 10000, "feed": "sip"}
        if asof:
            params["asof"] = asof
        if token:
            params["page_token"] = token
        body = get(f"{ALPACA_DATA_URL}/v2/stocks/auctions", params)
        for symbol, days in (body.get("auctions") or {}).items():
            rows += [parse_auction_day(symbol, day) for day in days]
        token = body.get("next_page_token")
        if not token:
            return rows


def match_to_bars(auctions, bars, candidates, tolerance=0.02):
    """Rattache chaque séance d'un titre à l'enchère du bon symbole.

    `candidates` : lignes (security_id, symbol, own_symbol), le symbole du titre et ses anciens symboles. Le contrôle
    porte sur l'identité du titre, pas sur l'égalité des prix : une ligne est `matched` si son enchère de clôture est
    à moins de `tolerance` de la clôture brute de la barre (ou son enchère d'ouverture de l'ouverture de la barre,
    faute d'enchère de clôture). Un mauvais symbole donne en général des prix sans rapport. Si plusieurs symboles
    passent le contrôle (`n_matched` > 1), **le plus proche de la barre l'emporte** : un symbole porté autrefois par
    une autre société peut avoir un prix voisin par hasard, alors que le bon reproduit la barre (clôture d'abord,
    ouverture ensuite). À distance égale, le symbole du titre passe d'abord. Sans ligne conforme, celle du symbole du
    titre est gardée avec `matched = False`.
    `bars` : security_id, date, bar_open, bar_close.
    """
    table = candidates.merge(auctions, on="symbol").merge(bars, on=["security_id", "date"])
    by_close = (table.close_price / table.bar_close - 1).abs()
    by_open = (table.open_price / table.bar_open - 1).abs()
    table["matched"] = (by_close <= tolerance) | (table.close_price.isna() & (by_open <= tolerance))
    # Seules les lignes conformes sont départagées par le prix : clôture d'abord, ouverture ensuite.
    table["distance"] = by_close.fillna(by_open).where(table.matched)
    table["open_distance"] = by_open.where(table.matched)
    table["n_matched"] = table.groupby(["security_id", "date"]).matched.transform("sum").astype(int)
    table = table.sort_values(["security_id", "date", "matched", "distance", "open_distance", "own_symbol"],
                              ascending=[True, True, False, True, True, False])
    return table.drop_duplicates(["security_id", "date"]).drop(columns=["distance", "open_distance"]).reset_index(drop=True)
