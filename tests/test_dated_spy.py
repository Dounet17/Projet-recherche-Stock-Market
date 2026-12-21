"""Contrôles des états SPY, sans réseau ni calcul de performance."""

import sys
import unittest
from pathlib import Path

import pandas as pd
from lxml import html

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "reports"))
import collect_dated_spy as spy


class SPYParsing(unittest.TestCase):
    def test_text_continuation_and_broken_headings(self):
        body = """SCEDULE OF INVESTMENTS
SEPTEMBER 30, 1999
COMMON STOCKS     SHARES    VALUE
International Business Machines
  Corp. ........ 2,256,788  $ 273,917,008
SEPTEMBER 30, 1999
Common stocks  Shares Value
Acme Co. *.....     250,000    20,000,000
Total Investments - (Cost $192,000,000) $293,917,008
"""
        rows, total = spy._text_rows(body)
        self.assertEqual(len(rows), 2)
        self.assertEqual(
            rows[0],
            spy.Holding("International Business Machines Corp", 2256788, 273917008, 5),
        )
        self.assertEqual(total, sum(r.value for r in rows))

    def test_html_retains_classes_and_ignores_surrounding_tables(self):
        table = html.fromstring("""<table>
        <tr><td>Other</td><td>500</td><td>999,999</td></tr>
        <tr><td>Common Stocks</td><td>Shares</td><td>Value</td></tr>
        <tr><td>Alpha, Inc.Class A<sup>(a)</sup></td><td>200</td><td>$</td><td>4,200</td></tr>
        <tr><td>Alpha, Inc. Class C</td><td>100</td><td>$ 2,100</td></tr>
        <tr><td>Total Common Stocks (Cost $6,000)</td><td>$6,300</td></tr>
        <tr><td>Other</td><td>500</td><td>999,999</td></tr>
        </table>""")
        rows, total = spy._html_rows(table)
        self.assertEqual(
            [r.name for r in rows], ["Alpha, Inc. Class A", "Alpha, Inc. Class C"]
        )
        self.assertEqual(total, 6300)

    def test_only_exact_known_duplicate_is_removed(self):
        block = [
            spy.Holding("United Rentals, Inc", 1, 200, 1),
            spy.Holding("United Technologies Corp", 2, 300, 2),
            spy.Holding("UnitedHealth Group, Inc", 3, 400, 3),
        ]
        other = [spy.Holding(f"Stock {i}", 1, 1, i) for i in range(497)]
        raw = other + block + block
        self.assertEqual(len(spy._reconcile(raw, 1397, "0001193125-19-302203")), 500)
        with self.assertRaises(ValueError):
            spy._reconcile(raw, 1397, "another")
        with self.assertRaises(ValueError):
            spy._reconcile(raw, 1398, "0001193125-19-302203")
        raw[-1] = spy.Holding(block[-1].name, 4, 400, 6)
        with self.assertRaises(ValueError):
            spy._reconcile(raw, 1397, "0001193125-19-302203")

    def test_historical_classes(self):
        self.assertEqual(spy.symbol("Google, Inc. (Class A)", "2014-03-31"), "GOOG")
        self.assertEqual(spy.symbol("Google, Inc. (Class A)", "2014-05-30"), "GOOGL")
        self.assertEqual(spy.symbol("Alphabet, Inc. Class C", "2020-03-31"), "GOOG")
        self.assertEqual(spy.symbol("Meta Platforms, Inc. Class A", "2022-05-27"), "FB")
        self.assertEqual(
            spy.symbol("Meta Platforms, Inc. Class A", "2022-06-09"), "META"
        )
        with self.assertRaises(KeyError):
            spy.symbol("Alphabet, Inc.", "2024-09-30")


class PublishedFiles(unittest.TestCase):
    def test_totals_rank_and_chronology(self):
        h = pd.read_csv(spy.OUT / "holdings.csv")
        f = pd.read_csv(spy.OUT / "filings.csv")
        base = f[f.form == "N-30D"].set_index("accession")
        self.assertEqual((len(h), len(base), base.holdings.sum()), (450, 45, 22600))
        self.assertEqual(set(h.accession), set(base.index))
        self.assertTrue(((h.as_of < h.filed) & (h.filed <= "2024-12-31")).all())
        self.assertEqual(h.filed.min(), "1996-03-04")
        self.assertEqual(h.filed.max(), "2024-11-27")
        self.assertEqual(base.at[spy.WRONG_PERIOD, "as_of"], "2014-09-30")
        self.assertEqual(base.at[spy.WRONG_PERIOD, "sec_report_date"], "2013-09-30")
        for key, group in h.groupby("accession"):
            record = base.loc[key]
            self.assertListEqual(group["rank"].tolist(), list(range(1, 11)))
            self.assertEqual(group.symbol.nunique(), 10)
            self.assertTrue(group.value_usd.diff().dropna().lt(0).all())
            self.assertEqual(group.value_usd.sum(), record.top10_usd)
            self.assertGreater(group.value_usd.min(), record.eleventh_usd)
            self.assertTrue(
                (group.weight - group.value_usd / record.total_usd)
                .abs()
                .le(5.1e-13)
                .all()
            )
            self.assertTrue((group.filed == record.filed).all())
            self.assertTrue((group.as_of == record.as_of).all())

    def test_comparison_nport_is_separate(self):
        h = pd.read_csv(spy.OUT / "holdings.csv")
        n = pd.read_csv(spy.OUT / "nport_check.csv")
        comparison = n.merge(h, on=["as_of", "rank", "symbol"], validate="one_to_one")
        self.assertEqual(len(comparison), 110)
        self.assertTrue((comparison.nport_filed <= comparison.filed).all())
        self.assertTrue(comparison.unit_gap_usd.abs().lt(0.00000016).all())
        self.assertTrue((comparison.nport_shares != comparison.shares).all())
        self.assertTrue(
            (
                comparison.name.map(spy._nport_name)
                == comparison.nport_name.map(spy._nport_name)
            ).all()
        )


if __name__ == "__main__":
    unittest.main()
