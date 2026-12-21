"""Contrôles du classement, du calendrier historique et de l'autofinancement sur séries artificielles."""

import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "reports"))
from run_historical_members import aggregate, hm, study


def market(n=800):
    dates = pd.bdate_range("1970-01-01", periods=n)
    rng = np.random.default_rng(42)
    price = 100 * np.exp(rng.normal(0, 0.01, (n, 25)).cumsum(axis=0))
    return hm.Tape(
        dates,
        pd.Index(range(25)),
        np.ones_like(price, bool),
        price,
        np.ones_like(price, bool),
    )


class Members(unittest.TestCase):
    def test_intervals(self):
        dates = pd.bdate_range("1980-01-01", periods=5)
        periods = pd.DataFrame({"start": [dates[1]], "end": [dates[4]], "ticker": "A"})
        data = pd.DataFrame(
            {
                "date": dates,
                "ticker": "A",
                "source": ["ok", "ok", "carried-patch", "ok", "ok"],
                "adj_close": [1, 2, 2, 4, 5],
            }
        )
        tape = hm.tape(dates, periods, data)
        np.testing.assert_array_equal(
            tape.member[:, 0], [False, True, True, True, False]
        )
        np.testing.assert_array_equal(tape.valid[:, 0], [True, True, False, True, True])
        np.testing.assert_allclose(hm.marked_growth(tape)[:, 0], [1, 2, 1, 2, 1.25])

    def test_rank(self):
        m = market()
        rank = hm.rank(m, 400)
        manual = np.diff(np.log(m.price[275:401]), axis=0)
        np.testing.assert_array_equal(
            rank, np.argsort(-manual.mean(axis=0) / manual.std(axis=0))
        )
        m.price[:, :] *= np.arange(1, 26)
        np.testing.assert_array_equal(rank, hm.rank(m, 400))
        m.member[149, 0] = False
        m.valid[400, 1] = False
        m.price[399, 2] *= 10
        self.assertEqual(set(hm.rank(m, 400)), set(range(3, 25)))

    def test_future_and_fixing(self):
        m = market()
        old = hm.schedule(m, 260, 780)
        cutoff = sorted(old)[9]
        m.price[cutoff:] *= np.arange(1, 26)
        m.member[cutoff:, 0] = False
        alt = hm.schedule(m, 260, 780)
        for day in old:
            if day <= cutoff:
                for key in old[day]:
                    np.testing.assert_array_equal(alt[day][key], old[day][key])

    def test_tied_without_looking_at_names(self):
        m = market()
        m.price[:, 0] = m.price[:, 1]
        chosen = hm.rank(m, 400)
        self.assertEqual(set(chosen), set(range(2, 25)))

    def test_buffer(self):
        signal = hm.plans(np.arange(11), [4, 5, 7])
        self.assertEqual(signal["H40"].tolist(), [0, 1, 2])
        self.assertEqual(signal["H41"].tolist(), [4, 0, 1])
        self.assertEqual(hm.plans(np.arange(10), [1, 2])["H41"].tolist(), [1, 2])


class Financing(unittest.TestCase):
    def test_trade(self):
        p = np.array([40.0, 40.0, 20.0, 0.0])
        cash, fees, turn = hm.rebalance(
            p, 10.0, np.array([True, True, False, True]), np.array([0, 3]), 0.005
        )
        self.assertAlmostEqual(p[2], 20)
        self.assertAlmostEqual(p[0], p[3])
        self.assertEqual(p[1], 0)
        self.assertAlmostEqual(110, p.sum() + cash + fees)
        self.assertAlmostEqual(fees, turn * 0.005)
        self.assertAlmostEqual(turn, np.abs(p - [40, 40, 20, 0]).sum())

    def test_missing_buy(self):
        p = np.zeros(2)
        cash, fees, _ = hm.rebalance(
            p, 100.0, np.array([True, False]), np.array([0, 1]), 0.01
        )
        self.assertAlmostEqual(p[0], cash)
        self.assertAlmostEqual(cash + p.sum() + fees, 100)

    def test_suspension_then_exit(self):
        m = market()
        m.member[12:, 0] = False
        m.price[10, 0] = 100.0
        m.price[11:13, 0] = np.nan
        m.valid[11:13, 0] = False
        events = {10: {"initial": np.array([0])}}
        path, events = hm.simulate(
            m, hm.marked_growth(m), events, 10, 20, "initial", 1, 0.10
        )
        self.assertAlmostEqual(path.nav.iloc[-1], 1e4 * 0.9 * 0.995 / 1.005)
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["date"], m.dates[12])
        self.assertAlmostEqual(path.cash.iloc[1], 0)
        self.assertAlmostEqual(path.cash.iloc[2], path.nav.iloc[2])

    def test_known_exit(self):
        m = market()
        m.member[12:, 0] = False
        events = {10: {"initial": np.array([0])}}
        path, _ = hm.simulate(
            m, hm.marked_growth(m), events, 10, 20, "initial", 1, 0.10
        )
        self.assertAlmostEqual(
            path.nav.iloc[-1], 1e4 * m.price[12, 0] / m.price[10, 0] * 0.995 / 1.005
        )

    def test_year(self):
        frame = pd.DataFrame(
            {"net": [-0.1, 0.1, 0.2]},
            index=pd.to_datetime(["1970-12-31", "1971-01-04", "1972-01-04"]),
        )
        np.testing.assert_allclose(aggregate(frame), [-0.01, 0.2])

    def test_whole_pipeline(self):
        dates = pd.bdate_range("1970-01-01", "2015-12-31")
        m = market(len(dates))
        factors = pd.DataFrame(
            {"Mkt-RF": np.sin(np.arange(len(dates))) * 0.001, "RF": 0.00001},
            index=dates,
        )
        sp = pd.Series(0.05, index=range(1971, 2016))
        results = study(m, factors, sp)
        self.assertEqual(len(results["annual"]), 45)
        self.assertEqual(len(results["counts"]), 540)
        self.assertEqual(len(results["paired"]), 5)
        self.assertAlmostEqual(
            1e4 * (1.05**45),
            results["metrics"].query("period=='full' and rule=='sp500'").final.item(),
        )


if __name__ == "__main__":
    unittest.main()
