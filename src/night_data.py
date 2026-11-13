"""Données du portage de nuit : prix d'exécution, admissibilité et diagnostics, lus dans les fichiers nettoyés.

Ce module ne passe pas par `universe_data.load_universe`, qui efface les séances `suspect_print` et rabaisse les prix
qui les suivent : cette neutralisation mêle la décision et la mesure. Ici trois choses sont séparées.

- **Prix d'exécution** : prix de l'enchère rattachée au titre, sinon prix de la barre, ajusté des seules opérations
  sur titres (`adj_close / close` du jour). Aucun prix n'est effacé ni rabaissé. Une enchère rattachée est une vraie
  transaction de grande taille : son prix est gardé même loin de la clôture. Seule l'ouverture d'une barre, qui peut
  être une transaction isolée, est écartée hors de [1/3, 3] fois la clôture brute.
- **Alerte** (`alert`) : séance `suspect_print` du nettoyage. Certaines alertes dépendent du lendemain : elles ne
  servent donc **jamais** à une décision, seulement à une seconde mesure prudente du résultat. À la nuit d'un
  dividende documenté, l'alerte due au seul écart entre brut et ajusté est levée ; celle de la règle des cours
  aberrants reste.
- **Dividende documenté** (`cash`) : le facteur du fournisseur traite un dividende D comme un détachement
  rétroactif, rapport des facteurs 1 / (1 - D / clôture de la veille) (vérifié à 0,1 % près sur 99 % des 71 092
  nuits à dividende documenté de 2016-2024). Le rendement de nuit qu'il donne vaut donc P1 / (P0 - D) au lieu du
  rendement de l'actionnaire (P1 + D) / P0, très différent pour un dividende exceptionnel (KDP, juillet 2018). Une
  nuit est **résolue** quand un dividende en numéraire d'Alpaca (`cash_dividends_dev.parquet`) porte sur un symbole
  du titre (symbole ou alias non ambigu) à cette date de détachement, qu'aucune opération de quantité documentée
  ne tombe le même jour, et que le rapport des facteurs confirme le montant à 0,5 % près. Son saut est alors retiré
  du facteur (les prix gardent leur rapport brut cette nuit-là) et D, dans les unités des prix, est versé au
  détenteur de la veille. Le montant et la date de détachement sont annoncés d'avance.
- **Opération sur titres non résolue** (`factor_jump`) : la nuit change encore le facteur de plus de 2 % après ce
  retrait (fractionnement, scission, fusion, dividende non documenté). Ces nuits sortent des scores et la mesure
  prudente les traite comme des alertes. Connu à la date d'effet, annoncée d'avance.
- **Ajustement douteux** (`undetermined`) : alerte dont le rendement brut et le rendement ajusté diffèrent de plus
  de 0,5 sans opération connue. Il dépend lui aussi d'informations tardives (opérations jusqu'à 7 jours après, ou
  lendemain) : il ne sert qu'aux mesures, jamais aux scores ni aux ordres. Il est levé à la nuit d'un dividende
  documenté, dont l'écart est expliqué.
"""

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

MISMATCH = 0.5                    # écart entre rendement brut et ajusté qui rend l'ajustement douteux
FACTOR_JUMP = 0.02                # variation du facteur d'ajustement d'une séance à l'autre qui signale une opération
DIVIDEND_TOLERANCE = 0.005        # écart relatif toléré entre le rapport des facteurs et celui qu'implique le dividende
QUANTITY_ACTIONS = (               # opérations qui changent les quantités : (type, colonne du symbole, colonne de date)
    ("forward_splits", "symbol", "ex_date"), ("reverse_splits", "symbol", "ex_date"),
    ("stock_dividends", "symbol", "ex_date"), ("spin_offs", "source_symbol", "ex_date"),
    ("unit_splits", "old_symbol", "effective_date"), ("unit_splits", "new_symbol", "effective_date"),
    ("stock_mergers", "acquiree_symbol", "effective_date"), ("stock_mergers", "acquirer_symbol", "effective_date"),
    ("stock_and_cash_mergers", "acquiree_symbol", "effective_date"), ("cash_mergers", "acquiree_symbol", "effective_date"))
OPEN_GUARD = (1 / 3, 3.0)         # une ouverture de barre hors de cet intervalle autour de la clôture n'est pas un prix
LIQUIDITY_WINDOW, LIQUIDITY_MIN = 20, 10


@dataclass(frozen=True)
class NightPanel:
    """Matrices indexées par séance et par titre. Prix ajustés des opérations sur titres, jamais neutralisés."""

    open: pd.DataFrame              # prix d'exécution à l'ouverture
    close: pd.DataFrame             # prix d'exécution à la clôture
    bar_open: pd.DataFrame          # mêmes prix lus dans les seules barres
    bar_close: pd.DataFrame
    raw_close: pd.DataFrame         # clôture brute de la barre : filtres de prix
    auction_open: pd.DataFrame      # l'ouverture vient-elle d'une enchère rattachée ?
    auction_close: pd.DataFrame
    auction_usd: pd.DataFrame       # montant échangé à l'enchère d'ouverture
    traded: pd.DataFrame
    alert: pd.DataFrame
    undetermined: pd.DataFrame
    factor_jump: pd.DataFrame       # la nuit qui mène à cette séance change le facteur de plus de 2 % (opération non résolue)
    cash: pd.DataFrame              # dividende documenté versé au détenteur de la veille, unités des prix ; NaN sinon
    eligible: pd.DataFrame
    exits: pd.DataFrame             # rendements de sortie des titres disparus : base, optimistic, pessimistic
    securities: pd.DataFrame


def _matrix(values, rows, cols, shape, fill=np.nan, dtype=float):
    out = np.full(shape, fill, dtype=dtype)
    out[rows, cols] = values
    return out


def _price_rule(returns, present):
    """Règle des cours aberrants du nettoyage (`universe_clean.flag_suspect_prints`) sur les rendements ajustés.

    La séance suivante est la suivante du même titre dans le fichier (une ligne sans échange a un rendement manquant).
    """
    n = len(returns)
    rows = np.where(present, np.arange(n)[:, None], n)
    following_row = np.vstack([np.minimum.accumulate(rows[::-1], axis=0)[::-1][1:], np.full((1, rows.shape[1]), n)])
    padded = np.vstack([returns, np.full((1, returns.shape[1]), np.nan)])
    following = np.take_along_axis(padded, following_row, axis=0)
    with np.errstate(invalid="ignore"):
        reverted = ((returns >= 1.0) & (following <= -0.5)) | ((returns <= -0.5) & (following >= 1.0))
        return reverted | (returns >= 3.0) | (returns <= -0.9)


def _symbol_owners(securities):
    """Symbole ou alias -> titre, pour les seuls symboles qui ne désignent qu'un titre."""
    aliases = securities[["security_id", "alias_symbols"]].explode("alias_symbols").dropna()
    names = pd.concat([securities[["security_id", "symbol"]], aliases.rename(columns={"alias_symbols": "symbol"})])
    names = names.drop_duplicates()
    return names[~names.symbol.duplicated(keep=False)]


def _read_until(path, symbol, date, last, extra=(), kind=None):
    """Lit `symbol`, `date` (et `extra`) des seules lignes datées au plus tard `last`, filtrées avant conversion."""
    names = pq.read_schema(path).names
    if symbol not in names or date not in names:
        return pd.DataFrame(columns=["symbol", "date", *extra])
    table = pq.read_table(path, columns=list(dict.fromkeys([symbol, date, *extra, *(["kind"] if kind else [])])))
    column = table[date]
    stamps = pc.cast(column, pa.timestamp("s")) if pa.types.is_string(column.type) else pc.cast(column, pa.timestamp("ns"))
    keep = pc.less_equal(stamps, pc.cast(pa.scalar(pd.Timestamp(last).to_pydatetime()), stamps.type))
    if kind:
        keep = pc.and_(keep, pc.equal(table["kind"], kind))
    table = table.filter(pc.fill_null(keep, False))
    frame = pd.DataFrame({"symbol": table[symbol].to_pandas(), "date": pd.to_datetime(stamps.filter(pc.fill_null(keep, False)).to_pandas())})
    for column in extra:
        frame[column] = table[column].to_pandas()
    return frame


def _documented(dividends_path, actions_path, securities, dates, columns):
    """Dividendes en numéraire (montant brut) et opérations de quantité, en matrices séance x titre.

    Une date où le titre reçoit des dividendes sous deux symboles différents reste non résolue (montant manquant).
    Seules les lignes datées au plus tard à la dernière séance sont lues.
    """
    owners = _symbol_owners(securities)
    last = dates.max()
    dividends = _read_until(dividends_path, "symbol", "ex_date", last, extra=("rate",)).merge(owners, on="symbol")
    per_day = dividends.groupby(["security_id", "date"]).agg(rate=("rate", "sum"), symbols=("symbol", "nunique"))
    per_day = per_day[per_day.symbols == 1].rate.unstack("security_id")
    amount = per_day.reindex(index=dates, columns=columns).to_numpy(dtype=float)
    events = [_read_until(actions_path, symbol, date, last, kind=kind) for kind, symbol, date in QUANTITY_ACTIONS]
    events = pd.concat(events).dropna().merge(owners, on="symbol").drop_duplicates(["security_id", "date"])
    quantity = pd.DataFrame(False, index=dates, columns=columns)
    for name, day in zip(events.security_id, events.date):
        if name in quantity.columns and day in quantity.index:
            quantity.at[day, name] = True
    return amount, quantity.to_numpy()


def load_panel(prices_path, securities_path, auctions_path, types=("common", "adr"), symbols=None,
               min_price=5.0, min_dollar_volume=100e6, end=None, dividends_path=None, actions_path=None):
    """Charge les prix nettoyés, les enchères et les fiches des titres, sans rien neutraliser.

    `eligible` : séance échangée, clôture brute d'au moins `min_price` et montant échangé médian sur 20 séances
    (10 au moins) d'au moins `min_dollar_volume`. Tout est connu à la clôture de la séance.
    """
    securities = pd.read_parquet(securities_path)
    all_securities = securities
    selected = securities.security_type.isin(types) & ~securities.too_short
    if symbols is not None:
        selected &= securities.symbol.isin(symbols)
    retained = securities.loc[selected].set_index("security_id", drop=False)
    source = pd.read_parquet(Path(prices_path), columns=["security_id", "ts_utc", "open", "close", "volume", "adj_close",
                                                         "ret_adj", "traded", "suspect_print"])
    date_codes, stamps = pd.factorize(source.ts_utc, sort=True)       # calendrier complet, avant le filtre des titres
    dates = pd.DatetimeIndex(stamps).tz_convert("America/New_York").tz_localize(None).normalize()
    dates.name = "date"
    if end is not None and dates.max() > pd.Timestamp(end):
        raise ValueError(f"Le fichier de prix dépasse {end} : {dates.max().date()}")
    columns = pd.Index(retained.index, name="security_id")
    column_codes = columns.get_indexer(source.security_id)
    keep = column_codes >= 0
    source, rows, cols = source.loc[keep], date_codes[keep], column_codes[keep]
    shape = (len(dates), len(columns))

    traded = _matrix(source.traded.to_numpy(dtype=bool), rows, cols, shape, False, bool)
    alert = _matrix(source.suspect_print.to_numpy(dtype=bool), rows, cols, shape, False, bool)
    raw_open = _matrix(source.open.to_numpy(dtype=float), rows, cols, shape)
    raw_close = _matrix(source.close.to_numpy(dtype=float), rows, cols, shape)
    volume = _matrix(source.volume.to_numpy(dtype=float, na_value=np.nan), rows, cols, shape)
    adjusted = _matrix(source.adj_close.to_numpy(dtype=float), rows, cols, shape)
    adjusted_return = _matrix(source.ret_adj.to_numpy(dtype=float), rows, cols, shape)
    present = _matrix(True, rows, cols, shape, False, bool)
    del source, rows, cols, keep, column_codes, date_codes

    def frame(values):
        return pd.DataFrame(values, index=dates, columns=columns, copy=False)

    raw_close[~traded] = np.nan
    factor = adjusted / raw_close                                    # ajustement du jour, opérations sur titres seules
    previous = frame(raw_close).ffill().shift(1).to_numpy()          # dernière clôture brute échangée avant la séance
    raw_return = raw_close / previous - 1
    undetermined = alert & (np.abs(raw_return - adjusted_return) > MISMATCH)
    # Une opération sur titres change le facteur à sa date d'effet, annoncée d'avance. Le rapport entre deux facteurs
    # voisins ne dépend pas des opérations ultérieures. Un dividende documenté et confirmé est retiré du facteur.
    last_factor = frame(factor).ffill().shift(1).to_numpy()
    step = factor / last_factor
    cash = np.full(shape, np.nan)
    if dividends_path is not None:
        amount, quantity = _documented(dividends_path, actions_path, all_securities, dates, columns)
        implied = 1 / (1 - amount / previous)
        resolved = traded & ~quantity & np.isfinite(step) & (np.abs(step / implied - 1) <= DIVIDEND_TOLERANCE)
        jumps = np.where(resolved, step, 1.0)
        later = np.cumprod(jumps[::-1], axis=0)[::-1]                   # produit des sauts retirés à partir de t
        factor = factor * np.vstack([later[1:], np.ones((1, shape[1]))])   # sauts strictement postérieurs à t
        cash = np.where(resolved, amount * factor, np.nan)
        last_factor = frame(factor).ffill().shift(1).to_numpy()
        # L'écart entre brut et ajusté d'un dividende confirmé est expliqué : il n'est plus un ajustement douteux, et
        # son alerte ne reste que si la règle des cours aberrants du nettoyage la donne d'elle-même.
        undetermined &= ~resolved
        alert &= ~resolved | _price_rule(adjusted_return, present)
    factor_jump = traded & (np.abs(factor / last_factor - 1) > FACTOR_JUMP)

    ratio = raw_open / raw_close
    bar_open = np.where(traded & (ratio >= OPEN_GUARD[0]) & (ratio <= OPEN_GUARD[1]), raw_open * factor, np.nan)
    bar_close = raw_close * factor

    auctions = pd.read_parquet(auctions_path)
    kept = auctions[auctions.matched & auctions.security_id.isin(columns)]
    execution, known = {}, {}
    for side, bar in (("open", bar_open), ("close", bar_close)):
        raw = kept.pivot(index="date", columns="security_id", values=f"{side}_price")
        raw = raw.reindex(index=dates, columns=columns).to_numpy(dtype=float)
        known[side] = np.isfinite(raw) & (raw > 0) & np.isfinite(factor)
        execution[side] = np.where(known[side], raw * factor, bar)
    usd = kept.assign(usd=kept.open_price * kept.open_size).pivot(index="date", columns="security_id", values="usd")

    dollars = raw_close * volume
    dollars[present & ~traded] = 0.0                                 # ligne présente sans échange : montant nul
    liquidity = frame(dollars).rolling(LIQUIDITY_WINDOW, min_periods=LIQUIDITY_MIN).median().to_numpy()
    eligible = traded & (raw_close >= min_price) & (liquidity >= min_dollar_volume)

    exits = retained[["exit_return_base", "exit_return_optimistic", "exit_return_pessimistic"]].copy()
    exits.columns = ["base", "optimistic", "pessimistic"]
    exits.loc[retained.alive_at_end] = np.nan
    return NightPanel(open=frame(execution["open"]), close=frame(execution["close"]), bar_open=frame(bar_open),
                      bar_close=frame(bar_close), raw_close=frame(raw_close), auction_open=frame(known["open"]),
                      auction_close=frame(known["close"]), auction_usd=usd.reindex(index=dates, columns=columns),
                      traded=frame(traded), alert=frame(alert), undetermined=frame(undetermined), factor_jump=frame(factor_jump),
                      cash=frame(cash),
                      eligible=frame(eligible), exits=exits, securities=retained)
