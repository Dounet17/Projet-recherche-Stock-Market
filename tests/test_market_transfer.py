"""H43. Cohortes et liquidation sur séries synthétiques uniquement."""

import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "reports"))
import run_market_transfer as transfer


def sources():
    frame = pd.MultiIndex.from_product(
        [transfer.ID_LIST, transfer.ALL, transfer.cs.BASKETS],
        names=["location", "month", "basket"],
    ).to_frame(index=False)
    frame["name"] = frame.basket.str.rsplit("_", n=1).str[0]
    frame["pf"] = frame.basket.str[-1].astype(int)
    frame = frame.loc[
        ~(
            (frame.location.isin(["qat", "bra"]) & (frame.month < "2004-10"))
            | ((frame.location == "rus") & (frame.month > "2022-07"))
        )
    ].copy()
    frame["ret"] = np.where(frame.pf == 3, 0.01, 0)
    return frame.assign(n=10), pd.Series(0.0, index=transfer.DATES)


def prepare():
    data, rf = sources()
    return transfer.prepare(data, rf, transfer.ID_LIST)


class MarketTransfer(unittest.TestCase):
    def test_calendar(self):
        panels, coverage = prepare()
        self.assertEqual(coverage.primary.sum(), 16)
        self.assertEqual(coverage.prior.sum(), 15)
        self.assertEqual(len(panels["rus"]), 211)
        self.assertEqual(str(panels["rus"].index[-1]), "2022-07")
        self.assertFalse(
            set(transfer.ID_LIST) & set(transfer.cs.CORE + transfer.cs.OTHERS)
        )

    def test_reject(self):
        frame, rf = sources()
        for bad in (
            frame[~((frame.location == "bra") & (frame.month == "2005-01"))],
            frame.assign(location="usa"),
            frame.assign(ret=np.nan),
            pd.concat([frame, frame.iloc[:1]]),
        ):
            with self.assertRaises(ValueError):
                transfer.prepare(bad, rf, transfer.ID_LIST)

    def test_future_and_2004(self):
        frame, rf = sources()
        p1, _ = transfer.prepare(frame, rf, transfer.ID_LIST)
        frame.loc[(frame.month < "2005-01") | (frame.month >= "2012-01"), "ret"] = 0.5
        p2, _ = transfer.prepare(frame, rf, transfer.ID_LIST)
        for c in transfer.ID_LIST:
            a, b = [transfer.cs.simulate(p[c], 1) for p in (p1, p2)]
            pd.testing.assert_frame_equal(a.loc[:"2011-12"], b.loc[:"2011-12"])

    def test_attrition(self):
        data = {
            c: pd.DataFrame(12000.0, index=transfer.DATES, columns=transfer.cs.ACCOUNTS)
            for c in transfer.PRIOR
        }
        data["rus"] = pd.DataFrame(
            6000.0, index=transfer.RUSSIA, columns=transfer.cs.ACCOUNTS
        )
        out = transfer.prior_accounts(data)
        np.testing.assert_allclose(out["prior_cash"], 11600.0)
        np.testing.assert_allclose(out["prior_loss"].iloc[:210], 11600.0)
        np.testing.assert_allclose(out["prior_loss"].iloc[210], 11200 + 400 / 0.999)
        np.testing.assert_allclose(data["rus"].iloc[-1], 6000.0)
        np.testing.assert_allclose(out["prior_loss"].iloc[211:], 11200.0)
        with self.assertRaises(ValueError):
            transfer.prior_accounts({**data, "rus": data["rus"].iloc[:-1]})

    def test_study_and_gates(self):
        panels, _ = prepare()
        out = transfer.study(panels, draws=499)
        cap = out["capital"]
        tests = out["tests"]
        verdict = out["decision"].iloc[0]
        self.assertEqual(verdict.status, "reussie")
        self.assertEqual(verdict.wins, 16)
        self.assertAlmostEqual(verdict.bonferroni13, 0.026)
        self.assertEqual(len(out["leave_one_out"]), 16)
        self.assertEqual(
            transfer.decision(cap, tests.assign(p=0.004)).status.item(), "nulle"
        )
        self.assertEqual(
            transfer.decision(cap.assign(H43=1), tests).status.item(), "echec"
        )
        for code in ("prior_cash", "prior_loss"):
            stressed = cap.copy()
            stressed.loc[stressed.country == code, "H43"] = 1
            self.assertEqual(transfer.decision(stressed, tests).status.item(), "nulle")
        stressed = cap.copy()
        stressed.loc[stressed.country.isin(transfer.CORE[:6]), "H43"] = 1
        self.assertEqual(transfer.decision(stressed, tests).status.item(), "nulle")
        test = out["monthly"].query("country=='group'")
        self.assertEqual(len(test), 240)
        np.testing.assert_allclose(
            test[transfer.NAMES].iloc[-1].to_numpy(dtype=float),
            out["leave_one_out"].iloc[0][transfer.NAMES].to_numpy(dtype=float),
        )


if __name__ == "__main__":
    unittest.main()
