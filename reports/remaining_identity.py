"""Identités datées communes aux calculs 2025–octobre 2026 ; chaque symbole répond pour lui-même."""

from collections import defaultdict
import numpy as np
import pandas as pd

from prepare_remaining_data import CACHE, ROOT
from prepare_remaining_universe import actions

START = pd.Timestamp("2024-10-01")
END = pd.Timestamp("2026-10-30")
UNKNOWN = ("", "unknown", 0, "unknown")
PROOF = CACHE / "sec/proof.parquet"
DEV = ROOT / "data/universe_clean"


def all_actions():
    frame = actions()
    extras = sorted((CACHE / "quantity/actions").glob("*.jsonl.gz"))
    if len(extras) != 25:
        raise ValueError("Collecte des opérations de quantité incomplète")
    return pd.concat(
        [frame, *[pd.read_json(f, lines=True, convert_dates=False) for f in extras]], ignore_index=True
    ).drop_duplicates("id")


def calendar_day(ts):
    return ts.dt.tz_convert("America/New_York").dt.tz_localize(None).dt.normalize()


def seeds(raw):
    sec = pd.read_parquet(DEV / "securities_dev.parquet")
    alive = sec[sec.alive_at_end].set_index("security_id")
    history = pd.read_parquet(
        DEV / "prices_dev.parquet",
        columns=["security_id", "ts_utc", "close", "volume"],
        filters=[("ts_utc", ">=", pd.Timestamp(START, tz="UTC"))],
    )
    history = history[history.security_id.isin(alive.index) & history.volume.gt(1000)]
    history["date"] = calendar_day(history.ts_utc)
    w = raw[(raw.date < pd.Timestamp("2025-01-01")) & raw.volume.gt(1000)]
    evidence = w[["date", "symbol", "close", "volume"]].merge(
        history[["date", "security_id", "close", "volume"]], on=["date", "close", "volume"]
    )
    counts = evidence.groupby(["symbol", "security_id"]).date.nunique().rename("count").reset_index()
    counts = counts.sort_values(["symbol", "count", "security_id"], ascending=[True, False, True])
    counts["second"] = counts.groupby("symbol")["count"].shift(-1).fillna(0)
    top = counts.drop_duplicates("symbol")
    top = top[(top["count"] >= 3) & (top["count"] > top.second)]
    resolved = {}
    for symbol, sid in zip(top.symbol, top.security_id):
        r = alive.loc[sid]
        resolved[symbol] = (sid, r.security_type, 0 if pd.isna(r.cik) else int(r.cik), "dec_2024")
    return resolved


def build_mapping(raw, actions_):
    original = seeds(raw)
    present = set(raw.symbol.unique())
    proof = pd.read_parquet(PROOF)
    supplement = ROOT / "reports/lab_2026-11/remaining/H23/supplementary_filings.csv"
    if supplement.exists():
        verified = pd.read_csv(supplement)
        verified["filed"] = pd.to_datetime(verified.filed)
        proof = pd.concat([proof, verified], ignore_index=True).sort_values(["filed", "accession_number"])
    releases = ROOT / "reports/lab_2026-11/remaining/H23/issuer_releases.csv"
    if releases.exists():
        verified = pd.read_csv(releases, parse_dates=["filed"])
        verified["accession_number"] = verified.url
        proof = pd.concat([proof, verified], ignore_index=True).sort_values(["filed", "accession_number"])
    # Un dépôt fait un vendredi devient utilisable à la séance suivante.
    evidence = defaultdict(list)
    for r in proof[proof.symbol.isin(present)].itertuples():
        evidence[max(START, r.filed + pd.Timedelta(days=1))].append(r)
    moves = defaultdict(list)
    for r in actions_[actions_.kind.eq("name_changes")].itertuples():
        if isinstance(r.old_symbol, str) and isinstance(r.new_symbol, str) and r.old_symbol != r.new_symbol:
            moves[pd.Timestamp(r.process_date)].append((r.old_symbol, r.new_symbol))
    retired = defaultdict(list)
    for r in actions_[
        actions_.kind.isin(["cash_mergers", "stock_mergers", "stock_and_cash_mergers", "worthless_removals"])
    ].itertuples():
        # Une conversion d'actions sur le même symbole (TRI, QGEN, AZN)
        # est une opération de quantité, pas une disparition de la cote.
        if r.kind != "worthless_removals" and r.acquiree_symbol == r.acquirer_symbol:
            continue
        symbol = r.symbol if r.kind == "worthless_removals" else r.acquiree_symbol
        date = r.process_date if r.kind == "worthless_removals" else r.effective_date
        if isinstance(symbol, str) and isinstance(date, str):
            retired[pd.Timestamp(date) + pd.Timedelta(days=1)].append(symbol)
    records, conflicts = {}, []
    # Les deux codes peuvent matcher les barres de décembre, chacun sur sa
    # partie du trimestre. Le nouveau code ne désigne cet émetteur qu'au renommage.
    for day in sorted(moves):
        if START < day <= pd.Timestamp("2024-12-31"):
            for old, new in moves[day]:
                if old in original and new in original and original[old][0] == original[new][0]:
                    del original[new]
    current = original.copy()

    def assign(symbol, day, state):
        current[symbol] = state
        if symbol in present:
            records[symbol, day] = state

    for symbol, state in current.items():
        records[symbol, START] = state
    for day in sorted(set(evidence) | set(moves) | set(retired)):
        if not START <= day <= END:
            continue
        for symbol in retired[day]:
            if symbol in current:
                assign(symbol, day, UNKNOWN)
        for old, new in moves[day]:
            prior = current.get(old, UNKNOWN)
            dest = current.get(new, UNKNOWN)
            if not prior[0]:
                continue
            if dest[0] and prior[0] != dest[0] and dest[2] and prior[2] and dest[2] != prior[2]:
                conflicts.append((day, old, new, "rename_conflict"))
                # Un autre CIK coté sous le nouveau symbole : ne pas joindre les deux séries.
                assign(old, day, UNKNOWN)
                continue
            assign(new, day, prior)
            assign(old, day, UNKNOWN)
        for r in evidence[day]:
            symbol, cik = r.symbol, int(r.issuercik)
            before = current.get(symbol, UNKNOWN)
            if before[0] and before[1] not in ("unknown", "spac"):
                if before[2] and before[2] != cik:
                    conflicts.append((day, symbol, str(cik), "filing_other_issuer"))
                continue
            state = (before[0] if before[0] and before[2] == cik else f"SEC-{cik}-{symbol}", r.type, cik, "filing")
            assign(symbol, day, state)
    mapping = pd.DataFrame(
        [(s, d, *state) for (s, d), state in records.items()],
        columns=["symbol", "effective", "security_id", "security_type", "cik", "evidence"],
    ).sort_values(["effective", "symbol"])
    conflicts = pd.DataFrame(conflicts, columns=["date", "symbol", "other", "reason"])
    return mapping, conflicts


def identify(frame, mapping, symbol="symbol", date="date"):
    q = frame.dropna(subset=[symbol, date]).copy()
    q[date] = pd.to_datetime(q[date], errors="coerce")
    # Quelques dates de détachement publiées portent un millésime erroné (3026).
    q = q[q[date].between(START, END)].copy()
    q[date] = q[date].astype("datetime64[ns]")
    m = mapping.rename(columns={"symbol": symbol})
    m["effective"] = pd.to_datetime(m.effective).astype("datetime64[ns]")
    return pd.merge_asof(
        q.sort_values([date, symbol]),
        m.sort_values(["effective", symbol]),
        left_on=date,
        right_on="effective",
        by=symbol,
        direction="backward",
    )


def prices_by_identity(raw, adjusted, mapping, events=None):
    raw = raw.merge(
        adjusted[["symbol", "ts_utc", "close"]].rename(columns={"close": "adj_close"}),
        on=["symbol", "ts_utc"],
        how="left",
        validate="one_to_one",
    )
    mapped = identify(raw, mapping)
    # Une cotation antérieure à la première preuve de type fournit un historique
    # seulement au moment de cette preuve. Aucune admissibilité avant 'admitted'.
    missing = mapped.security_id.isna()
    if missing.any():
        first = mapping.drop_duplicates("symbol").set_index("symbol")
        old = mapped.loc[missing, ["symbol", "date"]].join(first, on="symbol")
        # Un symbole qui sera réutilisé lors d'un changement de nom peut
        # encore désigner une autre société. Son ancien cours ne suit pas le renommage.
        allowed = (
            old.evidence.eq("filing")
            & old.security_id.eq("SEC-" + old.cik.fillna(0).astype(int).astype(str) + "-" + old.symbol)
            & old.security_type.isin(["common", "adr"])
            & (old.effective - old.date).le(pd.Timedelta(days=120))
        )
        fill = old.loc[allowed]
        for c in ("security_id", "security_type", "cik", "evidence", "effective"):
            mapped.loc[fill.index, c] = fill[c]
    mapped["admitted"] = mapped.security_id.fillna("").ne("") & (mapped.date >= mapped.effective)
    mapped["traded"] = (mapped.volume > 0) & (mapped.close > 0) & (mapped.open > 0) & mapped.adj_close.gt(0)
    names = mapped[mapped.security_type.isin(["common", "adr"]) & mapped.security_id.ne("")].copy()
    # Contrôler tout recouvrement le même jour entre les alias d'un titre.
    dupe = names[names.duplicated(["security_id", "date"], keep=False)]
    disagree = dupe.groupby(["security_id", "date"]).close.nunique().gt(1)
    names["native"] = names.symbol.eq(names.security_id.str.split("#").str[0])
    names = names.sort_values(
        ["security_id", "date", "admitted", "native", "symbol"], ascending=[True, True, False, False, True]
    ).drop_duplicates(["security_id", "date"])
    # Les séries "asof=-" de deux tickers peuvent avoir des échelles ajustées
    # différentes. Raccorder le nombre d'actions au renommage, puis conserver
    # tous les rapports du fournisseur à l'intérieur de chaque segment.
    g = names.groupby("security_id", sort=False)
    previous_name = g.symbol.shift()
    changed = previous_name.notna() & previous_name.ne(names.symbol)
    factor = names.adj_close / names.close
    previous_factor = factor.groupby(names.security_id).shift()
    previous_close = g.close.shift()
    multipliers = pd.Series(1.0, index=names.index)
    names["rename_factor_raw"] = np.nan
    names["rename_factor_used"] = np.nan
    if events is not None:
        applicable = events[
            events.kind.isin(["forward_splits", "reverse_splits", "stock_dividends", "cash_dividends"])
        ].copy()
        applicable["date"] = pd.to_datetime(applicable.ex_date, errors="coerce")
        by_day = {day: part for day, part in applicable.groupby("date")}
    else:
        by_day = {}
    for ix, r in names.loc[changed].iterrows():
        target = 1.0
        cash = 0.0
        ev = by_day.get(r.date)
        if ev is not None:
            subset = ev[ev.symbol.isin([r.symbol, previous_name.at[ix]])]
            for a in subset.itertuples():
                if a.kind == "cash_dividends" and a.rate > 0:
                    cash += a.rate
                elif a.kind == "stock_dividends" and a.rate > 0:
                    target *= a.rate
                elif a.kind in ("forward_splits", "reverse_splits") and a.new_rate > 0 and a.old_rate > 0:
                    target *= a.new_rate / a.old_rate
        if cash and target == 1.0 and previous_close.at[ix] > cash:
            target /= 1 - cash / previous_close.at[ix]
        before = previous_factor.at[ix]
        after = factor.at[ix]
        if np.isfinite(before) and np.isfinite(after) and before > 0 and after > 0:
            names.at[ix, "rename_factor_raw"] = after / before
            names.at[ix, "rename_factor_used"] = target
            multipliers.at[ix] = target * before / after
    names["adj_close"] = names.adj_close * multipliers.groupby(names.security_id).cumprod()
    names["ret_adj"] = names.groupby("security_id").adj_close.pct_change(fill_method=None)
    prior = names.groupby("security_id").ret_adj.shift()
    reversed_move = (prior.ge(1) & names.ret_adj.le(-0.5)) | (prior.le(-0.5) & names.ret_adj.ge(1))
    names["suspect_print"] = names.ret_adj.ge(3) | names.ret_adj.le(-0.9) | reversed_move
    return mapped, names, disagree[disagree].reset_index()[["security_id", "date"]]
