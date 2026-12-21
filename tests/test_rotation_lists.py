"""H46. Listes et choix sur données fictives, sans accès aux historiques du projet."""

import sys
import unittest
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import rotation_lists as rl
from price_lab import MEGACAPS, momentum_top
from universe_data import Universe


def fixture():
    dates = pd.bdate_range("2016-01-04", "2024-12-31").drop(pd.Timestamp("2018-01-01"))
    ids = list(rl.ORIGINAL) + [f"T{i:03d}#0" for i in range(510)]
    columns = pd.Index(ids[::-1], name="security_id")
    rates = np.random.default_rng(42).normal(0.0003, 0.012, (len(dates), len(ids)))
    close = pd.DataFrame(
        80 * np.exp(rates.cumsum(axis=0)), index=dates, columns=columns
    )
    raw = pd.DataFrame(20.0, index=dates, columns=columns)
    volume = pd.DataFrame(
        np.broadcast_to(np.arange(len(ids)) + 2e6, close.shape).copy(),
        index=dates,
        columns=columns,
    )
    data = Universe(
        open=None,
        high=None,
        low=None,
        volume=None,
        close=close,
        raw_close=raw,
        dollar_volume=volume,
        tradable=None,
        traded=None,
        cost_bps=None,
    )
    ends = dates[~dates.to_period("M").duplicated(keep="last")]
    decisions = ends[(ends >= "2017-12") & (ends < "2024-12")]

    def ranks(n):
        table = pd.MultiIndex.from_product(
            [decisions, range(n)], names=["decision", "number"]
        ).to_frame(index=False)
        i = table.number
        table["security_id"] = i.map(dict(enumerate(ids)))
        table["symbol"] = i.map(lambda k: f"OLD{n - k:03d}")
        table["cik"] = i + 100
        table["liquidity"] = (n - i) * 1e8
        table["capitalization"] = (i + 1) * 2e9
        return table.sample(frac=1, random_state=21)

    return data, ranks(50), ranks(168)


class RotationLists(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data, cls.h32, cls.h44 = fixture()
        cls.result = rl.prepare(cls.data, cls.h32, cls.h44)

    def test_contract(self):
        out = self.result
        dates = out["dates"]
        self.assertEqual(len(dates), 85)
        self.assertEqual(
            list(dates[:3]),
            list(pd.to_datetime(["2017-12-29", "2018-01-02", "2018-02-01"])),
        )
        self.assertEqual(dates[-1], pd.Timestamp("2024-12-02"))
        for field in ("score", "ok"):
            self.assertEqual(out[field].shape, (85, self.data.close.shape[1]))
        self.assertEqual(out["ok"].dtype, np.dtype(bool))
        for name, count in (("liquid50", 50), ("sec168", 168), ("broad500", 500)):
            positions = out["pools"][name]
            self.assertEqual(len(np.unique(positions)), count)
            self.assertTrue(self.data.close.columns[positions].is_monotonic_increasing)
        for ranks in out["lists"].values():
            self.assertEqual(ranks.shape, (85, 7))
            self.assertTrue(np.issubdtype(ranks.dtype, np.integer))
            self.assertTrue(all(len(set(row)) == 7 for row in ranks))
            np.testing.assert_array_equal(ranks[0], ranks[1])
        symbols = self.data.close.columns[out["lists"]["original"][0]]
        self.assertEqual(list(symbols), [s + "#0" for s in MEGACAPS])
        np.testing.assert_array_equal(
            out["lists"]["original"], out["lists"]["original"][[0]].repeat(85, axis=0)
        )

    def test_match_h03(self):
        out = self.result
        chosen = rl.winner(out["score"], out["ok"], out["lists"]["original"])
        baseline = momentum_top(rl.ORIGINAL, top=1)(self.data)
        sampled = baseline.loc[
            [pd.Timestamp("2017-12-01"), *out["dates"][1:]]
        ].to_numpy()
        expected = np.where(sampled.sum(axis=1) > 0, sampled.argmax(axis=1), -1)
        np.testing.assert_array_equal(chosen, expected)

    def test_two_distinct_dates(self):
        close = self.data.close.copy()
        code = rl.ORIGINAL[0]
        close.loc["2017-12-29", code] *= 100
        out = rl.prepare(replace(self.data, close=close), self.h32, self.h44)
        j = close.columns.get_loc(code)
        self.assertEqual(out["lists"]["momentum"][0, 0], j)
        np.testing.assert_array_equal(out["score"][0], self.result["score"][0])
        np.testing.assert_array_equal(out["ok"][0], self.result["ok"][0])
        self.assertEqual(
            out["score"][1, j],
            close[code].pct_change(126, fill_method=None).loc["2018-01-02"],
        )

    def test_dynamic_ranks(self):
        h32, h44 = self.h32.copy(), self.h44.copy()
        h32.loc[h32.decision.eq("2018-01-31"), "liquidity"] = 1e10
        h44.loc[h44.decision.eq("2018-01-31"), "capitalization"] = 1e11
        out = rl.prepare(self.data, h32, h44)
        for key, frame, criterion in (
            ("liquidity", h32, "symbol"),
            ("cap", h44, "liquidity"),
        ):
            target = frame[frame.decision.eq("2018-01-31")].sort_values(
                criterion, ascending=key == "liquidity"
            )
            np.testing.assert_array_equal(
                self.data.close.columns[out["lists"][key][2]],
                target.security_id.iloc[:7],
            )
            np.testing.assert_array_equal(
                out["lists"][key][:2], self.result["lists"][key][:2]
            )
            np.testing.assert_array_equal(
                out["lists"][key][3], self.result["lists"][key][3]
            )
        h32 = h32.assign(symbol="OLD")
        out = rl.prepare(self.data, h32, h44)
        self.assertEqual(
            list(self.data.close.columns[out["lists"]["liquidity"][2]]),
            list(rl.ORIGINAL),
        )

    def test_no_future_information(self):
        cutoff = pd.Timestamp("2021-06-01")
        after = self.data.dates > cutoff
        close = self.data.close.copy()
        close.loc[after] *= np.linspace(0.2, 2, close.shape[1])
        close.loc[after, rl.ORIGINAL[0]] = np.nan
        prices = self.data.raw_close.copy()
        volume = self.data.dollar_volume.copy()
        prices.loc[after] = 0
        volume.loc[after] = 0
        h32, h44 = self.h32.copy(), self.h44.copy()
        h32.loc[h32.decision > cutoff, "liquidity"] = h32.number + 1e8
        h44.loc[h44.decision > cutoff, "capitalization"] = 1e12 - h44.number
        alt = rl.prepare(
            replace(self.data, close=close, raw_close=prices, dollar_volume=volume),
            h32,
            h44,
        )
        before = self.result["dates"] <= cutoff
        for key in ("score", "ok"):
            np.testing.assert_array_equal(alt[key][before], self.result[key][before])
        for key in alt["pools"]:
            np.testing.assert_array_equal(alt["pools"][key], self.result["pools"][key])
        for key, ranks in alt["lists"].items():
            np.testing.assert_array_equal(
                ranks[before], self.result["lists"][key][before]
            )
            chosen = rl.winner(alt["score"], alt["ok"], ranks)
            initial = rl.winner(
                self.result["score"], self.result["ok"], self.result["lists"][key]
            )
            np.testing.assert_array_equal(chosen[before], initial[before])
        self.assertFalse(
            np.array_equal(alt["lists"]["cap"][-1], self.result["lists"]["cap"][-1])
        )

    def test_initial_pool_does_not_require_next_open_or_survival(self):
        close = self.data.close.copy()
        code = rl.ORIGINAL[0]
        close.loc["2018-01-02":, code] = np.nan
        absent = rl.prepare(replace(self.data, close=close), self.h32, self.h44)
        j = close.columns.get_loc(code)
        for pool in absent["pools"].values():
            self.assertIn(j, pool)
        self.assertTrue(np.isneginf(absent["score"][1:, j]).all())
        self.assertTrue((absent["lists"]["original"][:, 0] == j).all())
        self.assertTrue((absent["lists"]["liquidity"][:, 0] == j).all())

    def test_raw_filters_and_history(self):
        before = self.data.dates.get_loc("2017-12-29")
        raw, dv, close = (
            self.data.raw_close.copy(),
            self.data.dollar_volume.copy(),
            self.data.close.copy(),
        )
        raw.iloc[before, -1] = 4.99
        dv.iloc[before, -2] = 999999
        close.iloc[before - 199, -3] = np.nan
        close.iloc[before - 200, -4] = np.nan
        raw.iloc[before, -4] = 5
        dv.iloc[before, :40] = 999999
        dv.iloc[before, :21] = 1e6
        dv.iloc[before, 21:29] = 1e6
        data = replace(self.data, raw_close=raw, dollar_volume=dv, close=close)
        eligible = rl._broad_pool(data, before, close.columns)
        self.assertEqual(len(eligible), 500)
        self.assertTrue(set(eligible).isdisjoint({514, 515, 516}))
        self.assertIn(513, eligible)
        self.assertTrue((dv.iloc[before, eligible] >= 1e6).all())
        self.assertTrue((dv.iloc[before, eligible] == 1e6).any())

    def test_missing_price_and_no_fallback(self):
        close = pd.DataFrame(10.0, index=range(200), columns=range(7))
        close.iloc[-1] = [40.0, 20.0, 10.0, 11.0, 12.0, 13.0, 30.0]
        close.iloc[0, 0] = np.nan
        close.iloc[-127, 6] = np.nan
        close.iloc[-1, 5] = np.nan
        score, ok = rl._signals(close, np.array([199]))
        self.assertEqual(score[0, 0], 3)
        self.assertFalse(ok[0, 0])
        self.assertTrue(ok[0, 1])
        self.assertFalse(ok[0, 2])
        self.assertTrue(np.isneginf(score[0, 5:]).all())
        ranks = np.arange(7)[None, :]
        self.assertEqual(rl.winner(score, ok, ranks)[0], -1)
        score[0, 1] = score[0, 0]
        self.assertEqual(rl.winner(score, ok, ranks)[0], -1)
        self.assertEqual(rl.winner(score, ok, ranks[:, ::-1])[0], 1)

    def test_invalid_archive(self):
        with self.assertRaises(ValueError):
            rl.prepare(self.data, self.h32.iloc[1:], self.h44)
        with self.assertRaises(ValueError):
            rl.prepare(self.data, self.h32, self.h44.assign(security_id="absent"))
        with self.assertRaises(ValueError):
            rl.prepare(self.data, self.h32.assign(cik=1), self.h44)


if __name__ == "__main__":
    unittest.main()
