"""Contrôles artificiels de l'extrait semestriel, sans archive financière."""

import subprocess
import sys
import unittest
import zipfile
from pathlib import Path
from tempfile import TemporaryDirectory

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "reports"))
import collect_dated_caps as dc


class DatedCaps(unittest.TestCase):
    def setUp(self):
        self.mapping = pd.DataFrame(
            {
                "ticker": ["ABC-197010", "XYZ"],
                "PERMNO": [12222, 34444],
                "start": pd.to_datetime(["1970-01-02", "1970-12-31"]),
                "end": pd.to_datetime(["1970-12-31", "1996-01-02"]),
            }
        )
        self.days = pd.DatetimeIndex(["1970-06-30", "1970-12-31"])
        self.want = dc.required(self.mapping, self.days, n=1)

    def test_calendar(self):
        days = pd.bdate_range("1968-01-01", "1996-12-31")
        chosen = dc.schedule(days)
        self.assertEqual(len(chosen), 52)
        self.assertEqual(chosen[0], pd.Timestamp("1970-06-30"))
        self.assertEqual(chosen[-1], pd.Timestamp("1995-12-29"))
        with self.assertRaises(ValueError):
            dc.schedule(days[days.year != 1978])
        with self.assertRaises(ValueError):
            dc.schedule(days[::-1])

    def test_bijection(self):
        members = self.mapping.drop(columns="PERMNO")
        members.loc[1, "end"] = pd.Timestamp("2003-03-01")
        dc.reconcile(self.mapping, members)
        for invalid in [
            self.mapping.assign(PERMNO=11111),
            self.mapping.assign(ticker="ABC"),
            self.mapping.assign(ticker=["SPY", "XYZ"]),
            self.mapping.iloc[[0]],
        ]:
            with self.assertRaises(ValueError):
                dc.reconcile(invalid, members)
        members.loc[0, "end"] = pd.Timestamp("1970-12-30")
        with self.assertRaises(ValueError):
            dc.reconcile(self.mapping, members)

    def test_membership_cut(self):
        self.assertEqual(list(self.want.PERMNO), [12222, 34444])
        with self.assertRaises(ValueError):
            dc.required(self.mapping, self.days, n=2)

    def project(self, payload):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "fake.zip"
            with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as z:
                z.writestr(dc.ENTRY, payload)
            return dc.projection(path, self.want)

    def test_restricted_projection(self):
        raw = (
            "PERMNO,date,other,other,PRC,hidden,SHROUT,hidden\n"
            "12222,1970-06-30,X,X,-2.5,X,222,X\n"
            "34444,1970-12-31,X,X,4.0,X,333,X\n"
            "34444,1970-06-30,X,X,forbidden,X,forbidden,X\n"
            "12222,1970-12-31,X,X,forbidden,X,forbidden,X\n"
            "12222,1970-06-29,X,X,forbidden,X,forbidden,X\n"
            "11111,1970-06-30,X,X,forbidden,X,forbidden,X\n"
            "12222,1996-06-28,X,X,forbidden,X,forbidden,X\n"
        )
        actual = self.project(raw)
        self.assertEqual(list(actual), ["PERMNO", "date", "PRC", "SHROUT"])
        part, counts = dc.join(self.want, actual)
        self.assertEqual(list(part.PRC), [-2.5, 4.0])
        self.assertEqual(list(part.SHROUT), [222, 333])
        self.assertEqual(counts["negative_prices"], 1)
        self.assertEqual(counts["provided"], 2)
        with self.assertRaises(subprocess.CalledProcessError):
            self.project(raw.replace("SHROUT", "bad"))

    def test_missing_and_duplicate(self):
        actual = self.want[dc.KEY].iloc[[0]].assign(PRC=0.0, SHROUT=0)
        data, stats = dc.join(self.want, actual)
        self.assertEqual(len(data), 2)
        self.assertEqual(stats["missing_prices"], 1)
        self.assertEqual(stats["nonpositive_quantities"], 1)
        self.assertEqual(stats["zero_prices"], 1)
        self.assertEqual(stats["provided"], 1)
        self.assertTrue(pd.isna(data.iloc[-1].PRC))
        with self.assertRaises(pd.errors.MergeError):
            dc.join(self.want, pd.concat([actual, actual]))
        with self.assertRaises(ValueError):
            dc.join(self.want, actual.assign(PERMNO=44444))


if __name__ == "__main__":
    unittest.main()
