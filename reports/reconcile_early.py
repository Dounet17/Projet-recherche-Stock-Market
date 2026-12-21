"""Relecture des seules expériences H52–H54 archivées, sans import des moteurs.

Exécuter depuis la racine avec venv/bin/python -IB reports/reconcile_early.py.
Les calculs sont en lecture seule. Les cours unitaires sont limités à 1970–1996.
"""

import hashlib
import json
import math
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "reports/lab_2026-11"
OUT = LAB / "early_rotation/results"
POST = LAB / "rotation_publique/results"
HISTORY = ROOT / "data/historical_members"
FIRST, LAST = pd.Timestamp("1970-01-01"), pd.Timestamp("1996-12-31")
BOUNDS = [("date", ">=", FIRST), ("date", "<=", LAST)]
CODES = ("H52", "H53", "H54")
MAX_ERROR = Counter()


def eq(x, y, label):
    if x != y:
        raise ValueError(f"{label} obtenu {x!r}, attendu {y!r}")


def near(x, y, label, tol=1e-5):
    a, b = np.asarray(x, float), np.asarray(y, float)
    eq(a.shape, b.shape, label)
    worst = float(np.max(np.abs(a - b)))
    if not math.isfinite(worst) or worst > tol:
        raise ValueError(f"{label} écart maximal {worst}")
    MAX_ERROR[label] = max(worst, MAX_ERROR[label])


def verify_files():
    d = json.loads((OUT / "manifest.json").read_text())
    for k in ("inputs", "code", "outputs"):
        for rel, digest in d[k].items():
            file = (OUT if k == "outputs" else ROOT) / rel
            with file.open("rb") as f:
                eq(hashlib.file_digest(f, "sha256").hexdigest(), digest, rel)
        print(k, len(d[k]), "empreintes conformes")


def read(name, folder=OUT):
    return pd.read_csv(
        folder / name, keep_default_na=False, float_precision="round_trip"
    )


class Panel:
    def __init__(self):
        f = pd.read_parquet(
            ROOT / "data/french/factors_data.parquet",
            columns=["Mkt-RF", "RF"],
            filters=BOUNDS,
        )
        eq(
            (len(f), f.index.is_unique, f.index.is_monotonic_increasing),
            (6825, True, True),
            "French",
        )
        self.days = f.index
        self.labels = self.days.strftime("%Y-%m-%d").tolist()
        self.iday = {d: i for i, d in enumerate(self.labels)}
        self.french = {}
        for y, part in f.groupby(f.index.year):
            self.french[int(y)] = math.exp(
                math.fsum(
                    math.log1p(a + b)
                    for a, b in part.itertuples(index=False, name=None)
                )
            )
        self.sp = {
            r.year: Decimal(1) + Decimal(str(r.sp500_percent)) / 100
            for r in read("benchmark.csv", HISTORY).itertuples()
            if 1972 <= r.year <= 1996
        }
        eq(len(self.sp), 25, "années du S&P 500")
        members = pd.read_parquet(
            HISTORY / "membership.parquet", filters=[("start", "<=", LAST)]
        )
        symbols = sorted(members.ticker.unique())
        self.keys = {s: i for i, s in enumerate(symbols)}
        self.symbols = symbols
        self.member = np.zeros((len(f), len(symbols)), bool)
        for ticker, start, end in members[["ticker", "start", "end"]].itertuples(
            index=False, name=None
        ):
            dates = self.days >= start
            if pd.notna(end):
                dates &= self.days < end
            self.member[dates, self.keys[ticker]] = True
        data = pd.read_parquet(
            HISTORY / "prices.parquet",
            columns=["ticker", "date", "adj_close", "source"],
            filters=BOUNDS,
        )
        data = data.loc[data.ticker.isin(self.keys)]
        i = self.days.get_indexer(data.date)
        j = data.ticker.map(self.keys).to_numpy(dtype=int)
        if i.min() < 0:
            raise ValueError("Cours hors calendrier")
        self.price = np.full(self.member.shape, np.nan)
        self.carried = np.zeros_like(self.member)
        self.seen = np.zeros_like(self.member)
        self.seen[i, j] = True
        eq(int(self.seen.sum()), len(data), "cours dupliqué")
        self.carried[i, j] = data.source.eq("carried-patch")
        values = data.adj_close.to_numpy(float)
        valid = (values > 0) & np.isfinite(values) & ~self.carried[i, j]
        self.price[i[valid], j[valid]] = values[valid]

    def period(self, start, end):
        return self.iday[
            next(s for s in reversed(self.labels) if s[:4] == str(start - 1))
        ], self.iday[next(s for s in reversed(self.labels) if s[:4] == str(end))]

    def references(self, start, end):
        index = [Decimal(10000)]
        market = [10000.0]
        for year in range(start, end + 1):
            index.append(index[-1] * self.sp[year])
            market.append(market[-1] * self.french[year])
        return np.array(index, dtype=float), np.array(market)

    def missing(self, i, j):
        if not self.seen[i, j]:
            return "absent"
        return "carried-patch" if self.carried[i, j] else "invalide"


def targets(decisions, market):
    out = {}
    for d in decisions.itertuples():
        i = market.iday[d.execution]
        eq(i, market.iday[d.decision] + 1, "délai de décision")
        names = tuple(market.keys[s] for s in d.selected.split("|") if s)
        if d.code == "H53":
            eq(len(set(names)), 20, "cibles H53")
        elif len(names) > 1:
            raise ValueError("Plusieurs cibles H52")
        out[i] = names
    eq(len(out), len(decisions), "décisions uniques")
    return out


def replay(m, code, period, left, right, log, goals):
    # Le portefeuille est reconstruit en unités à partir de chaque montant signé.
    # Les ventes forcées sont vérifiées avant de retirer la ligne et de créditer le net.
    by_day = defaultdict(list)
    for r in log.itertuples():
        by_day[m.iday[r.date]].append(r)
    units = {}
    marks = {}
    quoted = {}
    missing = []
    exits = []
    blocks = []
    movements = Counter()
    cash = 10000.0
    fees = turnover = loss = 0.0
    history = []
    for i in range(left, right + 1):
        today = m.labels[i]
        required = set()
        held = {}
        for j, qty in units.items():
            price = m.price[i, j]
            outside = not m.member[i, j]
            if outside:
                required.add(j)
            if np.isfinite(price):
                marks[j] = price
                quoted[j] = i
            else:
                missing.append(
                    (today, m.symbols[j], m.missing(i, j), outside, m.labels[quoted[j]])
                )
            held[j] = marks[j] * qty
        nav = cash + math.fsum(held.values())
        gross_traded = 0.0
        frozen = set()
        for row in by_day.get(i, ()):
            j = m.keys[row.id]
            side = row.side
            amount = row.amount
            price = m.price[i, j]
            fresh = np.isfinite(price)
            movements[side] += 1
            near(row.fees, abs(amount) / 200, "frais unitaires", 1e-8)
            if side == "blocked":
                eq((amount, row.fees, row.loss), (0, 0, 0), "ordre bloqué")
                if i not in goals or (m.member[i, j] and fresh):
                    raise ValueError("Blocage injustifié")
                blocks.append(
                    (today, row.id, j in units, j in goals[i], held.get(j, 0.0) / nav)
                )
                frozen.add(j)
                continue
            if side in ("exit", "final"):
                eq(side == "exit", j in required, "retrait constaté")
                if side == "final":
                    eq(i, right, "liquidation")
                haircut = 0 if fresh else held[j] / 10
                near(row.loss, haircut, "décote")
                near(-amount, held[j] - haircut, "produit de sortie")
                if side == "exit":
                    eq(m.member[i - 1, j], True, "dernier jour membre")
                    required.remove(j)
                    exits.append(
                        (
                            today,
                            row.id,
                            m.labels[quoted[j]],
                            i - quoted[j],
                            held[j],
                            row.loss,
                        )
                    )
                units.pop(j)
            elif side in ("buy", "sell"):
                if not fresh or not m.member[i, j] or i not in goals:
                    raise ValueError(f"Transaction non admissible {row}")
                eq(row.loss, 0, "perte hors retrait")
                eq(side == "buy", amount > 0, "sens de l'ordre")
                marks[j] = price
                quoted[j] = i
                residual = held.get(j, 0.0) + amount
                if residual < -1e-6:
                    raise ValueError(f"Vente excessive {row}")
                if abs(residual) < 1e-6:
                    units.pop(j)
                else:
                    units[j] = residual / price
            else:
                raise ValueError(side)
            gross_traded += abs(amount)
            fees += abs(amount) / 200
            loss += row.loss
            cash -= amount + abs(amount) / 200
        if required or cash < -1e-5:
            raise ValueError(
                f"{period} {today} retrait oublié ou découvert {required}, {cash}"
            )
        turnover += gross_traded / nav
        marked = {j: n * marks[j] for j, n in units.items()}
        equity = cash + math.fsum(marked.values())
        if i in goals:
            # Contrôle des cibles hors lignes temporairement immobilisées.
            wanted = set(goals[i]) - frozen
            eq(set(marked) - frozen, wanted, f"cibles de {today}")
            if wanted:
                locked = sum(marked.get(j, 0) for j in frozen)
                slot = equity / (20 if code == "H53" else 1)
                objective = min(slot, (equity - locked) / len(wanted))
                near(
                    [marked[j] for j in wanted],
                    [objective] * len(wanted),
                    "poids après frais",
                )
        history.append((equity, cash))
    eq(len(units), 0, "liquidation intégrale")
    eq(sum(movements.values()), len(log), "toutes lignes lues")
    if period == "historical":
        print(code, movements, "frais", fees, "décotes", loss)
        print(
            "Absences maintenues ou sorties",
            Counter((reason, outside) for _, _, reason, outside, _ in missing),
        )
        print(
            "Jours distincts",
            len({d for d, *_ in missing}),
            "titres",
            len({s for _, s, *_ in missing}),
        )
        print("Jours hors retrait", len({d for d, _, _, out, _ in missing if not out}))
        print(
            "Dates communes avec deux titres distincts",
            sorted(
                {d for d, _, _, out, _ in missing if not out}
                & {d for d, _, _, out, _ in missing if out}
            ),
        )
        print(
            "Nombre de titres avec une valorisation gelée",
            len({s for _, s, _, out, _ in missing if not out}),
        )
        print("Ordres bloqués", blocks)
        print("Retraits", len(exits), "dont décote", sum(x[-1] > 0 for x in exits))
        for x in exits:
            print(*x)
        if exits:
            print(
                "Somme avant décote sur les retraits sans cours",
                math.fsum(x[-2] for x in exits if x[-1] > 0),
            )
            print(
                "Somme après décote sur les retraits sans cours",
                math.fsum(x[-2] - x[-1] for x in exits if x[-1] > 0),
            )
        print(
            "Marques maintenues", Counter(s for _, s, _, out, _ in missing if not out)
        )
    return np.array(history), {
        "fees": fees,
        "turnover": turnover,
        "orders": len(log) - len(blocks),
        "loss": loss,
        "blocked": len(blocks),
        "exits": len(exits),
    }


def risk(values):
    high = low = peak = 0
    worst = 0.0
    for j, value in enumerate(values):
        if value > values[peak]:
            peak = j
        draw = value / values[peak] - 1
        if draw < worst:
            high, low, worst = peak, j, draw
    return worst, high, low


def check_metrics(info, values, sessions, dates, years, stats):
    nav, cash = values.T
    drop, p, t = risk(nav)
    near(nav[-1], info.net, "capital final")
    near((nav[-1] / 10000) ** (1 / years) - 1, info.cagr, "croissance", 1e-10)
    near(drop, info.drawdown, "baisse", 1e-10)
    eq((dates[p], dates[t]), (info.peak, info.trough), "bornes de la baisse")
    held = int((nav[:-1] - cash[:-1] > 1e-6).sum())
    eq(held, int(info.days_invested), "séances investies")
    near(held / sessions, info.exposed, "exposition", 1e-10)
    for k, v in stats.items():
        if k == "turnover":
            near(v / years, info[k], k, 1e-9)
        elif k in {"loss", "fees"}:
            near(v, info[k], k)
        else:
            eq(v, int(info[k]), k)


def central(m, accounts, decisions):
    trades = read("trades.csv.gz")
    daily = read("daily.csv.gz")
    annual = read("annual.csv")
    samples = {}
    compare_count = 0
    for period, block in accounts.loc[accounts.case.eq("base")].groupby(
        "period", sort=False
    ):
        start, end = int(block.start.iloc[0]), int(block.end.iloc[0])
        lo, hi = m.period(start, end)
        dates = m.labels[lo : hi + 1]
        sp, fr = m.references(start, end)
        index = [
            k
            for k, d in enumerate(dates)
            if k == len(dates) - 1 or d[:4] != dates[k + 1][:4]
        ]
        paths = {}
        stats = {}
        for code in ("H53", "H52"):
            blotter = trades[trades.code.eq(code) & trades.period.eq(period)]
            picks = decisions[
                decisions.code.eq(code)
                & decisions.period.eq(period)
                & decisions.case.eq("base")
            ]
            goals = targets(picks, m)
            eq(
                len(goals),
                (4 if code == "H53" else 12) * (end - start + 1),
                "nombre d'exécutions",
            )
            paths[code], stats[code] = replay(m, code, period, lo, hi, blotter, goals)
            compare_count += len(blotter)
        paths["H54"] = paths["H53"] * 0.5 + paths["H52"] * 0.5
        stats["H54"] = {
            k: (stats["H52"][k] + stats["H53"][k]) / (2 if k in {"fees", "loss"} else 1)
            for k in stats["H53"]
            if k != "turnover"
        }
        for code in CODES:
            printed = daily[daily.code.eq(code) & daily.period.eq(period)]
            eq(printed.date.tolist(), dates, "dates des comptes")
            near(
                paths[code], printed[["net", "cash"]].to_numpy(), "journaux quotidiens"
            )
            info = block[block.code.eq(code)].iloc[0]
            check_metrics(
                info, paths[code], hi - lo, dates, end - start + 1, stats[code]
            )
            years = annual[annual.code.eq(code) & annual.period.eq(period)]
            eq(years.year.tolist(), list(range(start - 1, end + 1)), "années")
            actual = paths[code][index, 0]
            near(actual, years.net, "niveaux annuels")
            near(sp, years.sp500, "Damodaran", 1e-7)
            near(fr, years.french, "French", 1e-7)
            better = (actual[1:] / actual[:-1]) > (sp[1:] / sp[:-1])
            eq([False, *better.tolist()], years.wins.tolist(), "victoires annuelles")
            if period == "historical":
                samples[code] = actual
                samples["sp500"], samples["french"] = sp, fr
                print(code, "solde", actual[-1], "références", sp[-1], fr[-1])
                print("Années gagnées", years.year.iloc[1:].to_numpy()[better])
    eq(compare_count, len(trades), "ordres contrôlés")
    print("Ordres, jours et années", len(trades), len(daily), len(annual))
    return samples


def tests(samples):
    # Sommes cumulées sur une série doublée. Le dernier morceau peut être tronqué.
    evidence = read("inference.csv").set_index(["code", "ref", "block"])
    eq(len(evidence), 18, "tests et contrôles")
    main = {}
    for width in (3, 1, 5):
        count, leftover = divmod(25, width)
        rng = np.random.Generator(np.random.PCG64(5254))
        starts = rng.integers(25, size=(49999, count + bool(leftover)))
        joint = {}
        for code in CODES:
            raw = {}
            for ref in ("sp500", "french"):
                left, right = samples[code], samples[ref]
                diff = np.array(
                    [
                        math.log((left[i] / left[i - 1]) / (right[i] / right[i - 1]))
                        for i in range(1, 26)
                    ]
                )
                partial = np.r_[0, np.cumsum(np.tile(diff, 2))]
                sums = partial[width : width + 25] - partial[:25]
                simulated = sums[starts[:, :count]].sum(axis=1)
                if leftover:
                    rightmost = starts[:, -1]
                    simulated += partial[rightmost + leftover] - partial[rightmost]
                p = (1 + np.count_nonzero(simulated >= 2 * math.fsum(diff))) / 50000
                bounds = np.percentile(simulated / 25, [2.5, 97.5])
                row = evidence.loc[code, ref, width]
                eq(row.n, 25, "longueur")
                eq(p, row.p, "p brute")
                near(math.fsum(diff) / 25, row.log_gap, "écart de croissance", 1e-10)
                near(bounds, [row.lower, row.upper], "intervalle", 1e-10)
                raw[ref] = p
            joint[code] = max(raw.values())
        adjusted = 0.0
        for i, k in enumerate(sorted(joint, key=joint.get)):
            adjusted = min(1.0, max(adjusted, (3 - i) * joint[k]))
            for ref in ("sp500", "french"):
                status = evidence.loc[k, ref, width]
                eq(joint[k], status.joint, "p conjointe")
                near(adjusted, status.holm3, "Holm", 1e-14)
            if width == 3:
                main[k] = (joint[k], adjusted)
            print(k, width, "p jointe et Holm", joint[k], adjusted)
    print(
        "Sensibilité illustrative à la taille de famille",
        [(n, min(1, n * main["H53"][0])) for n in (3, 7, 8, 52)],
    )
    return main


def later():
    # Chaque intervalle repart de 5 000 par compartiment. Aucune réallocation en cours de route.
    archive = json.loads((POST / "manifest.json").read_text())["outputs"]
    pairs = {}
    for file, keys in [
        ("accounts.csv", ["period", "case"]),
        ("daily.csv.gz", ["period", "date"]),
        ("monthly.csv.gz", ["period", "case", "month"]),
    ]:
        with (POST / file).open("rb") as f:
            eq(hashlib.file_digest(f, "sha256").hexdigest(), archive[file], file)
        old = read(file, POST)
        left, right = [
            old[old.code.eq(code)].set_index(keys).sort_index()
            for code in ("H47", "H50")
        ]
        common = left.index.intersection(right.index)
        new = read("post_" + file).set_index(keys).sort_index()
        for df in (left, right, new):
            eq(df.index.is_unique, True, file + " index unique")
        eq(new.index.tolist(), common.tolist(), file + " cas communs")
        a, b = left.loc[common], right.loc[common]
        near(a["index"], b["index"], file + " indices", 1e-8)
        near(new.benchmark, a["index"], file + " référence", 1e-8)
        near(new.net, a.net * 0.5 + b.net * 0.5, file + " H54", 1e-8)
        if file == "accounts.csv":
            eq(len(new), 33, "scénarios H54 après 1996")
            near(new.fees, (a.fees + b.fees) * 0.5, "frais combinés", 1e-8)
            near(new.orders, a.orders + b.orders, "ordres combinés", 0)
            near(new.final_share_left, a.net / (a.net + b.net), "poids final", 1e-12)
            for x in (a, b):
                near(new.start, x.start, "première année", 0)
                near(new.end, x.end, "dernière année", 0)
        pairs[file] = new
        print("Après 1996", file, len(new))
    for (period, case), r in pairs["accounts.csv"].iterrows():
        series = pairs["monthly.csv.gz"].loc[period, case]
        length = r.end - r.start + 1
        eq(len(series), 12 * length + 1, "nombre de mois")
        eq(
            (series.index[0], series.index[-1]),
            (f"{r.start - 1}-12", f"{r.end}-12"),
            "bornes mensuelles",
        )
        every_dec = series[series.index.str.endswith("-12")]
        wins = np.diff(np.log(every_dec.net)) > np.diff(np.log(every_dec.benchmark))
        eq(int(wins.sum()), r.years_ahead, "années de surperformance après 1996")
        near(
            (r.net / 10000) ** (1 / length) - 1, r.cagr, "croissance postérieure", 1e-10
        )
        if case == "base":
            daily = pairs["daily.csv.gz"].loc[period]
            monthly = daily.groupby(daily.index.str[:7]).last()
            eq(
                monthly.index.tolist(),
                series.index.tolist(),
                "dates mensuelles communes",
            )
            near(monthly.net, series.net, "mois après 1996", 1e-8)
            near(
                monthly.benchmark,
                series.benchmark,
                "mois de référence après 1996",
                1e-8,
            )
            drop, peak, trough = risk(daily.net.to_numpy())
            near(drop, r.drawdown, "baisse postérieure", 1e-10)
            print(
                period,
                r.net,
                r.benchmark,
                drop,
                daily.index[peak],
                daily.index[trough],
                r.final_share_left,
            )
        else:
            eq(r.drawdown, "", "aucune baisse quotidienne imputée aux variantes")


def scenario_goals(m, code, case, choices):
    # Les témoins renouvelés de H53 n'ont pas la liste entière dans le journal.
    # Les 505 cours, la présence continue et les bornes retrouvent ici l'effectif
    # publié, sans rejet supplémentaire de volatilité nulle ou d'égalité parfaite.
    if case not in {"initial", "renewed"}:
        goals = targets(choices, m)
        return {
            k + int(case == "delay"): (v, 1 if code == "H52" else 20)
            for k, v in goals.items()
        }
    ordered = {}
    for s in choices.itertuples():
        i = m.iday[s.decision]
        if code == "H52":
            names = [m.keys[key] for key in s.candidates.split("|")]
            group = [j for j in names if m.member[i, j]]
            slots = 7
            eq(len(group), s.admissible, "admissibilité H52")
        elif case == "initial":
            group = [m.keys[key] for key in s.selected.split("|")]
            slots = 20
        else:
            history = m.price[i - 504 : i + 1]
            ratio = history[1:] / history[:-1]
            valid = m.member[i - 504 : i + 1].all(axis=0) & (
                (ratio > 0.5) & (ratio < 2)
            ).all(axis=0)
            group = np.flatnonzero(valid)
            slots = len(group)
            eq(slots, s.admissible, "admissibilité H53")
            if not all(valid[m.keys[x]] for x in s.ranked.split("|")):
                raise ValueError("Composition du témoin renouvelé")
        ordered[i + 1] = (group, slots)
        if case == "initial":
            break
    return ordered


def budget(values, liquid, keep, slots, cash, rate):
    # Inconnue de la dichotomie = montant net par ligne admissible.
    # Chacune des contraintes doit couvrir le coût de toutes les transactions.
    delta = np.zeros_like(values)
    delta[liquid] = -values[liquid]
    n = len(keep)
    if n:
        gross = cash + values.sum()
        free = cash + values[liquid].sum()
        old = values[keep]
        disposed = values[liquid].sum() - old.sum()
        lo, hi = 0.0, min(gross / slots, free / n)
        for _ in range(60):
            per = (lo + hi) / 2
            commission = rate * (disposed + np.abs(old - per).sum())
            if max(slots * per - gross, n * per - free) + commission <= 0:
                lo = per
            else:
                hi = per
        delta[keep] += lo
    return delta


def from_goals(m, code, case, goals, left, right, ratios):
    # Contrôle des scénarios pour lesquels seuls les soldes mensuels sont archivés.
    # Les positions sont valorisées par ratios en dollars, sans calcul de parts.
    rate = {"free": 0.0, "fees_x2": 0.01}.get(case, 0.005)
    haircut = {"total_loss": 1.0, "no_haircut": 0.0}.get(case, 0.1)
    offset = 2 if case == "delay" else 1
    marks = np.zeros(len(m.keys))
    cash = 10000.0
    fees = turnover = loss = 0.0
    trades = exits = attempts = 0
    history = [(cash, cash)]
    pending = None
    for i in range(left + 1, right + 1):
        marks *= ratios[i]
        gross = cash + marks.sum()
        liquid = np.isfinite(m.price[i]) & m.member[i]
        departing = (marks > 0) & ~m.member[i]
        exits += departing.sum()
        if i == right:
            departing = marks > 0
        if departing.any():
            charges = haircut * marks[departing & ~np.isfinite(m.price[i])].sum()
            proceeds = marks[departing].sum() - charges
            loss += charges
            cash += proceeds * (1 - rate)
            fees += proceeds * rate
            trades += departing.sum()
            turnover += proceeds / gross
            marks[departing] = 0.0
        if i in goals or pending is not None:
            if pending is None:
                names, slots = goals[i]
                wanted = np.zeros_like(liquid)
                wanted[list(names)] = True
                accessible = liquid & m.member[i - offset : i + 1].all(axis=0)
                attempts += ((wanted & ~accessible) | ((marks > 0) & ~liquid)).sum()
                change = budget(
                    marks,
                    liquid,
                    np.flatnonzero(wanted & accessible),
                    slots,
                    cash,
                    rate,
                )
                change[np.abs(change) < gross * 1e-12] = 0.0
                if case == "separate":
                    pending = np.clip(change, 0, None)
                    change = np.minimum(change, 0)
            else:
                attempts += ((pending > 0) & ~liquid).sum()
                change = np.where(liquid, pending, 0.0)
                pending = None
            nominal = np.abs(change).sum()
            debit = nominal * rate
            fees += debit
            turnover += nominal / gross
            trades += np.count_nonzero(change)
            cash -= change.sum() + debit
            marks += change
        if abs(cash) < 1e-12 * gross:
            cash = 0.0
        if cash < 0 or (marks < 0).any():
            raise ValueError(f"{code} {case} portefeuille négatif le {m.labels[i]}")
        history.append((cash + marks.sum(), cash))
    return np.array(history), {
        "orders": trades,
        "exits": exits,
        "blocked": attempts,
        "loss": loss,
        "fees": fees,
        "turnover": turnover,
    }


def scenarios(m, accounts, decisions):
    monthly = read("monthly.csv.gz")
    holdings = pd.DataFrame(m.price).ffill().to_numpy()
    ratios = np.ones_like(holdings)
    np.divide(
        holdings[1:], holdings[:-1], out=ratios[1:], where=np.isfinite(holdings[:-1])
    )
    eq(len(accounts), 51, "comptes")
    checked = 0
    outputs = {}
    for (period, case), block in accounts.groupby(["period", "case"], sort=False):
        start, end = int(block.start.iloc[0]), int(block.end.iloc[0])
        left, right = m.period(start, end)
        dates = m.labels[left : right + 1]
        months = {d[:7]: k for k, d in enumerate(dates)}
        yr = [i for d, i in months.items() if d.endswith("-12")]
        sp, fr = m.references(start, end)
        paths = {}
        stats = {}
        for code in CODES[:2]:
            group = decisions[
                decisions.period.eq(period)
                & decisions.code.eq(code)
                & decisions.case.eq("data" if case == "data" else "base")
            ]
            goals = scenario_goals(m, code, case, group)
            paths[code], stats[code] = from_goals(
                m, code, case, goals, left, right, ratios
            )
        paths["H54"] = (paths["H52"] + paths["H53"]) * 0.5
        stats["H54"] = {
            k: (stats["H52"][k] + stats["H53"][k]) / (2 if k in {"loss", "fees"} else 1)
            for k in stats["H53"]
            if k != "turnover"
        }
        for code in CODES:
            row = block[block.code.eq(code)].iloc[0]
            booked = monthly[
                monthly.period.eq(period)
                & monthly.case.eq(case)
                & monthly.code.eq(code)
            ]
            eq(list(months), booked.month.tolist(), "dates mensuelles")
            near(paths[code][list(months.values()), 0], booked.net, "mensualités")
            checked += len(booked)
            check_metrics(
                row, paths[code], right - left, dates, end - start + 1, stats[code]
            )
            near([row.sp500, row.french], [sp[-1], fr[-1]], "soldes de référence")
            series = paths[code][yr, 0]
            wins = (np.diff(np.log(series)) > np.diff(np.log(sp))).sum()
            eq(row.years_ahead, wins, "années gagnées")
            if code == "H54":
                near(
                    paths["H52"][-1, 0] / 2 / series[-1],
                    row.final_share_left,
                    "poids H52",
                    1e-10,
                )
            outputs[code, period, case] = (series[-1], sp[-1], fr[-1])
        print(
            "Scénario", period, case, [round(float(paths[k][-1, 0]), 2) for k in CODES]
        )
    eq(checked, len(monthly), "mois")
    print("Mois avant 1997", checked)
    return outputs


def verdicts(outputs, probabilities):
    records = read("verdicts.csv").set_index("code")
    for code in CODES:
        core, reference, _ = outputs[code, "historical", "base"]
        necessary = [
            ("historical", v) for v in ("base", "delay", "separate", "fees_x2", "data")
        ]
        necessary.extend([("first", "base"), ("second", "base")])
        success = core > outputs[code, "historical", "renewed"][0]
        for period, case in necessary:
            net, sp, fr = outputs[code, period, case]
            success = success and net > max(sp, fr)
        p, holm = probabilities[code]
        result = (
            "echec"
            if core <= reference
            else "reussie"
            if success and holm < 0.05
            else "nulle"
        )
        eq(
            (success, result),
            (records.loc[code, "economic"], records.loc[code, "status"]),
            "verdict",
        )
        near([p, holm], records.loc[code, ["joint", "holm3"]], "critère", 1e-12)
        print(code, result)


def main():
    verify_files()
    panel = Panel()
    accounts = read("accounts.csv")
    decisions = read("decisions.csv.gz")
    compiled = central(panel, accounts, decisions)
    p = tests(compiled)
    later()
    outputs = scenarios(panel, accounts, decisions)
    verdicts(outputs, p)
    print("Écarts maximaux", MAX_ERROR)


if __name__ == "__main__":
    main()
