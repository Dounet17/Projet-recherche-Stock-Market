"""Petits marchés fictifs. Aucun accès aux cours ou aux fichiers de résultats."""

import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "reports"))
import extend_h51 as run

from retail import Tape
from retail_inputs import publications


def specimen():
    history = pd.bdate_range(end="2024-12-31", periods=220)
    sample = pd.bdate_range("2025-01-02", "2026-10-30")
    sample = sample[np.linspace(0, len(sample) - 1, 459, dtype=int)]
    last = pd.bdate_range("2026-11-02", "2026-11-30").drop(pd.Timestamp("2026-11-26"))
    days = history.append(sample).append(last)
    names = (*tuple("ABCDEFG"), "SPY", "")
    size = (len(days), len(names))
    marks = np.full(size, 1_000_000, dtype=np.int64)
    marks[:, 0] += np.arange(len(days)) * 500
    marks[:, -1] = 0
    tape = Tape(
        days,
        names,
        marks,
        marks.copy(),
        np.full(size, 10_000),
        np.ones(size, dtype=int),
        np.zeros(size, dtype=int),
        np.ones(size, dtype=bool),
    )
    idx = np.flatnonzero(
        (days.year >= 2025) & ~days.to_period("M").duplicated()
    ).tolist()
    docs = {
        i: (
            SimpleNamespace(
                as_of=days[i] - pd.Timedelta(days=120),
                filed=days[i] - pd.Timedelta(days=60),
                accession=str(i),
            ),
            names[:7],
        )
        for i in idx
    }
    return tape, docs, 1000 + np.arange(len(days), dtype=float)


class Tests(unittest.TestCase):
    def setUp(self):
        self.t, self.docs, self.sp = specimen()
        self.a, self.z = min(self.docs), max(self.docs)

    def test_jan_and_november_start_from_cash(self):
        results = run.compute(self.t, self.docs, self.sp)
        self.assertEqual(len(results["monthly.csv"]), 48)
        self.assertEqual(len(results["decisions.csv"]), 23)
        self.assertEqual(tuple(results), run.JOURNALS)
        self.assertEqual(results["accounts.csv"].days.to_list(), [479, 479, 20, 20])
        self.assertEqual(results["accounts.csv"].orders.to_list(), [2] * 4)
        for k, frame in results["daily.csv.gz"].groupby(["window", "case"]):
            self.assertEqual(frame.net.iloc[0], 1_000_000)
            self.assertEqual(frame.shares.iloc[:2].tolist(), [0, 0])
            self.assertEqual(frame.benchmark.iloc[0], 10_000)
            self.assertEqual(frame.shares.iloc[-1], 0)
            first = self.z if k[0] == "2026-11" else self.a
            self.assertAlmostEqual(
                frame.benchmark.iloc[-1], 10000 * self.sp[-1] / self.sp[first - 1]
            )
        orders = results["orders.csv"]
        self.assertEqual(
            orders[orders.side == "buy"].date.to_list(),
            [self.t.date(self.a + 1)] * 2 + ["2026-11-03"] * 2,
        )

    def test_publication_cutoff(self):
        data = []
        for date, filed in [
            ("2026-03-31", "2026-05-29"),
            ("2026-09-30", "2026-11-01"),
            ("2026-09-30", "2026-11-27"),
        ]:
            for rank in range(1, 9):
                data.append(
                    {
                        "as_of": pd.Timestamp(date),
                        "filed": pd.Timestamp(filed),
                        "accession": filed,
                        "rank": rank,
                        "symbol": str(rank),
                    }
                )
        docs = publications(pd.DataFrame(data), self.t.days, [self.z])
        self.assertEqual(docs[self.z][0].accession, "2026-05-29")
        self.assertEqual(docs[self.z][1], tuple("1234567"))
        with self.assertRaises(ValueError):
            publications(pd.DataFrame(data[8:]), self.t.days, [self.z])

    def test_no_information_after_a_signal(self):
        before = run.select(self.t, self.docs)[1].iloc[0].to_dict()
        self.t.marks[self.a + 1 :, 1] *= 100
        self.t.splits[self.a + 4, 0] = 10
        self.t.members[-1, 0] = False
        self.assertEqual(before, run.select(self.t, self.docs)[1].iloc[0].to_dict())

    def test_no_trade_from_a_mark(self):
        self.t.auction[self.z + 1, 0] = 0
        out = run.compute(self.t, self.docs, self.sp)
        base = out["accounts.csv"].iloc[2]
        self.assertEqual((base.failed, base.net, base.orders), (1, 10000, 0))
        self.assertEqual(out["orders.csv"].iloc[-3].outcome, "missing")

    def test_no_replacement_when_top_fails(self):
        self.t.marks[:, 1] += np.arange(len(self.t.days)) * 20
        self.t.marks[self.a - 30 : self.a, 0] *= 10
        targets, _ = run.select(self.t, self.docs)
        self.assertEqual(targets[0], self.t.flat)

    def test_sell_then_two_full_sessions(self):
        k = self.a + 30
        first = next(run.ledgers(self.t, [self.a, k], [0, 1], self.sp))
        self.assertEqual(
            first[-1].date.tolist(),
            [self.t.date(i) for i in (self.a + 1, k + 1, k + 4, -1)],
        )

    def test_limit_at_equality_and_exit_without_auction(self):
        self.t.auction[self.z + 1, 0] = (self.t.marks[self.z, 0] * 105 // 10000) * 100
        self.t.auction[-1, self.t.names.index("SPY")] = 0
        results = run.compute(self.t, self.docs, self.sp)
        self.assertEqual(
            results["orders.csv"].outcome.to_list()[-3:], ["limit", "filled", "missing"]
        )
        self.assertGreater(results["accounts.csv"].iloc[-1].remaining, 0)

    def test_all_cash_with_no_passing_stock(self):
        self.t.marks[:, 0] = 1_000_000
        results = run.compute(self.t, self.docs, self.sp)
        self.assertEqual(set(results["orders.csv"].case), {"spy"})
        self.assertEqual(
            results["accounts.csv"].query("case=='base'").profit.to_list(), [0, 0]
        )

    def test_incomplete_index(self):
        self.sp[-1] = np.nan
        with self.assertRaises(ValueError):
            run.compute(self.t, self.docs, self.sp)

    def test_archive_cannot_be_overwritten(self):
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.object(run, "OUT", Path(tmp)),
            self.assertRaisesRegex(ValueError, "déjà archivés"),
        ):
            run.run()


if __name__ == "__main__":
    unittest.main()
