"""Contrôles du collecteur sur données fictives, sans accès aux données du projet."""

import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "reports"))
import collect_dated_members as dm


class DatedMembers(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)

    def test_arrow_clip(self):
        data = pd.DataFrame(1.0, columns=dm.FIELDS, index=range(6))
        data["ticker"] = ["ABC", "ABC", "ABC", "ABC", "SPY", "OTHER"]
        data["date"] = pd.to_datetime(
            [
                "1991-12-31",
                "1992-01-02",
                "2024-12-31",
                "2025-01-01",
                "1995-01-03",
                "2008-07-07",
            ]
        )
        data["source"] = "fake"
        path = self.folder / "before.parquet"
        dest = self.folder / "after.parquet"
        data.to_parquet(path, index=False)
        dm.clip_prices(path, ["ABC"], dest)
        result = pd.read_parquet(dest)
        self.assertEqual(list(result.ticker), ["ABC", "ABC"])
        self.assertEqual(list(result.date), list(data.date.iloc[1:3]))
        with self.assertRaises(ValueError):
            dm.clip_prices(path, ["ABC", "SPY"], dest)

    def test_periods(self):
        periods = pd.DataFrame(
            {
                "ticker": ["ABC", "ABC", "DEF", "END", "FUT"],
                "start": pd.to_datetime(
                    [
                        "1990-01-01",
                        "1992-01-07",
                        "1992-01-03",
                        "1991-06-01",
                        "2025-01-02",
                    ]
                ),
                "end": pd.to_datetime(
                    ["1992-01-03", None, "2025-05-01", "1992-01-01", None]
                ),
            }
        )
        path = self.folder / "periods.parquet"
        periods.to_parquet(path, index=False)
        clean = dm.periods_from(path)
        self.assertEqual(list(clean.ticker), ["ABC", "ABC", "DEF"])
        self.assertEqual(clean.start.min(), dm.START)
        self.assertEqual(clean.end.isna().sum(), 2)
        days = pd.DatetimeIndex(["1992-01-02", "1992-01-03", "1992-01-07"])
        mask = dm.membership_mask(days, pd.Index(["ABC", "DEF"]), clean)
        np.testing.assert_array_equal(mask, [[1, 0], [0, 1], [1, 1]])
        periods.loc[1, "start"] = pd.Timestamp("1992-01-02")
        periods.to_parquet(path, index=False)
        with self.assertRaises(ValueError):
            dm.periods_from(path)

    def test_snapshots(self):
        days = pd.DatetimeIndex(["2010-03-08", "2010-03-09"])
        names = pd.Index(["ABC", "DEF"])
        mask = np.array([[True, False], [True, True]])
        data = pd.DataFrame(
            {"date": [days[0], days[1], days[1]], "ticker": ["ABC", "ABC", "DEF"]}
        )
        self.assertEqual(dm.reconcile(days, names, mask, data), 2)
        for invalid in [data.iloc[:2], data.iloc[[0, 1, 1]], data.assign(ticker="DEF")]:
            with self.assertRaises(ValueError):
                dm.reconcile(days, names, mask, invalid)

    def test_availability(self):
        q = pd.DataFrame(2.0, columns=dm.FIELDS, index=range(5))
        q["source"] = ["crsp", "carried-patch", "yahoo", "yahoo", "yahoo"]
        q["open"] = [np.nan, 2, 1, 2, 2]
        q["volume"] = [np.nan, 0, 10, 0, 10]
        q.loc[4, "adj_close"] = np.inf
        flags = dm.checks(q)
        np.testing.assert_array_equal(flags["valid_close"], [1, 0, 1, 1, 0])
        np.testing.assert_array_equal(flags["valid_open"], [0, 0, 1, 1, 0])
        np.testing.assert_array_equal(flags["open_outside"], [0, 0, 1, 0, 0])
        np.testing.assert_array_equal(flags["zero_volume"], [0, 1, 0, 1, 0])
        np.testing.assert_array_equal(flags["unknown_volume"], [1, 0, 0, 0, 0])

    def test_nominal_scales(self):
        data = pd.DataFrame(
            {
                "ticker": list("AAABBB"),
                "source": ["crsp-splice", "yahoo", "yahoo", "crsp", "crsp", "crsp"],
                "date": pd.to_datetime(["2000-02-01", "2000-02-02", "2000-02-03"] * 2),
                "stock_splits": [0.0, 4.0, 0.5, 0.0, 4.0, 0.5],
            }
        )
        # L'opération du jour est déjà dans le prix du jour. Une série CRSP
        # n'est pas réexprimée selon les divisions ultérieures.
        adjusted = dm.nominal_scale(data.sample(frac=1, random_state=5)).sort_index()
        np.testing.assert_allclose(adjusted.unit_factor, [2, 0.5, 1, 1, 1, 1])

    def test_explicit_aliases(self):
        self.assertEqual(dm.statement_label("T", "AT & T Corp"), "T-200511")
        self.assertEqual(dm.statement_label("T", "AT&T, Inc"), "T")
        self.assertEqual(dm.statement_label("SBC", "SBC Communications, Inc"), "T")
        self.assertEqual(dm.statement_label("GOOG", "Google, Inc. (Class A)"), "GOOGL")
        self.assertEqual(dm.statement_label("GOOG", "Alphabet, Inc. Class C"), "GOOG")
        self.assertEqual(dm.statement_label("RD", "Royal Dutch Petroleum Co"), "RDS-A")
        self.assertEqual(
            dm.statement_label("LU", "Lucent Technologies, Inc"), "LU-200611"
        )

    def test_filing_numbers_and_class(self):
        row = SimpleNamespace(
            raw_line=2, name="Test Corp. Class A", shares=12345, value_usd=678900
        )
        dm.check_line(["Test Corp.", "   Class A ...... 12,345   678,900"], row)
        markup = [
            "",
            "<TR><TD>Test Corp. Class A (a)</TD>",
            "<TD>12,345</TD><TD>$ 678,900</TD></TR>",
        ]
        dm.check_line(markup, row)
        for field, value in (
            ("name", "Test Corp. Class C"),
            ("shares", 12),
            ("value_usd", 5),
            ("raw_line", 0),
        ):
            bad = SimpleNamespace(**{**vars(row), field: value})
            with self.assertRaises(ValueError):
                dm.check_line(markup, bad)


if __name__ == "__main__":
    unittest.main()
