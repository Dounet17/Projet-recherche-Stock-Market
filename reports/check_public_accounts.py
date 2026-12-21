"""Relecture intégrale des choix et comptes publiés pour H47, H48, H49 et H50.

Les seules demandes acceptées proviennent des lignes d'archives contrôlées
par empreinte. Aucune importation des programmes de sélection ou de placement.
Vérifier en plus les 45 originaux SEC par verify_published_picks.py.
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
ARCH = LAB / "rotation_publique/results"
FUND = ROOT / "data/rotation_publique"
STOCK = ROOT / "data/dated_members"
SECTORS = ["XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY"]
CAPACITY = {"H47": 1, "H48": 3, "H49": 3, "H50": 20}
TERMS = ("historical", "design", "full", "first", "second")
ALLOWED = {
    "base",
    "delay",
    "separate",
    "free",
    "fees_x2",
    "no_haircut",
    "total_loss",
    "initial",
    "renewed",
    "late_filing",
    "adjusted",
}


def same(a, b, stamp=""):
    if a != b:
        raise ValueError(f"{stamp} : {str(a)[:300]} au lieu de {str(b)[:300]}")


def near(a, b, tol=1.0e-6):
    np.testing.assert_allclose(a, b, rtol=0, atol=tol, equal_nan=False)


def integrity():
    saved = json.loads((ARCH / "manifest.json").read_text())
    # Deux changements documentaires ou de relecture après le calcul.
    # Inverser les deux différences de 1773573 → be3d2ae en mémoire permet
    # de retrouver les empreintes exactes, même sans les objets Git.
    before = {
        "src/public_rules.py": (
            'day < pd.Timestamp("2005-12-01")',
            'day < pd.Timestamp("2005-11-21")',
        ),
        "reports/run_public_rotation.py": (
            (
                "    # Un vecteur de probabilités toutes égales à 1 est lu comme entier par défaut.\n"
                '    verdicts = pd.read_csv(folder / "verdicts.csv", dtype={"p": float, "holm4": float})\n'
                '    evidence = evidence.astype({"p": float, "holm4": float})'
            ),
            '    verdicts = pd.read_csv(folder / "verdicts.csv")',
        ),
    }
    for name, base in [("inputs", ROOT), ("code", ROOT), ("outputs", ARCH)]:
        for path, sha in saved[name].items():
            if name == "code" and path in before:
                text = (base / path).read_text()
                old = text.replace(*before[path], 1)
                same(hashlib.sha256(old.encode()).hexdigest(), sha, path)
                continue
            with (base / path).open("rb") as stream:
                same(hashlib.file_digest(stream, "sha256").hexdigest(), sha, path)


@dataclass
class Panel:
    dates: pd.DatetimeIndex
    index: np.ndarray
    labels: pd.Index
    price: np.ndarray
    inside: np.ndarray

    def __post_init__(self):
        shape = (len(self.dates), len(self.labels))
        same(self.price.shape, shape, "Cours")
        same(self.inside.shape, shape, "Membres")
        same(self.dates[-1], pd.Timestamp("2024-12-31"), "Fin")
        if (
            not self.labels.is_unique
            or not self.dates.is_unique
            or not self.dates.is_monotonic_increasing
        ):
            raise ValueError("Ordre ou unicité")
        self.price = np.ascontiguousarray(self.price)
        self.inside = np.ascontiguousarray(self.inside)
        self.valid = np.isfinite(self.price)
        self.mark = pd.DataFrame(self.price).ffill().fillna(0.0).to_numpy()
        if (self.mark < 0).any() or (self.index <= 0).any():
            raise ValueError("Série invalide")
        self.ends = np.flatnonzero(~self.dates.to_period("M").duplicated(keep="last"))
        self.starts = np.r_[0, self.ends[:-1] + 1]
        self.absent = (
            np.flatnonzero(np.any(self.inside[:-1] & ~self.inside[1:], axis=1)) + 1
        )
        self.fees = np.select(
            [self.dates.year <= 2000, self.dates.year <= 2010], [0.0025, 0.001], 0.0005
        )
        self.names = self.labels.to_numpy()
        self.by_id = {v: i for i, v in enumerate(self.names)}

    def span(self, start, end):
        rows = self.ends[
            (self.dates.year[self.ends] >= start) & (self.dates.year[self.ends] <= end)
        ]
        same(len(rows), 12 * (end - start + 1), "Calendrier")
        return self.dates.searchsorted(pd.Timestamp(start, 1, 1)) - 1, rows[-1], rows

    def sessions(self, code, start, end):
        days = self.starts[
            (self.dates.year[self.starts] >= start)
            & (self.dates.year[self.starts] <= end)
        ]
        return days[::3] if code == "H50" else days


def market():
    sp = pd.read_parquet(FUND / "SP500TR.parquet").Close.loc["1992":"2024"]
    same(len(sp), 8311)
    levels = (
        pd.read_csv(ROOT / "data/passive_indices/sp500.csv").set_index("month").level
    )
    months = sp.groupby(sp.index.strftime("%Y-%m")).last()
    near(months, levels.loc[months.index], 0.005)
    security = pd.read_parquet(STOCK / "membership.parquet")
    quote = pd.read_parquet(
        STOCK / "prices.parquet",
        columns=["ticker", "date", "adj_close", "source"],
        filters=[("date", "<=", sp.index[-1])],
    )
    quote = quote[quote.source.ne("carried-patch") & quote.adj_close.gt(0)]
    keys = pd.Index(sorted(security.ticker.unique()))
    data = quote.pivot(index="date", columns="ticker", values="adj_close").reindex(
        index=sp.index, columns=keys
    )
    # Bornes inclusives à gauche, exclusives à droite. Calcul par cumul des entrées/sorties.
    delta = np.zeros((len(sp) + 1, len(keys)), dtype=np.int8)
    columns = keys.get_indexer(security.ticker)
    np.add.at(delta, (sp.index.searchsorted(security.start), columns), 1)
    np.add.at(
        delta,
        (
            sp.index.searchsorted(security.end.fillna(pd.Timestamp("2025-01-01"))),
            columns,
        ),
        -1,
    )
    flag = delta[:-1].cumsum(axis=0, dtype=np.int8)
    if not np.isin(flag, [0, 1]).all():
        raise ValueError("Chevauchement d'appartenances")
    same(int(flag.sum()), 4166432, "Membres")
    models = Panel(sp.index, sp.to_numpy(), keys, data.to_numpy(), flag.astype(bool))
    same(int(np.count_nonzero(models.inside & ~models.valid)), 167, "Manquants")
    ix = sp.loc["1998-12-22":]
    main = []
    other = []
    for key in SECTORS:
        series = pd.read_parquet(FUND / f"{key}.parquet")
        same(len(series), 6548, key)
        same(list(series.index), list(ix.index), key)
        if series["Capital Gains"].ne(0).any():
            raise ValueError("Distribution supplémentaire")
        # Calcul par logarithmes quotidiens, puis somme cumulative.
        log = np.log((series.Close + series.Dividends) / series.Close.shift()).fillna(
            0.0
        )
        main.append(np.exp(log.cumsum().to_numpy()))
        other.append(series["Adj Close"].to_numpy())
    chosen = [
        Panel(
            ix.index,
            ix.to_numpy(),
            pd.Index(SECTORS),
            np.array(a).T,
            np.ones((len(ix), len(SECTORS)), bool),
        )
        for a in [main, other]
    ]
    return models, *chosen


def sector_order(window):
    if window.shape != (253, 9) or not np.isfinite(window).all():
        raise ValueError("Fenêtre sectorielle")
    log = np.diff(np.log(window), axis=0)
    one = log.sum(axis=0)
    scores = np.round((one + log[126:].sum(axis=0)) / 2.0, 10)
    eligible = np.round(np.exp(one), 10) > 1
    order = np.argsort(-scores, kind="stable")
    return order, scores[order], eligible[order]


def residual_order(path, membership, index):
    """Régression des 252 premiers jours avec constante. Scores sur 231 autres jours."""
    if len(path) != 505 or path.shape != membership.shape or len(index) != 505:
        raise ValueError("Fenêtre trimestrielle")
    keys = np.flatnonzero((membership & np.isfinite(path)).all(axis=0))
    daily = np.diff(np.log(path[:, keys]), axis=0)
    ok = (np.abs(daily) < np.log(2)).all(axis=0)
    # Comparaisons aux bornes sur les rapports, pour les cas exactement égaux.
    edge = (np.abs(np.abs(daily) - np.log(2)) < 1e-12).any(axis=0)
    if edge.any():
        growth = path[1:, keys[edge]] / path[:-1, keys[edge]]
        ok[edge] = ((growth > 0.5) & (growth < 2)).all(axis=0)
    keys = keys[ok]
    returns = np.diff(np.log(index))
    x = np.column_stack([np.ones(252), returns[:252]])
    coef, _, rank, _ = np.linalg.lstsq(x, daily[:252, ok], rcond=None)
    if rank != 2:
        raise ValueError("Indice constant")
    formation = daily[252:-21, ok]
    errors = formation - np.outer(returns[252:-21], coef[1])
    spread = errors.std(axis=0, ddof=1)
    valid = spread > 1.0e-12
    scores = np.round(errors[:, valid].mean(axis=0) / spread[valid], 10)
    keys = keys[valid]
    order = np.argsort(-scores, kind="stable")
    if len(scores) != len(np.unique(scores)):
        original = np.round(formation[:, valid], 10)
        values = [(score, *original[::-1, j]) for j, score in enumerate(scores)]
        counts = Counter(values)
        order = sorted(
            [i for i, k in enumerate(values) if counts[k] == 1],
            key=values.__getitem__,
            reverse=True,
        )
    return keys[order], scores[order]


@dataclass
class ListAt:
    eligible: np.ndarray
    ranking: np.ndarray
    scores: np.ndarray
    filters: np.ndarray | None
    accession: str = ""


def book(stock, sector, adjusted):
    tables = {}
    links = pd.read_csv(ARCH / "links.csv", parse_dates=["as_of", "filed"])
    filings = []
    for accession, rows in links.groupby("accession"):
        same(rows["rank"].to_list(), list(range(1, 11)), "Rangs SEC")
        same(rows.id.nunique(), 10, "Identités")
        ids = stock.labels.get_indexer(rows.id)
        if min(ids) < 0 or rows.as_of.nunique() != 1 or rows.filed.nunique() != 1:
            raise ValueError("État incohérent")
        filings.append((rows.as_of.iloc[0], rows.filed.iloc[0], accession, ids))
    same(len(filings), 45)
    for code, n in [("H47", 7), ("H48", 10)]:
        for lag, label in [(0, "base"), (1, "late_filing")]:
            entries = {}
            for t in stock.sessions(code, 1997, 2024):
                cutoff = stock.dates[t].to_period("M") - lag
                relevant = [
                    r
                    for r in filings
                    if 1 <= cutoff.ordinal - r[1].to_period("M").ordinal <= 18
                ]
                if not relevant:
                    entries[t] = ListAt(*(np.array([], int) for _ in range(4)))
                    continue
                _, _, accession, ids = max(relevant, key=lambda z: (z[0], -z[1].value))
                active = ids[:n][stock.inside[t, ids[:n]]]
                elig = active[stock.valid[t - 199 : t + 1, active].all(axis=0)]
                current = stock.price[t, elig]
                gross = np.array(
                    [round(float(q), 10) for q in current / stock.price[t - 126, elig]]
                )
                above = np.array(
                    [
                        round(float(q), 10) > 1
                        for q in current
                        / stock.price[t - 199 : t + 1, elig].mean(axis=0)
                    ],
                    bool,
                )
                order = np.argsort(-gross, kind="stable")
                entries[t] = ListAt(
                    active, elig[order], gross[order] - 1, above[order], accession
                )
            tables[code, label] = entries
    for frame, label in [(sector, "base"), (adjusted, "adjusted")]:
        entries = {}
        for t in frame.sessions("H49", 2000, 2024):
            ranking, scores, valid = sector_order(frame.price[t - 252 : t + 1])
            entries[t] = ListAt(np.arange(9), ranking, scores, valid)
        tables["H49", label] = entries
    entries = {}
    for t in stock.sessions("H50", 1997, 2024):
        days = slice(t - 504, t + 1)
        ranking, scores = residual_order(
            stock.price[days], stock.inside[days], stock.index[days]
        )
        entries[t] = ListAt(ranking, ranking, scores, None)
    tables["H50", "base"] = entries
    return tables


def ordered(code, listing, previous, exclude):
    if code == "H50":
        top = listing.ranking[:40].tolist()
        retained = [i for i in top if i in previous]
        return (retained + [i for i in top if i not in retained])[:20]
    slot = CAPACITY[code]
    available = [i for i, j in enumerate(listing.ranking) if j not in exclude][:slot]
    return [
        int(listing.ranking[k])
        for k in available
        if listing.filters[k] and (code == "H49" or listing.scores[k] > 0)
    ]


def targets(code, frame, records, a, b, case, exclude=(), record=None):
    if case not in ALLOWED:
        raise ValueError("Cas absent des archives")
    prev = []
    schedule = {}
    days = frame.sessions(code, a, b)
    if record is not None:
        same(len(record), len(days), code)
        check = iter(record.itertuples(index=False))
    for day in days:
        listing = records[day]
        selected = ordered(code, listing, prev, exclude)
        prev = selected
        if record is not None:
            row = next(check)
            same(row.decision, str(frame.dates[day].date()))
            same(row.execution, str(frame.dates[day + 1].date()))
            same(row.slots, CAPACITY[code])
            same(row.accession, listing.accession)
            if code in ("H49", "H50"):
                same(row.universe, len(listing.eligible))
                same(
                    row.ranked,
                    "|".join(frame.names[listing.ranking[:40]]),
                    row.decision,
                )
                if code == "H49":
                    same(row.candidates, "|".join(SECTORS))
                    same(row.selected, row.asset_ids)
                    same(row.filter, "|".join(str(int(v)) for v in listing.filters))
                else:
                    same(row.filter + row.candidates, "")
                    same(row.selected, row.asset_ids)
            near(
                listing.scores[:40],
                np.array(row.scores.split("|"), float) if row.scores else [],
                1.01e-10,
            )
            same(row.asset_ids, "|".join(frame.names[selected]), (code, day))
        divisor = CAPACITY[code]
        if case in ("initial", "renewed") and not (code == "H50" and case == "initial"):
            selected = listing.eligible
            divisor = {"H47": 7, "H48": 10, "H49": 9, "H50": len(selected)}[code]
        schedule[int(day)] = (list(selected), divisor)
        if case == "initial":
            break
    return schedule


def per_position(held, eligible, divisor, frozen, cash, fee):
    """Résoudre exactement par intervalles linéaires le financement des ordres.

    Si chaque ligne cible vaut x et que j d'entre elles doivent être achetées,
    le volume échangé vaut V - 2*sum(anciens montants des j) + (2*j-m)*x.
    V exclut les lignes immobilisées, m est le nombre de cibles achetables.
    """
    count = len(eligible)
    if not count:
        return 0.0
    if not count <= divisor or not 0 <= fee < 1:
        raise ValueError("Nombre de parts ou taux")
    total = held.sum() + cash
    locked = held[frozen].sum()
    floating = total - locked
    current = np.sort(held[eligible])
    j = np.arange(count + 1)
    # Précompter les frais sur les ventes et les achats à chacun des seuils.
    deduction = fee * (floating - cash - 2 * np.r_[0.0, np.cumsum(current)])
    marginal = fee * (2 * j - count)
    candidate = np.minimum(
        (total - deduction) / (divisor + marginal),
        (floating - deduction) / (count + marginal),
    )
    first = (candidate >= np.r_[0.0, current] - 1.0e-10) & (
        candidate <= np.r_[current, np.inf] + 1.0e-10
    )
    if not first.any():
        raise ValueError("Budget insoluble")
    return max(0.0, float(candidate[np.argmax(first)]))


@dataclass
class Journal:
    dates: pd.DatetimeIndex
    net: np.ndarray
    funds: np.ndarray
    benchmark: np.ndarray
    records: list
    stats: dict


def drop(values):
    relative = values / np.maximum.accumulate(values) - 1
    low = int(np.argmin(relative))
    peak = int(np.argmax(values[: low + 1]))
    return float(relative[low]), peak, low


def evaluate(frame, schedule, a, b, case, retain=False):
    """Reconstituer les seules périodes de l'archive, sans choix de paramètres."""
    if case not in ALLOWED:
        raise ValueError("Convention")
    start, end, _ = frame.span(a, b)
    step = 2 if case == "delay" else 1
    haircut = {"total_loss": 1.0, "no_haircut": 0.0}.get(case, 0.1)
    scalefee = {"free": 0.0, "fees_x2": 2.0}.get(case, 1.0)
    factor = frame.fees * scalefee
    dates = frame.dates[start : end + 1]
    bench = frame.index[start : end + 1] / frame.index[start] * 10000.0
    positions = np.array(sorted({j for ids, _ in schedule.values() for j in ids}), int)
    local = {j: i for i, j in enumerate(positions)}
    orders = {
        t + step: ([local[j] for j in ids], size) for t, (ids, size) in schedule.items()
    }
    at = set(orders)
    if case == "separate":
        at.update(t + 1 for t in orders)
    changes = frame.absent[(frame.absent > start) & (frame.absent < end)]
    applicable = np.any(
        frame.inside[np.ix_(changes - 1, positions)]
        & ~frame.inside[np.ix_(changes, positions)],
        axis=1,
    )
    at.update(changes[applicable])
    at.add(end)
    if min(at) <= start or max(at) > end:
        raise ValueError("Ordre hors calendrier")
    nav = np.empty(len(dates))
    bank = np.empty(len(dates))
    bank[0] = nav[0] = cash = 10000.0
    owned = np.zeros(len(positions))
    prev = start
    waiting = None
    losses = costs = turnover = 0.0
    blocked = exits = executions = 0
    transactions = []
    for t in sorted(at):
        current = frame.mark[t, positions]
        sl = slice(prev - start + 1, t - start)
        live = owned > 0
        if t - prev > 1:
            nav[sl] = cash + frame.mark[prev + 1 : t, positions[live]] @ owned[live]
            bank[sl] = cash
        prev = t
        by_value = owned * current
        start_value = cash + by_value.sum()
        member = frame.inside[t, positions]
        quoted = frame.valid[t, positions]
        tradable = member & quoted
        rate = factor[t]
        # Le prix peut manquer à la première séance d'absence. La décote
        # retenue dans le compte est alors rapportée séparément.
        retire = live & (~member | (t == end))
        idx = np.flatnonzero(retire)
        if len(idx):
            discarded = by_value[idx] * haircut * ~quoted[idx]
            proceeds = by_value[idx] - discarded
            gross = proceeds.sum()
            costs += gross * rate
            turnover += gross / start_value
            cash += gross * (1 - rate)
            executions += len(idx)
            exits += int((~member[idx]).sum())
            losses += discarded.sum()
            if retain:
                for k, amount, loss in zip(idx, proceeds, discarded, strict=True):
                    transactions.append(
                        (
                            str(frame.dates[t].date()),
                            frame.names[positions[k]],
                            "exit" if not member[k] else "final",
                            -amount,
                            amount * rate,
                            loss,
                        )
                    )
            by_value[idx] = 0.0
            owned[idx] = 0.0
        if t in orders or waiting is not None:
            if waiting is not None:
                if waiting[0] != t or t in orders:
                    raise ValueError("Séparation des achats et ventes")
                desired = waiting[1]
                absent = (desired > 0) & ~tradable
                change = np.where(tradable, desired, 0.0)
                waiting = None
            else:
                ids, size = orders[t]
                wanted = np.zeros(len(positions), dtype=bool)
                wanted[ids] = True
                through = frame.inside[t - step : t + 1, positions].all(axis=0)
                absent = ((by_value > 0) & ~tradable) | (wanted & ~(tradable & through))
                allowed = np.flatnonzero(wanted & through & tradable)
                value = per_position(by_value, allowed, size, ~tradable, cash, rate)
                change = np.where(tradable, -by_value, 0.0)
                change[allowed] += value
                change[np.abs(change) < 1.0e-12 * max(1.0, start_value)] = 0.0
                if case == "separate":
                    later = np.maximum(0, change)
                    change = np.minimum(change, 0)
                    available = cash - change.sum() * (1 - rate)
                    required = later.sum() * (1 + factor[t + 1])
                    if required > available:
                        later *= max(0.0, available) / required
                    waiting = (t + 1, later)
            blocked += np.count_nonzero(absent)
            if retain:
                for k in np.flatnonzero(absent):
                    transactions.append(
                        (
                            str(frame.dates[t].date()),
                            frame.names[positions[k]],
                            "blocked",
                            0.0,
                            0.0,
                            0.0,
                        )
                    )
            # Centièmes résiduels provenant de l'ordre des sommes flottantes.
            buys = change > 0
            required = change[buys].sum() * (1 + rate)
            available = cash - change[~buys].sum() * (1 - rate)
            if required > available:
                if required - available > 1.0e-7:
                    raise ValueError("Achats non financés")
                change[buys] *= max(0.0, available) / required
            traded = np.abs(change).sum()
            costs += traded * rate
            turnover += traded / start_value
            executions += np.count_nonzero(change)
            cash -= change.sum() + traded * rate
            by_value += change
            if cash < -1.0e-7 or (by_value < -1.0e-7).any():
                raise ValueError("Position à découvert")
            if cash < 1.0e-12 * max(1.0, start_value):
                cash = 0.0
            if retain:
                for k in np.flatnonzero(change):
                    amount = change[k]
                    transactions.append(
                        (
                            str(frame.dates[t].date()),
                            frame.names[positions[k]],
                            "buy" if amount > 0 else "sell",
                            amount,
                            abs(amount) * rate,
                            0.0,
                        )
                    )
            owned[tradable] = by_value[tradable] / current[tradable]
        bank[t - start] = cash
        nav[t - start] = cash + by_value.sum()
    if (
        owned.any()
        or waiting is not None
        or not np.isfinite(nav).all()
        or nav.min() <= 0
    ):
        raise ValueError("Clôture comptable")
    invested = nav[:-1] > bank[:-1] + 1.0e-7
    years = b - a + 1
    path, high, low = drop(nav)
    stats = {
        "drawdown": path,
        "peak": str(dates[high].date()),
        "trough": str(dates[low].date()),
        "net": nav[-1],
        "fees": costs,
        "loss": losses,
        "orders": executions,
        "turnover": turnover / years,
        "exposed": invested.mean(),
        "days_invested": int(invested.sum()),
        "exits": exits,
        "blocked": blocked,
        "cagr": (nav[-1] / nav[0]) ** (1 / years) - 1,
        "index_drawdown": drop(bench)[0],
        "index": bench[-1],
        "index_cagr": (bench[-1] / bench[0]) ** (1 / years) - 1,
    }
    yearend = ~dates.year.duplicated(keep="last")
    stats["years_ahead"] = sum(
        np.diff(nav[yearend]) / nav[yearend][:-1]
        > np.diff(bench[yearend]) / bench[yearend][:-1]
    )
    return Journal(dates, nav, bank, bench, transactions, stats)


def inspect(stock, sector, alt, tables):
    raw = pd.read_csv(ARCH / "decisions.csv.gz", keep_default_na=False)
    decisions = dict(tuple(raw.groupby(["code", "period"])))
    tracks = dict(
        tuple(pd.read_csv(ARCH / "monthly.csv.gz").groupby(["code", "period", "case"]))
    )
    tapes = dict(tuple(pd.read_csv(ARCH / "daily.csv.gz").groupby(["code", "period"])))
    trades = dict(
        tuple(pd.read_csv(ARCH / "trades.csv.gz").groupby(["code", "period"]))
    )
    accounts = pd.read_csv(ARCH / "accounts.csv")
    same(
        (len(accounts), len(tracks), len(tapes), len(trades), len(raw)),
        (141, 141, 20, 20, 2972),
    )
    peak = Counter()
    for r in accounts.to_dict(orient="records"):
        code, period, case = r["code"], r["period"], r["case"]
        if case == "base":
            print("Relecture", code, period, flush=True)
        a, b = r["start"], r["end"]
        frame = (alt if case == "adjusted" else sector) if code == "H49" else stock
        records = tables[code, case if case in {"adjusted", "late_filing"} else "base"]
        full = case == "base"
        plans = targets(
            code,
            frame,
            records,
            a,
            b,
            case,
            record=decisions[code, period] if full else None,
        )
        ledger = evaluate(frame, plans, a, b, case, retain=full)
        for k, value in ledger.stats.items():
            if k in [
                "peak",
                "trough",
                "orders",
                "days_invested",
                "exits",
                "blocked",
                "years_ahead",
            ]:
                same(value, r[k], (code, period, case, k))
            else:
                peak[k] = max(peak[k], abs(value - r[k]))
                near(value, r[k])
        rows = tracks.pop((code, period, case))
        mark = ~ledger.dates.to_period("M").duplicated(keep="last")
        same(ledger.dates[mark].strftime("%Y-%m").tolist(), rows.month.tolist(), "Mois")
        near(ledger.net[mark], rows.net)
        near(ledger.benchmark[mark], rows["index"])
        peak["month"] = max(peak["month"], np.abs(ledger.net[mark] - rows.net).max())
        if full:
            tape = tapes.pop((code, period))
            archived = trades.pop((code, period))
            same(
                ledger.dates.strftime("%Y-%m-%d").tolist(),
                tape.date.tolist(),
                "Calendrier",
            )
            for key, level in (
                ("net", ledger.net),
                ("cash", ledger.funds),
                ("index", ledger.benchmark),
            ):
                near(level, tape[key])
                peak["day_" + key] = max(
                    peak["day_" + key], np.max(np.abs(level - tape[key]))
                )
            same(len(ledger.records), len(archived), "Ordres")
            for calculated, reported in zip(
                ledger.records,
                archived.iloc[:, 2:].itertuples(index=False, name=None),
                strict=True,
            ):
                same(calculated[:3], reported[:3], "Instruction")
            compare = np.array([r[3:] for r in ledger.records])
            diff = np.abs(compare - archived[["amount", "fees", "haircut"]].to_numpy())
            peak["ordre"] = max(peak["ordre"], diff.max())
            near(diff, 0)
    if tracks or tapes or trades:
        raise ValueError("Archive non rapprochée")
    print("Maximum", peak, flush=True)
    return accounts


def extras(stock, sector, tables):
    five = pd.read_csv(ARCH / "five_years.csv")
    omitted = pd.read_csv(ARCH / "without.csv")
    same((len(five), len(omitted)), (93, 162), "Redémarrages et retraits")
    for code in CAPACITY:
        records = tables[code, "base"]
        frame = sector if code == "H49" else stock
        first = 2000 if code == "H49" else 1997
        rows = five[five.code.eq(code)]
        same(
            rows.start.tolist(), list(range(first, 2021)), "Calendrier des redémarrages"
        )
        for r in rows.to_dict("records"):
            a, b = r["start"], r["end"]
            same(b - a, 4)
            plans = targets(code, frame, records, a, b, "base")
            out = evaluate(frame, plans, a, b, "base")
            near([out.net[-1], out.benchmark[-1]], [r["net"], r["index"]])
        print(
            code,
            "redémarrages de cinq ans en avance",
            sum(rows.net > rows["index"]),
            "/",
            len(rows),
            flush=True,
        )
    links = pd.read_csv(ARCH / "links.csv")
    for (code, period), rows in omitted.groupby(["code", "period"]):
        a, b = {
            "historical": (1997, 2017),
            "design": (2018, 2024),
            "full": (1997, 2024),
        }[period]
        entries = tables[code, "base"]
        accessions = {entries[t].accession for t in stock.sessions(code, a, b)}
        limit = {"H47": 7, "H48": 10}[code]
        original = links[links.accession.isin(accessions) & links["rank"].le(limit)]
        same(
            sorted(rows.removed.tolist()),
            sorted([*original.id.unique(), "TSLA|NVDA"]),
            "Liste des exclusions archivées",
        )
        for r in rows.to_dict("records"):
            names = {stock.by_id[v] for v in r["removed"].split("|")}
            goals = targets(code, stock, entries, a, b, "base", names)
            out = evaluate(stock, goals, a, b, "base")
            near(
                [out.net[-1], out.benchmark[-1], out.stats["drawdown"]],
                [r["net"], r["index"], r["drawdown"]],
            )
        print(code, period, len(rows), "exclusions publiées", flush=True)


def blocks(difference, size):
    """Sommes cumulées circulaires avec reste le cas échéant."""
    n = len(difference)
    if n < size or size <= 0:
        raise ValueError("Bloc trop long")
    cumulative = np.r_[0.0, np.cumsum(np.tile(difference, 2))]
    k, r = divmod(n, size)
    rng = np.random.default_rng(4750)
    positions = rng.integers(0, n, size=(49999, k + int(r > 0)))
    lengths = np.full(positions.shape[1], size)
    if r:
        lengths[-1] = r
    sample = (cumulative[positions + lengths] - cumulative[positions]).sum(axis=1) / n
    mean = difference.sum() / n
    lower, upper = np.percentile(sample * 12, [2.5, 97.5])
    return mean * 12, lower, upper, (1 + np.count_nonzero(sample >= 2 * mean)) / 50000.0


def inference(accounts):
    tracks = pd.read_csv(ARCH / "monthly.csv.gz")
    info = pd.read_csv(ARCH / "inference.csv").set_index(["code", "block"])
    statuses = pd.read_csv(ARCH / "verdicts.csv").set_index("code")
    same((len(info), len(statuses)), (12, 4))
    p = {}
    for code in CAPACITY:
        original = tracks.loc[
            tracks.period.eq("historical")
            & tracks.case.eq("base")
            & tracks.code.eq(code)
        ]
        difference = np.diff(np.log(original.net)) - np.diff(np.log(original["index"]))
        for duration in [3, 12, 24]:
            row = info.loc[code, duration]
            same(len(difference), row.n)
            values = blocks(difference, duration)
            near(values, row[["log_gap", "lower", "upper", "p"]], 1.0e-12)
            p[code, duration] = values[-1]
    corrected = {}
    for duration in [3, 12, 24]:
        bound = 0.0
        for i, code in enumerate(sorted(CAPACITY, key=lambda key: p[key, duration])):
            bound = min(1.0, max(bound, (4 - i) * p[code, duration]))
            corrected[code, duration] = bound
            near(bound, info.loc[code, duration].holm4, 1.0e-12)
    for code in CAPACITY:
        all_rows = accounts[accounts.code.eq(code)].set_index(["period", "case"])
        win = all_rows.net.gt(all_rows["index"])
        economic = all(win.at[t, "base"] for t in TERMS) and all(
            win.at["historical", k] for k in ("delay", "separate", "fees_x2")
        )
        status = "echec"
        if win.at["historical", "base"]:
            status = "reussie" if economic and corrected[code, 12] < 0.05 else "nulle"
        saved = statuses.loc[code]
        same(status, saved.status, "Verdict " + code)
        same(economic, saved.economic, "Critère économique")
        near([p[code, 12], corrected[code, 12]], [saved.p, saved.holm4], 1.0e-12)
        print(code, status, p[code, 12], corrected[code, 12])


def main():
    integrity()
    stock, sector, alt = market()
    tables = book(stock, sector, alt)
    account = inspect(stock, sector, alt, tables)
    inference(account)
    extras(stock, sector, tables)
    print("Rapprochement H47 à H50 réussi.")


if __name__ == "__main__":
    main()
