"""H52 et H53, relecture des choix publiés et contrôle de continuité en détention.

Sans import des moteurs et sans recomposer un compte. Les mouvements servent
seulement à identifier les intervalles en portefeuille. Aucun nouveau scénario.
"""

import hashlib
import json
import math
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports/lab_2026-11/early_rotation/results"
HM = ROOT / "data/historical_members"
CAPS = ROOT / "data/dated_caps"
FACTORS = ROOT / "data/french/factors_data.parquet"
LO, HI = pd.Timestamp("1970-01-01"), pd.Timestamp("1996-12-31")
WINDOWS = {
    "historical": (1972, 1996),
    "first": (1972, 1983),
    "second": (1984, 1996),
    **{f"five_{y}": (y, y + 4) for y in range(1972, 1997, 5)},
}


def require(ok, *context):
    if not ok:
        raise ValueError("Écart " + " ".join(map(str, context)))


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read_inputs():
    manifest = json.loads((OUT / "manifest.json").read_text())
    for path in (
        HM / "membership.parquet",
        HM / "prices.parquet",
        CAPS / "caps.parquet",
        CAPS / "gspc.parquet",
        FACTORS,
    ):
        require(sha(path) == manifest["inputs"][str(path.relative_to(ROOT))], path)
    for name in ("decisions.csv.gz", "trades.csv.gz"):
        require(sha(OUT / name) == manifest["outputs"][name], name)
    bounds = [("date", ">=", LO), ("date", "<=", HI)]
    members = pd.read_parquet(HM / "membership.parquet", filters=[("start", "<=", HI)])
    prices = pd.read_parquet(HM / "prices.parquet", filters=bounds)
    caps = pd.read_parquet(CAPS / "caps.parquet", filters=bounds)
    sp = pd.read_parquet(CAPS / "gspc.parquet", filters=bounds).set_index("date").close
    french = pd.read_parquet(FACTORS, columns=["Mkt-RF", "RF"], filters=bounds)
    days = french.index
    require(
        days.is_unique and days.is_monotonic_increasing and days.equals(sp.index),
        "calendriers",
    )
    require(len(days) == 6825 and sum(days.year < 1972) == 507, "séances")
    logs = pd.read_csv(OUT / "decisions.csv.gz", keep_default_na=False)
    tx = pd.read_csv(
        OUT / "trades.csv.gz", usecols=["date", "id", "side", "code", "period", "case"]
    )
    # Le rendement de French à la séance t part de la clôture t-1.
    factors = {
        "base": np.diff(np.log(sp.to_numpy())),
        "data": np.log1p(french["Mkt-RF"].to_numpy() + french.RF.to_numpy())[1:],
    }
    return days, members, prices, caps, factors, logs, tx


def grid(days, intervals, raw):
    # Aucun contrôle du statut de fin de période, des jours cotés futurs ou
    # de la date contenue dans une étiquette. Ordre des colonnes inversé.
    names = tuple(sorted(set(intervals.ticker), reverse=True))
    loc = {name: j for j, name in enumerate(names)}
    ok = np.zeros((len(names), len(days)), bool)
    for row in intervals.itertuples():
        ok[loc[row.ticker]] |= (row.start <= days) & (days < row.end)
    require(np.all(ok.sum(axis=0) == 500), "500 lignes chaque séance")
    subset = raw[
        raw.ticker.isin(loc) & raw.source.ne("carried-patch") & raw.adj_close.gt(0)
    ]
    require(not subset.duplicated(["ticker", "date"]).any(), "clôtures dupliquées")
    daynum = days.get_indexer(subset.date)
    require(daynum.min() >= 0, "date non cotée")
    close = np.full(ok.shape, np.nan)
    close[subset.ticker.map(loc), daynum] = subset.adj_close
    return names, loc, ok, close


def lists(days, caps, names, ok):
    require(not caps.duplicated(["date", "PERMNO"]).any(), "PERMNO dupliqué")
    require(
        caps.groupby("ticker").PERMNO.nunique().eq(1).all()
        and caps.groupby("PERMNO").ticker.nunique().eq(1).all(),
        "correspondance PERMNO",
    )
    tables = {}
    for day, frame in caps.groupby("date"):
        i = days.get_loc(day)
        require(
            days[i + 1].month != day.month and day.month in (6, 12),
            day,
            "fin de semestre",
        )
        require(
            len(frame) == 500
            and set(frame.ticker)
            == {n for n, present in zip(names, ok[:, i], strict=True) if present},
            day,
            "membres de l'arrêté",
        )
        values = []
        for r in frame.itertuples():
            if pd.notna(r.PRC) and r.PRC != 0 and pd.notna(r.SHROUT) and r.SHROUT > 0:
                values.append((-abs(r.PRC) * r.SHROUT, r.PERMNO, r.ticker))
        tables[(day.year, day.month)] = (
            day,
            tuple(row[2] for row in sorted(values)[:7]),
        )
    require(len(tables) == 52, "nombre d'arrêtés")
    return tables


def ranking(i, present, prices, names, factor):
    # 505 clôtures, 504 rapports. Les extrêmes sont contrôlés même sur les
    # 21 variations ignorées par la régression et la formation du signal.
    window = slice(i - 504, i + 1)
    incumbents = np.flatnonzero(present[:, window].all(axis=1))
    path = prices[incumbents, window]
    valid = np.isfinite(path).all(axis=1)
    movement = path[:, 1:] / path[:, :-1]
    sane = ((movement > 0.5) & (movement < 2)).all(axis=1)
    # Moindres carrés avec constante pour estimer la pente, puis retrait de
    # la pente seule. La constante ne figure pas dans les résidus de classement.
    y = np.log(movement[sane, :483])
    x = factor[i - 504 : i - 21]
    design = np.column_stack([np.ones(252), x[:252]])
    coef = np.linalg.lstsq(design, y[:, :252].T, rcond=None)[0][1]
    eps = y[:, 252:] - coef[:, None] * x[252:]
    std = np.std(eps, axis=1, ddof=1)
    keep = std > 1e-12
    scores = np.round(eps.mean(axis=1)[keep] / std[keep], 10)
    ids = incumbents[sane][keep]
    # Aucun ex aequo n'est constaté, y compris au-delà du rang 40.
    require(len(set(scores)) == len(scores), i, "égalité à examiner")
    order = np.argsort(-scores)
    exclusions = Counter(
        {
            "présence": 500 - len(incumbents),
            "cours": int((~valid).sum()),
            "borne": int((valid & ~sane).sum()),
            "dispersion": int((~keep).sum()),
        }
    )
    return tuple(names[ids[k]] for k in order), scores[order], exclusions


def compare(row, field, want):
    got = getattr(row, field)
    require(
        want == got,
        row.code,
        row.period,
        row.case,
        row.decision,
        field,
        "publié",
        got,
        "reconstitué",
        want,
    )


def verify_logs(days, inventory, grid_data, refs, logs):
    names, loc, ok, prices = grid_data
    monthly = days.to_series().groupby(days.to_period("M")).first()
    dates = {stamp.year * 100 + stamp.month: days.get_loc(stamp) for stamp in monthly}
    cache = {}
    coverage = Counter()
    stats = Counter()
    valid_rows = 0
    choices = {"H52": {}, "H53": {}}
    for period, (start, end) in WINDOWS.items():
        for variant in ("base", "data") if period == "historical" else ("base",):
            for code in ("H52", "H53"):
                mask = (
                    (logs.code == code)
                    & (logs.period == period)
                    & (logs.case == variant)
                )
                rows = logs[mask]
                central = period == "historical" and variant == "base"
                step = 3 if code == "H53" else 1
                indices = [
                    dates[y * 100 + m]
                    for y in range(start, end + 1)
                    for m in range(1, 13, step)
                ]
                require(
                    len(rows) == len(indices),
                    period,
                    variant,
                    code,
                    "nombre de décisions",
                )
                previous = set()
                for i, row in zip(indices, rows.itertuples(), strict=True):
                    valid_rows += 1
                    day = days[i]
                    compare(row, "decision", day.date().isoformat())
                    compare(row, "execution", days[i + 1].date().isoformat())
                    if code == "H53":
                        if (i, variant) not in cache:
                            cache[i, variant] = ranking(
                                i, ok, prices, names, refs[variant]
                            )
                        ranked, scores, excluded = cache[i, variant]
                        admissible = len(ranked)
                        held = [k for k in ranked[:40] if k in previous]
                        chosen = (
                            held
                            + [k for k in ranked if k not in held][: 20 - len(held)]
                        )
                        require(
                            len(chosen) == 20 and len(set(chosen)) == 20,
                            day,
                            "taille de cible",
                        )
                        if central:
                            coverage.update(excluded)
                            stats["maintien"] += len(held)
                            stats["rang_21_40"] += len(set(held) & set(ranked[20:40]))
                            stats["admissibles"] += admissible
                        previous = set(chosen)
                    else:
                        january = day.month <= 6
                        if variant == "base":
                            tag = (day.year - 1, 6 if january else 12)
                        else:
                            tag = (day.year - 2, 12) if january else (day.year - 1, 6)
                        at, published = inventory[tag]
                        compare(row, "as_of", at.date().isoformat())
                        compare(
                            row,
                            "admissible_from",
                            f"{day.year}-01-01" if january else f"{day.year}-07-01",
                        )
                        compare(row, "candidates", "|".join(published))
                        present = [k for k in published if ok[loc[k], i]]
                        admissible = len(present)
                        board = []
                        for k in present:
                            seq = prices[loc[k], i - 199 : i + 1]
                            if np.isfinite(seq).all():
                                relative = round(float(seq[-1] / seq[73]), 10)
                                above = (
                                    round(float(seq[-1]) / (math.fsum(seq) / 200), 10)
                                    > 1
                                )
                                board.append((k, relative - 1, above))
                        board.sort(key=lambda t: -t[1])
                        ranked = [t[0] for t in board]
                        scores = [t[1] for t in board]
                        chosen = [k for k, s, trend in board[:1] if s > 0 and trend]
                        if central:
                            stats["H52_classés"] += len(ranked)
                            stats["H52_absents"] += 7 - len(present)
                            stats["H52_incomplets"] += len(present) - len(ranked)
                            stats["H52_espèces"] += int(not chosen)
                    compare(row, "admissible", admissible)
                    compare(row, "ranked", "|".join(ranked[:40]))
                    compare(row, "scores", "|".join(f"{z:.10f}" for z in scores[:40]))
                    compare(row, "selected", "|".join(chosen))
                    if central:
                        choices[code][days[i + 1]] = tuple(chosen)
    require(valid_rows == len(logs) == 1600, "journaux complets")
    print(
        "1 600 décisions conformes, dont 100 décisions H53 centrales. Contrôle de 8 000 scores H53 distincts par date et scénario de marché."
    )
    print("Exclusions H53 sur 50 000 lignes trimestrielles", dict(coverage))
    print("Détail des deux comptes centraux", dict(stats))
    return choices


def check_durations(code, targets, days, grid_data, caps, tx, raw):
    """Retrouver l'ensemble détenu sans convertir des ordres en dollars ou en poids."""
    _, loc, members, prices = grid_data
    log = tx[(tx.period == "historical") & (tx.code == code)]
    require(
        log.case.eq("base").all()
        and log.date.is_monotonic_increasing
        and log.side.isin(["buy", "sell", "exit", "final", "blocked"]).all()
        and not log.duplicated(["date", "id"]).any(),
        code,
        "journal",
    )
    journal = {
        pd.Timestamp(date): dict(zip(frame.id, frame.side, strict=True))
        for date, frame in log.groupby("date")
    }
    require(
        journal.keys() <= set(days[days.year >= 1972]), code, "ordre hors calendrier"
    )
    ids = {k for group in targets.values() for k in group}
    cap_data = caps[caps.ticker.isin(ids)]
    match = cap_data.drop_duplicates(["ticker"]).set_index("ticker").PERMNO.to_dict()
    require(ids == match.keys(), code, "PERMNO introuvable")
    by_name = {name: set(group.date) for name, group in cap_data.groupby("ticker")}
    if code == "H53":
        for date, selected in targets.items():
            pos = days.get_loc(date)
            for name in selected:
                require(
                    by_name[name].intersection(days[pos - 505 : pos]),
                    name,
                    date,
                    "absence de PERMNO dans les 505 séances",
                )
    spent = set()
    live = set()
    last = {}
    intervals = []
    forced = []
    for i, day in enumerate(days):
        if day.year < 1972:
            continue
        tape = journal.get(day, {})
        today = {j for j in live if members[loc[j], i]}
        removed = live - today
        require(
            removed == {j for j, v in tape.items() if v == "exit"},
            code,
            day,
            "retraits d'indice",
        )
        for name in live:
            fresh = np.isfinite(prices[loc[name], i])
            intervals.append((name, day, days[last[name]], not fresh))
            if name in removed:
                forced.append(
                    (
                        name,
                        match[name],
                        day.date(),
                        days[last[name]].date(),
                        i - last[name],
                        fresh,
                    )
                )
            if fresh:
                last[name] = i
        final = day == days[-1]
        if final:
            require(
                today == {k for k, v in tape.items() if v == "final"}
                and set(tape.values()) <= {"final", "exit"},
                code,
                day,
                "liquidation",
            )
            today = set()
        elif day in targets:
            require("final" not in tape.values(), code, day, "liquidation anticipée")
            wanted = set(targets[day])
            blocked = {
                j
                for j in today | wanted
                if not np.isfinite(prices[loc[j], i]) or not members[loc[j], i]
            }
            require(
                blocked == {j for j, v in tape.items() if v == "blocked"},
                code,
                day,
                "blocage",
            )
            next_holdings = (wanted - blocked) | (today & blocked)
            bought = {j for j, v in tape.items() if v == "buy"}
            sold = {j for j, v in tape.items() if v == "sell"}
            require(
                next_holdings - today <= bought <= next_holdings, code, day, "achat"
            )
            require(today - next_holdings <= sold <= today, code, day, "vente")
            for name in next_holdings - today:
                last[name] = i
            today = next_holdings
        else:
            require(set(tape.values()) <= {"exit"}, day, "mouvement hors rééquilibrage")
        spent.update(today)
        live = today
    require(not live and spent == ids, code, "titres effectivement acquis")
    survivors = {k for k in ids if members[loc[k], -1]}
    invisible = [x for x in forced if not x[-1]]
    print(
        f"{code} · {len(ids)} titres. Nombre d'absents du S&P 500 fin 1996, {len(ids - survivors)}. {len(forced)} sorties, dont {len(invisible)} sans cotation."
    )
    print("Ordres", dict(Counter(log.side)))
    for row in invisible:
        print(*row[:5])
    held = pd.DataFrame(intervals, columns=["ticker", "date", "prior", "missing"])
    fresh = raw[
        raw.ticker.isin(ids) & raw.source.ne("carried-patch") & raw.adj_close.gt(0)
    ]
    keys = ["ticker", "date"]
    paired = held.merge(fresh, on=keys, how="left", validate="one_to_one").merge(
        fresh[["ticker", "date", "close", "adj_close", "source"]].rename(
            columns={
                "date": "prior",
                "close": "unadjusted",
                "adj_close": "previous",
                "source": "origin",
            }
        ),
        on=["ticker", "prior"],
        validate="many_to_one",
        how="left",
    )
    require(
        paired.previous.notna().all()
        and paired.missing.equals(paired.adj_close.isna()),
        code,
        "marques",
    )
    paired["change"] = paired.adj_close / paired.previous - 1
    paired["raw"] = paired.close / paired.unadjusted - 1
    valid = paired[~paired.missing]
    switch = valid[valid.source != valid.origin]
    extreme = valid[(valid.change <= -0.5) | (valid.change >= 1)]
    large = valid[valid.change.abs() >= 0.30]
    print(
        "Mouvements absolus d'au moins 30 %",
        len(large),
        "dont changement de source",
        int((large.source != large.origin).sum()),
    )
    print("Variation absolue maximale sur raccord", switch.change.abs().max())
    print(
        "Écart absolu maximal de variation entre close et adj_close sur raccord",
        (switch.change - switch.raw).abs().max(),
    )
    if invisible:
        print(
            "Nombre médian de séances depuis la dernière observation avant une sortie sans cours",
            np.median([r[4] for r in invisible]),
        )
    print(
        f"{len(paired)} titres-séances, {len(valid)} clôtures comparables, {len(switch)} changements de source, {len(extreme)} rapports hors ]0,5 et 2[."
    )
    print("Volume manquant ou nul", valid.volume.isna().sum(), valid.volume.eq(0).sum())
    traded = (
        log[log.side.isin(["buy", "sell", "final"])]
        .rename(columns={"id": "ticker"})
        .copy()
    )
    traded["date"] = pd.to_datetime(traded.date)
    volumes = traded.merge(
        fresh[["ticker", "date", "volume"]], on=keys, validate="one_to_one"
    )
    require(len(volumes) == len(traded), code, "date d'ordre sans observation")
    print(
        "Achats, ventes et liquidations hors sorties",
        len(volumes),
        "dont volume absent",
        volumes.volume.isna().sum(),
        "ou nul",
        volumes.volume.eq(0).sum(),
    )
    for category, frame, n in (
        ("Changements de source", switch, 3),
        ("Principaux mouvements", valid, 15 if code == "H53" else 3),
    ):
        report = frame.loc[
            frame.change.abs().nlargest(n).index,
            ["ticker", "prior", "date", "change", "raw", "origin", "source"],
        ]
        print(category)
        print(report.to_string(index=False))
    return paired


def main():
    if len(sys.argv) != 1:
        raise SystemExit("Vérification sans paramètre des seules archives publiées.")
    days, members, prices, caps, refs, logs, tx = read_inputs()
    grids = grid(days, members, prices)
    table = lists(days, caps, grids[0], grids[2])
    choices = verify_logs(days, table, grids, refs, logs)
    for code in ("H53", "H52"):
        check_durations(code, choices[code], days, grids, caps, tx, prices)


if __name__ == "__main__":
    main()
