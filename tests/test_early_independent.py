"""H52–H54, contrôle adverse uniquement sur données inventées, sans lecture des archives."""

import itertools
import json
import math
import statistics
import sys
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "reports")]

import run_early_rotation as runner

import early_rotation as early
import public_account as ledger
import public_rules as rules


def sample(size=49):
    """Séances de semaine artificielles. Les noms sont volontairement en ordre inverse."""
    dates = pd.bdate_range("1970-01-01", "1974-12-31")
    rng = np.random.default_rng(35872)
    x = rng.normal(0.00025, 0.011, len(dates))
    shocks = rng.normal(0.0003, 0.015, (len(dates), size))
    returns = x[:, None] * rng.uniform(-0.2, 1.3, size) + shocks
    prices = 90 * np.exp(np.cumsum(returns, axis=0))
    return rules.Market(
        dates,
        tuple(f"X{size - i:03}" for i in range(size)),
        prices,
        np.ones_like(prices, bool),
        100 * np.exp(np.cumsum(x)),
    )


def artificial_list(keys):
    return rules.Filing(
        pd.Timestamp("1971-06-30"),
        pd.Timestamp("1971-12-31"),
        "fabriqué",
        tuple(keys),
        tuple(map(str, keys)),
        "test",
    )


class HistoricalRanking(unittest.TestCase):
    def test_limit_no_replacement_and_contemporaneous_membership(self):
        m = sample(9)
        m.price[:] = 100
        i = m.days.get_loc("1972-01-03")
        # La meilleure des lignes publiées sort la veille. Une autre manque la
        # toute première clôture requise, une troisième n'est membre que depuis hier.
        m.member[i - 1 :, 0] = False
        m.price[i - 199, 1] = np.nan
        m.member[: i - 1, 2] = False
        m.price[i - 200, 2] = np.nan
        m.price[i] = [195, 185, 170, 170, 150, 140, 130, 220, 210]
        f = artificial_list(range(9))
        first = rules.choose_published(m, i, f, "H47")
        self.assertEqual(first.active, (2,))
        self.assertEqual(first.ranked, (2, 3, 4, 5, 6))
        self.assertIn(1, first.eligible)
        self.assertNotIn(7, first.eligible)
        equal = rules.targets("H47", [first], "renewed")[i]
        self.assertEqual(equal, {k: 1 / 7 for k in range(1, 7)})
        # À score égal, la priorité reste au rang publié. Un refus ne se reporte
        # jamais sur la seconde ligne, même si celle-ci passe les deux filtres.
        m.price[i - 199 : i - 126, 2] = 600
        refusal = rules.choose_published(m, i, f, "H47")
        self.assertEqual(refusal.ranked[:2], (2, 3))
        self.assertEqual(refusal.above[:2], (False, True))
        self.assertEqual(refusal.active, ())

    def test_strict_rounding_on_both_thresholds(self):
        m = sample(7)
        m.price[:] = 100
        i = m.days.get_loc("1972-01-03")
        f = artificial_list(range(7))
        # Un ratio strictement positif avant arrondi revient à un après arrondi.
        m.price[i - 150, 0] = 70
        m.price[i, 0] = 100 * (1 + 4e-11)
        choice = rules.choose_published(m, i, f, "H47")
        self.assertEqual(
            (choice.scores[0], choice.above[0], choice.active), (0, True, ())
        )
        m.price[i, 0] = 100 * (1 + 6e-11)
        self.assertEqual(rules.choose_published(m, i, f, "H47").active, (0,))
        # La variation à 126 intervalles est positive mais la moyenne est juste
        # assez proche pour donner une égalité à dix décimales.
        m.price[i - 150, 0] = 109.9999999
        m.price[i - 126, 0] = 90
        m.price[i, 0] = 100
        self.assertEqual(rules.choose_published(m, i, f, "H47").active, ())

    def test_independent_scalar_residuals_and_skip_interval(self):
        m = sample()
        idx = m.days.get_loc("1972-01-03")
        segment = slice(idx - 504, idx + 1)
        p = m.price[segment].copy()
        sp = m.sp[segment].copy()
        member = m.member[segment].copy()
        # Défauts aux frontières, y compris dans les 21 dernières variations.
        member[0, 0] = False
        p[504, 1] = p[503, 1] / 2
        p[504, 2] = p[503, 2] * 2
        p[484, 3] = np.nan
        p[:, 4] = 1
        ranked, scores = rules.residual_rank(p, member, sp)
        x = [math.log(b / a) for a, b in itertools.pairwise(sp)]
        expected = {}
        for k in range(5, len(m.names)):
            series = p[:, k]
            y = [math.log(b / a) for a, b in itertools.pairwise(series)]
            beta = statistics.covariance(x[:252], y[:252]) / statistics.variance(
                x[:252]
            )
            residual = [y[t] - beta * x[t] for t in range(252, 483)]
            expected[k] = round(
                statistics.fmean(residual) / statistics.stdev(residual), 10
            )
        self.assertEqual(
            ranked, tuple(sorted(expected, key=expected.get, reverse=True))
        )
        np.testing.assert_allclose(
            scores, [expected[k] for k in ranked], atol=1.1e-10, rtol=0
        )
        p[484:, 5:] *= 1.08
        sp[484:] *= 0.93
        self.assertEqual(rules.residual_rank(p, member, sp), (ranked, scores))
        p[483, 5] *= 1.03
        self.assertNotEqual(rules.residual_rank(p, member, sp), (ranked, scores))

    def test_restart_drops_previous_targets_even_with_warm_ranks(self):
        m = sample(42)
        # 0 et 1 sont élus en octobre, puis respectivement 40e et 41e en janvier.
        old = tuple(range(42))
        new = (*range(2, 41), 0, 1, 41)
        cache = {
            i: (old if m.days[i].year == 1972 else new, tuple(range(42, 0, -1)))
            for i in m.signals(1972, 1973, True)
        }
        continuous = rules.plan("H50", m, 1972, 1973, rank_cache=cache)
        restart = rules.plan("H50", m, 1973, 1973, rank_cache=cache)
        self.assertIn(0, continuous[4].active)
        self.assertNotIn(1, continuous[4].active)
        self.assertEqual(restart[0].active, new[:20])
        self.assertEqual(restart[0].weights(), dict.fromkeys(new[:20], 0.05))
        self.assertEqual(
            rules.targets("H50", restart, "initial"),
            {restart[0].decision: restart[0].weights()},
        )

    def test_exact_prehistory_and_future_invariance(self):
        m = sample()
        jan = m.days.get_loc("1972-01-03")

        def shorter(start):
            return rules.Market(
                m.days[start:], m.names, m.price[start:], m.member[start:], m.sp[start:]
            )

        self.assertEqual(
            rules.plan("H50", shorter(jan - 504), 1972, 1972)[0].decision, 504
        )
        with self.assertRaises(ValueError):
            rules.plan("H50", shorter(jan - 503), 1972, 1972)
        original = rules.plan("H50", m, 1972, 1973)
        cut = m.days.get_loc("1973-01-01")
        later = replace(m, price=m.price.copy(), member=m.member.copy(), sp=m.sp.copy())
        later.price[cut + 1 :] = later.price[cut + 1 :, ::-1] * 4
        later.member[cut + 1 :, :10] = False
        later.sp[cut + 1 :] *= 0.3
        amended = rules.plan("H50", later, 1972, 1973)
        self.assertEqual(original[:5], amended[:5])
        self.assertNotEqual(original[5:], amended[5:])


class Execution(unittest.TestCase):
    def test_amounts_for_1970s_costs_and_missing_exit(self):
        m = sample(3)
        m.price[:] = 100
        i = m.days.get_loc("1972-01-03")
        m.price[i + 1 :, 0] = 150
        m.price[i + 2 : i + 4, 0] = 165
        m.price[i + 4, 0] = np.nan
        m.member[i + 4 :, 0] = False
        # La hausse de 100 à 150 précède l'achat. Le seul gain capturé est de 10 %.
        for scale in (0, 2, 4):
            for haircut in (0, 0.1, 1):
                fee = scale * 0.0025
                stake = 10000 / (1 + fee)
                proceeds = stake * 1.1 * (1 - haircut)
                actual = ledger.account(
                    m,
                    {i: {0: 1}},
                    1972,
                    1972,
                    ledger.Scenario(cost=scale, haircut=haircut),
                    True,
                )
                self.assertEqual([x[2] for x in actual.journal], ["buy", "exit"])
                self.assertEqual(actual.journal[0][0], "1972-01-04")
                self.assertEqual(actual.equity[1], 10000)
                self.assertAlmostEqual(actual.equity[2], stake)
                self.assertAlmostEqual(actual.loss, stake * 1.1 * haircut)
                self.assertAlmostEqual(actual.fees, fee * (stake + proceeds))
                self.assertAlmostEqual(actual.equity[-1], proceeds * (1 - fee))

    def test_ownership_until_next_close_and_new_listing(self):
        m = sample(3)
        m.price[:] = 100
        i, j = m.signals(1972, 1972)[:2]
        m.price[j + 1 :, 0] = 140
        m.price[j + 1 :, 1] = 80
        m.price[j + 2 :, 1] = 88
        targets = {i: {0: 1}, j: {1: 1}}
        run = ledger.account(m, targets, 1972, 1972, ledger.Scenario(cost=2), True)
        fee = 0.005
        expected = 10000 * 1.4 * 1.1 * ((1 - fee) / (1 + fee)) ** 2
        self.assertAlmostEqual(run.equity[-1], expected)
        m.member[j + 1, 1] = False
        for timing in (
            ledger.Scenario(cost=2),
            ledger.Scenario(cost=2, delay=2),
            ledger.Scenario(cost=2, separate=True),
        ):
            cancelled = ledger.account(m, targets, 1972, 1972, timing, True)
            self.assertEqual(cancelled.blocked, 1)
            self.assertNotIn(
                (m.names[1], "buy"), [(r[1], r[2]) for r in cancelled.journal]
            )


def inventories(m):
    records = []
    for shift, date in enumerate(
        ("1970-12-31", "1971-06-30", "1971-12-31", "1972-06-30", "1972-12-29")
    ):
        for i, k in enumerate(m.names):
            records.append(
                {
                    "date": pd.Timestamp(date),
                    "ticker": k,
                    "PERMNO": 10000 + i,
                    "PRC": 1.0,
                    "SHROUT": 1.0 + (shift + i) % len(m.names),
                }
            )
    return pd.DataFrame(records)


class HistoricalLists(unittest.TestCase):
    def test_calendar_complete_semesters_and_order_of_inputs(self):
        m = sample(12)
        frame = inventories(m)
        reversed_rows = frame.iloc[::-1].reset_index(drop=True)
        for months, names in [
            (6, ["1971-06-30", "1971-12-31", "1972-06-30", "1972-12-29"]),
            (12, ["1970-12-31", "1971-06-30", "1971-12-31", "1972-06-30"]),
        ]:
            table = early.snapshots(m, reversed_rows, months=months)
            self.assertEqual(table, early.snapshots(m, frame, months=months))
            selected = early.rotation(m, table, 1972, 1973)
            self.assertEqual(
                [x.filing.as_of for x in selected],
                [pd.Timestamp(d) for d in names for _ in range(6)],
            )
            for decision in selected:
                stamp = m.days[decision.decision]
                self.assertEqual(
                    stamp, m.days[m.days.to_period("M") == stamp.to_period("M")][0]
                )
                self.assertLess(decision.filing.as_of, stamp)
            previous = table.pop(pd.Timestamp("1972-01-01"))
            with self.assertRaises(ValueError):
                early.rotation(m, table, 1972, 1973)
            table[pd.Timestamp("1972-01-01")] = replace(
                previous, as_of=pd.Timestamp("1972-01-02")
            )
            with self.assertRaises(ValueError):
                early.rotation(m, table, 1972, 1973)

    def test_absolute_capitalization_and_permanent_identity(self):
        m = sample(12)
        all_dates = inventories(m)
        frame = all_dates[all_dates.date == pd.Timestamp("1971-06-30")].copy()
        frame["PRC"] = [-4, 10, 9, 8, 7, 6, 5, 5, 0, np.nan, 100, 100]
        frame["SHROUT"] = [4, 1, 1, 1, 1, 1, 1, 1, 1000, 1000, 0, np.nan]
        # Le septième et le huitième sont à égalité, mais le nom du huitième
        # précède celui du septième dans l'ordre alphabétique.
        snapshot = early.snapshots(m, frame.iloc[::-1])[pd.Timestamp("1972-01-01")]
        self.assertEqual(snapshot.keys, tuple(range(7)))
        self.assertEqual(snapshot.missing, 4)
        frame.loc[frame["ticker"] == m.names[6], "PERMNO"] = 20000
        other = early.snapshots(m, frame)[snapshot.start]
        self.assertEqual(other.keys, (*range(6), 7))
        self.assertNotEqual(other.keys, snapshot.keys)

    def test_invalid_snapshots_refused_before_any_signal(self):
        m = sample(12)
        all_dates = inventories(m)
        frame = all_dates[all_dates.date == pd.Timestamp("1971-06-30")].copy()
        cases = [
            frame.iloc[1:],
            frame.assign(date=pd.Timestamp("1971-06-29")),
            frame.assign(PERMNO=1111),
            frame.assign(ticker=m.names[0]),
            frame.assign(SHROUT=[1] * 6 + [0] * 6),
            frame.assign(PERMNO=np.nan),
        ]
        for n, bad in enumerate(cases):
            with self.subTest(case=n), self.assertRaises(ValueError):
                early.snapshots(m, bad)
        with self.assertRaises(ValueError):
            early.snapshots(m, frame, months=5)

    def test_future_inventories_cannot_change_active_semester(self):
        m = sample(12)
        frame = inventories(m)
        later = frame.copy()
        changed = later.date >= pd.Timestamp("1971-12-01")
        later.loc[changed, "SHROUT"] = 100000 / later.loc[changed, "SHROUT"]
        before = early.rotation(m, early.snapshots(m, frame), 1972, 1972)
        after = early.rotation(m, early.snapshots(m, later), 1972, 1972)
        self.assertEqual(before[:6], after[:6])
        self.assertNotEqual(before[6:], after[6:])
        lost = before[0].filing.keys[0]
        m.member[before[0].decision, lost] = False
        revised = early.rotation(m, early.snapshots(m, frame), 1972, 1972)
        self.assertEqual(revised[0].eligible, before[0].filing.keys[1:])
        self.assertEqual(len(revised[0].ranked), 6)


class SplitCapital(unittest.TestCase):
    def test_two_independent_accounts_preserve_both_sides_of_crossing(self):
        m = sample(3)
        m.price[:] = 100
        i, j, k = m.signals(1972, 1972)[:3]
        m.price[i + 2 : j + 2, 0] = 150
        m.price[i + 2 : j + 2, 1] = 50
        m.price[j + 2 :, 0] = 75
        m.price[j + 2 :, 1] = 100
        m.price[k + 1 :, 0] = np.nan
        m.member[k + 1 :, 0] = False
        a = {i: {0: 1}, j: {1: 1}}
        b = {i: {1: 1}, j: {0: 1}}
        cases = early.SCENARIOS
        self.assertEqual(cases["base"], ledger.Scenario(cost=2))
        self.assertEqual(cases["fees_x2"], ledger.Scenario(cost=4))
        for name, scenario in cases.items():
            with self.subTest(scenario=name):
                pair = tuple(
                    ledger.account(m, targets, 1972, 1972, scenario, record=True)
                    for targets in (a, b)
                )
                separate = tuple(
                    ledger.account(m, targets, 1972, 1972, scenario, deposit=5000)
                    for targets in (a, b)
                )
                joint = early.combine(*pair)
                x, y = separate
                full = x.equity + y.equity
                np.testing.assert_allclose(joint.equity, full, atol=1e-8, rtol=0)
                np.testing.assert_allclose(
                    joint.funds, x.funds + y.funds, atol=1e-8, rtol=0
                )
                self.assertAlmostEqual(joint.fees, x.fees + y.fees)
                self.assertAlmostEqual(joint.loss, x.loss + y.loss)
                self.assertEqual(joint.orders, x.orders + y.orders)
                self.assertEqual(joint.forced, x.forced + y.forced)
                self.assertEqual(joint.blocked, x.blocked + y.blocked)
                worst = min(q / max(full[: t + 1]) - 1 for t, q in enumerate(full))
                self.assertAlmostEqual(joint.stats()["drawdown"], worst)
                if name == "base":
                    # Quatre transactions au même fixing, aucune compensation.
                    self.assertEqual(
                        sum(
                            r[0] == m.days[j + 1].date().isoformat()
                            for acct in pair
                            for r in acct.journal
                        ),
                        4,
                    )
                    self.assertNotAlmostEqual(
                        worst, (x.stats()["drawdown"] + y.stats()["drawdown"]) / 2
                    )
                    self.assertNotAlmostEqual(x.equity[-1], y.equity[-1])

    def test_misalignment_or_double_allocation_is_rejected(self):
        m = sample(3)
        a = ledger.account(m, {}, 1972, 1972)
        b = ledger.account(m, {}, 1973, 1973)
        c = ledger.account(m, {}, 1972, 1972, deposit=5000)
        for other in (b, c):
            with self.assertRaises(ValueError):
                early.combine(a, other)


class Inference(unittest.TestCase):
    def test_annual_blocks_in_annual_units_with_truncation(self):
        # Départs aléatoires PCG64 tirés en une fois. Les colonnes de décalage
        # remplissent chaque bloc par tranches, indépendamment du code commun.
        r = np.random.default_rng(216).normal(0.081, 0.18, (25, 2))
        levels = 10000 * np.exp(np.vstack([np.zeros((1, 2)), np.cumsum(r, axis=0)]))
        left, right = levels.T
        diff = np.diff(np.log(left)) - np.diff(np.log(right))
        for length in (1, 3, 5):
            stats = early.annual_test(left, right, length)
            rng = np.random.Generator(np.random.PCG64(5254))
            starts = rng.integers(25, size=(49999, math.ceil(25 / length)))
            values = np.empty((49999, 25))
            for col in range(25):
                block, offset = divmod(col, length)
                values[:, col] = diff[(starts[:, block] + offset) % 25]
            bank = values.mean(axis=1)
            p = (1 + np.count_nonzero(bank >= 2 * diff.mean())) / 50000
            self.assertEqual(stats["p"], p)
            self.assertAlmostEqual(stats["log_gap"], diff.mean())
            np.testing.assert_allclose(
                [stats["lower"], stats["upper"]],
                np.percentile(bank, [2.5, 97.5]),
                rtol=0,
                atol=1e-13,
            )
        for bad in (0, -1, np.nan, np.inf):
            changed = left.copy()
            changed[-1] = bad
            self.assertEqual(early.annual_test(changed, right)["p"], 1.0)
            self.assertEqual(early.annual_test(left, changed)["p"], 1.0)

    def test_joint_holm_and_falsifiers(self):
        rows = []
        years = []
        for code in early.CODES:
            for period, cases in {
                "historical": (
                    "base",
                    "fees_x2",
                    "delay",
                    "separate",
                    "data",
                    "renewed",
                ),
                "first": ("base",),
                "second": ("base",),
            }.items():
                for case in cases:
                    rows.append(
                        (
                            code,
                            period,
                            case,
                            12000 if case != "renewed" else 11500,
                            10000,
                            11000,
                        )
                    )
            for year in range(1971, 1997):
                years.append((code, "historical", year, 12000, 10000, 11000))
        accounts = pd.DataFrame(
            rows, columns=["code", "period", "case", "net", "sp500", "french"]
        )
        annual = pd.DataFrame(
            years, columns=["code", "period", "year", "net", "sp500", "french"]
        )

        def evaluate(frame):
            # L'inférence réelle est contrôlée séparément. Des probabilités
            # imposées permettent de tester les branches de décision au seuil.
            def test(net, ref, block):
                code = annual.loc[net.index[0], "code"]
                p = {
                    "H52": (0.003, 0.009),
                    "H53": (0.021, 0.011),
                    "H54": (0.040, 0.05),
                }[code][ref.name == "french"]
                return {"p": p if block == 3 else 1.0, "block": block}

            with patch.object(early, "annual_test", side_effect=test):
                return early.evaluate(frame, annual)

        inference, verdicts = evaluate(accounts)
        np.testing.assert_allclose(verdicts.joint, [0.009, 0.021, 0.05])
        np.testing.assert_allclose(verdicts.holm3, [0.027, 0.042, 0.05])
        self.assertEqual(list(verdicts.status), ["reussie", "reussie", "nulle"])
        self.assertTrue(inference[inference.block != 3].holm3.eq(1).all())
        for period, case in accounts.loc[
            accounts.code == "H52", ["period", "case"]
        ].itertuples(index=False, name=None):
            alt = accounts.copy()
            flag = (alt.code == "H52") & (alt.period == period) & (alt.case == case)
            alt.loc[flag, "net"] = 12000 if case == "renewed" else 11000
            self.assertEqual(evaluate(alt)[1].status.iloc[0], "nulle")
        alt = accounts.copy()
        alt.loc[0, "net"] = 10000
        self.assertEqual(evaluate(alt)[1].status.iloc[0], "echec")
        with self.assertRaises(ValueError):
            early.evaluate(accounts, annual.iloc[1:])


class Launcher(unittest.TestCase):
    def test_artificial_loader_end_exclusive_and_carried_quotes(self):
        # Toutes les lectures sont interceptées. Les dimensions reproduisent
        # exclusivement les contrôles de forme du lanceur.
        raw = pd.bdate_range("1970-01-01", "1996-12-31")
        target = raw[np.linspace(0, len(raw) - 1, 6825, dtype=int)].as_unit("us")
        fake = pd.DataFrame({"Mkt-RF": 0.001, "RF": 0.0001}, index=target)
        names = [f"Inventé{i:04}" for i in range(1037)]
        tickers = pd.DataFrame({"ticker": names, "start": target[2], "end": target[-2]})
        prices = pd.DataFrame(
            {
                "ticker": [names[0]] * 4 + [names[1]],
                "date": [target[1], target[2], target[3], target[-2], target[-1]],
                "source": ["observé", "observé", "carried-patch", "observé", "observé"],
                "adj_close": [100, 105, 109, 200, 0],
            }
        )
        dates = pd.date_range("1970-12-31", periods=52, freq="6ME")
        caps = pd.DataFrame({"date": dates.repeat(500)})
        inputs = {
            "factors_data.parquet": fake,
            "gspc.parquet": pd.DataFrame(
                {"date": target, "close": np.arange(6825) + 40.0}
            ),
            "membership.parquet": tickers,
            "prices.parquet": prices,
            "caps.parquet": caps,
        }
        bench = pd.DataFrame(
            {"sp500_percent": 8.0}, index=pd.Index(range(1972, 1997), name="year")
        )
        with (
            patch.object(
                pd,
                "read_parquet",
                side_effect=lambda path, **kw: inputs[path.name].copy(),
            ),
            patch.object(pd, "read_csv", return_value=bench),
        ):
            market, french, _, annual = runner.source()
        self.assertEqual(market.names[0], names[0])
        self.assertFalse(market.member[1, 0])
        self.assertTrue(market.member[2, 0])
        self.assertTrue(market.member[-3, 0])
        self.assertFalse(market.member[-2, 0])
        self.assertEqual(market.price[1, 0], 100)
        self.assertTrue(np.isnan(market.price[3, 0]))
        self.assertTrue(np.isnan(market.price[-1, 1]))
        self.assertEqual(market.price[-2, 0], 200)
        np.testing.assert_array_equal(market.sp, np.arange(6825) + 40.0)
        np.testing.assert_allclose(french.sp[1:] / french.sp[:-1], 1.0011)
        np.testing.assert_allclose(annual, 0.08)

    def test_common_postperiod_scenarios_without_transfers(self):
        # Simulation du seul schéma d'archivage de H47/H50. Les lignes,
        # dates et montants sont intégralement artificiels, même après 1996.
        base = ("base", "initial", "renewed")
        others = ("fees_x2", "free", "delay", "separate", "no_haircut", "total_loss")
        months, days, summary = [], [], []
        for code, values in [
            ("H47", [10000, 16000, 6000, 13000]),
            ("H50", [10000, 4000, 10000, 11000]),
        ]:
            for period in ("historical", "design", "full", "first", "second"):
                cases = base
                if period not in {"first", "second"}:
                    cases += others
                    if code == "H47":
                        cases += ("late_filing",)
                common = {"period": period, "code": code}
                index = [10000, 10200, 9600, 10300]
                dates = ["1996-12-31", "1997-01-31", "1997-02-28", "1997-12-31"]
                for case in cases:
                    summary.append(
                        {
                            **common,
                            "start": 1997,
                            "end": 1997,
                            "case": case,
                            "net": values[-1],
                            "index": index[-1],
                            "fees": 20 if code == "H47" else 60,
                            "orders": 6 if code == "H47" else 7,
                        }
                    )
                    for date, net, sp in zip(dates, values, index, strict=True):
                        months.append(
                            {
                                **common,
                                "case": case,
                                "month": date[:7],
                                "net": net,
                                "index": sp,
                            }
                        )
                        if case == "base":
                            days.append(
                                {**common, "date": date, "net": net, "index": sp}
                            )
        inputs = {
            "accounts.csv": pd.DataFrame(summary),
            "monthly.csv.gz": pd.DataFrame(months),
            "daily.csv.gz": pd.DataFrame(days),
        }
        saved = {}
        manifest = json.dumps({"outputs": dict.fromkeys(inputs, "empreinte-fictive")})
        with (
            patch.object(Path, "read_text", return_value=manifest),
            patch.object(runner, "digest", return_value="empreinte-fictive"),
            patch.object(
                pd, "read_csv", side_effect=lambda path: inputs[path.name].copy()
            ),
            patch.object(
                runner,
                "write",
                side_effect=lambda folder, key, df: saved.update({key: df}),
            ),
        ):
            runner.descriptive(Path("sortie-fictive"), archive=Path("entree-fictive"))
        rows = saved["post_accounts.csv"]
        self.assertEqual(len(rows), 33)
        self.assertNotIn("late_filing", set(rows.case))
        self.assertEqual(
            rows.groupby("period").size().to_dict(),
            {"historical": 9, "design": 9, "full": 9, "first": 3, "second": 3},
        )
        np.testing.assert_allclose(rows.net, 12000)
        np.testing.assert_allclose(rows.final_share_left, 13000 / 24000)
        np.testing.assert_allclose(rows.fees, 40)
        np.testing.assert_allclose(rows.orders, 13)
        np.testing.assert_allclose(rows[rows.case == "base"].drawdown, -0.2)
        self.assertTrue(rows[rows.case != "base"].drawdown.isna().all())
        daily = saved["post_daily.csv.gz"]
        np.testing.assert_allclose(
            daily[daily.period == "full"].net, [10000, 10000, 8000, 12000]
        )


if __name__ == "__main__":
    unittest.main()
