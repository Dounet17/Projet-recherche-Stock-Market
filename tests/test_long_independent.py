"""Relecture adverse de H55 sur panneaux entièrement fictifs, sans accès aux archives."""

import math
import statistics
import sys
import unittest
from dataclasses import replace
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "reports"))
import run_long_rotation as run

import long_rotation as lr
from early_rotation import annual_test
from public_account import account
from public_rules import Market, plan, residual_rank, targets


def fake_market():
    dates = pd.bdate_range("1994-01-03", "1998-12-31")
    names = tuple(f"X{j:02d}" for j in range(53))
    gen = np.random.default_rng(5507)
    index = np.exp(gen.normal(0.0, 0.01, len(dates)).cumsum())
    prices = 100 * np.exp(
        gen.normal(0.0, 0.02, (len(dates), len(names))).cumsum(axis=0)
    )
    membership = np.ones_like(prices, dtype=bool)
    # Deux historiques indiscernables. Ces deux lignes doivent être exclues.
    prices[:, 1] = prices[:, 0]
    day = dates.searchsorted("1997-01-01")
    membership[day - 499, 2] = False
    prices[day - 7, 3] = np.nan
    prices[day, 4] = prices[day - 1, 4] * 2
    prices[day, 5] = prices[day - 1, 5] / 2
    membership[:day, -1] = False
    return Market(dates, names, prices, membership, index)


def manual_ranking(market, decision):
    """Calcul scalaire des coefficients et des clefs de départage, titre par titre."""
    start = decision - 504

    def increments(series):
        return [
            math.log(float(series[i]) / float(series[i - 1]))
            for i in range(start + 1, decision + 1)
        ]

    market_moves = increments(market.sp)
    scores = {}
    for j in range(len(market.names)):
        if not all(market.member[start : decision + 1, j]):
            continue
        prices = market.price[:, j]
        if not all(
            0.5 < prices[i] / prices[i - 1] < 2 for i in range(start + 1, decision + 1)
        ):
            continue
        stock = increments(prices)
        beta = statistics.covariance(
            stock[:252], market_moves[:252]
        ) / statistics.variance(market_moves[:252])
        residuals = [stock[i] - beta * market_moves[i] for i in range(252, 483)]
        sigma = statistics.stdev(residuals)
        if sigma <= 1e-12:
            continue
        score = round(statistics.mean(residuals) / sigma, 10)
        key = (score, tuple(round(v, 10) for v in reversed(stock[252:483])))
        scores.setdefault(key, []).append(j)
    return [
        (scores[key][0], key[0])
        for key in sorted(scores, reverse=True)
        if len(scores[key]) == 1
    ]


def transfer_fixture():
    days = pd.bdate_range("1996-12-20", "1997-01-17")
    labels = ("A-199612", "A", "B", "C")
    start = days[3]
    cut = days[8]
    until = days[-3]
    history = pd.DataFrame(
        {
            "ticker": labels,
            "start": [days[0], cut, days[1], days[5]],
            "end": [cut, pd.NaT, pd.NaT, days[10]],
        }
    )
    rows = []
    for i, d in enumerate(days):
        for j, key in enumerate(labels):
            src = "carried-patch" if (i, j) == (6, 2) else "fixture"
            rows.append((key, d, float(10 * j + i + 1), src))
    quotes = pd.DataFrame(rows, columns=["ticker", "date", "adj_close", "source"])
    left = history.copy()
    left["end"] = left.end.fillna(until).clip(upper=until)
    right = history.copy()
    right["start"] = right.start.clip(lower=start)
    return (
        days,
        labels,
        cut,
        (start, until),
        (left, quotes.loc[quotes.date.lt(until)].copy()),
        (right, quotes.loc[quotes.date.ge(start)].copy()),
    )


def mini_ledger():
    days = pd.to_datetime(
        [
            "1996-12-31",
            "1997-01-02",
            "1997-01-03",
            "1997-01-06",
            "1997-01-07",
            "1997-01-08",
            "1997-01-09",
            "2000-12-29",
            "2001-01-02",
            "2001-01-03",
            "2001-01-04",
            "2010-12-30",
            "2010-12-31",
            "2011-01-03",
            "2011-01-04",
            "2011-01-05",
            "2011-12-30",
        ]
    )
    prices = np.array(
        [[20 + i, 50 - i, 30 + 2 * i, 9 + i / 2] for i in range(len(days))], float
    )
    prices[2, 1] = np.nan
    prices[4:6, 0] = np.nan
    prices[12, 3] = np.nan
    prices[15:, 2] = np.nan
    member = np.ones_like(prices, dtype=bool)
    member[5:, 0] = False
    member[10:, 1] = False
    member[13, 3] = False
    market = Market(days, ("A", "B", "C", "D"), prices, member, np.ones(len(days)))
    instructions = {
        1: {0: 0.6, 1: 0.4},
        3: {1: 0.7, 2: 0.3},
        7: {1: 0.2, 2: 0.3, 3: 0.5},
        11: {2: 0.8, 3: 0.2},
        14: {2: 0.5, 3: 0.5},
    }
    return market, instructions


def manual_book(market, instructions, scenario):
    """Livre journalier en décimales. Résolution du budget par dichotomie."""
    zero, one = Decimal(0), Decimal(1)

    def rate(t):
        year = market.days[t].year
        central = "0.005" if year <= 2000 else "0.002" if year <= 2010 else "0.001"
        return Decimal(central) * Decimal(str(scenario.cost)) / 2

    cash = Decimal(10000)
    equity = [cash]
    funds = [cash]
    fees = lost = zero
    n = len(market.names)
    shares = [zero] * n
    prices = [zero] * n
    planned = {}
    for t in range(1, len(market.days)):
        final = t == len(market.days) - 1
        has_price = np.isfinite(market.price[t])
        traded = has_price & market.member[t]
        commission = rate(t)
        for j in range(n):
            if has_price[j]:
                prices[j] = Decimal(str(market.price[t, j]))
            if shares[j] and (final or not market.member[t, j]):
                proceeds = shares[j] * prices[j]
                if not has_price[j]:
                    missing = proceeds * Decimal(str(scenario.haircut))
                    lost += missing
                    proceeds -= missing
                cash += proceeds * (one - commission)
                fees += proceeds * commission
                shares[j] = zero
        now = [p * q for p, q in zip(prices, shares, strict=True)]
        selected = instructions.get(t - scenario.delay)
        if not final and (selected is not None or t in planned):
            if t in planned:
                movements = [
                    amount if traded[j] else zero for j, amount in enumerate(planned[t])
                ]
            else:
                weights = [
                    Decimal(str(selected.get(j, 0)))
                    if traded[j] and all(market.member[t - scenario.delay : t + 1, j])
                    else zero
                    for j in range(n)
                ]
                gross = sum(now) + cash
                frozen = sum(now[j] for j in range(n) if not traded[j])

                def allocation(
                    level, frozen=frozen, weights=weights, now=now, traded=traded
                ):
                    liquid = max(level - frozen, zero)
                    scalar = (
                        level
                        if sum(weights) * level <= liquid
                        else liquid / sum(weights)
                    )
                    return [
                        scalar * w - now[j] if traded[j] else zero
                        for j, w in enumerate(weights)
                    ]

                left, right = zero, gross
                for _ in range(110):
                    mid = (left + right) / 2
                    bill = sum(abs(v) for v in allocation(mid)) * commission
                    if mid + bill <= gross:
                        left = mid
                    else:
                        right = mid
                movements = allocation(left)
                if scenario.separate:
                    demand = [max(zero, v) for v in movements]
                    movements = [min(zero, v) for v in movements]
                    balance = cash - sum(movements) * (one - commission)
                    total = sum(demand) * (one + rate(t + 1))
                    factor = one if balance >= total else balance / total
                    planned[t + 1] = [v * factor for v in demand]
            for j, amount in enumerate(movements):
                if amount:
                    cash -= amount + abs(amount) * commission
                    fees += abs(amount) * commission
                    shares[j] += amount / prices[j]
        equity.append(cash + sum(q * p for q, p in zip(shares, prices, strict=True)))
        funds.append(cash)
    return np.array(equity, float), np.array(funds, float), float(fees), float(lost)


class LongIndependent(unittest.TestCase):
    def test_alignment_and_recycled_labels(self):
        args = transfer_fixture()
        days, names, cut, cover, _, _ = args
        quotes, members, quality = lr.compose(*args)
        np.testing.assert_array_equal(members[:, 0], days < cut)
        np.testing.assert_array_equal(members[:, 1], days >= cut)
        np.testing.assert_array_equal(members[:, 2], days >= days[1])
        np.testing.assert_array_equal(
            members[:, 3], (days >= days[5]) & (days < days[10])
        )
        self.assertTrue(np.isnan(quotes[6, 2]))
        self.assertEqual(quality["no_price"], 1)
        self.assertEqual(
            quality["overlap"], members[(days >= cover[0]) & (days < cover[1])].sum()
        )
        self.assertEqual(quotes[8, 1], 19)
        self.assertEqual(quotes.shape, (len(days), len(names)))
        # La comparaison couvre aussi les jours communs hors appartenance.
        for j in [0, 1, 2]:
            hist, bars = args[-1]
            changed = bars.copy()
            changed.loc[
                (changed.date == days[9]) & (changed.ticker == names[j]), "adj_close"
            ] *= 2
            with self.assertRaises(ValueError):
                lr.compose(*args[:-1], (hist, changed))
        mismatch = hist.copy()
        mismatch.loc[1, "start"] = days[9]
        with self.assertRaises(ValueError):
            lr.compose(*args[:-1], (mismatch, bars))
        with self.assertRaises(ValueError):
            lr.compose(*args[:-1], (pd.concat([hist, hist.iloc[[2]]]), bars))

    def test_independent_scores_and_boundaries(self):
        market = fake_market()
        decision = market.days.searchsorted("1997-01-01")
        choice = plan("H50", market, 1997, 1997)[0]
        self.assertEqual(choice.decision, decision)
        manual = manual_ranking(market, decision)
        self.assertEqual(list(choice.ranked), [j for j, _ in manual])
        np.testing.assert_allclose(
            choice.scores, [s for _, s in manual], rtol=0, atol=1.1e-10
        )
        self.assertTrue(set(range(6)).isdisjoint(choice.ranked))
        self.assertEqual(len(choice.ranked), 46)
        self.assertEqual(choice.active, choice.ranked[:20])
        # Seules les variations saines des 21 derniers jours changent.
        subset = slice(decision - 504, decision + 1)
        prices = market.price[subset].copy()
        prices[-21:, 6:] *= 1.01
        idx = market.sp[subset].copy()
        idx[-21:] *= 0.99
        self.assertEqual(
            residual_rank(prices, market.member[subset], idx),
            (choice.ranked, choice.scores),
        )

    def test_invariance_future_labels_and_price_scale(self):
        m = fake_market()
        cutoff = m.days.searchsorted("1997-01-01")
        original = plan("H50", m, 1996, 1998)
        altered = replace(
            m,
            price=m.price.copy(),
            member=m.member.copy(),
            sp=m.sp.copy(),
            names=tuple(f"Future-{j:06d}" for j in reversed(range(len(m.names)))),
        )
        altered.price[cutoff + 1 :] = np.nan
        altered.member[cutoff + 1 :] = False
        altered.sp[cutoff + 1 :] *= 3
        altered.price[: cutoff + 1] *= np.where(np.arange(len(m.names)) % 2, 0.5, 4)
        later = plan("H50", altered, 1996, 1998)
        self.assertEqual(original[:5], later[:5])
        self.assertNotEqual(original[5], later[5])
        past = account(m, targets("H50", original), 1996, 1998, lr.CASES["base"])
        changed = account(altered, targets("H50", later), 1996, 1998, lr.CASES["base"])
        before = past.days <= m.days[cutoff]
        for field in ("equity", "funds"):
            np.testing.assert_allclose(
                getattr(past, field)[before],
                getattr(changed, field)[before],
                rtol=0,
                atol=1e-8,
            )
        # Une permutation des colonnes ne doit pas trancher les ex aequo.
        perm = np.random.default_rng(9601).permutation(len(m.names))
        shuffled = replace(
            m,
            price=m.price[:, perm],
            member=m.member[:, perm],
            names=tuple(m.names[j] for j in perm),
        )
        for a, b in zip(original, plan("H50", shuffled, 1996, 1998), strict=True):
            self.assertEqual(a.active, tuple(perm[list(b.active)]))
            self.assertEqual(a.ranked, tuple(perm[list(b.ranked)]))

    def test_no_reset_annual_bridge_and_witnesses(self):
        market = fake_market()
        cache = {}
        continuous = plan("H50", market, 1996, 1998, rank_cache=cache)
        fresh = plan("H50", market, 1997, 1998, rank_cache=cache)
        self.assertEqual(fresh[0].active, fresh[0].ranked[:20])
        self.assertEqual(continuous[4].ranked, fresh[0].ranked)
        self.assertNotEqual(set(continuous[4].active), set(fresh[0].active))
        keep = set(continuous[3].active).intersection(continuous[4].ranked[:40])
        self.assertTrue(keep.issubset(continuous[4].active))
        initial = targets("H50", continuous, "initial")
        self.assertEqual(
            initial, {continuous[0].decision: dict.fromkeys(continuous[0].active, 0.05)}
        )
        renewed = targets("H50", continuous, "renewed")
        self.assertEqual(
            set(renewed[continuous[4].decision]), set(continuous[4].ranked)
        )
        book = account(
            market,
            targets("H50", continuous),
            1996,
            1998,
            lr.CASES["base"],
            record=True,
        )
        self.assertFalse(any(day == "1996-12-31" for day, *_ in book.journal))
        self.assertEqual(
            book.journal[0][0], str(market.days[continuous[0].decision + 1].date())
        )
        self.assertTrue(
            all(
                day == "1998-12-31"
                for day, _, kind, *_ in book.journal
                if kind == "final"
            )
        )

    def test_cash_costs_exits_and_late_execution(self):
        market, instructions = mini_ledger()
        for case in (
            "base",
            "half",
            "fees_x2",
            "delay",
            "separate",
            "no_haircut",
            "total_loss",
        ):
            with self.subTest(case=case):
                scenario = lr.CASES[case]
                result = account(
                    market, instructions, 1997, 2011, scenario, record=True
                )
                net, cash, fees, lost = manual_book(market, instructions, scenario)
                np.testing.assert_allclose(result.equity, net, rtol=0, atol=1e-8)
                np.testing.assert_allclose(result.funds, cash, rtol=0, atol=1e-8)
                self.assertAlmostEqual(result.fees, fees, places=8)
                self.assertAlmostEqual(result.loss, lost, places=8)
                self.assertAlmostEqual(result.funds[-1], result.equity[-1], places=8)
                self.assertGreaterEqual(result.funds.min(), 0)
                self.assertGreater(result.blocked, 0)
                self.assertGreater(result.forced, 0)
                self.assertAlmostEqual(
                    sum(row[4] for row in result.journal), fees, places=8
                )
                self.assertAlmostEqual(
                    10000 - sum(row[3] + row[4] for row in result.journal),
                    net[-1],
                    places=8,
                )
                for day, _, kind, amount, cost, _ in result.journal:
                    y = int(day[:4])
                    rate = 0.005 if y <= 2000 else 0.002 if y <= 2010 else 0.001
                    self.assertAlmostEqual(
                        abs(amount) * rate * (scenario.cost / 2), cost, places=9
                    )
                    if kind == "blocked":
                        self.assertEqual((amount, cost), (0, 0))

    def test_benchmark_bridge_uses_december_once(self):
        historical = pd.Series(0.01, index=range(1971, 2016))
        historical.loc[1997:] = 0.88
        days = pd.to_datetime(
            ["1996-12-31"]
            + [f"{y}-{m}" for y in range(1997, 2025) for m in ("03-14", "12-31")]
        )
        tr = pd.Series(
            [50] + [v for year in range(1, 29) for v in (80, 50 + year)], index=days
        )
        result = lr.benchmark(historical, tr)
        self.assertEqual(result.index.tolist(), list(range(1971, 2025)))
        expected = [1.01**i for i in range(26)] + [
            1.01**25 * (50 + i) / 50 for i in range(1, 29)
        ]
        np.testing.assert_allclose(result, expected, rtol=1e-13)
        with self.assertRaises(ValueError):
            lr.benchmark(historical.drop(1994), tr)
        with self.assertRaises(ValueError):
            lr.benchmark(historical, tr.iloc[1:])

    def test_artificial_53_years_and_crosschecks(self):
        days = pd.bdate_range("1970-01-02", "2024-12-31")
        seed = np.random.default_rng(5503)
        price = 100 * np.exp(seed.normal(0, 0.008, (len(days), 47)).cumsum(axis=0))
        idx = 50 * np.exp(seed.normal(0, 0.007, len(days)).cumsum())
        boundary = days.searchsorted("1997-01-01")
        member = np.ones(price.shape, dtype=bool)
        member[:boundary, 0] = False
        member[boundary:, 2] = False
        names = tuple(f"SIM-{j:06d}" for j in range(len(price[0])))
        market = Market(days, names, price, member, idx)
        old = Market(
            days[:boundary],
            names[1:],
            price[:boundary, 1:],
            member[:boundary, 1:],
            idx[:boundary],
        )
        initial = plan("H50", old, 1972, 1996)
        cache = {}
        whole = plan("H50", market, 1972, 2024, rank_cache=cache)
        newest = plan("H50", market, 1997, 2024, rank_cache=cache)
        self.assertEqual((len(initial), len(whole), len(newest)), (100, 212, 112))
        prior = lr.pick_record(old, initial, "historical").assign(
            code="H53", case="base"
        )
        current = pd.concat(
            [
                lr.pick_record(market, whole, "full"),
                lr.pick_record(market, newest, "post"),
            ],
            ignore_index=True,
        )
        left = account(
            old, targets("H50", initial), 1972, 1996, lr.CASES["base"], record=True
        )
        right = account(
            market, targets("H50", whole), 1972, 2024, lr.CASES["base"], record=True
        )

        def table(book, period):
            return pd.DataFrame(
                {
                    "period": period,
                    "date": book.days.strftime("%Y-%m-%d"),
                    "net": book.equity,
                }
            )

        past = table(left, "historical").assign(code="H53")
        full = table(right, "full")
        self.assertNotEqual(left.equity[-1], right.equity[len(left.equity) - 1])
        liquidation = sum(row[4] for row in left.journal if row[2] == "final")
        self.assertAlmostEqual(
            left.equity[-1] + liquidation, right.equity[len(left.equity) - 1], places=7
        )
        self.assertFalse(any(row[0] == "1996-12-31" for row in right.journal))
        late = (
            current.loc[current.period.eq("post"), ["decision", "selected"]]
            .rename(columns={"selected": "asset_ids"})
            .assign(code="H50", period="full")
        )
        matches = lr.prior_agreement(current, full, prior, past, late)
        self.assertTrue(matches.in_common.eq(20).all())
        prior.loc[0, "selected"] = "X"
        with self.assertRaises(ValueError):
            lr.prior_agreement(current, full, prior, past, late)

    def test_windows_accounts_and_verdict_on_synthetic_days(self):
        days = pd.bdate_range("1970-01-02", "2024-12-31")
        seed = np.random.default_rng(55002)
        prices = 100 * np.exp(seed.normal(0, 0.01, (len(days), 49)).cumsum(axis=0))
        member = np.ones_like(prices, dtype=bool)
        member[days.year < 1997, -2:] = False
        member[days.year >= 1997, :2] = False
        prices[(days.year == 2002) & (days.month == 4), 7] = np.nan
        idx = np.exp(seed.normal(0, 0.013, len(days)).cumsum())
        market = Market(days, tuple(f"SIM-{j}" for j in range(49)), prices, member, idx)
        tr = pd.Series(
            230 * np.exp(seed.normal(0, 0.012, len(days)).cumsum()), index=days
        ).loc["1996-12-31":]
        annual = pd.Series(seed.normal(0, 0.08, 25), index=range(1972, 1997))
        ff = pd.Series(np.exp(seed.normal(0, 0.01, len(days)).cumsum()), index=days)
        ref = lr.benchmark(annual, tr)
        with (
            patch("pandas.read_csv", side_effect=AssertionError),
            patch("pandas.read_parquet", side_effect=AssertionError),
        ):
            selection = run.select(market, ref, tr, ff, {})
            outputs = run.evaluate(selection)
        self.assertEqual(len(outputs["accounts.csv"]), 36)
        self.assertEqual(len(outputs["decisions.csv.gz"]), 436)
        self.assertEqual(len(outputs["annual.csv"]), 113)
        self.assertEqual(len(outputs["inference.csv"]), 12)
        self.assertEqual(
            outputs["ten_years.csv"].start.tolist(), list(range(1972, 2016))
        )
        for row in outputs["ten_years.csv"].itertuples():
            self.assertEqual(row.end, row.start + 9)
            self.assertAlmostEqual(
                row.sp500, 10000 * ref[row.end] / ref[row.start - 1], places=8
            )
            first = selection.rolling[row.start][0]
            self.assertEqual(first.active, first.ranked[:20])
        for _, frame in outputs["annual.csv"].groupby("period"):
            years = frame.year
            np.testing.assert_allclose(
                frame.sp500, 10000 * ref.loc[years] / ref.loc[years.min()]
            )
            levels = ff.groupby(ff.index.year).last().loc[years]
            np.testing.assert_allclose(frame.french, 10000 * levels / levels.iloc[0])
        cases = outputs["accounts.csv"].query("case=='base'").copy()
        cases["net"] = cases["sp500"]
        self.assertEqual(run.conclusion(cases).status.iloc[0], "echec")
        cases["net"] += 1
        self.assertEqual(run.conclusion(cases).status.iloc[0], "nulle")
        self.assertTrue(run.conclusion(cases).continuity.iloc[0])
        cases.loc[cases.period == "design", "net"] -= 2
        self.assertEqual(run.conclusion(cases).status.iloc[0], "nulle")
        self.assertFalse(run.conclusion(cases).continuity.iloc[0])

    def test_annual_resampling(self):
        # Le tirage direct année par année ne reprend ni le découpage en lots
        # ni le facteur mensuel de la routine de production.
        n = 28
        rng = np.random.default_rng(555)
        left = np.r_[10000, 10000 * np.exp(np.cumsum(rng.normal(0, 0.18, n)))]
        right = np.r_[10000, 10000 * np.exp(np.cumsum(rng.normal(0, 0.17, n)))]
        annual = np.log(left[1:] / left[:-1]) - np.log(right[1:] / right[:-1])
        for length in (1, 3, 5):
            result = annual_test(left, right, length)
            gen = np.random.Generator(np.random.PCG64(5254))
            starts = gen.integers(0, n, (49999, math.ceil(n / length)))
            sampled = np.zeros(len(starts))
            for step in range(n):
                sampled += annual[(starts[:, step // length] + step % length) % n]
            sampled /= n
            lower, upper = np.quantile(sampled, [0.025, 0.975])
            expected = (1 + int(np.sum(sampled >= 2 * annual.mean()))) / 50000
            self.assertEqual(result["p"], expected)
            self.assertEqual(result["n"], n)
            self.assertAlmostEqual(result["lower"], lower, places=13)
            self.assertAlmostEqual(result["upper"], upper, places=13)
            self.assertAlmostEqual(result["log_gap"], annual.mean(), places=13)


if __name__ == "__main__":
    unittest.main()
