"""Tests H56 sur titres fictifs, sans accès aux cours du projet."""

import sys
import unittest
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import hold_switch as hs
import retail
from retail_inputs import publications


def panel():
    days = pd.bdate_range("2001-01-01", periods=315)
    names = ("A", "B", "C", "D", "E", "F", "G", "SPY", "")
    raw = np.full((len(days), len(names)), 100_000, np.int64)
    raw[:, -1] = 0
    for j in range(7):
        raw[:, j] += np.arange(len(days)) * (7 - j) * 100
    return retail.Tape(
        days,
        names,
        raw,
        raw.copy(),
        np.full_like(raw, 1_000_000),
        np.ones_like(raw),
        np.zeros_like(raw),
        np.ones_like(raw, bool),
    )


def signal(day, first, allowed=(0, 1)):
    pick = retail.Pick(
        day, allowed, tuple(0.1 for _ in allowed), tuple(True for _ in allowed), allowed, first
    )
    return hs.Ranked(pick, np.tile(np.linspace(-0.5, 0.5, len(allowed))[:, None], (1, 3)))


def prices(t):
    return hs.TrainingPrices(t.marks, t.splits, t.dividends)


class Chronology(unittest.TestCase):
    def test_ranks_independent_price_path_and_three_features(self):
        # Reconstituer de l'avant vers l'arrière l'historique fictif d'une action
        # dont le nombre de parts double deux fois. Les trois ordres diffèrent.
        t = panel()
        rng = np.random.default_rng(16)
        expected = []
        for k in range(7):
            daily = rng.integers(-19 * (k + 1), 21 * (k + 1), size=221)
            daily += 95 - 11 * k
            prices = 200_000 + np.cumsum(daily)
            t.marks[:221, k] = prices
            if k == 1:
                for day in (171, 210):
                    t.splits[day, k] = 2
                    t.marks[:day, k] *= 2
            p = pd.Series(prices, dtype=float)
            expected.append(
                [
                    p.iloc[-1] / p.iloc[-127] - 1,
                    np.log(p / p.shift(1)).tail(63).std(),
                    p.iloc[-1] / p.iloc[-22] - 1,
                ]
            )
        ranked = hs.rank(t, 220, tuple(range(7)))
        self.assertEqual(len(ranked.pick.passes), 7)
        want = (pd.DataFrame(expected).rank() - 1) / 6 - 0.5
        np.testing.assert_allclose(ranked.ranks, want, atol=1e-14)

    def test_strictly_previous_filing(self):
        day = pd.Timestamp("2003-02-03")
        rows = [
            (date, published, access, rank, name)
            for date, published, access in [
                ("2002-05-01", "2002-07-01", "old"),
                ("2002-09-30", "2003-01-31", "ok"),
                ("2002-10-31", "2003-02-01", "no"),
            ]
            for rank, name in enumerate("ABCDEFG", 1)
        ]
        h = pd.DataFrame(rows, columns=["as_of", "filed", "accession", "rank", "symbol"])
        for c in ["filed", "as_of"]:
            h[c] = pd.to_datetime(h[c])
        docs = publications(h, pd.DatetimeIndex([day]), [0])
        self.assertEqual(docs[0][0].accession, "ok")
        t = panel()
        s = SimpleNamespace(as_of=t.days[150], filed=t.days[225])
        with self.assertRaises(ValueError):
            hs.schedule(t, {220: (s, t.names[:7])})

    def test_leader_fails_no_substitute(self):
        t = panel()
        t.marks[:220, 0] = 500_000
        t.marks[94, 0] = 50_000
        t.marks[220, 0] = 150_000
        s = hs.rank(t, 220, [0, 1, 2])
        self.assertEqual(s.pick.passes, (1, 2))
        self.assertEqual(s.pick.choice, t.flat)
        self.assertEqual(hs.decision(s, 1, "ridge", None)[:2], (t.flat, "forced"))

    def test_ties_and_rank_direction(self):
        t = panel()
        t.marks[:, 2] = t.marks[:, 1]
        s = hs.rank(t, 220, [0, 1, 2])
        self.assertEqual(s.pick.choice, 0)
        np.testing.assert_array_equal(s.ranks[1], s.ranks[2])
        np.testing.assert_allclose(s.contrast(1)[[0, 1, 3]], [1, 0.75, 0.75])
        self.assertEqual(hs.rank(t, 220, [2, 1]).pick.choice, 2)
        self.assertEqual(hs.decision(s, 1, "ridge", np.zeros(4))[0], 0)

    def test_future_and_split_invariance(self):
        t = panel()
        before = hs.rank(t, 220, [0, 1, 2, 3])
        t.marks[:189, 0] *= 2
        t.splits[189, 0] = 2
        t.marks[221:] *= 30
        t.splits[221:, 2] = 11
        t.members[221:, 0] = False
        t.dividends[:, 1] = 400
        after = hs.rank(t, 220, [0, 1, 2, 3])
        self.assertEqual(before.pick, after.pick)
        np.testing.assert_array_equal(before.ranks, after.ranks)

    def test_no_pair_in_forced_month(self):
        t = panel()
        xx = [signal(210, 0, (0,)), signal(230, t.flat), signal(251, 1)]
        self.assertTrue(hs.examples(t, xx, prices(t), t.days[-1]).empty)
        self.assertEqual(hs.decision(xx[0], 1, "ridge", None)[0], 0)
        self.assertEqual(hs.decision(xx[2], t.flat, "ridge", None)[0], 1)

    def test_purge_and_unseen_data(self):
        t = panel()
        dates = [205, 225, 245, 265, 285, 305]
        picks = [hs.rank(t, i, [0, 1, 2]) for i in dates]
        cutoff = t.days[266]
        x = hs.examples(t, picks, prices(t), cutoff)
        self.assertEqual(x.end.max(), t.date(246))
        self.assertEqual(len(x), 4)
        np.testing.assert_allclose(x.groupby("decision").weight.sum(), [1, 1])
        self.assertEqual(x.buy.iloc[0], t.date(209))
        self.assertEqual(x.sale.iloc[0], t.date(206))
        t.marks[266:, 1] = 1_000_000
        t.dividends[266:, 2] = 12_345
        t.splits[266, 0] = 10
        after = hs.examples(t, [hs.rank(t, i, [0, 1, 2]) for i in dates], prices(t), cutoff)
        pd.testing.assert_frame_equal(x, after)
        np.testing.assert_array_equal(hs.fit(x), hs.fit(after))

    def test_target_delay_and_fees(self):
        t = panel()
        t.marks[211, 0] = 10_000_000
        t.marks[214, 0] = 100
        t.marks[231, 0] = 125
        t.marks[211, 1] = 100
        t.marks[231, 1] = 110
        t.dividends[214, 0] = 200
        t.dividends[231, 0] = 10
        t.dividends[211, 1] = 300
        x = hs.examples(t, [signal(210, 0), signal(230, 1)], prices(t), t.days[-1])
        self.assertEqual(len(x), 1)
        self.assertAlmostEqual(x.y.iloc[0], np.log(1.35 / 1.1 * (0.9995 / 1.0005)))

    def test_growth_distributions_never_reinvested(self):
        t = panel()
        t.marks[200, 1] = 100
        t.marks[210, 1] = 60
        t.splits[205, 1] = 2
        t.dividends[200, 1] = 200
        t.dividends[201, 1] = 2
        t.dividends[210, 1] = 3
        self.assertAlmostEqual(prices(t).growth(1, 200, 210), (120 + 2 + 6) / 100)
        t.marks[:, 1] *= 17
        t.dividends[:, 1] *= 17
        self.assertAlmostEqual(prices(t).growth(1, 200, 210), 1.28)

    def test_penalized_constant_and_weights(self):
        f = pd.DataFrame(
            {
                "decision": ["a", "a", "b"],
                "other": ["A", "B", "A"],
                "weight": [0.5, 0.5, 1.0],
                "y": [1.0, 3.0, 5.0],
            }
        )
        for c in hs.FEATURES:
            f[c] = float(c == "constant")
        np.testing.assert_allclose(hs.fit(f), [7 / 14, 0, 0, 0], atol=1e-14)
        with self.assertRaises(ValueError):
            hs.fit(pd.concat([f, f]))


class Accounts(unittest.TestCase):
    def test_portfolio_diverges_and_converges(self):
        t = panel()
        s = [signal(200, 0), signal(220, 1), signal(240, 1), signal(260, 0), signal(280, t.flat)]
        base, _ = hs.simulate(t, s, "base")
        cash, trace = hs.simulate(t, s, "inertia")
        self.assertEqual(trace.held.tolist(), ["", "A", "A", "A", "A"])
        self.assertEqual(trace.differs.sum(), 2)
        self.assertEqual(base.events[1]["side"], "sale")
        self.assertEqual(base.events[2]["date"], t.date(224))
        self.assertEqual(len(cash.events), 2)
        for beta, ref in [(np.zeros(4), base), (np.array([-1.0, 0, 0, 0]), cash)]:
            out, _ = hs.simulate(t, s, "ridge", beta)
            self.assertEqual(out.daily, ref.daily)
            self.assertEqual(out.events, ref.events)

    def test_limit_rejected_actual_holding_used(self):
        t = panel()
        t.auction[201, 0] = (int(t.marks[200, 0]) * 105 // 10000) * 100
        s = [signal(200, 0), signal(220, 1), signal(240, 0)]
        result, trace = hs.simulate(t, s, "inertia")
        self.assertEqual(result.events[0]["outcome"], "limit")
        self.assertEqual(trace.held.tolist(), ["", "", "B"])
        self.assertEqual(trace.target.tolist(), ["A", "B", "B"])

    def test_failed_sale_and_mandatory_switch(self):
        t = panel()
        t.auction[221, 0] = 0
        s = [signal(200, 0), signal(220, 1, (1, 2)), signal(240, 1)]
        result, trace = hs.simulate(t, s, "inertia")
        self.assertEqual(result.events[1]["outcome"], "missing")
        self.assertEqual(trace.target.tolist(), ["A", "B", "A"])
        self.assertEqual(trace.held.tolist(), ["", "A", "A"])

    def test_past_orders_ignore_future_prices(self):
        t = panel()
        s = [signal(200, 0), signal(220, 1), signal(240, 0)]
        before, choices = hs.simulate(t, s, "base")
        changed = replace(t, marks=t.marks.copy(), auction=t.auction.copy())
        changed.marks[230:] *= 9
        changed.auction[230:] *= 9
        after, later = hs.simulate(changed, s, "base")
        self.assertEqual(before.daily[:31], after.daily[:31])
        self.assertEqual(before.events[:3], after.events[:3])
        pd.testing.assert_frame_equal(choices.iloc[:2], later.iloc[:2])


if __name__ == "__main__":
    unittest.main()
