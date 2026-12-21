"""Relecture indépendante des seuls comptes H55 archivés. Aucun import métier.

Depuis la racine, exécuter venv/bin/python -IB reports/reconcile_long.py.
Ne modifie aucun fichier. Les prix sont bornés aux fenêtres du protocole.
"""

import hashlib
import json
import math
from collections import Counter
from decimal import Decimal
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "reports/lab_2026-11"
HERE = LAB / "long_rotation"
OUT = HERE / "results"
OLD = LAB / "early_rotation/results"
PUBLIC = LAB / "rotation_publique/results"
HISTORY = ROOT / "data/historical_members"
MODERN = ROOT / "data/dated_members"
MARKET = ROOT / "data"
WINDOWS = {
    "full": (1972, 2024),
    "post": (1997, 2024),
    "historical": (1997, 2017),
    "design": (2018, 2024),
}
ERROR = Counter()


def eq(left, right, what):
    if left != right:
        raise ValueError(f"{what} obtenu {left!r}, attendu {right!r}")


def near(left, right, what, tol=0.0001):
    a, b = np.asarray(left, float), np.asarray(right, float)
    eq(a.shape, b.shape, what)
    worst = float(np.max(np.abs(a - b)))
    if not math.isfinite(worst) or worst > tol:
        raise ValueError(f"{what} écart maximal {worst}")
    ERROR[what] = max(worst, ERROR[what])


def archived(name, folder=OUT):
    return pd.read_csv(
        folder / name, keep_default_na=False, float_precision="round_trip"
    )


def checksums():
    manifest = json.loads((OUT / "manifest.json").read_text())
    eq((manifest["id"], manifest["variantes"]), ("H55", 1), "déclaration")
    for group in ("inputs", "code", "outputs"):
        for name, value in manifest[group].items():
            file = (OUT if group == "outputs" else ROOT) / name
            with file.open("rb") as stream:
                eq(hashlib.file_digest(stream, "sha256").hexdigest(), value, name)
        print(group, len(manifest[group]))
    return manifest["status"]


def span(first, last, key="date"):
    return [(key, ">=", pd.Timestamp(first)), (key, "<=", pd.Timestamp(last))]


def ranges(table):
    start = pd.Timestamp("1992-01-01")
    stop = pd.Timestamp("2015-12-31") + pd.Timedelta(days=1)
    return sorted(
        (s, max(a, start), stop if pd.isna(b) else min(b, stop))
        for s, a, b in table[["ticker", "start", "end"]].itertuples(
            index=False, name=None
        )
        if a < stop and (pd.isna(b) or b > start)
    )


class Panel:
    def __init__(self):
        f = pd.read_parquet(
            MARKET / "french/factors_data.parquet",
            columns=["Mkt-RF", "RF"],
            filters=span("1970-01-01", "2024-12-31"),
        )
        self.days = f.index
        eq(
            (len(f), f.index.is_unique, f.index.is_monotonic_increasing),
            (13871, True, True),
            "calendrier",
        )
        self.labels = f.index.strftime("%Y-%m-%d").tolist()
        self.iday = {d: i for i, d in enumerate(self.labels)}
        self.year = f.index.year.to_numpy()
        self.french = np.log1p(f["Mkt-RF"].to_numpy() + f.RF.to_numpy())
        self.sp0 = archived("benchmark.csv", HISTORY).set_index("year").sp500_percent
        self.tr = pd.read_parquet(
            MARKET / "rotation_publique/SP500TR.parquet",
            columns=["Close"],
            filters=span("1996-12-31", "2024-12-31", "Date"),
        ).Close
        eq(
            self.tr.index.tolist(),
            f.loc["1996-12-31":].index.tolist(),
            "indice de rendement total",
        )
        self.sp = {}
        level = Decimal(10000)
        self.sp[1971] = 10000.0
        for year in range(1972, 1997):
            level *= 1 + Decimal(str(self.sp0.at[year])) / 100
            self.sp[year] = float(level)
        for year in range(1997, 2025):
            self.sp[year] = (
                float(level) * self.tr.loc[str(year)].iloc[-1] / self.tr.iloc[0]
            )
        for name, stop in [("gspc_long", "2024-12-31"), ("gspc", "1996-12-31")]:
            g = pd.read_parquet(
                MARKET / "dated_caps" / (name + ".parquet"),
                columns=["date", "close"],
                filters=span("1970-01-01", stop),
            )
            eq(
                g.date.tolist(),
                self.days[self.days <= pd.Timestamp(stop)].tolist(),
                "indice de prix",
            )
            if name == "gspc_long":
                self.price_index = g.close.to_numpy()
            else:
                near(self.price_index[: len(g)], g.close, "historique du signal", 0)
        old, new = [
            pd.read_parquet(where / "membership.parquet") for where in (HISTORY, MODERN)
        ]
        both = ranges(old)
        eq(len(both), 1103, "intervalles communs")
        eq(both, ranges(new), "correspondance des intervalles")
        # Ordre inverse des codes pour que l'ordre de stockage ne serve pas au départage.
        self.names = np.array(
            sorted(set(old.ticker) | set(new.ticker), reverse=True), dtype=object
        )
        self.ids = {s: j for j, s in enumerate(self.names)}
        eq(len(self.names), 1707, "identités")
        i0 = self.days.searchsorted(pd.Timestamp("1992-01-01"))
        i1 = self.days.searchsorted(pd.Timestamp("2015-12-31"), side="right")
        cut = self.iday["1996-12-31"] + 1
        self.member = np.zeros((len(f), len(self.names)), bool)
        self.price = np.full(self.member.shape, np.nan)
        for first, last, folder, history in [
            (0, i1, HISTORY, old),
            (i0, len(f), MODERN, new),
        ]:
            active = np.zeros((last - first, len(self.names)), bool)
            observed = np.full(active.shape, np.nan)
            d = self.days[first:last]
            for s, a, b in history[["ticker", "start", "end"]].itertuples(
                index=False, name=None
            ):
                mask = (d >= a) if pd.isna(b) else ((d >= a) & (d < b))
                if active[mask, self.ids[s]].any():
                    raise ValueError(f"Double intervalle {s}")
                active[mask, self.ids[s]] = True
            table = pq.read_table(
                folder / "prices.parquet",
                columns=["date", "ticker", "adj_close", "source"],
                filters=span(d[0], d[-1]),
            )
            found = np.zeros_like(active)
            for batch in table.to_batches(max_chunksize=200000):
                part = batch.to_pandas()
                i = d.get_indexer(part.date)
                j = part.ticker.map(self.ids).to_numpy(int)
                if i.min() < 0 or found[i, j].any():
                    raise ValueError("Doublon ou séance inconnue")
                found[i, j] = True
                p = part.adj_close.to_numpy(float)
                use = (
                    np.isfinite(p)
                    & (p > 0)
                    & part.source.ne("carried-patch").to_numpy()
                )
                observed[i[use], j[use]] = p[use]
            eq(found.sum(), len(table), "couples distincts")
            del table, found
            if first == 0:
                self.member[:i1] = active
                self.price[:i1] = observed
            else:
                before = self.member[i0:i1]
                eq(
                    np.array_equal(before, active[: i1 - i0]),
                    True,
                    "appartenance commune",
                )
                a, b = self.price[i0:i1], observed[: i1 - i0]
                eq(
                    np.array_equal(a[before], b[before], equal_nan=True),
                    True,
                    "prix des membres",
                )
                shared = np.isfinite(a) & np.isfinite(b)
                eq(np.array_equal(a[shared], b[shared]), True, "unités communes")
                coverage = {"both": int(shared.sum()), "overlap": int(before.sum())}
                self.member[cut:] = active[cut - i0 :]
                self.price[cut:] = observed[cut - i0 :]
            del active, observed
        coverage.update(
            members=int(self.member.sum()),
            no_price=int((self.member & ~np.isfinite(self.price)).sum()),
        )
        eq(coverage, json.loads((OUT / "coverage.json").read_text()), "couverture")
        print("Raccord", coverage)
        self.active = np.isfinite(self.price)
        # La propagation en avant est réservée à la valorisation des positions bloquées.
        self.marks = pd.DataFrame(self.price).ffill().fillna(0.0).to_numpy()
        self.ratios = np.ones_like(self.price)
        np.divide(
            self.marks[1:],
            self.marks[:-1],
            out=self.ratios[1:],
            where=self.marks[:-1] > 0,
        )
        self.fees = np.select(
            [self.year <= 2000, self.year <= 2010], [0.005, 0.002], default=0.001
        )

    def interval(self, start, end):
        return self.year.searchsorted(start) - 1, self.year.searchsorted(
            end, side="right"
        ) - 1

    def labels_for(self, ids):
        return "|".join(self.names[list(ids)])


def selections(m, picks):
    # Recalcul chronologique des résidus par pente des moindres carrés avec constante.
    # Pour les 231 jours de classement, seule la pente est retranchée.
    scorebook = {}
    for i, d in enumerate(m.days):
        if (
            d.year < 1972
            or d.month not in (1, 4, 7, 10)
            or d.month == m.days[i - 1].month
        ):
            continue
        eligible = np.flatnonzero(
            m.member[i - 504 : i + 1].all(axis=0)
            & m.active[i - 504 : i + 1].all(axis=0)
        )
        panel = m.price[i - 504 : i + 1, eligible]
        ok = ((panel[1:] > panel[:-1] * 0.5) & (panel[1:] < panel[:-1] * 2)).all(axis=0)
        eligible = eligible[ok]
        returns = np.diff(np.log(panel[:484, ok]), axis=0)
        x = np.diff(np.log(m.price_index[i - 504 : i - 20]))
        design = np.column_stack([x[:252], np.ones(252)])
        slope = np.linalg.lstsq(design, returns[:252], rcond=None)[0][0]
        window = returns[252:]
        residual = window - np.outer(x[252:], slope)
        std = residual.std(axis=0, ddof=1)
        if min(std) <= 1e-12:
            raise ValueError("Écart type nul à contrôler")
        score = np.round(residual.mean(axis=0) / std, 10)
        ranking = np.argsort(-score)
        if len(set(score)) != len(score):
            tie = [(v, *np.round(window[::-1, j], 10)) for j, v in enumerate(score)]
            freq = Counter(tie)
            ranking = sorted(
                (j for j, t in enumerate(tie) if freq[t] == 1),
                key=tie.__getitem__,
                reverse=True,
            )
        scorebook[i] = (tuple(eligible[ranking]), score[ranking])
    eq(len(scorebook), 212, "dates du classement")
    for period, (start, end) in WINDOWS.items():
        listed = picks[picks.period.eq(period)]
        targets = restart(m, scorebook, start, end)
        eq(len(listed), len(targets), "trimestres")
        for (i, wanted), r in zip(targets.items(), listed.itertuples(), strict=True):
            rank, score = scorebook[i]
            eq(
                (m.labels[i], m.labels[i + 1]),
                (r.decision, r.execution),
                "date de décision",
            )
            eq(len(rank), r.admissible, r.decision + " candidats")
            eq(m.labels_for(rank[:40]), r.ranked, r.decision + " rangs")
            near(
                score[:40], [float(a) for a in r.scores.split("|")], "scores", 1.01e-10
            )
            eq(m.labels_for(wanted), r.selected, r.decision + " cibles")
    return scorebook


def restart(m, book, start, end):
    chosen = {}
    last = set()
    for i, (rank, _) in book.items():
        if start <= m.year[i] <= end:
            # Deux groupes de priorité, tri stable selon les rangs de la séance.
            priority = last.intersection(rank[:40])
            new = sorted(rank, key=lambda j: int(j not in priority))[:20]
            chosen[i] = tuple(new)
            last = set(new)
    eq(len(chosen), 4 * (end - start + 1), "calendrier trimestriel")
    return chosen


def legacy(picks, tape, trades):
    old = archived("decisions.csv.gz", OLD).query(
        "code=='H53' and case=='base' and period=='historical'"
    )
    long = picks[picks.period.eq("full")].set_index("decision")
    cols = ["decision", "execution", "selected", "ranked", "scores", "admissible"]
    eq(
        old[cols].values.tolist(),
        long.reset_index().iloc[:100][cols].values.tolist(),
        "premiers choix H53",
    )
    earlier = (
        archived("daily.csv.gz", OLD)
        .query("code=='H53' and period=='historical'")
        .set_index("date")
    )
    fixed = tape[tape.period.eq("full")].set_index("date")
    eq(fixed.index[: len(earlier)].tolist(), earlier.index.tolist(), "dates H53")
    near(
        earlier[["net", "cash"]].iloc[:-1],
        fixed[["net", "cash"]].iloc[: len(earlier) - 1],
        "compte H53",
        1e-6,
    )
    journal = archived("trades.csv.gz", OLD).query(
        "code=='H53' and period=='historical'"
    )
    active = journal[journal.side.ne("final")]
    logged = trades[trades.period.eq("full") & trades.date.lt("1997")]
    for cols in [["date", "id", "side"], ["amount", "fees", "loss"]]:
        if cols[0] == "date":
            eq(active[cols].values.tolist(), logged[cols].values.tolist(), "ordres H53")
        else:
            near(active[cols], logged[cols], "montants H53", 1e-7)
    day = "1996-12-31"
    last = journal[journal.side.eq("final")]
    eq(set(last.date), {day}, "liquidation H53")
    eq(logged.date.eq(day).any(), False, "aucune transaction au raccord")
    near(
        fixed.loc[day, "net"] - earlier.loc[day, "net"],
        last.fees.sum(),
        "liquidation évitée",
        1e-6,
    )
    print(
        "Raccord H53",
        len(active),
        "lignes",
        len(last),
        "positions",
        earlier.loc[day, "net"],
        fixed.loc[day, "net"],
        fixed.loc[day, "cash"],
        last.fees.sum(),
    )
    h50 = (
        archived("decisions.csv.gz", PUBLIC)
        .query("code=='H50' and period=='full'")
        .set_index("decision")
    )
    reset = picks[picks.period.eq("post")].set_index("decision")
    common = archived("overlap_h50.csv").set_index("decision")
    eq(h50.index.tolist(), common.index.tolist(), "dates H50")
    eq(common.h50.tolist(), h50.asset_ids.tolist(), "positions H50")
    eq(common.h55.tolist(), reset.selected.tolist(), "positions H55")
    shared = [
        len(set(a.split("|")) & set(b.split("|")))
        for a, b in zip(common.h50, common.h55, strict=True)
    ]
    eq(common.in_common.tolist(), shared, "recoupement H50")
    print("Cibles communes avec H50", Counter(shared), float(np.mean(shared)))
    for period, origin in (("post", "1996-12-31"), ("design", "2017-12-29")):
        subset = picks[picks.period.eq(period)].set_index("decision")
        for day, s in subset.selected.items():
            a, b = set(long.at[day, "selected"].split("|")), set(s.split("|"))
            if a != b:
                print("Différence de mémoire", day, sorted(a - b), sorted(b - a))
        separate = tape[tape.period.eq(period)].set_index("date")
        values = fixed.net.loc[origin:] / fixed.net.at[origin] * 10000
        ratio = values / separate.net
        changed = ratio[ratio.pct_change().abs() > 1e-10]
        print(
            "Rebasé et redémarré",
            period,
            values.iloc[-1],
            separate.net.iloc[-1],
            "dernier changement du rapport",
            changed.index[-1],
            ratio.iloc[-1],
        )


def per_stock(current, gross, free, liquid_amount, rate, slots):
    """Résolution analytique du montant par ligne, coût proportionnel inclus.

    Pour une cible x et des anciennes lignes v, la somme des |x-v| est le
    maximum des droites obtenues en changeant successivement le signe des
    lignes de v par ordre croissant. Chaque droite borne la cible finançable.
    """
    k = len(current)
    if not k:
        return 0.0
    prefix = np.r_[0, np.cumsum(sorted(current))]
    fixed = rate * (liquid_amount - 2 * prefix)
    slope = rate * (2 * np.arange(k + 1) - k)
    return max(
        0.0,
        min(
            np.min((gross - fixed) / (slots + slope)),
            np.min((free - fixed) / (k + slope)),
        ),
    )


def replay(m, book, goals, start, end, case, record=False):
    first, last = m.interval(start, end)
    lag = 2 if case == "delay" else 1
    multiplier = {"half": 0.5, "fees_x2": 2.0}.get(case, 1.0)
    haircut = {"no_haircut": 0.0, "total_loss": 1.0}.get(case, 0.1)
    agenda = {
        i + lag: (book[i][0] if case == "renewed" else v) for i, v in goals.items()
    }
    if case == "initial":
        agenda = {min(agenda): agenda[min(agenda)]}
    cash = 10000.0
    positions = np.zeros(len(m.names))
    pending = None
    order_count = exit_count = blocked = 0
    loss = fees = turnover = 0.0
    values = np.empty((last - first + 1, 2))
    values[0] = [cash, cash]
    trades = []
    stale = Counter()
    for i in range(first + 1, last + 1):
        positions *= m.ratios[i]
        gross = cash + positions.sum()
        rate = m.fees[i] * multiplier
        quoted = m.active[i]
        live = m.member[i]
        outside = (positions > 0) & ~live
        dispose = outside if i < last else positions > 0
        if record:
            stale["gelées"] += np.count_nonzero((positions > 0) & ~quoted & live)
            stale["sorties"] += np.count_nonzero(outside & ~quoted)
        if dispose.any():
            for j in np.flatnonzero(dispose):
                discount = 0 if quoted[j] else positions[j] * haircut
                proceeds = positions[j] - discount
                charge = proceeds * rate
                loss += discount
                fees += charge
                cash += proceeds - charge
                turnover += proceeds / gross
                order_count += 1
                exit_count += int(outside[j])
                if record:
                    trades.append(
                        (
                            m.labels[i],
                            m.names[j],
                            "exit" if outside[j] else "final",
                            -proceeds,
                            charge,
                            discount,
                        )
                    )
                positions[j] = 0
        if i in agenda or pending is not None:
            tradable = quoted & live
            if pending is None:
                ids = agenda[i]
                wanted = np.zeros_like(live)
                wanted[list(ids)] = True
                accessible = tradable & m.member[i - lag : i + 1].all(axis=0)
                missed = (wanted & ~accessible) | ((positions > 0) & ~tradable)
                retained = np.flatnonzero(wanted & accessible)
                liquid_amount = positions[tradable].sum()
                x = per_stock(
                    positions[retained],
                    cash + positions.sum(),
                    cash + liquid_amount,
                    liquid_amount,
                    rate,
                    len(ids) if case == "renewed" else 20,
                )
                movement = np.zeros_like(positions)
                movement[tradable] = -positions[tradable]
                movement[retained] += x
                movement[abs(movement) < gross * 1e-12] = 0.0
                if case == "separate":
                    pending = np.maximum(movement, 0)
                    movement = np.minimum(movement, 0)
            else:
                missed = (pending > 0) & ~tradable
                movement = np.where(tradable, pending, 0.0)
                pending = None
            nominal = np.sum(np.abs(movement))
            charge = nominal * rate
            order_count += np.count_nonzero(movement)
            blocked += np.count_nonzero(missed)
            turnover += nominal / gross
            fees += charge
            cash -= movement.sum() + charge
            positions += movement
            if record:
                for j in np.flatnonzero(missed):
                    trades.append((m.labels[i], m.names[j], "blocked", 0.0, 0.0, 0.0))
                for j in np.flatnonzero(movement):
                    amount = movement[j]
                    trades.append(
                        (
                            m.labels[i],
                            m.names[j],
                            "buy" if amount > 0 else "sell",
                            amount,
                            abs(amount) * rate,
                            0.0,
                        )
                    )
        if abs(cash) < gross * 1e-12:
            cash = 0.0
        if cash < 0 or (positions < 0).any():
            raise ValueError(f"{case} découvert le {m.labels[i]}")
        values[i - first] = (cash + positions.sum(), cash)
    if record:
        print(start, end, "sans cours pendant la détention ou au retrait", stale)
    return (
        values,
        {
            "fees": fees,
            "orders": order_count,
            "blocked": blocked,
            "exits": exit_count,
            "loss": loss,
            "turnover": turnover / (end - start + 1),
        },
        trades,
    )


def drawdown(values):
    series = values / np.maximum.accumulate(values) - 1
    trough = int(series.argmin())
    peak = int(values[: trough + 1].argmax())
    return float(series[trough]), peak, trough


def account_metrics(m, values, stats, row):
    start, end = int(row.start), int(row.end)
    left, right = m.interval(start, end)
    dates = m.labels[left : right + 1]
    wealth = values[:, 0]
    eq(len(wealth), len(dates), "séances")
    near(wealth[-1], row.net, "solde")
    near(
        (wealth[-1] / 10000) ** (1 / (end - start + 1)) - 1,
        row.cagr,
        "croissance",
        1e-10,
    )
    drop, peak, trough = drawdown(wealth)
    eq((dates[peak], dates[trough]), (row.peak, row.trough), "point haut et creux")
    near(drop, row.drawdown, "baisse", 1e-10)
    invested = int(np.sum(wealth[:-1] - values[:-1, 1] > 1e-7))
    eq(invested, int(row.days_invested), "séances investies")
    near(invested / (right - left), row.exposed, "exposition", 1e-12)
    for k, v in stats.items():
        near(v, row[k], k, 0.0 if k in {"orders", "blocked", "exits"} else 1e-5)
    near(m.sp[end] * 10000 / m.sp[start - 1], row.sp500, "niveau annuel du S&P", 1e-7)


def compare_orders(m, orders, computed, tape, period):
    fields = ["date", "id", "side", "amount", "fees", "loss"]
    baseline = orders[orders.period.eq(period)].sort_values(fields[:3])
    new = pd.DataFrame(computed, columns=fields).sort_values(fields[:3])
    eq(len(new), len(baseline), "ordres archivés")
    for field in fields[:3]:
        diff = new[field].to_numpy() != baseline[field].to_numpy()
        if diff.any():
            idx = np.flatnonzero(diff)[0]
            raise ValueError(
                f"{period} {field} {new.iloc[idx]} vs {baseline.iloc[idx]}"
            )
    for field in fields[3:]:
        near(new[field], baseline[field], "journal " + field, 1e-5)
    # Contrôle supplémentaire de la caisse avec les seuls montants du journal.
    debits = baseline.groupby("date")[["amount", "fees"]].sum().sum(axis=1)
    cash = 10000 - debits.reindex(tape.date, fill_value=0.0).cumsum()
    near(cash, tape.cash, "caisse déduite des ordres")
    out = new[new.side.eq("exit")]
    print(
        period,
        "retraits",
        len(out),
        "dont décote",
        out.loss.gt(0).sum(),
        "montants",
        out.loss.sum(),
    )
    if period == "design":
        print(out.to_string(index=False))


def compare_accounts(m, book, tape, orders):
    accounts = archived("accounts.csv")
    months = archived("monthly.csv.gz")
    years = archived("annual.csv")
    eq(len(accounts), 36, "comptes")
    series = {}
    snapshots = {}
    for period, (start, end) in WINDOWS.items():
        goals = restart(m, book, start, end)
        first, last = m.interval(start, end)
        dates = m.labels[first : last + 1]
        monthly = {date[:7]: i for i, date in enumerate(dates)}
        every_dec = [i for k, i in monthly.items() if k.endswith("-12")]
        sp = [m.sp[y] * 10000 / m.sp[start - 1] for y in range(start - 1, end + 1)]
        french = [
            10000 * math.exp(math.fsum(m.french[first + 1 : first + i + 1]))
            for i in every_dec
        ]
        line = tape[tape.period.eq(period)]
        eq(line.date.tolist(), dates, "dates publiées")
        if period != "full":
            benchmark = m.tr.loc[dates[0] : dates[-1]].to_numpy()
            benchmark = 10000 * benchmark / benchmark[0]
            near(benchmark, line["index"], "S&P quotidien", 1e-8)
            near(benchmark[every_dec], sp, "S&P de décembre", 1e-8)
        else:
            eq(line["index"].eq("").all(), True, "pas de référence quotidienne fictive")
        cases = accounts[accounts.period.eq(period)]
        eq(
            set(cases.case),
            {
                "base",
                "half",
                "fees_x2",
                "delay",
                "separate",
                "no_haircut",
                "total_loss",
                "initial",
                "renewed",
            },
            "scénarios",
        )
        for _, info in cases.iterrows():
            case = info["case"]
            trace = case == "base" or (period == "design" and case == "delay")
            levels, stats, calculated = replay(m, book, goals, start, end, case, trace)
            account_metrics(m, levels, stats, info)
            net = levels[every_dec, 0]
            wins = np.diff(np.log(net)) > np.diff(np.log(sp))
            eq(int(wins.sum()), info.years_ahead, "années devant l'indice")
            near(french[-1], info.french, "French")
            if period != "full":
                near(
                    drawdown(benchmark)[0],
                    info.index_drawdown,
                    "baisse de l'indice",
                    1e-10,
                )
            else:
                eq(info.index_drawdown, "", "aucune baisse imputée pour le S&P long")
            rows = months[months.period.eq(period) & months.case.eq(case)]
            eq(rows.month.tolist(), list(monthly), "mois")
            near(levels[list(monthly.values()), 0], rows.net, "capital mensuel")
            if case == "base":
                compare_orders(m, orders, calculated, line, period)
                near(levels, line[["net", "cash"]], "capital et caisse journaliers")
                annual = years[years.period.eq(period)]
                eq(annual.year.tolist(), list(range(start - 1, end + 1)), "années")
                near(net, annual.net, "capital annuel")
                near(sp, annual.sp500, "indice annuel")
                near(french, annual.french, "French")
                series[period] = {
                    "net": net,
                    "sp500": np.array(sp),
                    "french": np.array(french),
                }
                print(
                    period,
                    net[-1],
                    stats,
                    "années gagnées",
                    annual.year.iloc[1:].to_numpy()[wins],
                )
            if period == "design" and trace:
                snapshots[case] = pd.DataFrame(
                    calculated, columns=["date", "id", "side", "amount", "fees", "loss"]
                )
                print("Décalage", case, net[-1], stats)
    a, b = snapshots["base"], snapshots["delay"]
    prior = set()
    changes = []
    for row, goal in restart(m, book, 2018, 2024).items():
        today = m.labels[row + 1]
        tomorrow = m.labels[row + 2]
        group = a[a.date.eq(today) & a.side.isin(["buy", "sell"])].set_index("id").side
        other = (
            b[b.date.eq(tomorrow) & b.side.isin(["buy", "sell"])].set_index("id").side
        )
        wanted = set(m.names[list(goal)])
        eq(set(group.index), set(other.index), "titres échangés avec décalage")
        for name, value in group.items():
            if other.at[name] != value:
                # La variation entre les fixings peut modifier le sens du rééquilibrage.
                eq(name in (prior & wanted), True, "titres maintenus")
                changes.append((today, name, value, other.at[name]))
        prior = wanted
    print("Changements de sens sur titres maintenus", len(changes), changes)
    return series


def rolling(m, book):
    records = archived("ten_years.csv")
    eq(records.start.tolist(), list(range(1972, 2016)), "départs glissants")
    for _, row in records.iterrows():
        start, end = int(row.start), int(row.end)
        eq(end - start, 9, "fenêtre de dix ans")
        choices = restart(m, book, start, end)
        levels, stats, _ = replay(m, book, choices, start, end, "base")
        account_metrics(m, levels, stats, row)
    print(
        "Fenêtres devant l'indice",
        int((records.net > records.sp500).sum()),
        "/",
        len(records),
    )


def inference(series, status):
    probabilities = archived("inference.csv").set_index(["period", "ref", "block"])
    eq(len(probabilities), 12, "tests descriptifs")
    for period in ("full", "post"):
        table = series[period]
        for ref in ("sp500", "french"):
            relative = table["net"] / table[ref]
            gap = np.log(relative[1:] / relative[:-1])
            n = len(gap)
            total = math.fsum(gap)
            cumulative = np.r_[0, np.cumsum(np.tile(gap, 2))]
            for block in (1, 3, 5):
                rng = np.random.Generator(np.random.PCG64(5254))
                starts = rng.integers(n, size=(49999, (n + block - 1) // block))
                length = np.minimum(block, np.arange(n, 0, -block))
                sampled = (cumulative[starts + length] - cumulative[starts]).sum(axis=1)
                p = (1 + np.count_nonzero(sampled >= 2 * total)) / 50000
                bounds = np.percentile(sampled / n, [2.5, 97.5])
                row = probabilities.loc[period, ref, block]
                eq(row.n, n, "nombre d'années")
                eq(p, row.p, "p brute")
                eq(min(1.0, 53 * p), row.bonferroni53, "sensibilité registre")
                near(
                    [total / n, *bounds],
                    [row.log_gap, row.lower, row.upper],
                    "intervalles",
                    1e-9,
                )
                if block == 3:
                    print("Inférence", period, ref, p, bounds)
    printed = archived("verdicts.csv").iloc[0]
    wins = {k: bool(v["net"][-1] > v["sp500"][-1]) for k, v in series.items()}
    result = "nulle" if wins["post"] else "echec"
    eq(
        (bool(printed.primary), bool(printed.continuity), printed.status),
        (wins["post"], all(wins[k] for k in ("post", "historical", "design")), result),
        "verdict",
    )
    eq(result, status, "statut du manifeste")


def main():
    status = checksums()
    picks = archived("decisions.csv.gz")
    tape = archived("daily.csv.gz")
    orders = archived("trades.csv.gz")
    legacy(picks, tape, orders)
    m = Panel()
    book = selections(m, picks)
    series = compare_accounts(m, book, tape, orders)
    inference(series, status)
    rolling(m, book)
    print("Lignes", len(picks), len(tape), len(orders))
    print("Écarts maximaux", ERROR)


if __name__ == "__main__":
    main()
