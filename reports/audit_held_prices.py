"""H53 et H55 · Contrôle des prix sur les titres réellement détenus.

Aucun moteur de portefeuille ni signal recalculé. Les montants des ordres
ne servent qu'au relevé facultatif des quantités implicites. Par défaut,
vérification hors ligne et en lecture seule des sources et du relevé publié.
La sortie standard est l'unique destination des tableaux de diagnostic.
"""

import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
from lxml import html

pa.set_cpu_count(2)
pa.set_io_thread_count(2)
ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "reports/lab_2026-11"
HERE = LAB / "controle_2026-12-21/cotations"
DATA = ROOT / "data"
FIRST = pd.Timestamp("1972-01-01")
LAST = pd.Timestamp("2024-12-31")
JOIN = pd.Timestamp("1997-01-01")
ALPACA = pd.Timestamp("2016-01-01")
IDS = ["date", "ticker"]
CASES = {
    "H53": "historical",
    "H55": "full",
    "H55_97": "post",
    "H55_97_17": "historical",
    "H55_18": "design",
}


def require(ok, *msg):
    if not ok:
        raise ValueError("Écart " + " ".join(map(str, msg)))


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def metadata(path):
    return json.loads(path.read_text(encoding="utf-8"))


def manifest():
    traces = {}
    for family, members in [
        ("early_rotation", ("historical_members",)),
        ("long_rotation", ("historical_members", "dated_members")),
    ]:
        root = LAB / family / "results"
        rec = metadata(root / "manifest.json")
        for name in ("decisions.csv.gz", "trades.csv.gz"):
            traces[root / name] = rec["outputs"][name]
        entries = [
            f"data/{member}/{base}.parquet"
            for member in members
            for base in ("prices", "membership")
        ]
        entries.append("data/french/factors_data.parquet")
        if family == "early_rotation":
            entries.append("data/dated_caps/caps.parquet")
        for name in entries:
            path = ROOT / name
            require(
                traces.setdefault(path, rec["inputs"][name]) == rec["inputs"][name],
                name,
            )
    for path, sha in traces.items():
        require(digest(path) == sha, path, "empreinte")
    return len(traces)


def windows(decisions, trades):
    """Lire les mouvements d'inventaire sans montant ni reconstruction des poids.

    Une vente au rééquilibrage n'éteint que les titres sortant de la cible.
    Un blocage maintient l'état antérieur. Les deux dates d'une plage sont
    incluses pour contrôler les prix. La variation finissant le jour de l'achat
    est exclue des diagnostics de variation en détention.
    """
    dates = decisions.execution
    require(dates.is_unique and dates.is_monotonic_increasing, "dates des décisions")
    targets = {
        d: set(t.split("|")) for d, t in zip(dates, decisions.selected, strict=True)
    }
    require(
        trades.date.is_monotonic_increasing and not trades.duplicated(IDS).any(),
        "journal",
    )
    require(set(targets) <= set(trades.date), "décision sans opération")
    held = {}
    spans = []
    for date, block in trades.groupby("date"):
        action = dict(zip(block.ticker, block.side, strict=True))
        moved = {}
        for ticker, side in action.items():
            moved.setdefault(side, set()).add(ticker)
        require(
            set(moved) <= {"buy", "sell", "exit", "final", "blocked"},
            "opération inconnue",
        )
        stopped = {v for v in action if action[v] in ("exit", "final")}
        if date in targets:
            blocked = moved.get("blocked", set())
            next_names = (targets[date] - blocked) | (blocked & held.keys())
            require(not (stopped & next_names), date, "sortie conservée")
            require(moved.get("buy", set()) <= next_names, date, "achat inattendu")
            require(moved.get("sell", set()) <= held.keys(), date, "vente sans titre")
        else:
            require(set(action.values()) <= {"exit", "final"}, date, "ordre hors revue")
            next_names = held.keys() - stopped
        require(stopped <= held.keys(), date, "sortie sans titre")
        for name in sorted(held.keys() - next_names):
            require(
                action.get(name) in ("sell", "exit", "final"),
                date,
                name,
                "vente absente",
            )
            spans.append((name, held.pop(name), date, action[name]))
        for name in sorted(next_names - held.keys()):
            require(action.get(name) == "buy", date, name, "entrée absente")
            held[name] = date
    require(not held, "inventaire final")
    return pd.DataFrame(spans, columns=["ticker", "start", "stop", "end_order"])


def load_windows(label):
    folder = LAB / ("early_rotation" if label == "H53" else "long_rotation") / "results"
    keys = ["period"] + (["case", "code"] if label == "H53" else [])

    def table(file, columns, day):
        t = pd.read_csv(
            folder / (file + ".csv.gz"), usecols=keys + columns, parse_dates=[day]
        )
        if label == "H53":
            t = t[t.code.eq("H53") & t.case.eq("base")]
        t = t[t.period.eq(CASES[label])].drop(columns=keys)
        require(t[day].between(FIRST, LAST).all(), label, day)
        return t

    goals = table("decisions", ["execution", "selected"], "execution")
    trades = table("trades", ["date", "id", "side"], "date").rename(
        columns={"id": "ticker"}
    )
    require(
        goals.selected.map(lambda x: len(set(x.split("|"))) == 20).all(),
        label,
        "cibles",
    )
    require(
        len(goals)
        == {"H53": 100, "H55": 212, "H55_97": 112, "H55_97_17": 84, "H55_18": 28}[
            label
        ],
        label,
    )
    return windows(goals, trades), trades


def exposure(spans, trades, days):
    starts = days.get_indexer(spans.start)
    stops = days.get_indexer(spans.stop)
    require((starts >= 0).all() and (stops > starts).all(), "séances de détention")
    lengths = 1 + stops - starts
    sessions = np.concatenate(
        [np.arange(i, j + 1) for i, j in zip(starts, stops, strict=True)]
    )
    values = pd.DataFrame(
        {
            "date": days[sessions],
            "ticker": np.repeat(spans.ticker.to_numpy(), lengths),
            "before": sessions != np.repeat(starts, lengths),
            "after": sessions != np.repeat(stops, lengths),
        }
    )
    result = values.merge(trades, on=IDS, how="outer", validate="1:1")
    # Un achat entièrement bloqué ne crée jamais de position.
    result = result[~(result.side.eq("blocked") & result.before.isna())]
    require(result.before.notna().all(), "opération sans exposition")
    return result


def shared_exposures(days):
    all_days = {}
    for label in CASES:
        spans, events = load_windows(label)
        d = exposure(spans, events, days)
        all_days[label] = d.set_index(IDS).sort_index()
    common = all_days["H55"].loc[:"1996-12-31"]
    require(common.index.equals(all_days["H53"].index), "H53 et H55 avant 1997")
    pd.testing.assert_frame_equal(
        common.loc[:"1996-12-30"], all_days["H53"].loc[:"1996-12-30"]
    )
    require(
        all_days["H55_97_17"].index.equals(all_days["H55_97"].loc[:"2017-12-31"].index),
        "deux départs identiques de 1997",
    )
    masks = pd.concat({k: v.before for k, v in all_days.items()}, axis=1)
    pool = masks.notna().reset_index()
    pool["before"] = masks.eq(True).any(axis=1).to_numpy()
    pool["after"] = (
        pd.concat({k: v.after for k, v in all_days.items()}, axis=1)
        .reindex(masks.index)
        .eq(True)
        .any(axis=1)
        .to_numpy()
    )
    # Les opérations sur un même couple de dates peuvent différer selon le départ.
    events = pd.concat([x.side for x in all_days.values()], axis=1).reindex(masks.index)
    pool["trade"] = events.isin(["buy", "sell", "final"]).any(axis=1).to_numpy()
    pool["exit"] = events.eq("exit").any(axis=1).to_numpy()
    pool["block"] = events.eq("blocked").any(axis=1).to_numpy()
    return pool, all_days


def read_prices(pool):
    """N'extraire du jeu de l'étude que les cours aux dates de détention."""
    pieces = []
    for name, start, end in (
        ("historical_members", FIRST, JOIN - pd.Timedelta(days=1)),
        ("dated_members", JOIN, LAST),
    ):
        sub = pool[pool.date.between(start, end)]
        keys = sorted(set(sub.ticker))
        folder = DATA / name
        fields = IDS + ["close", "adj_close", "volume", "source"]
        if name == "dated_members":
            fields += ["dividends", "stock_splits"]
        values = pd.read_parquet(
            folder / "prices.parquet",
            columns=fields,
            filters=[
                ("date", ">=", start),
                ("date", "<=", end),
                ("ticker", "in", keys),
            ],
        )
        frame = sub.merge(values, on=IDS, how="left", validate="1:1")
        del values
        members = pd.read_parquet(
            folder / "membership.parquet", filters=[("ticker", "in", keys)]
        )
        links = frame[IDS].merge(members, on="ticker")
        valid = links[
            (links.date >= links.start) & (links.end.isna() | (links.date < links.end))
        ]
        require(not valid.duplicated(IDS).any(), name, "plusieurs identités")
        member = pd.MultiIndex.from_frame(frame[IDS]).isin(
            pd.MultiIndex.from_frame(valid[IDS])
        )
        require(np.array_equal(~member, frame.exit), name, "appartenance et sortie")
        pieces.append(frame)
    return pd.concat(pieces, ignore_index=True)


def previous_observations(frame):
    """Rattacher la dernière marque disponible pendant l'exposition courante."""
    out = frame.sort_values(["ticker", "date"]).reset_index(drop=True)
    out["observed"] = out.adj_close.gt(0) & out.source.ne("carried-patch").fillna(False)
    require(
        (out.observed | ~out.trade).all() and (out.observed | out.before).all(),
        "achat ou vente sans observation",
    )
    group = out["episode"] = (~out.before).cumsum()
    for field in ("date", "adj_close", "close", "source"):
        val = out[field].where(out.observed)
        out["prev_" + field] = val.groupby(group).ffill().shift().where(out.before)
    require(out.prev_date.notna().equals(out.before), "ancrages")
    require(
        group.groupby(out.ticker).min().gt(0).all()
        and out.groupby(group).ticker.nunique().eq(1).all(),
        "chevauchement des détentions",
    )
    active = out.observed & out.before
    out["relative"] = (out.adj_close / out.prev_adj_close).where(active)
    out["raw"] = (out.close / out.prev_close).where(active)
    out["join"] = active & out.source.ne(out.prev_source)
    return out


def study():
    days = pd.read_parquet(
        DATA / "french/factors_data.parquet",
        columns=[],
        filters=[("date", ">=", FIRST), ("date", "<=", LAST)],
    ).index
    require(
        days[0] == pd.Timestamp("1972-01-03")
        and days[-1] == LAST
        and days.is_unique
        and days.is_monotonic_increasing,
        "calendrier",
    )
    pool, accounts = shared_exposures(days)
    obs = previous_observations(read_prices(pool))
    return days, obs, accounts


# Étiquettes de séries historiques, distinctes des symboles observés en séance.
# Les substitutions sont documentées dans RAPPORT.md. En particulier, le
# repreneur SW et la nouvelle Fox ne sont pas la ligne historique à la sortie.
TICKERS = {"SKYD": "VIAC", "WRK": "SW"}
REUSED = {"WRK": "2024-07-08", "FOX-201903": "2019-03-20", "FOXA-201903": "2019-03-20"}
# Alias observés pendant les seules plages du journal. Les deux dates
# correspondent aux expositions extrêmes et ne datent pas un changement de nom.
ALIASES = (
    ("BALL#0", "2019-04-02", "2021-04-05", "BLL"),
    ("COR#0", "2016-01-04", "2016-01-05", "ABC"),
    ("ELV#0", "2017-10-03", "2018-07-03", "ANTM"),
    ("GEN#0", "2016-10-04", "2017-10-03", "SYMC"),
    ("GL#0", "2017-04-04", "2017-07-05", "TMK"),
    ("JEF#0", "2017-04-04", "2017-07-05", "LUK"),
    ("MRSH#0", "2016-10-04", "2022-07-05", "MMC"),
    ("SW#0", "2024-07-02", "2024-07-05", "WRK"),
    ("TT#0", "2019-07-02", "2019-10-02", "IR"),
)
CHILDREN = {
    ("BBWI", "2021-08-03"): ("VSCO", 1 / 3),
    ("BWA", "2023-07-05"): ("PHIN", 1 / 5),
    ("GE", "2024-04-02"): ("GEV", 1 / 4),
    ("FOX-201903", "2019-03-19"): ("FOX", 1 / 3),
    ("FOXA-201903", "2019-03-19"): ("FOXA", 1 / 3),
}


def identify(rows):
    names = rows.ticker.str.replace(r"-\d{6}$", "", regex=True).str.replace("-", ".")
    names = names.replace(TICKERS)
    names = names.mask((rows.ticker == "BBWI") & (rows.date < "2021-08-03"), "LB")
    names = names.mask((rows.ticker == "WBD") & (rows.date < "2022-04-11"), "DISCA")
    for ticker, stub in (("FOX-201903", "TFCF"), ("FOXA-201903", "TFCFA")):
        names = names.mask(rows.ticker.eq(ticker) & rows.date.eq("2019-03-19"), stub)
    for ticker, limit in REUSED.items():
        names = names.mask(rows.ticker.eq(ticker) & rows.date.ge(limit))
    return (names + "#0").replace({"CTRA#0": "CTRA#1"})


def historical_symbol(rows):
    """Revenir au symbole daté à partir de la table des exceptions documentées."""
    symbol = rows.security_id.str.split("#").str[0]
    for ident, first, last, name in ALIASES:
        symbol = symbol.mask(
            rows.security_id.eq(ident) & rows.date.between(first, last), name
        )
    return symbol


def raw_auctions(rows, *, times=False):
    """Vérification directe des prix et volumes par symbole dans les lots SIP."""
    require(
        (rows.symbol.notna() | (rows.exit & ~rows.observed)).all(), "symbole absent"
    )
    rows = rows[rows.symbol.notna()]
    fields = ["symbol", "date", "close_price", "close_size", "close_time"]
    table = pd.read_parquet(
        DATA / "night/auctions_raw",
        columns=fields,
        filters=[
            ("symbol", "in", sorted(set(rows.symbol.dropna()))),
            ("date", ">=", ALPACA),
            ("date", "<=", LAST),
        ],
    )
    require(
        not table.duplicated(["symbol", "date"]).any(),
        "plusieurs enchères pour le même jour",
    )
    held = rows[["symbol", "date"]].merge(
        table, on=["symbol", "date"], how="left", validate="1:1"
    )
    local = pd.to_datetime(held.close_time, format="ISO8601", utc=True).dt.tz_convert(
        "America/New_York"
    )
    real = (
        held.close_size.gt(0)
        & held.close_price.gt(0)
        & held.date.dt.date.eq(local.dt.date)
    )
    for column in ("close_price", "close_size"):
        expected = held[column].where(real)
        require(
            np.array_equal(
                rows[column].to_numpy(dtype=float),
                expected.to_numpy(dtype=float),
                equal_nan=True,
            ),
            column,
            "enchères non reproduites",
        )
    if times:
        held["timestamp"] = local.dt.tz_localize(None)
        return held[real][["symbol", "date", "timestamp"]]
    return int(real.sum())


def independent_prices(codes):
    sec = pd.read_parquet(
        DATA / "universe_clean/securities_dev.parquet",
        columns=["security_id", "symbol", "cik", "adjustment_fallback"],
        filters=[("security_id", "in", codes)],
    )
    require(
        set(sec.security_id) == set(codes) and sec.security_id.is_unique,
        "segments indépendants",
    )
    bars = pd.read_parquet(
        DATA / "universe_clean/prices_dev.parquet",
        columns=[
            "ts_utc",
            "security_id",
            "close",
            "adj_close",
            "traded",
            "volume",
            "suspect_print",
        ],
        filters=[
            ("security_id", "in", codes),
            ("ts_utc", ">=", ALPACA.tz_localize("UTC")),
            ("ts_utc", "<=", pd.Timestamp("2024-12-31T23:59:59Z")),
        ],
    )
    bars["date"] = (
        bars.pop("ts_utc")
        .dt.tz_convert("America/New_York")
        .dt.tz_localize(None)
        .dt.normalize()
    )
    bars = bars[
        bars.traded
        & bars.volume.gt(0)
        & bars.close.gt(0)
        & bars.date.between(ALPACA, LAST)
    ]
    key = ["security_id", "date"]
    bars = bars.rename(
        columns={"close": "bar", "adj_close": "adjusted_bar", "volume": "bar_volume"}
    ).drop(columns="traded")
    auctions = pd.read_parquet(
        DATA / "night/auction_prices.parquet",
        columns=key
        + ["symbol", "close_price", "close_size", "close_time", "matched", "n_matched"],
        filters=[
            ("security_id", "in", codes),
            ("date", ">=", ALPACA),
            ("date", "<=", LAST),
        ],
    )
    local = pd.to_datetime(
        auctions.pop("close_time"), format="ISO8601", utc=True
    ).dt.tz_convert("America/New_York")
    complete = (
        (auctions.close_size > 0)
        & (auctions.close_price > 0)
        & (auctions.date.dt.date == local.dt.date)
    )
    auctions = auctions[complete].drop_duplicates(key, keep=False)
    require(not auctions.duplicated(["symbol", "date"]).any(), "enchère ambiguë")
    return bars.merge(auctions, on=key, how="outer", validate="1:1"), sec


def actions(catalogue):
    cash = pd.read_parquet(
        DATA / "universe/cash_dividends_dev.parquet",
        columns=["symbol", "ex_date", "rate"],
        filters=[("ex_date", ">=", ALPACA), ("ex_date", "<=", LAST)],
    ).drop_duplicates()
    for name, date, payments in [
        ("CTRA", "2022-08-12", [0.15, 0.50]),
        ("FANG", "2024-08-15", [0.90, 1.44]),
    ]:
        sel = cash.symbol.eq(name) & cash.ex_date.eq(date)
        require(
            sorted(cash.loc[sel, "rate"]) == payments,
            name,
            "deux composantes de dividende",
        )
        cash.loc[sel, "rate"] = sum(payments)
    cash = cash.drop_duplicates().drop_duplicates(["symbol", "ex_date"], keep=False)
    split = pd.read_parquet(
        DATA / "universe/corporate_actions_dev.parquet",
        columns=[
            "kind",
            "symbol",
            "ex_date",
            "old_rate",
            "new_rate",
            "source_symbol",
            "source_rate",
            "new_symbol",
        ],
        filters=[("ex_date", ">=", "2016-01-01"), ("ex_date", "<=", "2024-12-31")],
    )
    split["ex_date"] = pd.to_datetime(split.ex_date)
    mult = split[split.kind.isin(["forward_splits", "reverse_splits"])].copy()
    mult["multiple"] = mult.new_rate / mult.old_rate
    out = catalogue.copy()
    # Comparer la table des symboles aux enchères qui en disposent.
    out["has_auction"] = out.close_price.notna()
    expected = historical_symbol(out)
    require(
        (out.symbol.isna() | out.symbol.eq(expected)).all(),
        "correspondance des symboles",
    )
    out["symbol"] = expected
    index = pd.MultiIndex.from_arrays([out.symbol, out.date])
    for name, frame in [("multiple", mult), ("rate", cash)]:
        src = (
            frame[["symbol", "ex_date", name]]
            .drop_duplicates()
            .drop_duplicates(["symbol", "ex_date"], keep=False)
        )
        out[name] = src.set_index(["symbol", "ex_date"])[name].reindex(index).to_numpy()
    out["from_document"] = False
    # La division de Hormel est documentée séparément, sans utiliser le taux
    # constaté dans la série à contrôler comme référence indépendante.
    day = (out.ticker == "HRL") & out.date.eq("2016-02-10")
    require(day.sum() == 1 and out.loc[day, "multiple"].isna().all(), "HRL")
    out.loc[day, "multiple"] = 2.0
    out.loc[day, "from_document"] = True
    out["child"] = ""
    out["ratio"] = 0.0
    rights = split[split.kind.eq("spin_offs")].copy()
    for (ticker, date), (name, ratio) in CHILDREN.items():
        at = out.ticker.eq(ticker) & out.date.eq(date)
        require(at.sum() == 1, ticker, "scission")
        match = rights[rights.ex_date.eq(date) & rights.new_symbol.eq(name)]
        if len(match):
            require(
                len(match) == 1
                and match.source_symbol.iat[0] == ticker
                and np.isclose(match.new_rate.iat[0] / match.source_rate.iat[0], ratio),
                ticker,
                "quotité",
            )
        else:
            require(
                ticker in ("BBWI", "FOX-201903", "FOXA-201903"), "scission non recensée"
            )
            out.loc[at, "from_document"] = True
        if ticker in ("FOX-201903", "FOXA-201903"):
            out.loc[at, "multiple"] = 0.736817
        out.loc[at, "child"] = name
        out.loc[at, "ratio"] = ratio
    return out


def gross(now, previous, split, dividend, child):
    """Variation isolée des droits d'une action, aucun réemploi du produit."""
    return (now * split + dividend + child) / previous


def independent(frame):
    recent = frame[frame.date >= ALPACA].copy()
    recent["security_id"] = identify(recent)
    children = {v[0] + "#0" for v in CHILDREN.values()}
    names = sorted(set(recent.security_id.dropna()) | (children - {"VSCO#0"}))
    q, sec = independent_prices(names)
    # VSCO est conservé sous une autre étiquette dans le fichier nettoyé.
    # Revenir aux deux lots bruts datés évite d'utiliser ce raccord.
    vsco = paired_child()
    q = pd.concat([q, vsco], ignore_index=True)
    # La série historique de 21CF reste FOX/FOXA jusqu'au 18 mars, puis
    # tient compte des deux identités distinctes pour le 19 uniquement.
    ref = recent.merge(q, on=["security_id", "date"], how="left", validate="m:1")
    ir = pd.read_parquet(
        DATA / "night/auctions_raw/batch_0088.parquet",
        columns=["symbol", "date", "close_price", "close_size", "close_time"],
        filters=[
            ("symbol", "=", "IR"),
            ("date", ">=", pd.Timestamp("2019-07-02")),
            ("date", "<=", pd.Timestamp("2019-10-02")),
        ],
    )
    sel = ref.ticker.eq("TT") & ref.date.lt("2020-03-02")
    require(
        len(ir) == sel.sum()
        and ir.date.is_unique
        and ir.close_size.gt(0).sum() == 64
        and ref.loc[sel, "close_price"].isna().all(),
        "enchères IR",
    )
    ir = ir[ir.close_size.gt(0) & ir.close_price.gt(0)]
    for c in ("symbol", "close_price", "close_size"):
        ref.loc[sel, c] = ref.loc[sel, "date"].map(ir.set_index("date")[c])
    out = actions(ref)
    for field in ("bar", "close_price", "adjusted_bar", "security_id", "symbol"):
        previous = out.set_index(["ticker", "date"])[field]
        key = pd.MultiIndex.from_arrays([out.ticker, out.prev_date])
        out["prev_" + field] = previous.reindex(key).to_numpy()
    for field in ("bar", "close_price"):
        part = out.child.ne("")
        opening = q.set_index(["security_id", "date"])[field]
        portions = pd.MultiIndex.from_arrays(
            [out.loc[part, "child"] + "#0", out.loc[part, "date"]]
        )
        out["child_" + field] = 0.0
        out.loc[part, "child_" + field] = opening.reindex(portions).to_numpy()
        compare = gross(
            out[field],
            out["prev_" + field],
            out.multiple.fillna(1),
            out.rate.fillna(0),
            out.ratio * out["child_" + field],
        )
        out["return_" + field] = compare
        out["gap_" + field + "_bp"] = (out.relative - compare) * 10_000
    stable = out.security_id.eq(out.prev_security_id)
    out["adjusted_bp"] = (
        out.relative - out.adjusted_bar / out.prev_adjusted_bar
    ).where(stable) * 10_000
    out["auction_bar_bp"] = (out.close_price / out.bar - 1) * 10_000
    out["active"] = out.before & out.observed & out.prev_date.ge(ALPACA)
    out["distrib"] = out.rate.notna() | out.dividends.gt(0)
    out["event"] = out.multiple.notna() | out.child.ne("")
    out["fallback"] = out.security_id.map(
        sec.set_index("security_id").adjustment_fallback
    )
    return out


def paired_child():
    date = pd.Timestamp("2021-08-03")
    bar = pd.read_parquet(
        DATA / "universe/extra_dev_raw/batch_00058.parquet",
        filters=[
            ("symbol", "=", "VSCO"),
            ("ts_utc", "=", date.tz_localize("America/New_York").tz_convert("UTC")),
        ],
    )
    au = pd.read_parquet(
        DATA / "night/auctions_raw/batch_0177.parquet",
        filters=[("symbol", "=", "VSCO"), ("date", "=", date)],
    )
    require(
        len(bar) == len(au) == 1 and bar.volume.iat[0] > 0 and au.close_size.iat[0] > 0,
        "cotation de Victoria's Secret",
    )
    return pd.DataFrame(
        [
            {
                "date": date,
                "security_id": "VSCO#0",
                "symbol": "VSCO",
                "bar": bar.close.iat[0],
                "close_price": au.close_price.iat[0],
            }
        ]
    )


def fold(value):
    """Normaliser la typographie pour les libellés, en gardant les classes."""
    return re.sub("[^A-Z0-9]", "", value.upper())


def holdings(body, accession, total):
    """Tableau de placements inclus dans le premier document SEC du dépôt.

    Seuls les inventaires complets sont acceptés. Les lignes sont fictives
    dans les tests unitaires. Les dépôts réels sont rapprochés au dollar près
    de leur total et du nombre de titres consignés dans le journal de collecte.
    """
    base = body.decode("latin-1").split("</DOCUMENT>", 1)[0]
    rows = []

    def named(raw, shares, usd):
        title = " ".join(raw.split()).strip()
        title = re.sub(r"(?:[. *]|\([a-z]\))+$", "", title)
        rows.append((title, int(shares.replace(",", "")), int(usd.replace(",", ""))))

    if re.search(r"<html", base, re.IGNORECASE):
        tree = html.fromstring(base)
        active = False
        for line in tree.xpath("//tr"):
            cells = [
                " ".join(c.text_content().replace("$", "").split())
                for c in line.xpath("th|td")
            ]
            cells = [s for s in cells if s]
            if not cells:
                continue
            if fold("".join(cells)) == "COMMONSTOCKSSHARESVALUE":
                active = True
            if not active:
                continue
            if re.match("Total (?:Investments|Common Stocks)", cells[0], re.IGNORECASE):
                subtotal = int(cells[-1].replace(",", ""))
                break
            if len(cells) >= 3 and all(
                c.replace(",", "").isdigit() for c in cells[-2:]
            ):
                named(" ".join(cells[:-2]), *cells[-2:])
        else:
            raise ValueError(f"{accession} total HTML absent")
    else:
        start = re.search(r"(?im)^\s*COMMON STOCKS?\s+SHARES\s+VALUE", base)
        end = re.search(r"(?im)^\s*Total (?:Investments|Common Stocks)", base)
        require(
            start and end and start.end() < end.start(), accession, "bornes du tableau"
        )
        amounts = re.findall(r"\d[\d,]{7,}", base[end.start() : end.start() + 190])
        subtotal = int(amounts[1].replace(",", ""))
        lines = base[start.end() : end.start()].splitlines()
        for i, line in enumerate(lines):
            if re.fullmatch(
                r"\s*(?:DECEMBER 31|SEPTEMBER 30),\s*\d{4}\s*", line, re.IGNORECASE
            ):
                continue
            fields = re.fullmatch(
                r"(.+?\S)\s+([0-9][0-9,]+)\s+\$?\s*([0-9][0-9,]+)\s*", line
            )
            if fields:
                left = lines[i - 1] + " " if line.startswith("  ") else ""
                named(left + fields[1], fields[2], fields[3])
    if accession == "0001193125-19-302203":
        distinct = list(dict.fromkeys(rows))
        require(len(distinct) == len(rows) - 3, "bloc répété de septembre 2019")
        rows = distinct
    require(
        subtotal == total == sum(r[-1] for r in rows), accession, "valorisation totale"
    )
    result = pd.DataFrame(rows, columns=["issuer", "shares", "value_usd"])
    result["key"] = result.issuer.map(fold)
    return result


def read_spy(days):
    journal = pd.read_csv(LAB / "dated_spy/filings.csv", parse_dates=["as_of", "filed"])
    require(
        journal.as_of.le(LAST).all()
        and journal.filed.le(LAST).all()
        and (journal.filed >= journal.as_of).all()
        and journal.accession.is_unique,
        "dates des dépôts",
    )
    inventories = {}
    for row in journal.itertuples():
        path = DATA / "dated_spy" / (row.accession + ".txt")
        require(path.stem == row.accession and digest(path) == row.sha256, "SEC", path)
        positions = holdings(path.read_bytes(), row.accession, row.total_usd)
        require(row.holdings == len(positions), row.accession, "nombre de lignes")
        right = positions.sort_values("value_usd", ascending=False).head(10)
        require(
            right.value_usd.sum() == row.top10_usd,
            row.accession,
            "contrôle du total des dix premières lignes",
        )
        d = days[days.searchsorted(row.as_of, side="right") - 1]
        require(
            pd.Timedelta(0) <= row.as_of - d <= pd.Timedelta(days=4),
            row.as_of,
            "calendrier",
        )
        if d in inventories:
            other = inventories[d]
            pd.testing.assert_frame_equal(other[positions.columns], positions)
            continue
        inventories[d] = positions.assign(
            date=d, statement=row.as_of, accession=row.accession
        )
    require(len(journal) == 48 and len(inventories) == 46, "inventaires")
    return pd.concat(inventories.values(), ignore_index=True)


def executions(accounts, prices):
    """Prix bruts observés aux transactions datées, sans quantités ni montants."""
    trades = pd.concat(
        [
            v.side.reset_index().assign(period=CASES[label])
            for label, v in accounts.items()
            if label != "H53"
        ],
        ignore_index=True,
    )
    ops = trades[trades.date.ge(ALPACA) & trades.side.isin(["buy", "sell", "final"])]
    view = ops.merge(prices, on=IDS, how="left", validate="m:1")
    require(view.bar.gt(0).all() and view.observed.all(), "exécution sans barre brute")
    view["nominal"] = view.close_price.fillna(view.bar)
    view["quote"] = np.where(view.close_price.notna(), "enchere", "barre")
    view["nominal_to_close"] = view.nominal / view.close
    view["identity"] = identity_flag(view)
    return view.sort_values(["period", "date", "ticker"])[
        [
            "period",
            "date",
            "ticker",
            "side",
            "security_id",
            "symbol",
            "source",
            "close",
            "adj_close",
            "bar",
            "bar_volume",
            "close_price",
            "close_size",
            "quote",
            "nominal",
            "nominal_to_close",
            "identity",
        ]
    ].reset_index(drop=True)


def identity_flag(rows):
    """Nature du rapprochement. L'unicité ne prouve pas l'identité juridique."""
    split = rows.ticker.str.replace(r"-\d{6}$", "", regex=True)
    cls = rows.symbol.isin(["BRK.B", "NWSA", "NWS", "GOOG", "GOOGL", "DISCA", "DISCK"])
    reuse = rows.symbol.isin(["FOX", "FOXA", "INFO", "LB", "SE", "IR", "CTRA"])
    return np.select(
        [
            rows.symbol.isna(),
            reuse,
            cls,
            split.ne(rows.symbol) | rows.ticker.ne(rows.symbol),
        ],
        ["incertaine", "reutilisation", "classe", "alias"],
        default="directe",
    )


def order_table(orders):
    ledger = pd.read_csv(
        LAB / "long_rotation/results/trades.csv.gz",
        usecols=["period", "date", "id", "side", "amount"],
        parse_dates=["date"],
    )
    include = ledger.date.between(ALPACA, LAST) & ledger.side.isin(
        ["buy", "sell", "final"]
    )
    columns = ["period", "date", "ticker", "side"]
    result = orders.merge(
        ledger[include].rename(columns={"id": "ticker"}),
        on=columns,
        how="outer",
        validate="1:1",
    ).sort_values(columns)
    require(
        len(result) == 3293
        and result.amount.notna().all()
        and result.nominal.gt(0).all(),
        "rapprochement des montants aux cours bruts",
    )
    result["quantity"] = result.pop("amount").abs() / result.nominal
    result["date"] = result.date.dt.strftime("%Y-%m-%d")
    return result.reset_index(drop=True)


def order_evidence():
    """Cotations indépendantes et quantités implicites des opérations H55 dès 2016.

    Clé (period, date ISO, ticker correspondant à id, side). Aucun solde ni
    scénario. Les sorties de l'indice n'ont pas d'enchère du titre supprimé.
    """
    manifest()
    _, obs, accounts = study()
    paired = independent(obs)
    raw_auctions(paired)
    return order_table(executions(accounts, paired))


def spy_identity(rows, book, names):
    """Associer les émetteurs par date et libellé, sans faire intervenir les prix."""
    pairs = (
        names.assign(date=names.dates.str.split("|"))
        .explode("date")
        .drop(columns="dates")
    )
    pairs["date"] = pd.to_datetime(pairs.date)
    expected = rows[rows.date.isin(book.date)]
    require(
        not pairs.duplicated(IDS).any() and not pairs.duplicated(["date", "key"]).any(),
        "identité SPY ambiguë",
    )
    require(
        set(map(tuple, pairs[IDS].values)) == set(map(tuple, expected[IDS].values)),
        "table des émetteurs",
    )
    linked = expected.merge(pairs, on=IDS, validate="1:1").merge(
        book, on=["date", "key"], how="left", validate="1:1"
    )
    require(
        linked.shares.gt(0).all() and linked.value_usd.gt(0).all(), "ligne SPY absente"
    )
    return linked.sort_values(["ticker", "date"]).reset_index(drop=True)


def later_splits(dates, split_ratio):
    """Divisions du fournisseur postérieures à l'arrêté, jusqu'à la borne 2024.

    Ce seul calcul explicatif d'unités historiques ne participe à aucune
    estimation, décision ou simulation. Les facteurs postérieurs sont inconnus.
    """
    day = pd.DatetimeIndex(dates)
    require(day.max() <= LAST and day.min() >= FIRST, "borne")
    out = np.ones(len(dates))
    for d, ratio in split_ratio:
        require(d <= LAST and d >= FIRST and ratio > 0, "division invalide")
        out[day < d] *= ratio
    return out


def series_units(rows):
    """Unité de la série mère, aussi pour une journée raccordée ou corrigée.

    Seuls l'étiquette de provenance et le champ des changements d'unité sont
    examinés en dehors des dates de détention. La source principale doit être
    unique sur toute la portion de l'archive pour chaque titre.
    """
    file = DATA / "dated_members/prices.parquet"
    labels = sorted(set(rows.ticker))
    data = pd.read_parquet(
        file,
        columns=IDS + ["stock_splits", "source"],
        filters=[
            ("ticker", "in", labels),
            ("date", ">=", pd.Timestamp("1992-01-01")),
            ("date", "<=", LAST),
        ],
    )
    base = data[~data.source.str.endswith(("-patch", "-splice"))]
    unique = base[["ticker", "source"]].drop_duplicates()
    require(len(unique) == len(labels) and unique.ticker.is_unique, "source principale")
    require(data.stock_splits.ge(0).all(), "facteurs d'unité")
    out = rows.copy()
    out["base"] = out.ticker.map(unique.set_index("ticker").source)
    out["factor"] = 1.0
    events = data[data.stock_splits.gt(0) & data.stock_splits.ne(1)]
    for ticker, group in events.groupby("ticker"):
        take = out.base.eq("yahoo") & out.ticker.eq(ticker)
        if take.any():
            out.loc[take, "factor"] = later_splits(
                out.loc[take, "date"], zip(group.date, group.stock_splits, strict=True)
            )
    return out


def spy_marks(days, frame):
    book = read_spy(days)
    require(len(book) == 23100, "inventaires distincts")
    names = pd.read_csv(HERE / "noms_spy.csv")
    viewed = spy_identity(frame, book, names)
    require(len(viewed) == 917 and viewed.ticker.nunique() == 465, "arrêtés")
    keys = viewed.groupby("key").ticker.nunique()
    require(
        set(keys[keys.gt(1)].index) == {"MONSANTOCO", "TIMEWARNERINC"},
        "réemploi de nom",
    )
    viewed["nominal"] = viewed.value_usd / viewed.shares
    viewed["scale"] = viewed.nominal / viewed.close
    viewed = series_units(viewed)
    viewed["raw_gap"] = viewed.close - viewed.nominal
    viewed["nominal_gap"] = viewed.close * viewed.factor - viewed.nominal
    viewed["rest"] = viewed.scale / viewed.factor
    viewed["residual_bp"] = 10_000 * (1 / viewed.rest - 1)
    # Un demi-centime par action et l'arrondi du total de la ligne au dollar.
    viewed["tolerance"] = 0.005 + 0.5 / viewed.shares
    viewed["diagnostic"] = np.select(
        [
            ~viewed.observed,
            viewed.raw_gap.abs().le(viewed.tolerance),
            viewed.nominal_gap.abs().le(viewed.tolerance),
        ],
        ["sans_cours", "direct", "divisions"],
        default="ecart",
    )
    return viewed


def caps_marks(frame):
    caps = pd.read_parquet(
        DATA / "dated_caps/caps.parquet",
        columns=IDS + ["PERMNO", "PRC", "SHROUT"],
        filters=[("date", "<=", pd.Timestamp("1995-12-31"))],
    )
    require(
        caps.date.nunique() == 52
        and caps.groupby("date").size().eq(500).all()
        and not caps.duplicated(IDS).any(),
        "semestres CRSP",
    )
    sub = frame[frame.date.isin(caps.date)]
    join = sub.merge(caps, on=IDS, how="left", validate="1:1").sort_values(
        ["ticker", "date"]
    )
    require((join.PERMNO.notna() | join.exit).all(), "PERMNO")
    require(
        join.groupby("ticker").PERMNO.nunique().max() == 1
        and join.groupby("PERMNO").ticker.nunique().max() == 1,
        "identités multiples",
    )
    join["ratio"] = join.PRC.abs() / join.close
    join["gap_usd"] = join.close - join.PRC.abs()
    join["reference"] = join.groupby("ticker").ratio.shift(1)
    join["residual_bp"] = 1e4 * (join.ratio / join.reference - 1)
    join["multi"] = join.reference / join.ratio
    join["issued"] = join.SHROUT / join.groupby("ticker").SHROUT.shift(1)
    join["same_episode"] = join.episode.eq(join.groupby("ticker").episode.shift(1))
    return join


def ex_date(record, days):
    """Séance de détachement ordinaire, dates d'inscription en séance uniquement."""
    record = pd.Timestamp(record)
    i = days.get_indexer([record])[0]
    lag = (
        2
        if record < pd.Timestamp("2017-09-05")
        else int(record < pd.Timestamp("2024-05-28"))
    )
    # Le changement de cycle lui-même ne fait pas partie des quatorze cas.
    require(i >= lag and ALPACA <= record <= LAST, record, "inscription")
    return days[i - lag]


def documents(prices, days, notes):
    """Vérifier séparément les montants bruts indépendants relevés dans les avis."""
    records = notes.copy()
    require(
        not records.duplicated(IDS).any()
        and records.gross.gt(0).all()
        and records.source.str.startswith("https://").all(),
        "avis de dividende",
    )
    require(
        records.date.eq(records.record.map(lambda t: ex_date(t, days))).all(),
        "calendrier des détachements",
    )
    linked = prices.merge(
        records.rename(columns={"source": "document"}),
        on=IDS,
        how="outer",
        validate="1:1",
    )
    review = linked.document.notna()
    require(
        linked.loc[review, "active"].eq(True).all(), "avis hors des dates de détention"
    )
    require(
        np.allclose(
            linked.loc[review, "rate"],
            linked.loc[review, "archive"],
            rtol=0,
            atol=1e-10,
            equal_nan=True,
        ),
        "dividende initial",
    )
    # Les distributions de l'étude sont parfois dans l'unité modifiée des
    # cours. Ce test localise les différences, il ne détermine pas les taux.
    linked["scaled"] = linked.dividends * linked.bar / linked.close
    gap = (linked.scaled - linked.rate.fillna(0)).abs()
    require(
        (linked.active & gap.gt(0.001)).equals(review),
        "inventaire des différences de dividende",
    )
    linked["rate_with_proof"] = linked.gross.fillna(linked.rate).fillna(0.0)
    linked["pair_auction"] = linked.gap_close_price_bp.notna()
    linked["raw_bp"] = linked.gap_close_price_bp.fillna(linked.gap_bar_bp)

    def pair_field(name):
        return linked[name + "close_price"].where(
            linked.pair_auction, linked[name + "bar"]
        )

    ratio = gross(
        pair_field(""),
        pair_field("prev_"),
        linked.multiple.fillna(1),
        linked.rate_with_proof,
        linked.ratio * pair_field("child_"),
    )
    linked["reference"] = ratio.where(linked.active)
    linked["gap_bp"] = 10_000 * (linked.relative - ratio)
    require(linked.gap_bp.notna().equals(linked.active), "variation sans contrepartie")
    require(
        linked.loc[review, "gap_bp"].abs().le(0.01).all(), "observation avec communiqué"
    )
    return linked.sort_values(["ticker", "date"]).reset_index(drop=True)


def account(rows, ledgers, label):
    """Le jour de l'entrée peut différer d'un compte à l'autre."""
    ledger = ledgers[label]
    take = rows[rows[label]].copy()
    key = pd.MultiIndex.from_frame(take[IDS])
    matched = ledger.reindex(key)
    require(matched.before.notna().all(), "position non retrouvée")
    before = matched.before.to_numpy()
    require((take.before | ~before).all(), label, "historique")
    take["held"] = before
    take["order"] = matched.side.isin(["buy", "sell", "final"]).to_numpy()
    take["forced"] = matched.side.eq("exit").to_numpy()
    take["refused"] = matched.side.eq("blocked").to_numpy()
    return take


def n(mask):
    return int(mask.sum())


def count_by(values):
    return {str(k): int(v) for k, v in values.value_counts().items()}


def biggest(values):
    if not values.notna().any():
        return None
    return round(float(values.abs().max()), 6)


def states(rows):
    observed = rows.observed & rows.held
    forced = rows.forced
    traded = rows.order
    insufficient = ~rows.volume.gt(0).fillna(False)
    require(
        (~traded | rows.observed).all() and (rows.held | rows.order).all(),
        "entrée ou opération sans observation",
    )
    effective = rows[observed]
    joins = effective[effective["join"]]
    return {
        "titres": rows.ticker.nunique(),
        "seances_titres": len(rows),
        "ordres": n(traded),
        "ordres_sans_volume_positif": n(traded & insufficient),
        "bloques": n(rows.refused),
        "retraits": n(forced),
        "retraits_sans_cours": n(forced & ~rows.observed),
        "variations": len(effective),
        "sans_cours_hors_retraits": n(rows.held & ~forced & ~rows.observed),
        "sources": count_by(effective.source),
        "raccords": len(joins),
        "raccord_max_pct": biggest(100 * (joins.relative - 1)),
        "mouvement_30_pct": n(effective.relative.sub(1).abs() >= 0.30),
    }


def recent_summary(rows):
    """Écarts de la variation de la ligne, sans pondération par le compte."""
    pairs = rows[rows.held & rows.active]
    diff = pairs.gap_bp.abs()
    sel = diff > 1
    actions = pairs.event
    days = pairs.distrib
    return {
        "seances_titres": len(rows),
        "titres": rows.ticker.nunique(),
        "barres": n(rows.bar.notna()),
        "encheres": n(rows.has_auction),
        "ordres": n(rows.order),
        "ordres_barre_seule": n(rows.order & ~rows.has_auction),
        "paires": len(pairs),
        "paires_encheres": n(pairs.pair_auction),
        "distributions": n(days),
        "divisions": n(actions & pairs.child.eq("")),
        "scissions": n(pairs.child.ne("")),
        "avis": n(pairs.document.notna()),
        "ecarts_avant_avis_sup_1pb": n(pairs.raw_bp.abs().gt(1)),
        "ecarts_sup_1pb": n(sel),
        "ecarts_sup_10pb": n(diff > 10),
        "ecarts_sup_100pb": n(diff > 100),
        "ecarts_sup_1pb_encheres": n(sel & pairs.pair_auction),
        "ecarts_sup_1pb_ordres": n(sel & pairs.order),
        "max_pb": biggest(diff),
        "max_pb_ordres": biggest(diff[pairs.order]),
        "max_pb_divisions_scissions": biggest(diff[actions]),
        "max_pb_distributions": biggest(diff[days]),
    }


def mark_summary(rows):
    if rows.empty:
        return {}
    # Les quotients de prix normalisés peuvent être comparés sur des arrêtés
    # successifs d'une position conservée, indépendamment de l'unité absolue.
    prev = rows.groupby("episode").rest.shift(1)
    movement = 1e4 * (prev / rows.rest - 1)
    return {
        "titres": rows.ticker.nunique(),
        "arretes": rows.date.nunique(),
        "couples": len(rows),
        "diagnostic": count_by(rows.diagnostic),
        "paires_sans_sortie": int(movement.count()),
        "ecarts_sup_10pb": n(movement.abs() > 10),
        "ecart_max_pb": biggest(movement),
    }


def crosscheck_anchors(marks, crsp, other):
    # Le ratio de la ligne de l'ETF retrouve le prix nominal d'une action.
    # Aucune quantité du compte simulé n'est utilisée.
    old = marks.merge(crsp[IDS + ["PRC"]], on=IDS, validate="1:1")
    early = old.nominal - old.PRC.abs()
    current = marks.merge(other[IDS + ["bar", "close_price"]], on=IDS, validate="1:1")
    recent = current.nominal - current.close_price.fillna(current.bar)
    require(
        recent.notna().all() and len(current) == len(marks[marks.date >= ALPACA]),
        "arrêtés récents",
    )
    require(recent.abs().le(current.tolerance).all(), "relevé SIP et déclaration")
    require(early.notna().all() and len(old) == 40, "double ancrage ancien")
    return {
        "ancien": len(old),
        "ancien_ok": n(early.abs().le(old.tolerance)),
        "ancien_max_usd": biggest(early),
        "recent": len(current),
        "recent_encheres": int(current.close_price.count()),
        "recent_max_usd": biggest(recent),
        "recent_ok": n(recent.abs().le(current.tolerance)),
    }


def crsp_summary(rows):
    changed = rows.residual_bp.abs() > 10
    paired = rows[rows.same_episode]
    jumps = paired[paired.residual_bp.abs() > 10]
    multiple = jumps.multi.round(4)
    require(rows.PRC.notna().all() and rows.observed.all(), "pointage CRSP")
    return {
        "arretes": rows.date.nunique(),
        "couples": len(rows),
        "permno": rows.PERMNO.nunique(),
        "prix_negatifs": n(rows.PRC < 0),
        "prix_negatifs_sur_ordres": n((rows.PRC < 0) & rows.trade),
        "prix_brut_ok": n(rows.gap_usd.abs() <= 0.005),
        "crsp_commun": n(rows.source.str.startswith("crsp")),
        "paires": int(rows.residual_bp.count()),
        "ecarts_sup_10pb": n(changed),
        "paires_sans_sortie": len(paired),
        "ecarts_sans_sortie_sup_10pb": len(jumps),
        "rapports_echelle": count_by(multiple),
        "quantites_ecart_relatif_median_pct": round(
            float((jumps.issued / jumps.multi - 1).abs().median() * 100), 6
        ),
    }


EARLY_CHILDREN = (
    ("F", "1998-04-08", "AFS-A-200011", 0.262085),
    ("MRO", "2011-07-01", "MPC", 0.5),
    ("ABT", "2013-01-02", "ABBV", 1.0),
)


def early_children(frame):
    """Confronter trois scissions à la cote de la ligne distribuée ce jour-là.

    Les stocks distribués viennent du même jeu multi-sources. On n'en lit
    que le prix le jour de la scission et les changements d'unité.
    """
    file = DATA / "dated_members/prices.parquet"
    records = []
    for ticker, when, child, fraction in EARLY_CHILDREN:
        day = pd.Timestamp(when)
        row = frame[frame.ticker.eq(ticker) & frame.date.eq(day)].copy()
        require(
            len(row) == 1
            and row.before.iat[0]
            and row.observed.iat[0]
            and day < ALPACA,
            ticker,
            "exposition lors de la scission",
        )
        quote = pd.read_parquet(
            file,
            columns=["source", "close"],
            filters=[("ticker", "=", child), ("date", "=", day)],
        )
        require(
            len(quote) == 1 and quote.close.iat[0] > 0, ticker, "cotation de la filiale"
        )
        events = pd.read_parquet(
            file,
            columns=IDS + ["stock_splits"],
            filters=[
                ("ticker", "in", [child, ticker]),
                ("source", "=", "yahoo"),
                ("stock_splits", ">", 0),
                ("date", ">", day),
                ("date", "<=", LAST),
            ],
        )

        def units(name, source, events=events):
            return (
                events.loc[events.ticker.eq(name), "stock_splits"].prod()
                if source == "yahoo"
                else 1.0
            )

        child_unit = units(child, quote.source.iat[0])
        parent_unit = units(ticker, row.source.iat[0])
        # Seule la clôture Yahoo est déjà ajustée par le facteur du jour.
        today = row.stock_splits.iat[0] if row.source.iat[0] == "yahoo" else 1.0
        row["child"] = child
        row["child_price"] = quote.close.iat[0] * child_unit
        row["quantity_right"] = fraction
        row["parent_price"] = row.close * parent_unit
        row["previous_price"] = row.prev_close * parent_unit * today
        row["reference"] = (
            row.parent_price + row.child_price * fraction
        ) / row.previous_price
        row["gap_bp"] = 1e4 * (row.relative - row.reference)
        row["basis"] = "filiale"
        records.append(row)
    return pd.concat(records, ignore_index=True)


def differences(frame, prices, accounts):
    """Les séances avec écart > 1 pb vérifiable hors de la série étudiée.

    Le seul repère de presse pour Grumman est un rapport de cours bruts.
    Les deux colonnes de facteurs incluent le 1, même pour une perte.
    """
    take = prices[prices.gap_bp.abs() > 1].copy()
    take["basis"] = np.where(take.pair_auction, "enchere", "barre")
    grumman = frame[frame.ticker.eq("GQ-199404") & frame.date.eq("1994-03-07")].copy()
    require(
        len(grumman) == 1
        and grumman.close.iat[0] == 54.125
        and grumman.prev_close.iat[0] == 39.875,
        "cours publiés de Grumman",
    )
    grumman["basis"] = "prix_seuls"
    grumman["reference"] = 54.125 / 39.875
    grumman["gap_bp"] = 1e4 * (grumman.relative - grumman.reference)
    keep = IDS + ["prev_date", "relative", "reference", "gap_bp", "basis"]
    base = pd.concat([grumman[keep], take[keep]], ignore_index=True).sort_values(
        ["date", "ticker"]
    )
    spin = early_children(frame)
    # Les observations conditionnelles viennent à la suite des 67 premières
    # afin de préserver l'ordre de la pièce initiale.
    df = pd.concat(
        [base, spin.loc[spin.gap_bp.abs() > 1, keep]], ignore_index=True
    ).rename(columns={"prev_date": "previous", "relative": "archived"})
    keys = pd.MultiIndex.from_frame(df[IDS])
    require(
        keys.is_unique and df.previous.lt(df.date).all() and df.reference.gt(0).all(),
        "références des écarts",
    )
    for label, ledger in accounts.items():
        df[label] = ledger.before.reindex(keys).eq(True).to_numpy(dtype=int)
    require(df[list(accounts)].sum(axis=1).gt(0).all(), "écart hors détention")
    return df[
        [
            "ticker",
            "date",
            "previous",
            "archived",
            "reference",
            "gap_bp",
            "basis",
            *accounts,
        ]
    ].reset_index(drop=True)


def csv_text(table):
    return table.to_csv(
        index=False, float_format="%.12f", date_format="%Y-%m-%d", lineterminator="\n"
    )


def component_check(frame):
    """Repérer les distributions complexes sans en déduire une erreur de prix.

    Le champ close peut déjà intégrer les divisions. On conserve les points
    étrangers aux deux conventions ordinaires, avec et sans facteur du jour.
    """
    sub = frame[frame.date.between("1992-01-01", "1996-12-31")].copy()
    file = DATA / "dated_members/prices.parquet"
    meta = pd.read_parquet(
        file,
        columns=IDS + ["source", "dividends", "stock_splits"],
        filters=[
            ("ticker", "in", sorted(set(sub.ticker))),
            ("date", ">=", pd.Timestamp("1992-01-01")),
            ("date", "<=", pd.Timestamp("1996-12-31")),
        ],
    )
    old = sub.drop(columns=["dividends", "stock_splits"]).merge(
        meta, on=IDS, how="left", validate="1:1", suffixes=("", "_other")
    )
    require(
        old.source.fillna("").eq(old.source_other.fillna("")).all(),
        "provenance 1992–1996",
    )
    current = frame[frame.date >= JOIN]
    both = pd.concat([old, current], ignore_index=True)
    tested = both[both.before & both.observed].copy()
    require(
        tested.dividends.notna().all() and tested.stock_splits.notna().all(),
        "opérations sur titres",
    )
    plain = gross(tested.close, tested.prev_close, 1, tested.dividends, 0)
    factor = gross(
        tested.close,
        tested.prev_close,
        tested.stock_splits.replace({0: 1}),
        tested.dividends,
        0,
    )
    tested["component_bp"] = 1e4 * np.minimum(
        (plain - tested.relative).abs(), (factor - tested.relative).abs()
    )
    unusual = tested[tested.component_bp.abs() > 1]
    require(
        set(zip(unusual.ticker, unusual.date.dt.strftime("%Y-%m-%d"), strict=True))
        == set(CHILDREN) | {(t, d) for t, d, _, _ in EARLY_CHILDREN},
        "opération atypique à vérifier",
    )
    return tested


def old_operations(test, anchors, frame):
    """Contrôles de valeurs implicites dans une unité ancrée aux arrêtés."""

    def event(ticker, date):
        day = test[test.ticker.eq(ticker) & test.date.eq(date)]
        require(len(day) == 1, ticker, date)
        return day.iloc[0]

    def scale(ticker, date):
        point = anchors[anchors.ticker.eq(ticker) & anchors.date.eq(date)]
        require(len(point) == 1, ticker, date)
        return point.ratio.iat[0]

    def implicit(day, before=1, after=1, multiple=1):
        return round(
            float(
                day.relative * day.prev_close * before - day.close * after * multiple
            ),
            6,
        )

    d = event("GQ-199404", "1994-03-07")
    f = event("GQ-199404", "1994-02-02")
    require(d.dividends == 0.5833 and f.dividends == 0.3, "Grumman")
    mar = event("GD", "1993-03-30")
    jun = event("GD", "1993-06-15")
    sep = event("GD", "1993-09-22")
    apr = event("GD", "1994-04-11")
    a, b, c = (
        scale("GD", "1992-12-31"),
        scale("GD", "1993-06-30"),
        scale("GD", "1994-06-30"),
    )
    # Les facteurs de deux opérations observées entre les deux arrêtés
    # décrivent le changement d'unité avant, entre et après les distributions.
    require(
        abs(a / b - mar.stock_splits * jun.stock_splits) < 1e-5
        and abs(b / c - apr.stock_splits) < 1e-5,
        "GD",
    )
    require(abs(scale("GD", "1993-12-31") - b) < 1e-5, "GD septembre")
    mid = jun.stock_splits * b
    nem = [
        frame[(frame.ticker == "NEM") & frame.date.eq(d)].iloc[0]
        for d in ("1987-10-08", "1987-10-09")
    ]
    first, last = scale("NEM", "1987-06-30"), scale("NEM", "1987-12-31")
    return {
        "GQ_fevrier_1994": implicit(f),
        "GQ_mars_1994": implicit(d),
        "GD_mars_1993": implicit(mar, a, mid),
        "GD_juin_1993": implicit(jun, mid, b),
        "GD_septembre_1993": implicit(sep, b, b),
        "GD_avril_1994": implicit(apr, b, c, 2),
        "NEM_8_ou_9_octobre_1987": [implicit(t, first, last) for t in nem],
    }


def ford_receipt(frame, components):
    """Les quotités publiées par la société et reconstituées par le fournisseur."""
    ford = frame[frame.ticker.eq("F") & frame.date.eq("1998-04-08")].iloc[0]
    spin = components[components.ticker.eq("F")].iloc[0]
    source = (44.50 + 0.277731 * 83.75) / 65.5
    require(
        abs(ford.relative - source) < 1e-12 and spin.quantity_right == 0.262085,
        "termes Ford",
    )
    require(
        abs(spin.parent_price - 44.5) < 0.00001
        and abs(spin.previous_price - 65.5) < 0.00001
        and spin.child_price == 83.75,
        "unités Ford",
    )
    require(
        not ford.trade and ford.prev_date == pd.Timestamp("1998-04-07"), "séances Ford"
    )
    held = frame[frame.episode.eq(ford.episode)]
    require(
        held.date.min() == pd.Timestamp("1998-04-02")
        and held.date.max() == pd.Timestamp("1999-07-02"),
        "plage Ford",
    )
    # Les deux jours de l'opération et la vérification des autres paiements.
    file = DATA / "dated_members/prices.parquet"
    dates = pd.read_parquet(
        file,
        columns=IDS + ["dividends"],
        filters=[
            ("ticker", "in", ["F", "AFS-A-200011"]),
            ("date", ">=", pd.Timestamp("1998-04-02")),
            ("date", "<=", pd.Timestamp("1998-04-30")),
        ],
    )
    child = (
        pd.read_parquet(
            file,
            columns=IDS + ["close"],
            filters=[
                ("ticker", "=", "AFS-A-200011"),
                ("date", ">=", ford.prev_date),
                ("date", "<=", ford.date),
            ],
        )
        .set_index("date")
        .close
    )
    require(
        child.at[ford.prev_date] == 84.375 and child.at[ford.date] == 83.75,
        "Associates",
    )
    cash = dates[dates.dividends.ne(0)]
    require(
        len(cash) == 2
        and set(cash.ticker) == {"F", "AFS-A-200011"}
        and cash.date.eq("1998-04-29").all(),
        "autres distributions Ford ou AFS",
    )
    return {
        "facteur_source": round(source, 12),
        "facteur_quotite_publiee": round((44.5 + 0.262085 * 83.75) / 65.5, 12),
        "prix_filiale_implicite": round((ford.relative * 65.50 - 44.50) / 0.262085, 6),
        "ecart_pb_cours_ronds": round((0.277731 - 0.262085) * 83.75 / 65.50 * 10000, 6),
        "ecart_pb_cours_retablis": round(float(spin.gap_bp), 6),
    }


def anchors_overlap(marks):
    prior = pd.read_csv(
        LAB / "dated_members/statement_checks.csv",
        parse_dates=["date"],
        usecols=IDS + ["unit_factor", "shares", "value_usd"],
    )
    require(prior.date.between(FIRST, LAST).all(), "archives des dix premières lignes")
    match = marks.merge(prior, on=IDS, validate="1:1", suffixes=("", "_prior"))
    require(
        match.shares.eq(match.shares_prior).all()
        and match.value_usd.eq(match.value_usd_prior).all()
        and np.allclose(match.factor, match.unit_factor, atol=1e-8, rtol=0),
        "comparaison des arrêtés communs",
    )
    return len(match)


def gd_check(test, anchors, accounts):
    """Le 30 mars 1993, rapprochement séparé des anciennes cotations en huitièmes."""
    row = test[test.ticker.eq("GD") & test.date.eq("1993-03-30")].iloc[0]
    scale = anchors[anchors.ticker.eq("GD") & anchors.date.eq("1992-12-31")].ratio.iat[
        0
    ]
    before = row.prev_close * scale
    after = row.close * scale / row.stock_splits
    require(
        abs(before - 115.75) < 0.001
        and abs(after - 98.25) < 0.001
        and row.prev_date == pd.Timestamp("1993-03-29"),
        "cours de General Dynamics",
    )
    reference = (98.25 + 20) / 115.75
    out = {
        "ticker": "GD",
        "date": row.date,
        "previous": row.prev_date,
        "archived": row.relative,
        "reference": reference,
        "gap_bp": 1e4 * (row.relative - reference),
        "basis": "presse_et_avis",
    }
    for key, ledger in accounts.items():
        out[key] = int(bool(ledger.before.get((row.date, "GD"), False)))
    return pd.DataFrame([out])


def quote_proof(other, accounts):
    """Contrôles communs des prix témoins, hors montant des mouvements."""
    require(
        other.observed.eq(other.bar.notna()).all(),
        "observations sans barre ou inversement",
    )
    require(
        other.loc[other.has_auction, "close_size"].gt(0).all(), "quantités en enchère"
    )
    require(not other.n_matched.gt(1).any(), "enchère ambiguë")
    auctions = raw_auctions(other, times=True)
    verified = len(auctions)
    deals = executions(accounts, other)
    receipt = deals.drop_duplicates(IDS)
    sessions = receipt.merge(auctions, on=["symbol", "date"], validate="1:1")
    when = (sessions.timestamp - sessions.date).dt.total_seconds()
    require(
        len(sessions) == n(receipt.quote.eq("enchere"))
        and sessions.close_size.le(sessions.bar_volume).all(),
        "heure ou taille de l'enchère",
    )
    spread = (receipt.bar / receipt.close_price - 1) * 1e4
    exceptional = other[(other.n_matched == 0) & other.has_auction]
    require(not exceptional.trade.any(), "enchère éloignée sur transaction")
    proof = other.sort_values(IDS)[
        IDS
        + [
            "security_id",
            "symbol",
            "bar",
            "bar_volume",
            "close_price",
            "close_size",
            "multiple",
            "rate",
            "child",
            "ratio",
            "child_bar",
            "child_close_price",
        ]
    ]
    fingerprint = hashlib.sha256(csv_text(proof).encode()).hexdigest()
    changes = other[(other.gap_bp.abs() > 1)]
    common = other[other.active]
    prior = common.set_index(IDS).gap_bp
    after = common.set_index(["prev_date", "ticker"]).gap_bp
    require(prior.index.is_unique and after.index.is_unique, "variation multiple")
    key = pd.MultiIndex.from_frame(receipt[IDS])
    around = prior.reindex(key)
    following = after.reindex(key)
    paired = around.fillna(following)
    require(paired.notna().all(), "opération isolée")
    require(
        verified == n(other.has_auction) and n(common.event) == 11,
        "événements et enchères",
    )
    require(not changes.trade.any(), "écart de variation aux dates de transaction")
    return {
        "empreinte_observations": fingerprint,
        "encheres_brutes_verifiees": verified,
        "encheres_hors_rapprochement": len(exceptional),
        "prix_temoins_bruts_manquants": n(other.bar.isna()),
        "couples_ordres": len(receipt),
        "ordres_ancrage_veille": int(around.notna().sum()),
        "ordres_ancrage_suivant": int(around.isna().sum()),
        "max_pb_variation_sur_les_ordres": biggest(paired),
        "ordres_variation_suivante_sup_1pb": n(following.abs().gt(1)),
        "ordre_enchere_taille_sup_volume_journalier": n(
            sessions.close_size > sessions.bar_volume
        ),
        "ordres_horodates_avant_16h": n(when < 16 * 3600),
        "ordres_horodates_apres_16h01": n(when > 16 * 3600 + 60),
        "ordre_horodatage_max_s_apres_16h": round(float(when.max() - 16 * 3600), 3),
        "lignes_des_quatre_comptes": len(deals),
        "ordres_par_debut": count_by(deals.period),
        "identites_depuis_2018": count_by(deals[deals.period.eq("design")].identity),
        "ecart_barre_sur_enchere_sup_1pb_ordres": n(spread.abs() > 1),
        "max_barre_sur_enchere_pb_ordres": biggest(spread),
        "ecarts_sup_1pb_deux_jours_aout_2019": n(
            changes.date.between("2019-08-12", "2019-08-13")
        ),
        "ecarts_sup_1pb_titres": changes.ticker.nunique(),
        "ecarts_sup_1pb_dates": changes.date.nunique(),
        "ecarts_sup_1pb_ordres": n(changes.trade),
        "ecarts_sup_1pb_distributions": n(changes.distrib),
        "ecarts_sup_1pb_barres_seules": n(~changes.pair_auction),
        "max_pb_avis": biggest(common.loc[common.document.notna(), "gap_bp"]),
        "max_pb_hors_avis": biggest(common.loc[common.document.isna(), "gap_bp"]),
        "max_pb_si_barres_sans_enchere": biggest(common.gap_bar_bp),
        "max_pb_prix_ajuste_temoin_sur_scission": biggest(
            common.loc[common.child.ne(""), "adjusted_bp"]
        ),
    }


def press_comparisons(frame, anchors, marks):
    """Prix cités dans les pièces de presse du rapport.

    Les fac-similés de 1987, imparfaits, ne sont que des indices de cohérence.
    Aucune source extérieure n'est interrogée par le vérificateur.
    """
    held = frame.set_index(["ticker", "date"])

    def row(ticker, day):
        x = held.loc[(ticker, pd.Timestamp(day))]
        require(x.before and x.observed, ticker, day)
        return x

    ir = anchors[anchors.ticker.eq("TT") & anchors.date.eq("1987-12-31")].ratio.iat[0]
    apple = marks[marks.ticker.eq("AAPL") & marks.date.eq("2000-09-29")].iloc[0]
    require(apple.factor == 56 and abs(apple.nominal - 25.75) < 0.00001, "Apple")
    checks = [
        ("TGR-198902", "1987-10-19", 13.875, 9.125, 1.0),
        ("EKDKQ-201309", "1987-10-19", 90.125, 62.875, 1.0),
        ("TT", "1987-10-19", 38.375, 26.75, ir),
        ("GQ-199404", "1994-03-07", 39.875, 54.125, 1.0),
        ("MCK-199411", "1994-07-11", 73.25, 98.0, 1.0),
        ("LSI-201405", "2000-07-26", 48.8125, 32.75, 1.0),
        ("AAPL", "2000-09-29", 53.5, 25.75, apple.factor),
    ]
    out = {}
    for symbol, day, before, after, scale in checks:
        x = row(symbol, day)
        require(
            abs(x.prev_close * scale - before) < 0.001
            and abs(x.close * scale - after) < 0.001,
            symbol,
            day,
            "repères de cours",
        )
        out[symbol] = round(float(x.relative - 1) * 100, 6)
    return out


def audit():
    traces = manifest()
    days, frame, accounts = study()
    marks = spy_marks(days, frame)
    anchors = caps_marks(frame)
    press = press_comparisons(frame, anchors, marks)
    docs = pd.read_csv(HERE / "dividendes.csv", parse_dates=["date", "record"])
    require(
        len(docs) == 14 and docs.archive.isna().sum() == 6, "inventaire des communiqués"
    )
    prices = documents(independent(frame), days, docs)
    tested = component_check(frame)
    components = early_children(frame)
    splits = {
        ticker: round(float(gap), 6)
        for ticker, gap in zip(components.ticker, components.gap_bp, strict=True)
    }
    latest = {
        k: recent_summary(account(prices, accounts, k)) for k in CASES if k != "H53"
    }
    latest["ensemble"] = recent_summary(
        prices.assign(order=prices.trade, held=prices.before)
    )
    stamps = {
        "ensemble": mark_summary(marks),
        "1994_1996": mark_summary(marks[marks.date < JOIN]),
        "1997_2015": mark_summary(marks[marks.date.between(JOIN, "2015-12-31")]),
        "2016_2017": mark_summary(marks[marks.date.between(ALPACA, "2017-12-31")]),
        "2018_2024": mark_summary(marks[marks.date >= "2018-01-01"]),
        "deja_dans_dix_premieres_lignes": anchors_overlap(marks),
        "croisements": crosscheck_anchors(marks, anchors, prices),
    }
    ledger = {
        "empreintes_sources_et_journaux": traces,
        "lectures_manuelles_sha256": {
            file: digest(HERE / file) for file in ("noms_spy.csv", "dividendes.csv")
        },
        "couverture": {k: states(account(frame, accounts, k)) for k in CASES},
        "crsp": crsp_summary(anchors),
        "presse_cours_et_raccords": press,
        "sec": stamps,
        "observations_depuis_2016": latest,
        "preuves": quote_proof(prices, accounts),
        "composantes_depuis_1992": {
            "variations": len(tested),
            "ecarts_sup_1pb": n(tested.component_bp > 1),
            "ecarts_scissions_avant_2016_apres_filiale_pb": splits,
            "cas_Ford": ford_receipt(frame, components),
            "montants_implicites_par_action": old_operations(tested, anchors, frame),
        },
    }
    return {
        "controles": json.dumps(
            ledger, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False
        )
        + "\n",
        "divergences": csv_text(differences(frame, prices, accounts)),
        "complement": csv_text(gd_check(tested, anchors, accounts)),
    }


def union_table(body):
    """Le PDF historique de Union Carbide cote séparément l'action et son droit."""
    data = [
        (pd.Timestamp(int(y), int(month), int(day)), float(close), bool(star))
        for y, month, day, close, star in re.findall(
            r"^\s*(19\d\d)\s+(\d+)\s+(\d+)\s+([0-9.]+)[ \t]*(\*?)", body, re.MULTILINE
        )
    ]
    quotes = pd.DataFrame(data, columns=["date", "price", "right"]).drop_duplicates()
    require(
        len(quotes) and quotes.date.between("1974-01-01", "1989-12-31").all(),
        "dates Union Carbide",
    )
    require(not quotes.duplicated(["date", "right"]).any(), "ambiguïté Union Carbide")
    return quotes.pivot(index="date", columns="right", values="price").rename(
        columns={True: "droit", False: "action"}
    )


def union_proof(pdf):
    """Lecture facultative d'un document précis, sans téléchargement ni copie."""
    sha = hashlib.sha256(pdf).hexdigest()
    require(
        sha == "a94e356283c5e9f66ce0fbaa458e8e56319953b8082f9d7dd252de08b34dbf6a",
        "document Union Carbide 1974–1989",
    )
    body = subprocess.check_output(
        ["pdftotext", "-layout", "-", "-"], input=pdf
    ).decode()
    published = union_table(body)
    require(
        published.action.count() == 4029 and published.droit.count() == 151,
        "lignes Union Carbide",
    )
    manifest()
    days, frame, _ = study()
    held = (
        frame[
            frame.H53
            & frame.ticker.eq("UK-200102")
            & frame.date.between("1974-01-01", "1989-12-31")
        ]
        .copy()
        .join(published, on="date", validate="1:1")
    )
    require(len(held) == 572, "séances Union Carbide")
    exact = held.close == held.action
    trades = held.trade
    require(exact[trades].all(), "prix des ordres Union Carbide")
    # Les neuf dates d'inscription et montants bruts de l'émetteur. Chaque
    # montant correspond à quatre séances de décalage sur le calendrier local.
    records = {
        "1974-08-02": 0.55,
        "1974-11-01": 0.55,
        "1975-02-07": 0.60,
        "1975-05-02": 0.60,
        "1975-08-01": 0.60,
        "1986-02-07": 1.125,
        "1986-05-07": 0.375,
        "1986-08-07": 0.375,
        "1986-11-07": 0.375,
    }
    cash = {
        days[days.get_loc(pd.Timestamp(key)) - 4]: amount
        for key, amount in records.items()
    }
    ordinary = held.date.map(cash).fillna(0.0)
    require(n(ordinary > 0) == len(cash), "distributions Union Carbide")
    split = held.date.eq("1986-03-04")
    rights = held.droit.where(split, 0.0)
    require(n(split) == 1 and rights[split].iloc[0] == 39.625, "droit Union Carbide")
    # Ni les prix absents ni les six divergences du PDF ne sont imputés.
    previous = held.prev_date.map(published.action)
    good = exact & previous.eq(held.prev_close) & held.relative.notna()
    diff = (
        held.relative
        - (held.action * np.where(split, 3, 1) + ordinary + rights) / previous
    ) * 10000
    require(diff[good].abs().max() < 0.01, "mouvements Union Carbide sur prix communs")
    require(
        n(held.relative.notna()) == n(good) + 13, "paires Union Carbide non corroborées"
    )
    return {
        "pdf_sha256": sha,
        "seances": len(held),
        "prix_identiques": n(exact),
        "ordres_confirmes": n(trades),
        "manquants": held.date[held.action.isna()].dt.strftime("%Y-%m-%d").tolist(),
        "ecarts": [
            {"date": d.strftime("%Y-%m-%d"), "archive": p, "pdf": q}
            for d, p, q in held.loc[
                ~exact & held.action.notna(), ["date", "close", "action"]
            ].itertuples(index=False, name=None)
        ],
        "paires_identiques_par_les_deux_prix": n(good),
        "dont_dividendes": n(good & ordinary.gt(0)),
        "dont_droit_et_division": n(good & split),
        "max_absolu_pb_sur_prix_identiques": float(diff[good].abs().max()),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--table",
        choices=[
            "controles",
            "divergences",
            "complement",
            "ordres",
            "arretes",
            "union",
        ],
        help="envoi du tableau demandé à la sortie standard sans écriture sur disque",
    )
    options = parser.parse_args()
    if options.table == "union":
        print(
            json.dumps(union_proof(sys.stdin.buffer.read()), indent=2, allow_nan=False)
        )
        return
    if options.table == "ordres":
        sys.stdout.write(csv_text(order_evidence()))
        return
    if options.table == "arretes":
        manifest()
        days, frame, _ = study()
        marks = spy_marks(days, frame)
        sys.stdout.write(
            csv_text(
                marks[
                    [
                        "date",
                        "ticker",
                        "issuer",
                        "accession",
                        "statement",
                        "source",
                        "factor",
                        "nominal",
                        "close",
                        "residual_bp",
                        "diagnostic",
                    ]
                ]
            )
        )
        return
    tables = audit()
    if options.table:
        sys.stdout.write(tables[options.table])
        return
    for name, file in (
        ("controles", "controles.json"),
        ("divergences", "divergences.csv"),
        ("complement", "complement.csv"),
    ):
        require(
            tables[name].encode("utf-8") == (HERE / file).read_bytes(),
            file,
            "résultat distinct",
        )
    print("H53 et H55 · Rapprochements vérifiés. Les trois pièces concordent.")


if __name__ == "__main__":
    main()
