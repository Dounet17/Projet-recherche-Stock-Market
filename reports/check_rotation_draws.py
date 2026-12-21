"""Relecture H46 depuis les deux Parquet de développement et les scores H32/H44.

Les 60 000 listes fixes, leurs cinq conventions publiées et les listes nommées
sont décrites dans les archives. Aucun appel au moteur ou aux sélecteurs
d'origine. Aucun tirage supplémentaire. Comptabilité d'ouverture à ouverture.
"""

import hashlib
import json
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "reports/lab_2026-11"
ARCH = LAB / "rotation_univers/results"
FIXED = ARCH.parent / "corrected"
PRICES = ROOT / "data/universe_clean/prices_dev.parquet"
META = PRICES.with_name("securities_dev.parquet")
CASES = ("base", "fees_x2", "pessimistic", "optimistic", "cash_first")
SEEDS = {"liquid50": 4601, "sec168": 4602, "broad500": 4603}
FIRST = "2017-12-29"
LAST = "2024-12-31"
SEVEN = ["TSLA#0", "NVDA#0", "AAPL#0", "MSFT#0", "AMZN#0", "GOOGL#0", "META#0"]


def equal(x, y, label):
    if x != y:
        raise ValueError(f"{label} : {x} au lieu de {y}")


def agree(x, y):
    np.testing.assert_allclose(x, y, atol=2e-7, rtol=3e-13, equal_nan=False)


def archive():
    data = json.loads((ARCH / "manifest.json").read_text())
    for base, key in [(ROOT, "inputs"), (ARCH, "outputs")]:
        for name, digest in data[key].items():
            with (base / name).open("rb") as f:
                equal(hashlib.file_digest(f, "sha256").hexdigest(), digest, name)
    equal(data["seeds"], SEEDS, "Graines")
    equal(data["draws"], 20000, "Nombre de tirages")
    levels = (
        pd.read_csv(LAB / "passive_indices/monthly.csv")
        .query('study=="H42"')
        .set_index("month")
        .SP500TR
    )
    record = (
        pd.read_csv(LAB / "price/results.csv").set_index("name").loc["megacap_top1_mom"]
    )
    refs = (
        10000 * levels.at["2024-12"] / levels.at["2017-12"],
        record.benchmark_final,
        record.final_capital,
    )
    agree(refs, data["references"])
    return refs


def prices(filters, fields):
    frame = pd.read_parquet(
        PRICES, filters=filters, columns=["ts_utc", "security_id", *fields]
    )
    frame["date"] = (
        frame.pop("ts_utc")
        .dt.tz_convert("America/New_York")
        .dt.tz_localize(None)
        .dt.normalize()
    )
    if frame.date.max() > pd.Timestamp(LAST):
        raise ValueError("Période de prix non autorisée")
    return frame


def turnover(frame):
    return (frame.close * frame.volume).where(frame.traded, 0).mask(frame.suspect_print)


def broad(meta):
    """Omettre le critère rétrospectif de durée minimale, déjà satisfait par 200 séances."""
    frame = prices(
        [
            ("ts_utc", ">=", pd.Timestamp("2017-03-01", tz="UTC")),
            ("ts_utc", "<", pd.Timestamp("2018-01-01", tz="UTC")),
        ],
        ["adj_close", "close", "volume", "traded", "suspect_print"],
    )
    days = np.sort(frame.date.unique())[-200:]
    equal(pd.Timestamp(days[-1]), pd.Timestamp(FIRST), "Fin de la fenêtre initiale")
    names = meta.index[meta.security_type.isin(["common", "adr"])]
    eligible = frame[
        frame.security_id.isin(names)
        & frame.date.isin(days)
        & frame.traded
        & ~frame.suspect_print
        & frame.adj_close.gt(0)
    ]
    counts = eligible.groupby("security_id").date.nunique()
    complete = counts.index[counts.eq(200)]
    if meta.loc[complete, "too_short"].any():
        raise ValueError("Filtre rétrospectif actif à l'origine")
    latest = eligible[(eligible.date == days[-1]) & eligible.close.ge(5)]
    recent = eligible[eligible.date >= days[-20]]
    median = turnover(recent).groupby(recent.security_id).median()
    liquid = median.loc[
        median.index.isin(complete)
        & median.index.isin(latest.security_id)
        & median.ge(1.0e6)
    ]
    return sorted(liquid.sort_index().nlargest(500, keep="first").index)


@dataclass
class Panel:
    names: pd.Index
    dates: pd.DatetimeIndex
    close: np.ndarray
    opened: np.ndarray
    costs: np.ndarray
    end: np.ndarray
    exits: np.ndarray
    schedule: pd.DataFrame
    ranks: np.ndarray
    can_buy: np.ndarray

    @property
    def cash(self):
        return len(self.names)

    def column(self, ids):
        values = self.names.get_indexer(ids)
        if values.min() < 0:
            raise ValueError("Titre introuvable")
        return values


def prepare(names, meta, pooled):
    frame = prices(
        [("security_id", "in", list(names))],
        ["open", "close", "adj_close", "volume", "traded", "suspect_print", "ret_adj"],
    )
    frame["amount"] = turnover(frame)
    frame["adj_open"] = frame.open * (frame.adj_close / frame.close)
    bad_open = ~(frame.open / frame.close).between(1 / 3, 3)
    print(
        "Titres relus",
        len(names),
        "ouvertures écartées par comparaison au soir",
        int((frame.traded & ~frame.suspect_print & bad_open).sum()),
        "lignes suspectes",
        int(frame.suspect_print.sum()),
        flush=True,
    )
    frame.loc[bad_open, "adj_open"] = np.nan
    frame.loc[(~frame.traded) | frame.suspect_print, ["adj_open", "adj_close"]] = np.nan
    wide = frame.pivot(
        index="date", columns="security_id", values=["adj_open", "adj_close", "amount"]
    )
    days = wide.index
    equal(len(days), 2264, "Séances de développement")
    equal(days[-1], pd.Timestamp(LAST), "Borne finale")
    ids = wide["adj_open"].columns
    equal(list(ids), sorted(names), "Titres de la relecture")
    start = wide["adj_open"]
    close = wide["adj_close"]
    for sid, block in frame[frame.suspect_print].groupby("security_id"):
        history = close[sid].dropna()
        # Une hausse franchissant des observations signalées est neutralisée.
        breaks = history.index.searchsorted(block.date)
        changes = {
            history.index[t]: min(1.0, history.iloc[t - 1] / history.iloc[t])
            for t in breaks
            if 0 < t < len(history)
        }
        if changes:
            scale = pd.Series(changes).reindex(days, fill_value=1).cumprod()
            start = start.assign(**{sid: start[sid] * scale})
            close = close.assign(**{sid: close[sid] * scale})
    median = wide["amount"].rolling(20, min_periods=10).median().shift().to_numpy()
    costs = (
        np.select([median >= 1e8, median >= 1e7, median >= 1e6], [5, 15, 40], 100)
        / 10000
    )
    valid = close.notna().to_numpy()
    last = np.where(valid.any(axis=0), len(days) - 1 - valid[::-1].argmax(axis=0), -1)
    meta = meta.loc[ids]
    adjustments = meta[
        ["exit_return_base", "exit_return_optimistic", "exit_return_pessimistic"]
    ].copy()
    adjustments.loc[meta.alive_at_end] = np.nan
    month = days.to_period("M")
    marks = np.flatnonzero(
        ~month.duplicated(keep="last") & (days >= pd.Timestamp("2018-01-01"))
    )
    first = np.flatnonzero(~month.duplicated() & (days >= pd.Timestamp("2017-12-01")))
    prior = first[1:] - 1
    decision = np.insert(first[1:], 0, prior[0])
    schedule = pd.DataFrame(
        {
            "score": first,
            "decide": decision,
            "execute": decision + 1,
            "update": np.insert(prior, 0, prior[0]),
            "month_end": np.insert(marks, 0, -1),
        }
    )
    equal(len(schedule), 85, "Signaux")
    equal(days[first[0]], pd.Timestamp("2017-12-01"), "Signal initial")
    c = close.to_numpy()
    # Les ratios et la moyenne sont lus explicitement sur les seules 200 dates au plus.
    ranks = c[first] / c[first - 126] - 1
    ranks[~np.isfinite(ranks)] = -np.inf
    means = np.vstack([np.mean(c[i - 199 : i + 1], axis=0) for i in first])
    passed = (ranks > 0) & (c[first] > means)
    suspects = frame[
        frame.suspect_print & frame.date.isin(days[np.union1d(first, prior)])
    ]
    print(suspects[["date", "security_id", "ret_adj"]].to_string(index=False))
    print(
        frame.loc[
            frame.traded & ~frame.suspect_print & bad_open,
            ["date", "security_id", "open", "close"],
        ].to_string(index=False)
    )
    print(
        "Alertes aux dates de classement ou de constitution des listes",
        len(suspects),
        flush=True,
    )
    ever_in_seven = {
        name
        for group in pd.read_csv(ARCH / "orders.csv").ids
        for name in group.split("|")
    }
    ever_in_seven.update(
        name
        for group in pd.read_csv(FIXED / "orders.csv").corrected_ids
        for name in group.split("|")
    )
    if suspects.security_id.isin(pooled | ever_in_seven).any():
        raise ValueError("Alerte de clôture dans les listes examinées")
    removed = frame.loc[frame.traded & ~frame.suspect_print & bad_open]
    if (
        removed.security_id.isin(pooled).any()
        or removed.date.isin(days[decision + 1]).any()
    ):
        raise ValueError("Exécution potentiellement affectée par une ouverture écartée")
    alerts = frame[
        frame.suspect_print & frame.security_id.isin(pooled) & frame.date.ge(FIRST)
    ]
    print("Cours suspects en cours de vie dans un univers de tirage")
    print(alerts[["date", "security_id", "close", "ret_adj"]].to_string(index=False))
    return Panel(
        ids,
        days,
        c,
        start.to_numpy(),
        costs,
        last,
        adjustments.to_numpy(),
        schedule,
        ranks,
        passed,
    )


def load():
    meta = pd.read_parquet(META).set_index("security_id")
    original = pd.read_csv(ARCH / "pools.csv")
    inputs = []
    for db in ["liquid_fusion", "stock_styles"]:
        fields = ["decision", "security_id", "liquidity", "symbol", "cik"]
        if db == "stock_styles":
            fields += [
                "capitalization",
                "shares",
                "filed",
                "price",
                "shares_fy",
                "accession",
                "split_multiplier",
            ]
        scores = pd.read_csv(
            LAB / db / "results/scores.csv.gz", usecols=fields, parse_dates=["decision"]
        )
        scores = scores.loc[scores.decision.between(FIRST, "2024-11-29")].copy()
        equal(scores.decision.nunique(), 84, db)
        if (
            scores.duplicated(["decision", "security_id"]).any()
            or scores.duplicated(["decision", "cik"]).any()
        ):
            raise ValueError("Identité en double")
        if db == "stock_styles":
            if (pd.to_datetime(scores.filed) >= scores.decision).any():
                raise ValueError("Dépôt à venir")
            np.testing.assert_allclose(
                scores.price * scores.shares * scores.split_multiplier,
                scores.capitalization,
                rtol=3.0e-9,
            )
        inputs.append(scores)
    pools = {
        key: sorted(d.loc[d.decision.eq(FIRST), "security_id"])
        for key, d in zip(("liquid50", "sec168"), inputs, strict=True)
    }
    pools["broad500"] = broad(meta)
    for key, ids in pools.items():
        rows = original[original.pool.eq(key)]
        equal(rows.security.tolist(), ids, "Univers " + key)
        np.testing.assert_array_equal(rows.exited, ~meta.loc[ids].alive_at_end)
        print(key, len(ids), "dont sorties", rows.exited.sum(), flush=True)
        codes = meta.loc[ids, "cik"]
        print("CIK distincts", codes.nunique(), "manquants", codes.isna().sum())
        if key == "liquid50":
            retired = meta.loc[ids].loc[lambda t: ~t.alive_at_end]
            equal(retired.index.tolist(), ["AET#0", "CELG#0"], "Deux retraits")
            equal(retired.exit_return_base.tolist(), [0, 0], "Ajustements nuls")
            print(retired[["last_trade", "last_raw", "exit_reason"]].to_string())
    names = set(SEVEN).union(*pools.values(), *[d.security_id for d in inputs])
    return prepare(names, meta, set().union(*pools.values())), pools, inputs


def named_groups(p, liquid, sec):
    """Refaire les trois classements mensuels avant comparaison aux listes publiées."""
    liquid = liquid.set_index("decision")
    sec = sec.set_index("decision")
    bgne = sec.symbol.eq("BGNE") & sec.cik.eq(1651308)
    issues = {"0001651308-20-000020": 1007975711, "0001651308-21-000039": 1190821941}
    np.testing.assert_array_equal(
        sec.loc[bgne, "shares"], sec.loc[bgne, "accession"].map(issues)
    )
    sec["corrected"] = sec.capitalization.where(~bgne, sec.capitalization / 13)
    groups = {key: [] for key in ["liquidity", "momentum", "cap", "corrected"]}
    for day in p.schedule["update"]:
        stamp = p.dates[day]
        stocks = liquid.loc[stamp]
        ids = p.column(stocks.security_id)
        keys = p.close[day, ids] / p.close[day - 126, ids] - 1
        stocks = stocks.assign(rise=keys)
        table = sec.loc[stamp]
        for label, frame, name in [
            ("liquidity", stocks, "liquidity"),
            ("momentum", stocks, "rise"),
            ("cap", table, "capitalization"),
            ("corrected", table, "corrected"),
        ]:
            columns = (
                [name]
                + ([] if name == "liquidity" else ["liquidity"])
                + ["symbol", "cik"]
            )
            ranked = frame.sort_values(
                columns, ascending=[False] * (len(columns) - 2) + [True, True]
            )
            groups[label].append(p.column(ranked.security_id.head(7)))
    yield "original_fixed", np.tile(p.column(SEVEN), (85, 1))
    for label, entries in groups.items():
        if label != "corrected":
            yield label + "_fixed", np.tile(entries[0], (85, 1))
        yield label + "_rolling", np.array(entries)


def signal(p, table):
    """Classement stable. Un premier titre sous la moyenne impose les espèces."""
    if table.ndim != 3 or table.shape[0] != len(p.ranks) or table.shape[-1] != 7:
        raise ValueError("Format des listes")
    dates = np.arange(len(table))[:, None, None]
    scores = p.ranks[dates, table]
    pos = np.argmax(scores, axis=2, keepdims=True)
    top = np.take_along_axis(table, pos, axis=2)[:, :, 0]
    return np.where(p.can_buy[dates[:, :, 0], top], top, p.cash)


class Daily:
    """Variations quotidiennes depuis les ouvertures, règlement des retraits compris."""

    def __init__(self, p, case):
        if case not in CASES:
            raise ValueError("Convention non archivée")
        self.p = p
        self.days = p.schedule.execute.tolist()
        self.slots = {day: i for i, day in enumerate(self.days)}
        self.months = set(p.schedule.month_end[1:])
        self.skip = case == "cash_first"
        self.cost = np.pad(p.costs, ((0, 0), (0, 1))) * (2 if case == "fees_x2" else 1)
        self.valid = np.pad(
            np.isfinite(p.opened), ((0, 0), (0, 1)), constant_values=True
        )
        last_open = pd.DataFrame(p.opened).ffill().to_numpy()
        daily = last_open[1:] / last_open[:-1]
        exits = p.exits[:, {"optimistic": 1, "pessimistic": 2}.get(case, 0)]
        self.retired = np.r_[
            np.where(np.isfinite(exits), p.end, len(p.dates)), len(p.dates)
        ]
        cols = np.flatnonzero(
            (self.retired[:-1] >= self.days[0]) & (self.retired[:-1] < len(daily))
        )
        rows = self.retired[cols]
        daily[rows, cols] = (
            p.close[rows, cols] * (1 + exits[cols]) / last_open[rows, cols]
        )
        self.daily = np.pad(
            np.nan_to_num(daily, nan=1.0), ((0, 0), (0, 1)), constant_values=1.0
        )
        self.withdraw = set(rows)
        self.blocked_events = Counter()
        self.finished_events = Counter()
        self.begin = self.days[0]
        self.finish = len(p.dates) - 1

    def active(self, orders):
        n = orders.shape[1]
        amounts = np.full(n, 10000.0)
        held = np.full(n, self.p.cash, dtype=int)
        blocked = np.zeros(n, dtype=int)
        left = np.zeros(n, dtype=int)
        marks = []
        for t in range(self.begin, self.finish):
            if t in self.slots and not (self.skip and t == self.begin):
                target = orders[self.slots[t]]
                can_exit = self.valid[t, held]
                next_ids = np.where(self.valid[t, target], target, self.p.cash)
                next_ids[~can_exit] = held[~can_exit]
                skipped = (next_ids != target) & (amounts > 0)
                blocked += skipped
                if skipped.any():
                    affected = np.where(
                        can_exit[skipped], target[skipped], held[skipped]
                    )
                    self.blocked_events.update(
                        (str(self.p.dates[t].date()), str(self.p.names[j]))
                        for j in affected
                    )
                changes = held != next_ids
                rate = self.cost[t, held] + self.cost[t, next_ids]
                amounts -= amounts * changes * rate
                held = next_ids
            if t in self.withdraw:
                expired = self.retired[held] == t
                left += expired & (amounts > 0)
                self.finished_events.update(
                    self.p.names[held[expired & (amounts > 0)]].tolist()
                )
            amounts *= self.daily[t, held]
            if t in self.withdraw:
                held[expired] = self.p.cash
            if t + 1 == self.finish:
                amounts -= amounts * self.cost[t + 1, held]
            if t + 1 in self.months:
                marks.append(amounts.copy())
        return np.stack(marks), left, blocked

    def initial(self, groups):
        """Même achat à l'origine. Accumuler les rendements de chaque ligne jour par jour."""
        ids = np.where(self.valid[self.begin, groups], groups, self.p.cash)
        invested = 10000 * (1 - self.cost[self.begin, ids].mean(axis=1))
        cum = np.cumprod(self.daily[self.begin :], axis=0)
        cum[-1] *= 1 - self.cost[-1] * (self.retired >= self.finish)
        return np.stack(
            [
                cum[end - self.begin - 1, ids].mean(axis=1) * invested
                for end in sorted(self.months)
            ]
        )

    def equal(self, lists):
        """Sept lignes remises aux poids cibles, contrôle en dollars et en fractions."""
        positions = np.zeros(self.p.cash + 1)
        positions[-1] = 10000.0
        marks = []
        for t in range(self.begin, self.finish):
            if t in self.slots:
                ids = lists[self.slots[t]]
                if (
                    not self.valid[t, ids].all()
                    or not self.valid[t, positions > 0].all()
                ):
                    raise ValueError("Blocage non prévu du témoin nommé")
                total = positions.sum()
                target = np.zeros_like(positions)
                target[ids] = total / 7
                fee = np.dot(self.cost[t], np.abs(target - positions))
                positions = target * ((total - fee) / total)
            positions *= self.daily[t]
            for i in np.flatnonzero(self.retired == t):
                positions[-1] += positions[i]
                positions[i] = 0
            if t + 1 == self.finish:
                positions *= 1 - self.cost[t + 1]
            if t + 1 in self.months:
                marks.append(positions.sum())
        return np.array(marks)


def named(p, liquid, sec, refs):
    archive = pd.read_csv(ARCH / "orders.csv")
    correction = pd.read_csv(FIXED / "orders.csv")
    original = archive.query("portfolio=='cap_rolling'").reset_index(drop=True)
    pd.testing.assert_frame_equal(correction[original.columns], original)
    changes = correction.ids.ne(correction.corrected_ids)
    equal(int(changes.sum()), 5, "Listes corrigées")
    print("Listes affectées par BGNE")
    print(
        correction.loc[changes, ["list_date", "order", "corrected_order"]].to_string(
            index=False
        )
    )
    result = pd.read_csv(ARCH / "accounts.csv").set_index(["portfolio", "case"])
    corr_result = pd.read_csv(FIXED / "accounts.csv").set_index("case")
    tracks = pd.read_csv(ARCH / "monthly.csv")
    corrected = pd.read_csv(FIXED / "monthly.csv")
    equal(len(archive), 595, "Ordres nommés")
    equal(len(result), 35, "Soldes nommés")
    equal(len(corr_result), 5, "Soldes corrigés")
    aliases = (
        pd.concat([liquid, sec])
        .drop_duplicates(["decision", "security_id"])
        .set_index(["decision", "security_id"])
        .symbol
    )
    models = {}
    for name, ids in named_groups(p, liquid, sec):
        edited = name == "corrected_rolling"
        tag = "corrected_" if edited else ""
        line = correction if edited else archive[archive.portfolio == name]
        order = signal(p, ids[:, None, :])
        models[name] = (ids, order)
        identified = p.names.to_numpy()[ids]
        lists = p.schedule["update"].to_numpy().copy()
        if name.endswith("_fixed"):
            lists[:] = lists[0]
        for key, seq in [
            ("decision", p.schedule.decide),
            ("score_date", p.schedule.score),
            ("trade", p.schedule.execute),
            ("list_date", lists),
        ]:
            equal(
                line[key].tolist(),
                p.dates[seq].strftime("%Y-%m-%d").tolist(),
                "Date " + key,
            )
        equal(
            line[tag + "ids"].tolist(),
            ["|".join(s) for s in identified],
            name + " listes",
        )
        labels = [
            "|".join(aliases.get((p.dates[t], sid), sid.split("#")[0]) for sid in sel)
            for t, sel in zip(lists, identified, strict=True)
        ]
        equal(line[tag + "symbols"].tolist(), labels, name + " symboles")
        names = np.append(p.names.to_numpy(), "CASH")
        equal(
            line[tag + "order"].tolist(),
            names[order[:, 0]].tolist(),
            "Décisions " + name,
        )
    for case in CASES:
        engine = Daily(p, case)
        for name, (ids, order) in models.items():
            edited = name == "corrected_rolling"
            totals = corr_result.loc[case] if edited else result.loc[name, case]
            active, exits, blocked = engine.active(order)
            passive = engine.initial(ids[:1])
            agree(active[-1, 0], totals.active)
            agree(passive[-1, 0], totals["hold" if edited else "held"])
            equal(exits[0], totals.exited, "Sorties")
            equal(blocked[0], totals.blocked, "Blocages")
            if not edited:
                equal(
                    active[-1, 0] > max(passive[-1, 0], refs[0]),
                    totals.ahead_both,
                    "Double succès",
                )
            if name.endswith("_rolling"):
                rebalance = engine.equal(ids)
                agree(rebalance[-1], totals["equal" if edited else "renewed_equal"])
            if case == "base":
                if edited:
                    agree(corrected.cap_rolling, active[:, 0])
                    agree(corrected.cap_equal, rebalance)
                else:
                    agree(tracks[name], active[:, 0])
                    if name.endswith("_fixed"):
                        agree(tracks[name.replace("_fixed", "_hold")], passive[:, 0])
                    else:
                        agree(tracks[name.replace("_rolling", "_equal")], rebalance)
    print(
        "Concordance des 595 décisions initiales, 85 corrigées et 40 comptes nommés avec témoins.",
        flush=True,
    )


def summarize(active, held, refs, record):
    sp, spy, h03 = refs
    measured = np.array(
        [
            len(active),
            np.average(active),
            *np.percentile(active, [10, 50, 90, 99]),
            np.median(held),
            np.median(active - held),
            sum(active > held),
            sum(active > sp),
            sum(active > spy),
            sum(active > np.maximum(sp, held)),
            sum(active > h03),
            sum(active < 10000),
        ]
    )
    baseline = record.loc["n":"losses"].to_numpy(dtype=float)
    agree(measured, baseline)


def checks(p, pools, refs):
    archive = pd.read_csv(ARCH / "draws.csv.gz")
    summary = pd.read_csv(ARCH / "summary.csv").set_index(["pool", "case"])
    subsets = pd.read_csv(ARCH / "conditional.csv").set_index(["pool", "subset"])
    monthly = pd.read_csv(ARCH / "monthly.csv")
    equal(
        monthly.month.tolist(),
        p.dates[p.schedule.month_end[1:]].strftime("%Y-%m").tolist(),
        "Mois",
    )
    equal((len(archive), len(summary), len(subsets)), (60000, 15, 12), "Archives")
    worst = 0.0
    for key, seed in SEEDS.items():
        data = archive.loc[archive.pool == key]
        np.testing.assert_array_equal(data.draw, np.arange(20000))
        positions = p.column(pools[key])
        rng = np.random.default_rng(seed)
        draws = np.array(
            [rng.choice(len(positions), 7, replace=False) for _ in range(20000)]
        )
        panel = positions[draws]
        if (np.diff(np.sort(panel, axis=1), axis=1) == 0).any():
            raise ValueError("Titre dupliqué")
        expected = np.array([s.split("|") for s in data.names], dtype=object)
        np.testing.assert_array_equal(p.names.to_numpy()[panel], expected)
        print(
            key,
            "listes distinctes sans tenir compte de l'ordre",
            len(np.unique(np.sort(draws, axis=1), axis=0)),
        )
        for a, b in (("FOXA#0", "FOX#0"), ("GOOG#0", "GOOGL#0")):
            print(
                a,
                b,
                "ensemble dans",
                np.count_nonzero(
                    (expected == a).any(axis=1) & (expected == b).any(axis=1)
                ),
                "listes",
            )
        np.testing.assert_array_equal(
            np.isfinite(p.exits[:, 0][panel]).any(axis=1), data.contains_exit
        )
        orders = signal(p, np.broadcast_to(panel, (len(p.schedule), *panel.shape)))
        for case in CASES:
            book = Daily(p, case)
            values, exited, blocked = book.active(orders)
            buy = book.initial(panel)
            active, held = values[-1], buy[-1]
            for label, totals in [("active", active), ("held", held)]:
                reference = data[label + "_" + case]
                agree(totals, reference)
                worst = max(worst, np.max(np.abs(totals - reference)))
            reported = summary.loc[key, case]
            summarize(active, held, refs, reported)
            equal(np.count_nonzero(exited), reported.n_exited, "Retraits")
            equal(np.count_nonzero(blocked), reported.n_blocked, "Ordres bloqués")
            if case == "base":
                print("Ordres empêchés", book.blocked_events.most_common(12))
                print("Sorties des positions", book.finished_events.most_common(10))
                print(
                    "Doubles succès des listes contenant au moins une sortie",
                    int(
                        (
                            (active > np.maximum(held, refs[0])) & data.contains_exit
                        ).sum()
                    ),
                )
                np.testing.assert_array_equal(exited, data.exits)
                np.testing.assert_array_equal(blocked, data.blocked)
                for suffix, track in [("active", values), ("held", buy)]:
                    for q, vector in zip(
                        (10, 50, 90),
                        np.percentile(track, [10, 50, 90], axis=1),
                        strict=True,
                    ):
                        agree(vector, monthly[f"{key}_{suffix}_p{q}"])
                masks = (expected == "TSLA#0").any(axis=1).astype(int) + 2 * (
                    expected == "NVDA#0"
                ).any(axis=1)
                for mask, name in enumerate(
                    ["neither", "only_TSLA", "only_NVDA", "both"]
                ):
                    summarize(
                        active[masks == mask],
                        held[masks == mask],
                        refs,
                        subsets.loc[key, name],
                    )
                print(
                    key,
                    "double succès",
                    reported.wins_both,
                    "listes avec sortie",
                    data.contains_exit.sum(),
                    "blocages",
                    blocked.sum(),
                    "disparitions détenues",
                    exited.sum(),
                    flush=True,
                )
        print(key, "cinq conventions et 200 000 soldes concordants", flush=True)
    print(f"Maximum absolu sur les 600 000 soldes {worst:.10g} USD")


def main():
    refs = archive()
    panel, pools, inputs = load()
    named(panel, *inputs, refs)
    checks(panel, pools, refs)


if __name__ == "__main__":
    main()
