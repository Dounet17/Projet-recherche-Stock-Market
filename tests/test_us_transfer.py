"""Contrôles H45 sur données entièrement artificielles."""

import io
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "reports"))
import download_us_transfer as download
import run_us_transfer as us


def sources():
    df = pd.MultiIndex.from_product(
        [us.MONTHS.astype(str), us.cs.BASKETS], names=["month", "basket"]
    ).to_frame(index=False)
    df["name"] = df.basket.str.rsplit("_", n=1).str[0]
    df["pf"] = df.basket.str[-1].astype(int)
    data = df.assign(location="usa", n=20, ret=np.where(df.pf == 3, 0.006, -0.003))
    rates = pd.DataFrame({"month": us.MONTHS.astype(str), "RF_percent": 0.15})
    sp = pd.DataFrame({"year": us.YEARS, "sp_percent": 3.5})
    return data, rates, sp


class TransferTests(unittest.TestCase):
    def test_extract_us_only(self):
        periods = pd.period_range("1950-12", "1991-01", freq="M")
        series = pd.DataFrame(
            {
                "date": periods.to_timestamp("M").date,
                "freq": "monthly",
                "location": "usa",
                "name": "mkt",
                "weighting": "vw",
                "n_stocks": 1000,
                "ret": 0.01,
            }
        )
        result = download.us_portfolio(series.to_parquet(index=False), "mkt")
        self.assertEqual(len(result), 480)
        self.assertEqual(result.month.iloc[0], "1951-01")
        self.assertEqual(result.month.iloc[-1], "1990-12")
        with self.assertRaises(ValueError):
            download.us_portfolio(
                series.assign(weighting="vw_cap").to_parquet(index=False), "mkt"
            )
        with self.assertRaises(ValueError):
            download.us_portfolio(series.drop(index=2).to_parquet(index=False), "mkt")

    def test_extract_rf(self):
        body = b"\n ,Mkt-RF,SMB,HML,RF\n195012,1,1,1,1\n" + b"".join(
            f"{d.strftime('%Y%m')},1,2,3, 0.25\n".encode() for d in us.MONTHS
        )
        out = download.parse_rf(io.BytesIO(body + b"199101,stop\n"))
        self.assertEqual(len(out), 480)
        self.assertEqual(out.RF_percent.iloc[-1], "0.25")
        with self.assertRaises(ValueError):
            download.parse_rf(io.BytesIO(body.replace(b"195202", b"195203")))

    def test_extract_index(self):
        page = (
            "<table><tr><td>Year</td><td>S&amp;P 500 (includes dividends)</td></tr>"
            + "".join(
                f"<tr><td>{y}</td><td>{y - 1952}%</td></tr>" for y in range(1950, 1992)
            )
            + "</table>"
        )
        out = download.parse_sp(page.encode())
        self.assertEqual(len(out), 40)
        self.assertEqual(out.sp_percent.iloc[0], "-1")
        with self.assertRaises(ValueError):
            download.parse_sp(page.replace("includes dividends", "price").encode())

    def test_units_and_alignment(self):
        panel, sp = us.prepare(*sources())
        np.testing.assert_allclose(panel.ret_12_1_3, 0.0075)
        np.testing.assert_allclose(panel.mkt_0, -0.0015)
        np.testing.assert_allclose(sp, 0.035)
        self.assertEqual(list(panel.columns), us.cs.BASKETS)

    def test_invalid_inputs(self):
        data, rates, sp = sources()
        for bad in (
            data.iloc[1:],
            pd.concat([data, data.iloc[:1]]),
            data.assign(location="fra"),
            data.assign(ret=np.nan),
            data.assign(n=0),
            data.assign(ret=-2.0),
        ):
            with self.assertRaises(ValueError):
                us.prepare(bad, rates, sp)
        with self.assertRaises(ValueError):
            us.prepare(data, rates.assign(RF_percent=-99.99), sp)
        with self.assertRaises(ValueError):
            us.prepare(data, rates.iloc[::-1], sp)
        with self.assertRaises(ValueError):
            us.prepare(data, rates, sp.assign(year=us.YEARS + 1))

    def test_annual_calendar(self):
        panel, sp = us.prepare(*sources())
        with self.assertRaises(ValueError):
            us.annual_accounts(panel.iloc[1:], sp)
        with self.assertRaises(ValueError):
            us.annual_accounts(panel, sp.iloc[1:])
        out = us.study(panel, sp, draws=199)
        self.assertEqual(list(out["annual"].columns), ["year", *us.ACCOUNTS])
        self.assertEqual(len(out["monthly"]), 480)
        self.assertNotIn("sp500", out["monthly"].columns)
        annual = out["annual"].set_index("year")
        np.testing.assert_allclose(annual.sp500, 10000 * 1.035 ** np.arange(1, 41))
        month = out["monthly"].set_index("month")
        np.testing.assert_allclose(annual.drop(columns="sp500"), month.iloc[11::12])
        self.assertEqual(len(out["tests"]), 9)

    def test_windows_and_fees(self):
        panel, sp = us.prepare(*sources())
        out = us.study(panel, sp, draws=99)
        for row in out["capital"].itertuples():
            rate = 0.001 * row.scale
            n = 12 * (row.end - row.start + 1)
            self.assertAlmostEqual(
                row.market,
                10000 * (1 - 0.0015) ** n * (1 - rate) / (1 + rate),
                places=6,
            )
            self.assertAlmostEqual(row.sp500, 10000 * 1.035 ** (n // 12), places=6)
            mom = (1 - 0.01 * row.scale) ** (n // 12)
            acct = (1 - 0.005 * row.scale) ** (n // 12)
            target = 10000 * (1 - rate) / (1 + rate) * 1.0075**n * (mom + acct) / 2
            self.assertAlmostEqual(row.hold, target, places=6)

    def test_future_and_resets(self):
        panel, sp = us.prepare(*sources())
        a = us.study(panel, sp, draws=99)
        panel.loc["1971-01":] += 0.002
        sp.loc[1971:] -= 0.02
        b = us.study(panel, sp, draws=99)
        pd.testing.assert_frame_equal(a["monthly"].iloc[:240], b["monthly"].iloc[:240])
        pd.testing.assert_frame_equal(a["annual"].iloc[:20], b["annual"].iloc[:20])
        first = b["capital"].query("window=='first'").iloc[0]
        self.assertAlmostEqual(first.H45, b["annual"].H45.iloc[19] * 0.999, places=6)
        panel.loc[:"1970-12"] += 0.001
        sp.loc[:1970] += 0.01
        c = us.study(panel, sp, draws=99)
        pd.testing.assert_frame_equal(
            b["capital"].query("window=='second'"),
            c["capital"].query("window=='second'"),
        )

    def test_explicit_block_sums(self):
        rng = np.random.default_rng(132)
        changes = rng.normal(0.03, 0.08, size=(40, 5))
        balances = pd.DataFrame(
            10000 * np.exp(changes.cumsum(axis=0)), columns=us.ACCOUNTS, index=us.YEARS
        )
        x = changes[:, [0]] - changes[:, [1, 2, 4]]
        for k in (1, 2, 4):
            actual = us.paired_years(balances, k, draws=1041)
            anchors = np.random.default_rng(4545).integers(0, 40, size=(1041, 40 // k))
            sums = np.array([sum(x[(i + j) % 40] for j in range(k)) for i in range(40)])
            trials = sums[anchors].sum(axis=1) / 40
            p = (1 + (trials >= 2 * x.mean(axis=0)).sum(axis=0)) / 1042
            self.assertEqual(list(actual.ref), ["market", "neutral", "sp500"])
            np.testing.assert_allclose(
                actual.log_gap_annual, x.mean(axis=0), atol=1e-14
            )
            np.testing.assert_allclose(actual.p, p, atol=1e-14)
            np.testing.assert_allclose(
                actual[["low_95", "high_95"]],
                np.quantile(trials, [0.025, 0.975], axis=0).T,
                atol=1e-14,
            )

    def test_gates(self):
        cap = pd.DataFrame(list(us.CASES), columns=["window", "scale"]).assign(
            H45=101, market=99, neutral=98, sp500=100, hold=150
        )
        tests = pd.DataFrame({"ref": us.REFS, "block": 2, "p": [0.002, 0.003, 0.00356]})
        result = us.decision(cap, tests).iloc[0]
        self.assertEqual(result.status, "reussie")
        self.assertAlmostEqual(result.bonferroni14, 0.00356 * 14)
        self.assertEqual(
            us.decision(cap, tests.assign(p=0.00358)).status.item(), "nulle"
        )
        for i in cap.index:
            for ref in us.REFS:
                tied = cap.copy()
                tied.loc[i, ref] = 101
                self.assertEqual(
                    us.decision(tied, tests).status.item(),
                    "echec" if i == 0 else "nulle",
                )
        with self.assertRaises(ValueError):
            us.decision(cap, tests.iloc[1:])
        with self.assertRaises(ValueError):
            us.decision(cap.iloc[:-1], tests)


if __name__ == "__main__":
    unittest.main()
