"""Contrôles des classements et de l'inférence sur des données artificielles."""

import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "reports")]
from run_public_rotation import CODES, SCENARIOS, TERMS, classify

from public_account import Scenario, account
from public_inputs import identifier
from public_rules import (
    Filing,
    Market,
    choose_published,
    choose_residual,
    contemporaneous_symbol,
    disclosed,
    plan,
    residual_rank,
    targets,
)
from public_statistics import bootstrap, holm


def fixture(n=50):
    rng = np.random.default_rng(42)
    days = pd.bdate_range("2000-01-03", "2005-12-30")
    series = 100 * np.exp(np.cumsum(rng.normal(0.0003, 0.012, (len(days), n)), axis=0))
    sp = 1000 * np.exp(np.cumsum(rng.normal(0.0002, 0.009, len(days))))
    market = Market(
        days,
        tuple(f"X{i:02}" for i in range(n)),
        series,
        np.ones_like(series, bool),
        sp,
    )
    docs = []
    for year in range(2001, 2006):
        keys = tuple(range(year - 2001, 10 + year - 2001))
        docs.append(
            Filing(
                pd.Timestamp(year, 9, 30),
                pd.Timestamp(year, 11, 30),
                str(year),
                keys,
                tuple(market.names[i] for i in keys),
                "local",
            )
        )
    return market, tuple(docs)


class Signals(unittest.TestCase):
    def test_date_of_disclosure(self):
        _, docs = fixture()
        self.assertIsNone(disclosed(docs, pd.Timestamp("2001-11-30")))
        self.assertEqual(disclosed(docs, pd.Timestamp("2001-12-03")), docs[0])
        self.assertEqual(disclosed(docs, pd.Timestamp("2002-12-04"), 1), docs[0])
        self.assertIsNone(disclosed(docs[:1], pd.Timestamp("2003-06-02")))
        amend = Filing(docs[0].as_of, pd.Timestamp("2001-12-01"), "amend", (), (), "")
        self.assertEqual(disclosed((amend, *docs), pd.Timestamp("2002-02-01")), docs[0])

    def test_identities(self):
        self.assertNotEqual(
            identifier("T", pd.Timestamp("1995-10-01")),
            identifier("T", pd.Timestamp("2015-10-01")),
        )
        self.assertEqual(identifier("GOOG", pd.Timestamp("2014-03-31")), "GOOGL")
        self.assertEqual(identifier("GOOG", pd.Timestamp("2014-04-04")), "GOOG")
        self.assertEqual(
            contemporaneous_symbol("META", pd.Timestamp("2018-01-02")), "FB"
        )

        self.assertEqual(contemporaneous_symbol("T", pd.Timestamp("2005-11-30")), "SBC")
        self.assertEqual(contemporaneous_symbol("T", pd.Timestamp("2005-12-01")), "T")

    def test_weights_and_filter_sequence(self):
        m, docs = fixture()
        i = m.days.get_loc(pd.Timestamp("2002-01-03"))
        m.price[:] = 100.0
        # Le meilleur rapport est sur X00 mais la tendance ne le confirme pas.
        m.price[i - 126 : i, 0] = 220
        m.price[i - 126, 0] = 45
        m.price[i - 126, 1:4] = [70, 80, 85]
        m.price[i - 126, 7] = 10
        a = choose_published(m, i, docs[0], "H47")
        self.assertEqual(a.ranked[0], 0)
        self.assertEqual(a.active, ())
        b = choose_published(m, i, docs[0], "H48")
        self.assertEqual(b.ranked[:3], (7, 0, 1))
        self.assertEqual(b.weights(), {7: 1 / 3, 1: 1 / 3})
        m.price[i - 165, 0] = np.nan
        c = choose_published(m, i, docs[0], "H47", exclude={1})
        self.assertEqual(c.active, (2,))
        m.member[i, 2] = False
        d = choose_published(m, i, docs[0], "H47", exclude={1})
        self.assertEqual(d.active, (3,))
        self.assertNotIn(7, d.eligible)
        self.assertAlmostEqual(sum(targets("H47", [d], "initial")[i].values()), 5 / 7)

    def test_equivalent_and_future(self):
        m, docs = fixture()
        cut = m.days.get_loc("2004-07-14")
        changed = m.price.copy()
        changed[cut + 1 :] = changed[cut + 1 :, ::-1] * 4
        membership = m.member.copy()
        membership[cut + 1 :] = False
        sp = m.sp.copy()
        sp[cut + 1 :] *= 0.2
        future = Market(m.days, m.names, changed, membership, sp)
        scaled = Market(m.days, m.names, m.price * np.arange(1, 51), m.member, m.sp * 2)
        for code in CODES:
            a = plan(code, m, 2003, 2005, docs)
            b = plan(code, future, 2003, 2005, docs[:-2])
            c = plan(code, scaled, 2003, 2005, docs)
            for x, y, z in zip(a, b, c, strict=True):
                if x.decision <= cut:
                    self.assertEqual(x, y)
                self.assertEqual(x.ranked, z.ranked)
                self.assertEqual(x.active, z.active)
            left = account(m, targets(code, a), 2003, 2005)
            right = account(future, targets(code, b), 2003, 2005)
            stop = left.days.get_loc("2004-07-14") + 1
            np.testing.assert_allclose(
                left.equity[:stop], right.equity[:stop], atol=1e-8, rtol=0
            )

    def test_residual_formula_and_ties(self):
        m, _ = fixture()
        s = m.price[:505].copy()
        idx = m.sp[:505].copy()
        member = m.member[:505].copy()
        s[:, 0] = s[:, 1]
        member[45, 8] = False
        s[-10, 9] *= 5
        keys, scores = residual_rank(s, member, idx)
        self.assertFalse(set(keys) & {0, 1, 8, 9})
        self.assertEqual(len(keys), 46)
        for j, score in zip(keys, scores, strict=True):
            x = np.diff(np.log(idx))
            y = np.diff(np.log(s[:, j]))
            beta = np.polyfit(x[:252], y[:252], 1)[0]
            vals = y[252:483] - beta * x[252:483]
            self.assertAlmostEqual(score, vals.mean() / np.std(vals, ddof=1), places=9)
        s[-10:, 5] *= 1.05
        self.assertEqual(residual_rank(s, member, idx), (keys, scores))
        current = choose_residual(0, tuple(range(50)), tuple(range(50)), (24, 39, 40))
        self.assertEqual(current.active, (24, 39, *range(18)))

    def test_incomplete_purchases(self):
        m, _ = fixture()
        i = m.signals(2003, 2003)[0]
        m.price[i + 1, 2] = np.nan
        calc = account(m, {i: {2: 1}}, 2003, 2003)
        self.assertEqual(calc.blocked, 1)
        self.assertEqual(calc.orders, 0)
        self.assertEqual(calc.equity[-1], 10000)
        with self.assertRaises(ValueError):
            account(m, {i: {1: 0.6, 2: 0.5}}, 2003, 2003)
        with self.assertRaises(ValueError):
            Scenario(delay=0)


class Tests(unittest.TestCase):
    def test_block_bootstrap(self):
        delta = np.random.default_rng(2).normal(0.001, 0.08, 252)
        rng = np.random.default_rng(4750)
        bank = []
        for _ in range(1050):
            starts = rng.integers(252, size=11)
            sample = np.concatenate(
                [np.take(delta, range(i, i + 24), mode="wrap") for i in starts]
            )
            bank.append(sample[:252].mean())
        expected = (1 + np.sum(np.array(bank) >= delta.mean() * 2)) / 1051
        check = bootstrap(delta, 24, 1050)
        self.assertEqual(check["p"], expected)
        np.testing.assert_allclose(
            [check["lower"], check["upper"]], np.quantile(bank, [0.025, 0.975]) * 12
        )
        np.testing.assert_allclose(
            holm([0.019, 0.005, 0.021, 0.5]), [0.057, 0.02, 0.057, 0.5]
        )

    def test_verdict(self):
        rows = []
        for k in CODES:
            for period in TERMS:
                for key in SCENARIOS:
                    good = (k, period, key) not in [
                        ("H47", "historical", "base"),
                        ("H48", "historical", "delay"),
                    ]
                    rows.append([k, period, key, 11000 if good else 9900, 10000])
        accounts = pd.DataFrame(
            rows, columns=["code", "period", "case", "net", "index"]
        )
        stats = pd.DataFrame(
            {
                "code": CODES,
                "block": 12,
                "p": [0.003, 0.003, 0.035, 0.01],
                "holm4": [0.012, 0.012, 0.07, 0.02],
            }
        )
        self.assertEqual(
            list(classify(accounts, stats).status),
            ["echec", "nulle", "nulle", "reussie"],
        )


if __name__ == "__main__":
    unittest.main()
