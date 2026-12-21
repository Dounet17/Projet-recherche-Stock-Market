"""Vérification des cotations sur exemples entièrement artificiels."""

import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "reports"))
import audit_held_prices as price

TS = pd.Timestamp
DAYS = pd.bdate_range("2001-02-01", periods=8)


def entries(items):
    return pd.DataFrame(
        [(DAYS[i], name, side) for i, name, side in items],
        columns=["date", "ticker", "side"],
    )


def targets(items):
    return pd.DataFrame(
        [(DAYS[i], names) for i, names in items], columns=["execution", "selected"]
    )


class LedgerTest(unittest.TestCase):
    def test_partial_sale_retains_the_original_entry(self):
        goals = targets([(0, "A"), (2, "A|B"), (4, "A")])
        history = entries(
            [
                (0, "A", "buy"),
                (2, "A", "sell"),
                (2, "B", "buy"),
                (4, "B", "sell"),
                (4, "A", "buy"),
                (6, "A", "final"),
            ]
        )
        spans = price.windows(goals, history).set_index("ticker")
        self.assertEqual(len(spans), 2)
        self.assertEqual(spans.loc["A", "start"], DAYS[0])
        self.assertEqual(spans.loc["A", "stop"], DAYS[6])
        self.assertEqual(spans.loc["B", "stop"], DAYS[4])
        states = price.exposure(spans.reset_index(), history, DAYS)
        a = states[states.ticker.eq("A")]
        self.assertFalse(a.before.iat[0])
        self.assertTrue(a.before.iloc[1:].all())
        self.assertFalse(a.after.iat[-1])

    def test_blocked_seller_remains_until_removal(self):
        history = entries(
            [
                (0, "A", "buy"),
                (2, "A", "blocked"),
                (2, "B", "buy"),
                (4, "A", "exit"),
                (6, "B", "final"),
            ]
        )
        spans = price.windows(targets([(0, "A"), (2, "B")]), history)
        a = spans[spans.ticker.eq("A")].iloc[0]
        self.assertEqual(a.stop, DAYS[4])
        self.assertEqual(a.end_order, "exit")

    def test_blocked_purchase_creates_no_position(self):
        history = entries(
            [
                (0, "A", "buy"),
                (1, "B", "blocked"),
                (3, "B", "buy"),
                (5, "A", "final"),
                (5, "B", "final"),
            ]
        )
        spans = price.windows(targets([(0, "A"), (1, "A|B"), (3, "A|B")]), history)
        states = price.exposure(spans, history, DAYS)
        self.assertEqual(states[states.ticker.eq("B")].date.min(), DAYS[3])

    def test_rejects_missing_entry_and_overlapping_instructions(self):
        for history in (
            entries([(0, "X", "sell")]),
            entries([(0, "A", "buy"), (0, "A", "sell")]),
        ):
            with self.assertRaises(ValueError):
                price.windows(targets([(0, "A")]), history)

    def test_new_entry_has_no_credit_for_prior_change(self):
        rows = pd.DataFrame(
            {
                "date": DAYS[:5],
                "ticker": ["A"] * 5,
                "before": [False, True, True, False, True],
                "close": [2.0, 2.0, 3.0, 100.0, 101.0],
                "adj_close": [2.0, 2.0, 3.0, 100.0, 101.0],
                "source": ["one", "carried-patch", "two", "one", "one"],
                "trade": [True, False, True, True, True],
            }
        )
        out = price.previous_observations(rows)
        self.assertFalse(out.observed.iat[1])
        self.assertTrue(out["join"].iat[2])
        self.assertAlmostEqual(out.relative.iat[2], 1.5)
        self.assertTrue(pd.isna(out.relative.iat[3]))
        self.assertAlmostEqual(out.relative.iat[4], 1.01)
        self.assertNotEqual(out.episode.iat[2], out.episode.iat[3])
        rows.loc[1, "trade"] = True
        with self.assertRaises(ValueError):
            price.previous_observations(rows)

    def test_each_account_keeps_its_own_first_day(self):
        data = pd.DataFrame(
            {
                "date": DAYS[:2],
                "ticker": ["A", "A"],
                "before": [True, True],
                "id": [True, True],
            }
        )
        ledger = (
            entries([(0, "A", "buy"), (1, "A", "final")])
            .assign(before=[False, True])
            .set_index(price.IDS)
        )
        state = price.account(data, {"id": ledger}, "id")
        self.assertListEqual(state.held.tolist(), [False, True])
        self.assertEqual(int(state.order.sum()), 2)


class IssuerTest(unittest.TestCase):
    def test_two_classes_and_retired_tickers(self):
        rows = pd.DataFrame(
            {
                "ticker": [
                    "WBD",
                    "DISCK",
                    "BRK-B",
                    "CTRA",
                    "FOX-201903",
                    "FOXA-201903",
                    "FOX-201903",
                    "WRK",
                ],
                "date": pd.to_datetime(
                    ["2021-06-02"] * 4
                    + ["2019-03-19", "2019-03-19", "2019-03-20", "2024-07-08"]
                ),
            }
        )
        ids = price.identify(rows)
        self.assertEqual(
            ids.tolist()[:6],
            ["DISCA#0", "DISCK#0", "BRK.B#0", "CTRA#1", "TFCF#0", "TFCFA#0"],
        )
        self.assertTrue(ids.iloc[-2:].isna().all())

    def test_symbol_on_the_session_is_not_always_the_key(self):
        rows = pd.DataFrame(
            {
                "security_id": ["TT#0", "TT#0", "SW#0", "BALL#0"],
                "date": pd.to_datetime(
                    ["2019-08-12", "2021-10-01", "2024-07-03", "2019-08-12"]
                ),
            }
        )
        self.assertEqual(
            price.historical_symbol(rows).tolist(), ["IR", "TT", "WRK", "BLL"]
        )

    def test_html_inventory_and_false_total(self):
        page = (
            b"<html><body><table><tr><th>Common Stocks</th><th>Shares</th><th>Value</th></tr>"
            b"<tr><td>Sample Inc. A</td><td>2,000</td><td>$16,000</td></tr>"
            b"<tr><td>Sample Inc. B</td><td>1,100</td><td>$22,000</td></tr>"
            b"<tr><td>Total Investments</td><td>$38,000</td></tr>"
            b"</table></body></html></DOCUMENT>"
        )
        inv = price.holdings(page, "sample", 38000)
        self.assertEqual(inv.key.tolist(), ["SAMPLEINCA", "SAMPLEINCB"])
        self.assertEqual(int(inv.shares.sum()), 3100)
        with self.assertRaises(ValueError):
            price.holdings(page, "sample", 37000)

    def test_plain_text_inventory(self):
        page = (
            b"\nCOMMON STOCKS    SHARES  VALUE\n"
            b"Sample Group, A      500,000  $18,000,000\n"
            b"Sample Group, B      200,000   10,000,000\n"
            b"Total Investments   (cost 15,400,000)  28,000,000\n"
        )
        inv = price.holdings(page, "sample", 28000000)
        self.assertEqual(inv.key.tolist(), ["SAMPLEGROUPA", "SAMPLEGROUPB"])

    def test_mapped_name_unique_and_found(self):
        rows = entries([(0, "ABC", "buy"), (0, "DEF", "buy")])
        book = pd.DataFrame(
            {
                "date": [DAYS[0], DAYS[0]],
                "key": ["ONE", "TWO"],
                "shares": [90, 30],
                "value_usd": [900, 1300],
            }
        )
        names = pd.DataFrame(
            {
                "dates": [DAYS[0].date().isoformat()] * 2,
                "ticker": ["ABC", "DEF"],
                "key": ["ONE", "TWO"],
            }
        )
        self.assertEqual(len(price.spy_identity(rows, book, names)), 2)
        for ambiguous in (["ONE", "ONE"], ["THREE", "TWO"]):
            with self.assertRaises(ValueError):
                price.spy_identity(rows, book, names.assign(key=ambiguous))

    def test_split_units_strictly_after_the_date(self):
        factors = price.later_splits(DAYS[:4], [(DAYS[1], 3), (DAYS[3], 2)])
        np.testing.assert_array_equal(factors, [6, 2, 2, 1])
        with self.assertRaises(ValueError):
            price.later_splits(DAYS[:1], [(price.LAST + pd.Timedelta(days=1), 3)])
        with self.assertRaises(ValueError):
            price.later_splits(DAYS[:1], [(DAYS[3], 0)])

    def test_source_for_a_patch_uses_parent_convention(self):
        rows = entries([(0, "ABC", "buy"), (0, "DEF", "buy")])
        meta = pd.DataFrame(
            {
                "date": list(DAYS[:2]) * 2,
                "ticker": ["ABC", "ABC", "DEF", "DEF"],
                "source": ["crsp-patch", "yahoo", "tiingo", "tiingo"],
                "stock_splits": [0.0, 3.0, 1.0, 2.0],
            }
        )
        with patch.object(price.pd, "read_parquet", return_value=meta):
            self.assertListEqual(price.series_units(rows).factor.tolist(), [3.0, 1.0])
        meta.loc[0, "source"] = "tiingo"
        with (
            patch.object(price.pd, "read_parquet", return_value=meta),
            self.assertRaises(ValueError),
        ):
            price.series_units(rows)


class ActionTest(unittest.TestCase):
    def test_gross_distributions(self):
        self.assertAlmostEqual(price.gross(15, 30, 2, 0, 0), 1.0)
        self.assertAlmostEqual(price.gross(15, 20, 1, 1, 12 / 3), 1.0)
        self.assertAlmostEqual(price.gross(10, 12, 0.8, 0, 15 / 3), 13 / 12)

    def test_ordinarily_declared_dividend_calendar(self):
        days = pd.to_datetime(
            [
                "2016-01-21",
                "2016-01-22",
                "2016-01-25",
                "2019-04-04",
                "2019-04-05",
                "2024-09-10",
            ]
        )
        self.assertEqual(price.ex_date("2016-01-25", days), TS("2016-01-21"))
        self.assertEqual(price.ex_date("2019-04-05", days), TS("2019-04-04"))
        self.assertEqual(price.ex_date("2024-09-10", days), TS("2024-09-10"))
        with self.assertRaises(ValueError):
            price.ex_date("2019-04-06", days)

    def test_documented_amount_separated_from_original(self):
        date = TS("2024-09-06")
        fields = {
            "date": date,
            "ticker": "TEST",
            "close": 19.0,
            "bar": 19.0,
            "dividends": 1.0,
            "rate": 0.75,
            "active": True,
            "multiple": 1.0,
            "ratio": 0.0,
            "prev_bar": 20.0,
            "prev_close_price": 20.0,
            "close_price": 19.0,
            "child_bar": 0.0,
            "child_close_price": 0.0,
            "gap_close_price_bp": 125.0,
            "gap_bar_bp": 125.0,
            "relative": 1.0,
        }
        rows = pd.DataFrame([fields])
        notes = pd.DataFrame(
            [
                {
                    "date": date,
                    "record": date,
                    "ticker": "TEST",
                    "gross": 1.0,
                    "archive": 0.75,
                    "source": "https://example.com/issuer",
                }
            ]
        )
        days = pd.DatetimeIndex([date])
        result = price.documents(rows, days, notes).iloc[0]
        self.assertEqual(result.raw_bp, 125.0)
        self.assertEqual(result.rate, 0.75)
        self.assertEqual(result.gap_bp, 0.0)
        with self.assertRaises(ValueError):
            price.documents(rows, days, notes.assign(archive=0.65))

    def test_auction_must_belong_to_local_session(self):
        d = TS("2023-08-02")
        held = pd.DataFrame(
            [
                {
                    "ticker": "TEST",
                    "symbol": "TEST",
                    "date": d,
                    "observed": True,
                    "exit": False,
                    "close_price": 10.0,
                    "close_size": 25.0,
                }
            ]
        )
        raw = held.assign(close_time="2023-08-02T20:00:00Z")[
            ["symbol", "date", "close_price", "close_size", "close_time"]
        ]
        with patch.object(price.pd, "read_parquet", return_value=raw):
            self.assertEqual(price.raw_auctions(held), 1)
        raw["close_time"] = "2023-08-03T20:00:00Z"
        with (
            patch.object(price.pd, "read_parquet", return_value=raw),
            self.assertRaises(ValueError),
        ):
            price.raw_auctions(held)


class HistoricalIssuerTest(unittest.TestCase):
    def test_rights_and_comments_do_not_change_stock_price(self):
        body = (
            "1981 10 5 12.250   * Note détachée de la ligne du cours\n"
            "1981 10 5 24.500\n"
            "\f1981 10 6   24.500    commentaire * en fin de ligne\n"
            "1981 10 6 24.500\n"
        )
        values = price.union_table(body)
        self.assertEqual(len(values), 2)
        self.assertEqual(values.action.tolist(), [24.5, 24.5])
        self.assertEqual(values.droit.iloc[0], 12.25)
        self.assertTrue(pd.isna(values.droit.iloc[1]))

    def test_conflicting_prices_wrong_edition_or_unknown_pdf_are_rejected(self):
        with self.assertRaises(ValueError):
            price.union_table("1976 1 5 10.00\n1976 1 5 10.01")
        with self.assertRaises(ValueError):
            price.union_table("1991 1 5 10.00")
        with patch.object(price.subprocess, "check_output") as parse_pdf:
            with self.assertRaises(ValueError):
                price.union_proof(b"fichier inconnu")
            parse_pdf.assert_not_called()


if __name__ == "__main__":
    unittest.main()
