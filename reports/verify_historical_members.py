"""Contrôle H40–H41 par quantités en unités ajustées, sans importer le moteur de l'étude.

Lecture des fichiers gelés uniquement, aucun résultat écrit. Le deuxième calcul garde
strictement les mêmes dates, scores, fenêtres et conventions de règlement.
"""

import json
from hashlib import file_digest
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pyarrow as pa

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports/lab_2026-11/historical_members/results"
DATA = ROOT / "data/historical_members"
FRENCH = ROOT / "data/french/factors_data.parquet"
pa.set_cpu_count(2)
pa.set_io_thread_count(2)
CASH = 10_000.0
RULES = ("H40", "H41", "monthly", "initial")
WINDOWS = {"full": (1970, 2015), "early": (1970, 1992), "late": (1992, 2015)}


def read(name, **kwargs):
    return pd.read_csv(
        OUT / (name + ".csv"), keep_default_na=False, na_values=[""], float_precision="round_trip", **kwargs
    )


def universe():
    manifest = json.loads((OUT / "inputs.json").read_text())
    for directory, key in [(DATA, "saved"), (ROOT, "frozen")]:
        for filename, sha in manifest[key].items():
            with (directory / filename).open("rb") as stream:
                assert file_digest(stream, "sha256").hexdigest() == sha
    start, stop = pd.Timestamp("1970-01-01"), pd.Timestamp("2015-12-31")
    factors = pd.read_parquet(
        FRENCH,
        columns=["Mkt-RF", "RF"],
        filters=[("date", ">=", start), ("date", "<=", stop)],
    ).sort_index()
    dates = factors.index
    assert dates.is_unique and np.isfinite(factors).all().all()
    # Ordre des colonnes inversé pour contrôler l'absence de priorité par étiquette.
    dates_in_index = pd.read_parquet(DATA / "membership.parquet")
    labels = pd.Index(sorted(dates_in_index.ticker.unique(), reverse=True))
    changes = np.zeros((len(dates) + 1, len(labels)), dtype=np.int16)
    for endpoint, sign in [("start", 1), ("end", -1)]:
        row = dates.get_indexer(dates_in_index[endpoint], method="backfill")
        np.add.at(changes, (row, labels.get_indexer(dates_in_index.ticker)), sign)
    membership = np.cumsum(changes, axis=0, dtype=np.int16)
    assert np.isin(membership, [0, 1]).all() and not membership[-1].any()
    member = membership[:-1].astype(bool)
    del changes, membership
    frame = pd.read_parquet(DATA / "prices.parquet", filters=[("date", ">=", start), ("date", "<=", stop)])
    i = dates.get_indexer(frame.date)
    j = labels.get_indexer(frame.ticker)
    assert (j >= 0).all()
    good = i >= 0
    source_list = ["missing", "carried-patch"] + sorted(set(frame.source) - {"carried-patch"})
    kinds = pd.Categorical(frame.source, categories=source_list)
    source = np.zeros(member.shape, np.uint8)
    source[i[good], j[good]] = kinds.codes[good]
    assert np.count_nonzero(source) == good.sum()

    def matrix(col, default=np.nan):
        values = np.full(member.shape, default, dtype=float)
        values[i[good], j[good]] = frame[col].to_numpy()[good]
        return values

    prices = matrix("adj_close")
    raw = matrix("close")
    reported = matrix("volume")
    valid = source > 1
    assert np.isfinite(prices[valid]).all() and (prices[valid] > 0).all()
    prices[~valid] = np.nan
    print(
        "Calendrier, effectifs min/max, membres sans prix ou reportés",
        dates[0],
        dates[-1],
        len(dates),
        member.sum(axis=1).min(),
        member.sum(axis=1).max(),
        (member & (source == 0)).sum(),
        (member & (source == 1)).sum(),
    )
    return SimpleNamespace(
        days=dates,
        labels=labels,
        levels=prices,
        raw=raw,
        source=source,
        kinds=np.array(source_list),
        valid=valid,
        member=member,
        factors=factors,
        volume=reported,
    )


def rank_history(u):
    # La série doit être admissible à chacune des 252 séances se terminant à la veille du fixing.
    dates = pd.Series(np.arange(len(u.days)), index=u.days)
    closes = dates.groupby(dates.index.to_period("M")).max().loc["1970-12":"2015-12"]
    assert len(closes) == 541
    history = {}
    for execution in closes.iloc[:-1]:
        selection = slice(execution - 252, execution)
        idx = np.nonzero(np.logical_and(u.member[selection], u.valid[selection]).all(axis=0))[0]
        series = np.ascontiguousarray(u.levels[selection, idx].T)
        ratios = series[:, 1:] / series[:, :-1]
        ok = (ratios.min(axis=1) > 0.5) & (ratios.max(axis=1) < 2)
        daily = pd.DataFrame(np.log(ratios[ok, -125:]).round(12), index=idx[ok])
        risk = daily.std(axis=1, ddof=1)
        score = daily.mean(axis=1) / risk
        admissible = (risk > 0) & (~daily.duplicated(keep=False))
        order = score[admissible].sort_values(ascending=False)
        if order.duplicated().any():
            order = sorted(order.index, key=lambda x: (score[x], *daily.loc[x, ::-1]), reverse=True)
        else:
            order = order.index.tolist()
        history[execution] = order
    return closes, history


def targets(u, history, first, last):
    plans = {}
    rows = []
    previous = set()
    for i, ranked in history.items():
        if first <= i < last:
            n = len(ranked)
            size = int(np.ceil(n / 5))
            regular = ranked[:size]
            retain = [k for k in ranked[: int(np.ceil(n * 2 / 5))] if k in previous][:size]
            held = set(retain)
            resulting = (retain + [k for k in ranked if k not in held])[:size]
            previous = set(resulting)
            plans[i] = {"H40": regular, "H41": resulting, "monthly": ranked}
            if i == first:
                plans[i]["initial"] = ranked
            rows.append((u.days[i - 1], u.days[i], n, size, len(previous.intersection(regular))))
    if first == min(history) and last == len(u.days) - 1:
        counts = read("counts", parse_dates=["signal", "execution"])
        pd.testing.assert_frame_equal(
            pd.DataFrame(rows, columns=counts.columns), counts, check_dtype=False, check_exact=True
        )
    return plans


def exchange(values, cash, tradable, selection, rate):
    """Résoudre par dichotomie la position commune finançable, frais sur les deux sens."""
    wanted = np.zeros_like(tradable)
    wanted[selection] = True
    available = tradable & wanted
    old = values[available]
    sold = values[tradable & ~wanted].sum()
    blocked = values[~tradable].sum()
    budget = values.sum() + cash
    lo, hi = 0.0, budget / len(selection)
    # La cible totale et la somme bloquée + achats doivent tenir dans le budget après frais.
    for _ in range(55):
        unit = 0.5 * (lo + hi)
        fees = rate * (sold + np.abs(old - unit).sum())
        if fees + max(unit * len(selection), blocked + unit * old.size) <= budget:
            lo = unit
        else:
            hi = unit
    turnover = sold + np.abs(old - lo).sum()
    values[tradable] = 0
    values[available] = lo
    after = cash + old.sum() + sold - old.size * lo - rate * turnover
    assert after > -budget * 1e-12
    return max(0.0, after), turnover, wanted


def record_moves(u, i, name, live, mark, seen, units, prior_nav, movements):
    """Recenser les ruptures, changements de source et plus grands mouvements effectivement détenus."""
    shares = np.flatnonzero(live & u.valid[i])
    if not shares.size:
        return
    prev = seen[shares]
    jump = u.levels[i, shares] / mark[shares]
    raw_jump = u.raw[i, shares] / u.raw[prev, shares]
    switch = u.source[i, shares] != u.source[prev, shares]
    delta = (u.levels[i, shares] - mark[shares]) * units[shares] / prior_nav
    flags = (jump <= 0.5) | (jump >= 2.0) | switch | (i != prev + 1)
    # Conserver aussi l'extrême de chaque jour et le plus gros mouvement aux retraits d'indice.
    flags[np.argmax(abs(delta))] = True
    flags |= ~u.member[i, shares]
    for k in np.nonzero(flags)[0]:
        col = shares[k]
        movements.append(
            (
                name,
                u.days[i],
                u.labels[col],
                jump[k],
                raw_jump[k],
                delta[k],
                i - prev[k],
                u.kinds[u.source[prev[k], col]],
                u.kinds[u.source[i, col]],
                not u.member[i, col],
            )
        )


def account(u, first, last, name, plans, trace=False):
    """Tenir les positions en nombre d'unités ajustées conservé entre deux arbitrages."""
    quantity = np.zeros(len(u.labels))
    mark = np.zeros(len(u.labels))
    seen = np.full(len(u.labels), -1, dtype=int)
    cash = nav = CASH
    history, exits, movements, details = [], [], [], []
    for i in range(first, last + 1):
        day = u.days[i]
        rate = 0.005 if day.year < 2001 else 0.001
        if trace and i != first:
            record_moves(u, i, name, quantity > 0, mark, seen, quantity, nav, movements)
        # Seules les unités de la veille touchent la variation de la séance.
        fresh = u.valid[i]
        mark[fresh] = u.levels[i, fresh]
        seen[fresh] = i
        values = quantity * mark
        sell = (quantity > 0) & ((~u.member[i]) | (i == last))
        forced = sell & (~fresh | ~u.member[i])
        gross = values[sell].sum() - 0.10 * values[sell & ~fresh].sum()
        for j in np.nonzero(forced)[0]:
            uncertain = not fresh[j]
            exits.append(
                (name, day, u.labels[j], uncertain, values[j], values[j] * 0.10 * uncertain, i - seen[j])
            )
        quantity[sell] = values[sell] = 0
        cash += gross * (1 - rate)
        traded = 0.0
        if i in plans and name in plans[i]:
            can_trade = fresh & u.member[i]
            prior = values.copy()
            cash, traded, wanted = exchange(values, cash, can_trade, plans[i][name], rate)
            quantity[can_trade] = values[can_trade] / mark[can_trade]
            if trace:
                shift = abs(values - prior)
                changed = (shift > 0) & can_trade
                details.append(
                    (
                        name,
                        day,
                        wanted.sum(),
                        (wanted & ~u.member[i]).sum(),
                        (wanted & u.member[i] & ~fresh).sum(),
                        ((prior > 0) & ~can_trade).sum(),
                        changed.sum(),
                        (changed & np.isnan(u.volume[i])).sum(),
                        (changed & (u.volume[i] <= 0)).sum(),
                        shift.sum(),
                        shift[np.isnan(u.volume[i])].sum(),
                        shift[u.volume[i] <= 0].sum(),
                    )
                )
        nav = cash + np.dot(quantity, mark)
        history.append((nav, cash, (gross + traded) * rate, gross + traded))
    path = pd.DataFrame(history, index=u.days[first : last + 1], columns=["nav", "cash", "fees", "traded"])
    exits = pd.DataFrame(exits, columns=["rule", "date", "ticker", "stale", "value", "loss", "age"])
    moves = pd.DataFrame(
        movements, columns=["rule", "date", "ticker", "adj", "raw", "impact", "days", "old", "new", "exit"]
    )
    orders = pd.DataFrame(
        details,
        columns=[
            "rule",
            "date",
            "wanted",
            "not_member",
            "not_fresh",
            "blocked",
            "trades",
            "vol_na",
            "vol_zero",
            "amount",
            "missing_amount",
            "zero_amount",
        ],
    )
    return path, exits, moves, orders


def summarize(path, factors):
    years = path.index[-1].year - path.index[0].year
    previous = np.r_[CASH, path.nav.to_numpy()[:-1]]
    change = path.nav.to_numpy() / previous - 1
    annualization = (len(change) - 1) / years
    excess = change - factors.RF.to_numpy()
    regressors = np.column_stack([np.ones(len(change)), factors["Mkt-RF"].to_numpy()])
    intercept, sensitivity = np.linalg.lstsq(regressors, excess, rcond=None)[0]
    return {
        "final": path.nav.iloc[-1],
        "cagr": np.expm1(np.log(path.nav.iloc[-1] / CASH) / years),
        "max_drawdown": (path.nav.to_numpy() / np.maximum.accumulate(np.r_[CASH, path.nav])[1:]).min() - 1,
        "sharpe": excess.mean() * np.sqrt(annualization) / np.std(excess, ddof=1),
        "alpha": intercept * annualization,
        "beta": sensitivity,
        "volatility": np.std(change, ddof=1) * np.sqrt(annualization),
        "fees": path.fees.sum(),
        "cash_share": np.average((path.cash / path.nav).to_numpy()[:-1]),
        "turnover": np.dot(path.traded.to_numpy(), 1 / previous) / years,
    }


def match(actual, reference):
    np.testing.assert_allclose(actual, reference, rtol=2e-10, atol=1e-10)


def compare(full_annual, metrics):
    # Sommes des trois écarts consécutifs avant le tirage des blocs.
    origins = np.random.default_rng(4041).integers(45, size=(49_999, 15))
    observations = []
    for rule in ("H40", "H41"):
        for ref in ["sp500", "market"] if rule == "H40" else ["sp500", "market", "H40"]:
            d = np.log((1 + full_annual[rule]) / (1 + full_annual[ref]))
            blocks = (d + np.roll(d, -1) + np.roll(d, -2)) / 3
            simulations = blocks[origins].mean(axis=1)
            low, high = np.percentile(simulations, [2.5, 97.5])
            p = (np.count_nonzero(simulations >= 2 * d.mean()) + 1) / 50_000
            observations.append([rule, ref, d.mean(), low, high, p])
    paired = read("paired")
    computed = pd.DataFrame(observations, columns=paired.columns)
    pd.testing.assert_frame_equal(computed, paired, rtol=1e-10, atol=1e-12)
    decisions = read("decisions").set_index("rule")
    joint = computed.groupby("rule").p.max().sort_values()
    corrected = (joint * [2, 1]).cummax().clip(upper=1)
    for name in joint.index:
        match([joint[name], corrected[name]], decisions.loc[name, ["p_joint", "holm2"]].to_numpy(float))

        def limit(period):
            return max(metrics.loc[period, "passive", k].final for k in ("market", "sp500"))

        center = metrics.loc["full", "central", name].final
        hit = center > limit("full")
        robust = (
            hit
            and center > metrics.loc["full", "central", "monthly"].final
            and (name == "H40" or center > metrics.loc["full", "central", "H40"].final)
            and metrics.loc["full", "double", name].final > limit("full")
            and all(
                metrics.loc[period, "central", name].final > limit(period) for period in ("early", "late")
            )
        )
        assert hit == decisions.loc[name, "economic"]
        assert robust == decisions.loc[name, "robust"]
    print("Cinq tests annuels, p conjointes, correction de Holm et statuts conformes.")


def report_events(u, name, path, exits, moves, orders):
    # Contrôles rétrospectifs de qualité. Aucune intervention sur les positions ou les prix.
    stale = exits.loc[exits.stale].copy()
    future_quote = []
    for line in stale.itertuples():
        i = u.days.get_loc(line.date)
        j = u.labels.get_loc(line.ticker)
        later = np.flatnonzero(u.valid[i + 1 :, j])
        future_quote.append(later.size > 0)
        if later.size:
            print("Cours frais ultérieur", line.ticker, line.date.date(), u.days[i + 1 + later[0]].date())
    oldest = stale.loc[stale.age.idxmax()]
    print(
        name,
        "sorties",
        len(exits),
        "sans cours",
        len(stale),
        "prix de la veille",
        sum(stale.age == 1),
        "âge maximal",
        oldest.ticker,
        oldest.date.date(),
        oldest.age,
        "cours ultérieur dans l'extrait",
        sum(future_quote),
    )
    print("Cibles et arbitrages", orders.drop(columns=["date", "rule"]).sum().round(1).to_dict())
    extreme = (moves.adj <= 0.5) | (moves.adj >= 2)
    switches = moves.old != moves.new
    largest = moves.loc[moves.loc[switches, "impact"].abs().idxmax()]
    print(
        "Changements de source",
        switches.sum(),
        "hors bornes",
        sum(extreme & switches),
        "plus fort effet",
        largest.ticker,
        largest.date.date(),
        round(10_000 * largest.impact, 2),
        "pb",
        "mouvements extrêmes",
        extreme.sum(),
        "dont sorties",
        sum(extreme & moves.exit),
    )
    print(
        moves.loc[
            extreme, ["date", "ticker", "adj", "raw", "impact", "days", "old", "new", "exit"]
        ].to_string(index=False, float_format=lambda x: f"{x:.6f}")
    )
    # Écarts bruts à la seule séance de règlement, avant frais. Les montants des droits
    # proviennent des documents cités dans VERIFICATION.md. Aucune capitalisation ultérieure.
    palms = u.raw[u.days.get_loc("2000-07-28"), u.labels.get_loc("PALM-201006")]
    skyworks = u.raw[u.days.get_loc("2002-06-26"), u.labels.get_loc("SWKS")]
    rights = [
        ("ACV-201105", "2006-11-17", 25, 7.86),
        ("COMS-201004", "2000-07-28", 0, 1.484 * palms),
        ("NSI-200306", "2001-12-03", 0, 13.80),
        ("CNXT-201104", "2002-06-26", 0, 0.351 * skyworks),
    ]
    for ticker, day, cash, share in rights:
        row = exits[(exits.ticker == ticker) & (exits.date == day)]
        if row.empty:
            continue
        i = u.days.get_loc(day)
        p = u.raw[i, u.labels.get_loc(ticker)]
        amount = row.value.item() / p
        one = amount / path.nav.loc[u.days[i - 1]] * 10_000
        print(
            ticker,
            day,
            "prix",
            p,
            "nombre indicatif",
            round(amount, 4),
            "droits USD",
            round(amount * (cash + share), 2),
            "dont espèces",
            round(amount * cash, 2),
            "effet en pb",
            round(one * (cash + share), 2),
            "dont espèces",
            round(one * cash, 2),
        )


def check_exchanges(u, all_exits):
    """Écart local des liquidations avec quatre montants publiés, sans toucher aux comptes."""
    events = {"PETM-201503": 83.0, "HSP-201509": 90.0, "SIAL-201511": 140.0, "ALTR-201512": 54.0}
    for row in all_exits.loc[all_exits.ticker.isin(events)].itertuples():
        day, ticker = row.date, row.ticker
        assert row.stale
        j = u.labels.get_loc(ticker)
        i = np.flatnonzero(u.valid[: u.days.get_loc(day), j])[-1]
        price = u.raw[i, j]
        difference = row.value * (events[ticker] / price - 1) + row.loss
        print("Rachat", row.rule, day.date(), ticker, u.days[i].date(), price, round(difference, 2))


def main():
    u = universe()
    closes, history = rank_history(u)
    annual = read("annual", index_col="year")
    monthly = read("monthly", index_col="month")
    metrics = read("metrics").set_index(["period", "case", "rule"]).sort_index()
    all_exits = read("exits", parse_dates=["date"])
    check_exchanges(u, all_exits)
    benchmark = pd.read_csv(DATA / "benchmark.csv", index_col="year").sp500_percent / 100
    full_annual = {}
    errors = []

    for period, (first_year, last_year) in WINDOWS.items():
        first = closes.loc[str(first_year) + "-12"]
        last = closes.loc[str(last_year) + "-12"]
        plans = targets(u, history, first, last)
        assert len(plans) == 12 * (last_year - first_year)
        factors = u.factors.iloc[first : last + 1].copy()
        factors.iloc[0] = 0.0
        sp = benchmark.loc[first_year + 1 : last_year].to_numpy()
        if period == "full":
            full_annual["sp500"] = sp
            match(sp, annual.sp500.to_numpy())
        stock = np.exp(np.log1p(sp).sum())
        match(
            [CASH * stock, stock ** (1 / len(sp)) - 1],
            metrics.loc[period, "passive", "sp500"][["final", "cagr"]].to_numpy(),
        )
        market = CASH * np.exp(np.log1p(factors.sum(axis=1)).cumsum())
        for name in ("market", *RULES):
            if name == "market":
                case = "passive"
                path = pd.DataFrame({"nav": market, "cash": 0.0, "fees": 0.0, "traded": 0.0})
                result = summarize(path, factors)
            else:
                case = "central"
                path, exits, moves, orders = account(u, first, last, name, plans, trace=(period == "full"))
                result = summarize(path, factors)
                result.update(
                    removed_or_stale=len(exits), unquoted=exits.stale.sum(), haircut_usd=exits.loss.sum()
                )
                if period == "full":
                    cols = ["date", "ticker"]
                    actual = exits.drop(columns="age").sort_values(cols, ignore_index=True)
                    expected = all_exits[all_exits.rule == name].sort_values(cols, ignore_index=True)
                    pd.testing.assert_frame_equal(
                        actual, expected, check_dtype=False, check_exact=False, rtol=2e-10, atol=1e-10
                    )
                    report_events(u, name, path, exits, moves, orders)
            ref = metrics.loc[period, case, name]
            for key, value in result.items():
                match(value, ref[key])
            if period == "full":
                levels = path.nav.loc[u.days[closes.to_numpy()]].to_numpy()
                assert np.array_equal(u.days[closes.to_numpy()].strftime("%Y-%m"), monthly.index)
                match(levels, monthly[name].to_numpy())
                errors.append(np.max(np.abs(levels - monthly[name].to_numpy())))
                year_ends = levels[12::12]
                full_annual[name] = year_ends / np.r_[CASH, year_ends[:-1]] - 1
                match(full_annual[name], annual[name].to_numpy())
            print(period, name, f"{result['final']:.6f}", flush=True)
    print("Écart absolu mensuel maximal en USD", max(errors))
    compare(full_annual, metrics)


if __name__ == "__main__":
    main()
