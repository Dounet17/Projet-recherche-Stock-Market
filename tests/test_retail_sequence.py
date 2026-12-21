"""Tester les contrôles de chronologie sur pièces fictives, sans archives."""

import os
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "reports"))
import check_retail_sequence as check
from check_retail_sequence import Book, Fence, raw

DAY = pd.Timestamp("2019-04-01")


class Sequence(unittest.TestCase):
    def test_day_must_advance(self):
        fence = Fence()
        fence.advance(DAY)
        for t in (DAY, DAY - pd.Timedelta(days=1), pd.Timestamp("2025-01-02")):
            with self.assertRaises(ValueError):
                fence.advance(t)

    def test_denies_journals(self):
        fence = Fence()
        for filename in [
            "daily.csv.gz",
            "orders.csv",
            "decisions.csv",
            "accounts.csv",
            "monthly.csv",
        ]:
            with self.assertRaises(PermissionError):
                fence.guard("open", (raw.OUT / filename, "rb", os.O_RDONLY))
        with self.assertRaises(PermissionError):
            fence.guard("socket.connect", ())
        with self.assertRaises(PermissionError):
            fence.guard("open", (raw.RAW, "wb", os.O_WRONLY))
        with self.assertRaises(PermissionError):
            fence.guard("open", (raw.ROOT / "web/catalogue.html", "rb", os.O_RDONLY))
        fence.guard("open", (raw.SPY / "filings.csv", "r", os.O_RDONLY))

    def test_quote_date_guard(self):
        fence = Fence()
        fence.read = Mock(
            return_value=pd.DataFrame({"date": [DAY + pd.Timedelta(days=1)]})
        )
        fence.advance(DAY)
        with self.assertRaisesRegex(ValueError, "prix futur"):
            fence.subset(raw.RAW, ["date"], None)
        with self.assertRaisesRegex(ValueError, "identifiants"):
            fence.subset(raw.MEMBERS, ["ticker", "end"], None)
        with self.assertRaisesRegex(ValueError, "calendrier"):
            fence.subset(raw.FRENCH, ["date"], None)
        with self.assertRaisesRegex(ValueError, "autorisé"):
            fence.subset(raw.OUT / "daily.csv.gz", ["date"], None)
        fence.read.assert_called_once()

    def test_date_of_action_guard(self):
        fence = Fence()
        fence.advance(DAY)
        for expired in ("ex_date", "process_date"):
            r = {"ex_date": "2019-04-01", "process_date": "2019-04-01"}
            r[expired] = "2019-04-02"
            fence.read = Mock(return_value=pd.DataFrame([r]))
            with self.assertRaisesRegex(ValueError, "division future"):
                fence.subset(raw.ACTIONS, list(r), None)

    def test_late_order_and_budget(self):
        first = Book("delay")
        first.schedule(1, "2019-04-01", "X", False)
        self.assertEqual(first.prepare_on, 2)
        with self.assertRaisesRegex(ValueError, "préparation"):
            first.prepare(1, DAY)
        with patch.object(check, "close_price", return_value=(400000, 1000)):
            first.prepare(2, DAY + pd.Timedelta(days=1))
            self.assertEqual(first.order["limit"], 4200)
            self.assertEqual(first.order["quantity"], 237)
            self.assertNotIn("price", first.order)
            self.assertNotIn("date", first.order)
            with self.assertRaisesRegex(ValueError, "antérieur"):
                first.observe(2, DAY + pd.Timedelta(days=1))
            order = first.observe(3, DAY + pd.Timedelta(days=2))
        self.assertEqual(first.shares, 237)
        self.assertEqual(first.fees, 474)
        self.assertEqual(first.cash, 1_000_000 + order["flow"])

    def test_sale_and_two_sessions(self):
        old = Book("base", shares=10, stock="Z")
        old.schedule(10, "2019-04-01", "W", False)
        with patch.object(check, "close_price", return_value=(20000, 100)):
            old.prepare(10, DAY)
            old.observe(11, DAY + pd.Timedelta(days=1))
        self.assertEqual(old.prepare_on, 13)
        self.assertEqual(old.shares, 0)
        self.assertEqual(old.cash, 1001999)
        with self.assertRaises(ValueError):
            old.prepare(12, DAY + pd.Timedelta(days=2))

    def test_split_without_order(self):
        b = Book("base", stock="Z", shares=3, processed=DAY)
        day = DAY + pd.Timedelta(days=1)
        with patch.object(raw, "factors", return_value={("Z", day): 10}):
            b.adjust(day)
            b.adjust(day)
        self.assertEqual(b.shares, 30)
        self.assertEqual(b.splits, 1)
        self.assertEqual(b.cash, 1000000)

    def test_hard_stop_if_order_is_not_executable(self):
        ticket = {"quantity": 10, "side": "buy", "limit": 200, "budget": 2000}
        for price, size in [(20000, 500), (19900, 9), (0, 500), (19999, 100)]:
            with self.assertRaises(ValueError):
                check.settle(ticket, price, size)

    def test_one_cent_and_one_day(self):
        target = {
            "date": "2019-04-02",
            "prepared": "2019-04-01",
            "cash": 1000,
            "shares": 10,
        }
        correct = {k: str(v) for k, v in target.items()}
        keys = ("date",)
        check.compare([target], [correct], keys)
        self.assertEqual(
            check.negative_controls(
                [target], [correct], keys, ("cash", "shares", "prepared")
            ),
            3,
        )
        check.compare([target], [correct], keys)
        with self.assertRaisesRegex(ValueError, "doublon"):
            check.compare([target, target], [correct, correct], keys)
        with self.assertRaisesRegex(ValueError, "absent"):
            check.compare([target], [{**correct, "date": "2019-04-03"}], keys)


if __name__ == "__main__":
    unittest.main()
