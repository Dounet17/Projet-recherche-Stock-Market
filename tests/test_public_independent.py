"""H47–H50. Vérifications indépendantes sur titres et calendriers fictifs."""

import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import public_account as pa
import public_rules as pr


def panel(year=2010, n=3):
    days = pd.bdate_range(f"{year - 1}-12-25", f"{year}-12-31")
    days = days[days.searchsorted(pd.Timestamp(year, 1, 1)) - 1 :]
    prices = np.full((len(days), n), 100.0)
    return pr.Market(
        days,
        tuple(f"T{k}" for k in range(n)),
        prices,
        np.ones(prices.shape, bool),
        np.ones(len(days)),
    )


class IndependentAccounting(unittest.TestCase):
    def test_loss_of_every_dollar_is_permanent(self):
        for year in (2000, 2001, 2010, 2011):
            m = panel(year)
            m.member[4:, 0] = False
            m.price[4:, 0] = np.nan
            m.price[-1, 1] = 1000000
            for scale in (0, 1, 2):
                run = pa.account(
                    m,
                    {1: {0: 1}, 6: {1: 1}},
                    year,
                    year,
                    pa.Scenario(haircut=1, cost=scale),
                    True,
                )
                np.testing.assert_allclose(run.equity[4:], 0, atol=1e-8)
                self.assertAlmostEqual(run.stats()["drawdown"], -1)
                self.assertAlmostEqual(run.stats()["cagr"], -1)
                self.assertEqual(run.forced, 1)
                self.assertEqual(run.orders, 2)

    def test_removal_cancels_pending_purchase_even_on_readmission(self):
        m = panel()
        m.member[2, 0] = False
        for timing in (pa.Scenario(delay=2), pa.Scenario(separate=True)):
            run = pa.account(m, {1: {0: 1}}, 2010, 2010, timing, True)
            np.testing.assert_array_equal(run.equity, 10000)
            self.assertEqual(run.blocked, 1)
            self.assertEqual(run.orders, 0)

    def test_sale_and_buy_on_consecutive_closes(self):
        # Vente au jour 5, achats budgétés ce jour-là et exécutés au jour 6.
        # Le troisième titre est absent seulement au moment de l'achat.
        for year, fee in ((2000, 0.0025), (2001, 0.001), (2010, 0.001), (2011, 0.0005)):
            m = panel(year)
            m.price[5, 0] = 150
            m.price[6:, 0] = 180
            m.price[6:, 1] = 400
            m.price[-1, 1] = 800
            m.price[6, 2] = np.nan
            m.price[-1, 2] = 1000000
            run = pa.account(
                m,
                {1: {0: 1}, 4: {0: 0.4, 1: 0.3, 2: 0.3}},
                year,
                year,
                pa.Scenario(separate=True),
                True,
            )
            gross = 10000 / (1 + fee) * 1.5
            # Net = brut − frais × (brut − 40 % × net + 60 % × net).
            net = gross * (1 - fee) / (1 + 0.2 * fee)
            remaining = 0.3 * net * (1 + fee)
            final_holdings = net * (0.4 * 1.2 + 0.3 * 2)
            self.assertAlmostEqual(run.funds[5], 2 * remaining)
            self.assertAlmostEqual(run.funds[6], remaining)
            self.assertAlmostEqual(run.equity[6], remaining + net * (0.4 * 1.2 + 0.3))
            self.assertAlmostEqual(
                run.equity[-1], remaining + final_holdings * (1 - fee)
            )
            self.assertEqual(run.blocked, 1)
            self.assertEqual(run.orders, 5)
            self.assertAlmostEqual(
                run.fees, fee * (10000 / (1 + fee) + gross - 0.1 * net + final_holdings)
            )

    def test_gap_forced_sale_and_terminal_haircut(self):
        m = panel()
        m.price[2:, 0] = 160
        m.price[3:7, 0] = np.nan
        m.price[7:, 0] = 320
        m.member[7:, 0] = False
        m.price[7:, 1] = 80
        m.price[-1, 1] = np.nan
        run = pa.account(m, {1: {0: 0.5, 1: 0.5}, 3: {1: 1}}, 2010, 2010, record=True)
        stake = 5000 / 1.001
        self.assertAlmostEqual(run.equity[6], 2 * stake)
        self.assertAlmostEqual(run.equity[7], (2 * 0.999 + 0.8) * stake)
        self.assertAlmostEqual(run.loss, 0.08 * stake)
        self.assertAlmostEqual(run.equity[-1], (2 + 0.72) * stake * 0.999)
        self.assertEqual((run.blocked, run.forced), (1, 1))

    def test_budget_by_bisection(self):
        rng = np.random.default_rng(479)
        for _ in range(100):
            held = rng.uniform(0, 1000, 14)
            cash = rng.uniform(0, 500)
            wished = rng.dirichlet(np.ones(15))[:14]
            trade = rng.random(14) > 0.3
            f = rng.choice([0.005, 0.0025, 0.001, 0.0005, 0])
            free = held[trade].sum() + cash
            frozen = held[~trade].sum()
            w = wished[trade]
            lo, hi = 0, free + frozen
            for _ in range(60):
                nav = (lo + hi) / 2
                desired = nav * w
                value = np.minimum(1, (nav - frozen) / desired.sum()) * desired
                if nav + f * np.abs(value - held[trade]).sum() > free + frozen:
                    hi = nav
                else:
                    lo = nav
            actual = pa.solve(held, cash, wished, trade, f)
            np.testing.assert_allclose(actual[trade], value, atol=1e-8)
            np.testing.assert_array_equal(actual[~trade], held[~trade])


def filing(date, as_of="2009-03-31", tag="original"):
    return pr.Filing(
        pd.Timestamp(as_of),
        pd.Timestamp(date),
        tag,
        tuple(range(10)),
        tuple(f"T{k}" for k in range(10)),
        "fictif",
    )


class IndependentSignals(unittest.TestCase):
    def test_strict_publication_cutoff_order_and_expiry(self):
        day = pd.Timestamp("2010-01-04")
        old = filing("2008-07-01", "2008-03-31")
        a = filing("2009-12-01")
        modified = filing("2009-12-13", tag="modifié")
        same_month = filing("2010-01-01", "2009-09-30")
        items = [modified, same_month, old, a]
        self.assertIs(pr.disclosed(items, day), a)
        self.assertIs(pr.disclosed(items[::-1], day), a)
        self.assertIs(pr.disclosed(items, day, lag=1), old)
        self.assertIs(pr.disclosed([old], day), old)
        self.assertIsNone(pr.disclosed([old], pd.Timestamp("2010-02-01")))
        self.assertIsNone(pr.disclosed([same_month], day))

    def test_stable_ranking_and_no_rescue(self):
        m = panel(n=10)
        d = 232
        f = filing("2009-12-01")
        m.price[d, :] = [150, 150, 149, 148, 147, 146, 145, 200, 190, 180]
        m.price[d - 199 : d - 126, 0] = 900
        m.price[d - 170, 2] = np.nan
        m.member[d, 3] = False
        m.member[:d, 1] = False
        h47 = pr.choose_published(m, d, f, "H47")
        self.assertEqual(h47.active, ())
        self.assertEqual(h47.ranked, (0, 1, 4, 5, 6))
        self.assertEqual(pr.choose_published(m, d, f, "H47", {0}).active, (1,))
        self.assertEqual(
            pr.targets("H47", [h47], "initial")[d],
            {j: 1 / 7 for j in (0, 1, 2, 4, 5, 6)},
        )
        m.price[d - 199 : d - 126, 8] = 900
        h48 = pr.choose_published(m, d, f, "H48")
        self.assertEqual(h48.weights(), {7: 1 / 3, 9: 1 / 3})
        m.price[d + 1 :] = 1
        m.member[d + 1 :] = False
        self.assertEqual(pr.choose_published(m, d, f, "H48"), h48)

    def test_sectors_tie_and_no_positive_fallback(self):
        m = panel(n=9)
        d = 254
        m.price[d - 126, 0] = 10
        m.price[d, :] = [90, 140, 130, 130, 125, 124, 123, 122, 121]
        x = pr.choose_sectors(m, d)
        self.assertEqual(x.ranked[:4], (0, 1, 2, 3))
        self.assertEqual(x.weights(), {1: 1 / 3, 2: 1 / 3})
        m.price[d - 251, 2] = np.nan
        self.assertEqual(pr.choose_sectors(m, d).active, (1, 3))

    def test_residual_windows_and_eligibility(self):
        rng = np.random.default_rng(550)
        index = np.exp(np.cumsum(rng.normal(0, 0.01, 505)))
        a = np.exp(np.cumsum(rng.normal(0.0007, 0.02, (505, 64)), axis=0))
        ok = np.ones_like(a, dtype=bool)
        ok[1, 0] = False
        a[-1, 1] = a[-2, 1] * 0.5
        a[-1, 2] = a[-2, 2] * 2
        a[-2, 3] = np.nan
        a[:, 4] = 1
        order, scores = pr.residual_rank(a, ok, index)
        b = np.diff(np.log(index))
        truth = {}
        for i in range(5, 64):
            r = np.diff(np.log(a[:, i]))
            beta = np.polyfit(b[:252], r[:252], 1)[0]
            series = r[252:-21] - b[252:-21] * beta
            truth[i] = round(series.mean() / series.std(ddof=1), 10)
        self.assertEqual(order, tuple(sorted(truth, key=truth.get, reverse=True)))
        np.testing.assert_allclose(
            scores, [truth[i] for i in order], rtol=0, atol=1e-10
        )
        a[-21:, 5:] *= 1.1
        index[-21:] *= 2
        self.assertEqual(pr.residual_rank(a, ok, index), (order, scores))
        kept = pr.choose_residual(0, order, scores, (order[39], order[40]))
        self.assertIn(order[39], kept.active)
        self.assertNotIn(order[40], kept.active)
        short = pr.choose_residual(0, order[:3], scores[:3])
        self.assertEqual(
            sum(pr.targets("H50", [short], "initial")[0].values()), 0.05 * 3
        )

    def test_exact_residual_ties_excluded_in_any_order(self):
        # Quatre historiques de même moyenne et dispersion. La dernière
        # variation tranche le premier cas. Les deux copies sont éliminées.
        b = np.arange(505) % 2 + 1.0
        a = np.ones((505, 4))
        a[[300, 300, 300, 300], range(4)] = 1.25
        a[483, 0] = 1.125
        a[482:484, 1] = 1.125
        a[481:484, 2:] = 1.125
        ok = np.ones_like(a, dtype=bool)
        for perm in [np.arange(4), np.array([3, 1, 0, 2])]:
            ranked, scores = pr.residual_rank(a[:, perm], ok, b)
            self.assertEqual(list(perm[list(ranked)]), [0, 1])
            self.assertEqual(scores[0], scores[1])


if __name__ == "__main__":
    unittest.main()
