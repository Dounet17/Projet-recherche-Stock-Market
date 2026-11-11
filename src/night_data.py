"""Données du portage de nuit : prix d'exécution, admissibilité et diagnostics, lus dans les fichiers nettoyés.

Ce module ne passe pas par `universe_data.load_universe`, qui efface les séances `suspect_print` et rabaisse les prix
qui les suivent : cette neutralisation mêle la décision et la mesure. Ici trois choses sont séparées.

- **Prix d'exécution** : prix de l'enchère rattachée au titre, sinon prix de la barre, ajusté des seules opérations
  sur titres (`adj_close / close` du jour). Aucun prix n'est effacé ni rabaissé. Une enchère rattachée est une vraie
  transaction de grande taille : son prix est gardé même loin de la clôture. Seule l'ouverture d'une barre, qui peut
  être une transaction isolée, est écartée hors de [1/3, 3] fois la clôture brute.
- **Alerte** (`alert`) : séance `suspect_print` du nettoyage. Certaines alertes dépendent du lendemain : elles ne
  servent donc **jamais** à une décision, seulement à une seconde mesure prudente du résultat.
- **Opération sur titres** (`factor_jump`) : la nuit change le facteur d'ajustement de plus de 2 %. Pour un
  dividende D, le facteur du fournisseur donne P1 / (P0 - D) au lieu du rendement de l'actionnaire (P1 + D) / P0,
  très différent pour un dividende exceptionnel (KDP, juillet 2018). Le fichier des opérations ne contient aucun
  dividende en numéraire : on ne peut pas les distinguer d'un fractionnement. Ces nuits sortent donc des scores,
  et la mesure prudente les traite comme des alertes. Connu à la date d'effet, annoncée d'avance.
- **Ajustement douteux** (`undetermined`) : alerte dont le rendement brut et le rendement ajusté diffèrent de plus
  de 0,5 sans opération connue. Il dépend lui aussi d'informations tardives (opérations jusqu'à 7 jours après, ou
  lendemain) : il ne sert qu'aux mesures, jamais aux scores ni aux ordres.
"""

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

MISMATCH = 0.5                    # écart entre rendement brut et ajusté qui rend l'ajustement douteux
FACTOR_JUMP = 0.02                # variation du facteur d'ajustement d'une séance à l'autre qui signale une opération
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
    factor_jump: pd.DataFrame       # la nuit qui mène à cette séance change le facteur de plus de 2 % (opération)
    eligible: pd.DataFrame
    exits: pd.DataFrame             # rendements de sortie des titres disparus : base, optimistic, pessimistic
    securities: pd.DataFrame


def _matrix(values, rows, cols, shape, fill=np.nan, dtype=float):
    out = np.full(shape, fill, dtype=dtype)
    out[rows, cols] = values
    return out


def load_panel(prices_path, securities_path, auctions_path, types=("common", "adr"), symbols=None,
               min_price=5.0, min_dollar_volume=100e6, end=None):
    """Charge les prix nettoyés, les enchères et les fiches des titres, sans rien neutraliser.

    `eligible` : séance échangée, clôture brute d'au moins `min_price` et montant échangé médian sur 20 séances
    (10 au moins) d'au moins `min_dollar_volume`. Tout est connu à la clôture de la séance.
    """
    securities = pd.read_parquet(securities_path)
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
    # Une opération sur titres (dividende, fractionnement, scission) change le facteur à sa date d'effet, annoncée
    # d'avance. Le rapport entre deux facteurs voisins ne dépend pas des opérations ultérieures.
    last_factor = frame(factor).ffill().shift(1).to_numpy()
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
                      eligible=frame(eligible), exits=exits, securities=retained)
