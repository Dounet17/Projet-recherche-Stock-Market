"""H44. Comptes annuels originaux et terciles des seules actions admissibles du mois."""

import json
from collections import defaultdict
from datetime import date

import numpy as np
import pandas as pd

from liquid_fusion import block_test
from literature_portfolios import ETF, allocated, issuer_map

TAGS = {
    "equity": ("us-gaap", "StockholdersEquity", "USD"),
    "operating": ("us-gaap", "OperatingIncomeLoss", "USD"),
    "shares_fy": ("us-gaap", "CommonStockSharesOutstanding", "shares"),
    "shares": ("dei", "EntityCommonStockSharesOutstanding", "shares"),
}
STYLES = {"momentum": 0.5, "profitability": 0.25, "book_market": 0.25}
PRIMARY = ("SPY", "initial")
OTHERS = ("QQQ", "winners_held", "mix_held", "monthly")
CUTOFF = "2024-12-31"
CAMPAIGN = 13


def accepted_fact(record):
    """Filtrer chaque observation dès le décodage, avant tout regroupement ou accès à sa valeur."""
    if "accn" in record or "filed" in record:
        filed = record.get("filed")
        if not isinstance(filed, str) or not "2015-01-01" <= filed <= CUTOFF:
            return None
        if record.get("form") != "10-K":
            return None
    return record


def facts_by_accession(blob):
    # Le dictionnaire d'identité actuel de l'émetteur et les champs frame/fp ne servent pas.
    fields = json.loads(blob, object_hook=accepted_fact)["facts"] if blob else {}
    output = defaultdict(lambda: defaultdict(list))
    for label, (namespace, tag, unit) in TAGS.items():
        lines = fields.get(namespace, {}).get(tag, {}).get("units", {}).get(unit, [])
        for row in lines:
            if row is None or not row.get("accn") or not row.get("end"):
                continue
            end = date.fromisoformat(row["end"])
            filed = date.fromisoformat(row["filed"])
            if end > filed:
                continue
            if label == "operating":
                if not row.get("start"):
                    continue
                start = date.fromisoformat(row["start"])
                if not 350 <= (end - start).days + 1 <= 380:
                    continue
            elif row.get("start"):
                continue
            output[row["accn"]][label].append((filed, end, row.get("val")))
    return output


def statement(records, filed, period):
    """Joindre exclusivement les faits du même dépôt, sur le même exercice annuel."""
    if period is None:
        return {"status": "no_dated_instance"}
    if not records:
        return {"status": "no_original_facts"}
    possible = {
        end
        for stamp, end, _ in records.get("equity", [])
        if stamp == filed and abs((period - end).days) <= 16
    }
    if len(possible) != 1:
        return {"status": "ambiguous_fiscal_end"}
    fiscal = possible.pop()
    result = {"fiscal_end": fiscal}
    for label in TAGS:
        values = {
            (end, value)
            for stamp, end, value in records.get(label, [])
            if stamp == filed and (end == fiscal if label != "shares" else fiscal <= end <= filed)
        }
        if len(values) != 1:
            return {**result, "status": "missing_or_conflicting_" + label}
        stamp, value = values.pop()
        if (
            not isinstance(value, (int, float))
            or not np.isfinite(value)
            or (label != "operating" and value <= 0)
        ):
            return {**result, "status": "invalid_" + label}
        result[label] = float(value)
        if label == "shares":
            result["shares_date"] = stamp
    # Détecter notamment les erreurs d'échelle signalées par la SEC entre couverture et bilan.
    if not 0.5 < result["shares"] / result["shares_fy"] < 2:
        return {**result, "status": "inconsistent_share_units"}
    return {**result, "status": "ok"}


def latest(annual, day):
    """Un nouveau dépôt incomplet invalide le précédent dès qu'il devient public."""
    current = annual[annual.filed.lt(day)]
    current = current[current.filed.eq(current.groupby("cik").filed.transform("max"))]
    current = current.drop_duplicates("cik", keep=False).set_index("cik")
    return current.loc[
        current.status.eq("ok")
        & current.fiscal_end.ge(day - pd.Timedelta(days=550))
        & current.shares_date.le(current.filed)
        & current.shares_date.ge(current.fiscal_end)
    ]


def dated_names(day, symbols, prefix, explicit):
    pool = symbols.loc[symbols.date.eq(day), ["security_id", "symbol", "symbol_key"]].copy()
    pool["cik"] = pool.symbol_key.map(issuer_map(prefix, explicit, day))
    pool = pool.dropna(subset=["cik"])
    # Plusieurs classes cotées à des prix différents empêchent de valoriser le total d'actions du CIK.
    pool = pool.drop_duplicates("cik", keep=False).set_index("security_id")
    pool["cik"] = pool.cik.astype(int)
    return pool


def changes_of_units(day, pool, closes, raw, confirmed, splits):
    """Conserver les actions de couverture à leur échelle d'origine, hors splits déjà effectifs.

    Le rapport des deux changements d'unité détecte notamment un split manquant ou mal
    daté. Les niveaux ajustés absolus n'entrent jamais dans la capitalisation.
    """
    dates = closes.index[closes.index <= day]
    anchors = dates.searchsorted(pd.DatetimeIndex(pool.shares_date), side="right") - 1
    lo = int(max(0, anchors.min()))
    subset = dates[lo:]
    names = pool.index
    price = raw.loc[subset, names].to_numpy()
    adjusted = closes.loc[subset, names].to_numpy()
    dividends = confirmed.loc[subset, names].to_numpy()
    factors = np.ones_like(price)
    known = splits.loc[
        splits.ex_date.gt(subset[0])
        & splits.ex_date.le(day)
        & splits.process_date.le(day)
        & splits.symbol.isin(pool.symbol)
    ].drop_duplicates(["symbol", "ex_date", "new_rate", "old_rate"])
    if len(known):
        rows = known.merge(pool[["symbol", "shares_date"]].reset_index(), on="symbol", validate="m:1")
        rows = rows.loc[rows.ex_date.gt(rows.shares_date)]
        ratio = rows.new_rate.div(rows.old_rate)
        ratio = ratio.mask(rows.duplicated(["symbol", "ex_date"], keep=False) | ratio.le(0))
        i = subset.get_indexer(rows.ex_date)
        j = names.get_indexer(rows.security_id)
        factors[i[i >= 0], j[i >= 0]] = ratio.to_numpy()[i >= 0]
        factors[-1, j[i < 0]] = np.nan
    active = np.arange(lo, len(dates))[:, None] > anchors
    used = np.arange(lo, len(dates))[:, None] >= anchors
    with np.errstate(divide="ignore", invalid="ignore"):
        scale = adjusted / price
        discrepancy = np.abs(scale[1:] / scale[:-1] / factors[1:] - 1)
    ordinary = dividends[1:] & (factors[1:] == 1)
    invalid = ((~np.isfinite(scale) | (scale <= 0)) & used).any(axis=0)
    invalid |= (((discrepancy > 0.02) | ~np.isfinite(discrepancy)) & active[1:] & ~ordinary).any(axis=0)
    growth = np.where(active, factors, 1).prod(axis=0)
    growth[invalid | (anchors < 0) | ~np.isfinite(growth) | (growth <= 0)] = np.nan
    return pd.Series(growth, index=names)


def snapshot(day, names, annual, splits, closes, raw, liquidity, dividends):
    """Classement à la dernière clôture. Aucun champ de disponibilité à l'ouverture suivante."""
    dates = closes.index[closes.index <= day]
    period = day.to_period("M")
    ends = pd.Series(dates, index=dates.to_period("M")).groupby(level=0).max()
    first, last = ends.at[period - 12], ends.at[period - 1]
    if dates[-1] != day or not first < last < day:
        raise ValueError("Ancrages mensuels indisponibles")
    pool = names.copy()
    pool["price"] = raw.loc[day]
    pool["liquidity"] = liquidity.loc[day]
    counts = {"decision": day, "identified": len(pool)}
    pool = pool.loc[pool.price.ge(5) & pool.liquidity.ge(100e6)]
    counts["liquid"] = len(pool)
    pool = pool.join(latest(annual, day), on="cik", how="inner", validate="1:1")
    counts["annual"] = len(pool)
    if pool.empty:
        raise ValueError("Aucun 10-K admissible")
    history = closes.loc[first:day, pool.index]
    gross = history.iloc[1:].to_numpy() / history.iloc[:-1].to_numpy()
    eligible = ((gross > 0.5) & (gross < 2)).all(axis=0) & history.gt(0).all().to_numpy()
    pool = pool.loc[eligible].copy()
    if pool.empty:
        raise ValueError("Aucun historique admissible")
    counts["history"] = len(pool)
    pool["split_multiplier"] = changes_of_units(day, pool, closes, raw, dividends, splits)
    pool = pool.dropna(subset=["split_multiplier"]).copy()
    if pool.empty:
        raise ValueError("Aucune unité de capitalisation cohérente")
    pool["decision"] = day
    pool["momentum_from"] = first
    pool["momentum_to"] = last
    pool["momentum"] = (history.loc[last] / history.loc[first] - 1).round(12)
    pool["profitability"] = pool.operating / pool.equity
    pool["capitalization"] = pool.price * pool.shares * pool.split_multiplier
    pool["book_market"] = pool.equity / pool.capitalization
    if not np.isfinite(pool[list(STYLES)]).all().all():
        raise ValueError("Classement indéfini")
    picked = (len(pool) + 2) // 3
    pool["weight"] = 0.0
    for label, budget in STYLES.items():
        order = pool.sort_values(
            [label, "liquidity", "symbol", "cik"], ascending=[False, False, True, True]
        )
        pool["pick_" + label] = pool.index.isin(order.index[:picked])
        pool["weight"] += pool["pick_" + label] * (budget / picked)
    counts.update(eligible=len(pool), tercile=picked, selected=int(pool.weight.gt(0).sum()))
    return pool.sort_values(["symbol", "cik"]).reset_index(), counts


def allocations(scores, first):
    """Achat-conservation des titres du départ, y compris les chevauchements des trois poches."""
    orders = {name: {} for name in ("H44", *PRIMARY, *OTHERS)}
    orders["SPY"][first] = {ETF["SPY"]: 1.0}
    orders["QQQ"][first] = {ETF["QQQ"]: 1.0}
    for day, group in scores.loc[scores.decision.ge(first)].groupby("decision"):
        held = group.loc[group.weight.gt(0)].set_index("security_id").weight.to_dict()
        orders["H44"][day] = held
        orders["monthly"][day] = allocated(group.security_id)
        if day == first:
            orders["initial"][day] = allocated(group.security_id)
            orders["winners_held"][day] = allocated(group.loc[group.pick_momentum, "security_id"])
            orders["mix_held"][day] = held.copy()
    if any(first not in decisions for decisions in orders.values()):
        raise ValueError("Premier panier absent")
    return orders


def comparisons(daily):
    central = daily.loc[daily.period.eq("primary") & daily.spec.eq("central")]
    panel = central.pivot(index="realization", columns="portfolio", values="ret").sort_index()
    monthly = np.log1p(panel).groupby(panel.index.to_period("M")).sum(min_count=1)
    if panel.isna().any().any() or len(monthly) != 84:
        raise ValueError("La comparaison exige 84 mois communs")
    return pd.DataFrame(
        [
            {"control": name, **block_test(monthly.H44 - monthly[name], block)}
            for name in (*PRIMARY, *OTHERS)
            for block in (3, 6, 12)
        ]
    )


def decision(accounts, tests):
    main = tests.loc[tests.control.isin(PRIMARY) & tests.block_months.eq(3)]
    if len(main) != 2 or set(main.control) != set(PRIMARY) or main.p_one_sided.isna().any():
        raise ValueError("Témoins primaires manquants")
    observed = accounts.set_index(["period", "spec", "portfolio"]).final_usd

    def beats(period, spec):
        return all(observed.loc[period, spec, "H44"] > observed.loc[period, spec, name] for name in PRIMARY)

    central = beats("primary", "central")
    durable = (
        central
        and beats("recent", "central")
        and all(
            beats("primary", spec)
            for spec in ("double_cost", "pessimistic_exit", "deferred_exit", "no_alert")
        )
    )
    p = float(main.p_one_sided.max())
    adjusted = min(1.0, p * CAMPAIGN)
    status = "echec" if not central else "lancee" if durable and adjusted < 0.05 else "nulle"
    return pd.DataFrame(
        [
            {
                "rule": "H44",
                "beats_both": central,
                "economic_gate": durable,
                "p_joint": p,
                "bonferroni_13": adjusted,
                "status": status,
            }
        ]
    )
