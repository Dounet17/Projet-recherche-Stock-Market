"""Contrôle de la comparaison H51 à partir des seuls fichiers publiés."""

import csv
import gzip
import json
import re
import unittest
from decimal import Decimal as D
from pathlib import Path

PARENT = (
    Path(__file__).resolve().parents[1]
    / "reports/lab_2026-11/retail/extension_2026-12-21"
)
HERE = PARENT / "decalage"
OUT = HERE / "results"


def read(path):
    with (gzip.open if path.suffix == ".gz" else open)(
        path, "rt", newline=""
    ) as stream:
        return list(csv.DictReader(stream))


class ArchiveTest(unittest.TestCase):
    def test_calendar(self):
        full, short = read(OUT / "accounts.csv")
        all_orders = read(OUT / "orders.csv")
        days = [
            r["date"]
            for r in read(OUT / "daily.csv.gz")
            if r["window"] == full["window"]
        ]
        original = [
            r
            for r in read(PARENT / "results/orders.csv")
            if r["case"] == "base" and r["window"] == full["window"]
        ]
        records = [r for r in all_orders if r["window"] == full["window"]]
        self.assertEqual(len(records), 18)
        for a, b in zip(original, records, strict=True):
            for key in ("signal", "side", "symbol", "goal", "outcome"):
                self.assertEqual(a[key], b[key])
            i = days.index(a["date"]) + int(bool(a["signal"]))
            self.assertEqual((days[i - 1], days[i]), (b["prepared"], b["date"]))
        (rejected,) = [r for r in all_orders if r["window"] == short["window"]]
        self.assertEqual(
            (rejected["outcome"], rejected["date"]), ("limit", "2026-11-04")
        )
        self.assertEqual(int(rejected["limit"]), int(rejected["last"]) * 105 // 10000)
        self.assertGreaterEqual(int(rejected["price"]), int(rejected["limit"]) * 100)
        self.assertEqual(D(short["net"]), 10000)
        self.assertEqual(int(short["exposed"]), 0)

    def test_profits(self):
        pairs = read(HERE / "positions.csv")
        self.assertEqual(len(pairs), 9)
        for r in pairs:
            self.assertEqual(D(r["delay_profit"]) - D(r["base_profit"]), D(r["delta"]))
        self.assertEqual(sum(D(r["delta"]) for r in pairs), D("-2109.84"))
        self.assertEqual(sum(D(r["delay_profit"]) for r in pairs), D("-991.01"))

    def test_four_series(self):
        doc = (HERE / "comparaison.html").read_text()
        views = json.loads(
            doc.partition('<script id="data" type="application/json">')[2].partition(
                "</script>"
            )[0]
        )
        earlier = read(PARENT / "results/daily.csv.gz")
        added = read(OUT / "daily.csv.gz")
        self.assertEqual(list(map(len, views)), [480, 21])
        for series, account in zip(views, read(OUT / "accounts.csv"), strict=True):

            def filtered(rows, case, window=account["window"]):
                return [r for r in rows if r["window"] == window and r["case"] == case]

            for data, d, b, s in zip(
                series,
                filtered(added, "delay"),
                filtered(earlier, "base"),
                filtered(earlier, "spy"),
                strict=True,
            ):
                day, delay, base, index, spy = data
                self.assertEqual({day}, {d["date"], b["date"], s["date"]})
                for value, row in ((delay, d), (base, b), (spy, s)):
                    self.assertEqual(D(str(value)) * 100, int(row["net"]))
                    self.assertAlmostEqual(index, float(row["benchmark"]), places=5)

    def test_links(self):
        for page in [*HERE.glob("*.md"), HERE / "comparaison.html"]:
            pattern = r"\]\(([^)]+)\)" if page.suffix == ".md" else r'href="([^"]+)"'
            for ref in re.findall(pattern, page.read_text()):
                if not ref.startswith("https://"):
                    self.assertTrue((page.parent / ref.split("#")[0]).is_file(), ref)


if __name__ == "__main__":
    unittest.main()
