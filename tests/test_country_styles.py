"""H42. Contrôles sur des trajectoires entièrement artificielles."""

import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "reports"))
import run_country_styles as runner
from run_country_styles import cs


def panel():
    return pd.DataFrame(0.0, index=cs.CALENDAR, columns=cs.BASKETS)


def metadata():
    frame = pd.MultiIndex.from_product(
        [cs.CORE + cs.OTHERS, cs.CALENDAR, cs.BASKETS],
        names=["location", "month", "basket"],
    ).to_frame(index=False)
    frame["name"] = frame.basket.str.rsplit("_", n=1).str[0]
    frame["pf"] = frame.basket.str[-1].astype(int)
    return frame.assign(n=10, ret=0.03), pd.Series(0.001, index=cs.CALENDAR)


class CountryStyles(unittest.TestCase):
    def test_exact_fees_market_and_hold(self):
        p = panel().iloc[:12]
        out = cs.simulate(p, 1).iloc[-1]
        baseline = 10000 * 0.999 / 1.001
        self.assertAlmostEqual(out.market, baseline)
        self.assertAlmostEqual(out.hold, baseline * (0.99 + 0.995) / 2)
        self.assertAlmostEqual(out.neutral, out.hold)
        self.assertLess(out.H42, out.hold)

    def test_baskets(self):
        p = panel().iloc[:2]
        p.iloc[0, 2] = 0.2
        p.iloc[1, 5] = 0.4
        p.iloc[1, 8] = 0.4
        p.iloc[1, 9] = -0.1
        a = cs.simulate(p, 0)
        np.testing.assert_allclose(a.H42, [11000, 13200])
        np.testing.assert_allclose(a.hold, [11000, 13000])
        np.testing.assert_allclose(a.market, [10000, 9000])
        self.assertAlmostEqual(a.neutral.iloc[-1], 11000)

    def test_one_runaway_basket(self):
        p = panel()
        p["ret_12_1_3"] = 0.01
        last = cs.simulate(p, 1).iloc[-1]
        self.assertGreater(last.neutral, last.H42)
        self.assertGreater(last.hold, last.neutral)

    def test_future(self):
        p = panel()
        a = cs.simulate(p, 1)
        p.iloc[38:] = np.random.default_rng(42).uniform(-0.3, 0.3, (370, 10))
        pd.testing.assert_frame_equal(cs.simulate(p, 1).iloc[:38], a.iloc[:38])

    def test_excess_returns(self):
        frame, rf = metadata()
        p = cs.build_panels(frame.iloc[::-1], rf)
        for df in p.values():
            self.assertListEqual(list(df), cs.BASKETS)
            np.testing.assert_allclose(df, 0.031)

    def test_bad_coverage(self):
        frame, rf = metadata()
        for x in (
            frame.iloc[1:],
            pd.concat([frame, frame.iloc[:1]]),
            frame.assign(ret=np.nan),
        ):
            with self.assertRaises(ValueError):
                cs.build_panels(x, rf)

    def test_gap(self):
        p = panel().iloc[[1, 2, 4, 5, 6, 9, 10, 11]]
        pd.testing.assert_frame_equal(cs.longest(p), p.iloc[2:5])
        with self.assertRaises(ValueError):
            cs.simulate(p, 1)

    def test_stacked_wealth(self):
        p = panel()
        p["ret_12_1_3"] = 0.01
        p["mkt_0"] = 0.02
        paths = cs.simulate(p, 1)
        np.testing.assert_allclose(
            cs.log_spreads(paths).sum(axis=0),
            np.log(paths.H42.iloc[-1] / paths[cs.REFS].iloc[-1]),
        )

    def test_aggregation_and_threshold(self):
        data = {c: panel() for c in cs.CORE + cs.OTHERS}
        for i, c in enumerate(cs.CORE):
            data[c][["ret_12_1_3", "ope_be_3", "be_me_3"]] = 0.01 + i * 0.0001
        data["nzl"] = data["nzl"].iloc[30:]
        out = runner.study(data, draws=249)
        m = out["monthly"]
        sub = m[m.country.isin(cs.CORE)]
        group = m.query("country=='group'").set_index("month")
        pd.testing.assert_frame_equal(
            group[cs.ACCOUNTS], sub.groupby("month")[cs.ACCOUNTS].mean()
        )
        self.assertEqual(out["decision"].status.item(), "reussie")
        self.assertEqual(out["decision"].wins.item(), 18)
        self.assertEqual(out["decision"].bonferroni11.item(), 0.044)
        d = out["capital"]
        self.assertEqual(
            cs.decision(d, out["tests"].assign(p=0.005)).status.item(), "nulle"
        )
        self.assertEqual(
            cs.decision(d.assign(H42=1), out["tests"]).status.item(), "echec"
        )
        self.assertEqual(len(out["leave_one_out"]), 18)
        self.assertEqual(d[d.country == "nzl"].months.item(), 378)

    def test_misalignment(self):
        paths = {c: panel() for c in cs.CORE}
        paths["aus"] = paths["aus"].iloc[1:]
        with self.assertRaises(ValueError):
            cs.tests(paths, draws=3)


if __name__ == "__main__":
    unittest.main()
