"""Contrôles sur fichiers publiés seulement. Python standard, sans réseau ni compte Alpaca."""

import csv
import gzip
import hashlib
import json
import re
import unittest
from decimal import Decimal as D
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / "reports/lab_2026-11/retail/extension_2026-12-21"
OUT, SRC = FOLDER / "results", FOLDER / "sources"


def load(path):
    with (gzip.open if path.suffix == ".gz" else open)(
        path, "rt", newline=""
    ) as stream:
        return list(csv.DictReader(stream))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def group(rows, account):
    return [
        r
        for r in rows
        if (r["window"], r["case"]) == (account["window"], account["case"])
    ]


class Archive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.orders = load(OUT / "orders.csv")
        cls.daily = load(OUT / "daily.csv.gz")
        cls.accounts = load(OUT / "accounts.csv")
        cls.decisions = load(OUT / "decisions.csv")
        cls.positions = load(FOLDER / "positions.csv")
        cls.effects = load(FOLDER / "contributions.csv")
        cls.html = (FOLDER / "lecture.html").read_text()
        cls.page = json.loads(
            cls.html.partition('<script type="application/json" id="records">')[
                2
            ].partition("</script>")[0]
        )

    def test_recorded_hashes(self):
        manifest = json.loads((OUT / "manifest.json").read_text())
        seal = json.loads((SRC / "manifest.json").read_text())
        legacy = json.loads((FOLDER.parent / "results/manifest.json").read_text())
        self.assertEqual(digest(SRC / "manifest.json"), manifest["sources"])
        for base, mapping in (
            (OUT, manifest["outputs"]),
            (SRC, seal["tables"]),
            (ROOT, legacy["code"]),
        ):
            for name, expected in mapping.items():
                self.assertEqual(digest(base / name), expected, name)
        self.assertEqual(len(seal["inputs"]), 17)
        audit = json.loads((FOLDER / "audit.json").read_text())
        self.assertEqual(digest(OUT / "manifest.json"), audit["result_manifest"])

    def test_rank_and_dates(self):
        leaders = load(SRC / "holdings.csv")
        states = load(SRC / "states.csv")
        self.assertEqual(len(self.decisions), 23)
        self.assertEqual(len(leaders), 28)
        for row in self.decisions:
            eligible = [
                doc for doc in states if doc["filed"] < row["decision"][:7] + "-01"
            ]
            doc = max(eligible, key=lambda d: d["as_of"])
            self.assertEqual(doc["accession"], row["accession"])
            available = [s for s in leaders if s["accession"] == doc["accession"]]
            self.assertEqual(
                [s["symbol"] for s in available], row["candidates"].split("|")
            )
            self.assertEqual(row["eligible"], row["candidates"])
            scores = list(map(D, row["scores"].split("|")))
            winner = scores.index(max(scores))
            self.assertGreater(scores[winner], 0)
            self.assertEqual(row["above"].split("|")[winner], "1")
            self.assertEqual(row["choice"], available[winner]["symbol"])
        self.assertEqual(self.decisions[-1]["filed"], "2026-05-29")

    def test_four_ledgers(self):
        self.assertEqual(
            (len(self.accounts), len(self.orders), len(self.daily)), (4, 24, 1002)
        )
        for a in self.accounts:
            days = group(self.daily, a)
            orders = group(self.orders, a)
            self.assertEqual(
                (days[0]["date"], days[-1]["date"]), (a["baseline"], "2026-11-30")
            )
            self.assertEqual(len(days), int(a["days"]) + 1)
            self.assertEqual(len(orders), int(a["orders"]))
            flows = {r["date"]: r for r in orders}
            cash, fees, income, qty = 1_000_000, 0, 0, 0
            held = ""
            for i, r in enumerate(days):
                income += int(r["distribution"])
                order = flows.get(r["date"])
                if order:
                    self.assertEqual(order["outcome"], "filled")
                    self.assertEqual(order["prepared"], days[i - 1]["date"])
                    self.assertEqual(int(order["budget"]), cash)
                    n, price, fee = [
                        int(order[k]) for k in ("quantity", "price", "fee")
                    ]
                    self.assertGreaterEqual(int(order["size"]), n)
                    nominal = (n * price + 50) // 100
                    self.assertEqual(fee, (nominal + 1999) // 2000)
                    fees += fee
                    if order["side"] == "buy":
                        self.assertEqual((qty, held), (0, ""))
                        self.assertLess(price, 100 * int(order["limit"]))
                        held, qty = order["symbol"], n
                        cash -= fee + nominal
                    else:
                        self.assertEqual((qty, held), (n, order["symbol"]))
                        held, qty = "", 0
                        cash += nominal - fee
                self.assertGreaterEqual(cash, 0)
                self.assertEqual((r["symbol"], int(r["shares"])), (held, qty))
                self.assertEqual(
                    tuple(int(r[f]) for f in ("cash", "income", "fees")),
                    (cash, income, fees),
                )
                self.assertEqual(
                    int(r["net"]), cash + income + (qty * int(r["mark"]) + 50) // 100
                )
            self.assertEqual(qty, 0)
            self.assertEqual(D(a["net"]) * 100, cash + income)
            self.assertEqual(D(a["fees"]) * 100, fees)
            self.assertEqual(D(a["income"]) * 100, income)

    def test_index_and_profit(self):
        for row in self.accounts:
            index0 = D("12911.82") if row["days"] == "479" else D("17011.14")
            exact = D(10000) * D("16500.53") / index0
            self.assertEqual(
                exact.quantize(D(".01")), D(row["index"]).quantize(D(".01"))
            )
            change = sum(D(line["net_gain"]) for line in group(self.positions, row))
            self.assertEqual(D(row["net"]) - 10000, change)
            gap = sum(D(line["contribution_usd"]) for line in group(self.effects, row))
            self.assertLess(abs(gap - D(row["net"]) + D(row["index"])), D(".000001"))

    def test_display_all_points(self):
        self.assertEqual(len(self.page), 2)
        for view in self.page:
            h, spy = [
                group(self.daily, {"window": view["window"], "case": k})
                for k in ("base", "spy")
            ]
            for row, a, b in zip(view["series"], h, spy, strict=True):
                date, main, benchmark, etf, symbol, shares = row
                self.assertEqual(
                    (date, main, etf, symbol, shares),
                    (
                        a["date"],
                        int(a["net"]),
                        int(b["net"]),
                        a["symbol"],
                        int(a["shares"]),
                    ),
                )
                self.assertAlmostEqual(float(a["benchmark"]) * 100, benchmark, places=5)
            self.assertEqual(
                [s[0] for s in view["signals"]],
                [r["decision"] for r in self.decisions if r["decision"] > h[0]["date"]],
            )

    def test_links(self):
        for page in [*FOLDER.glob("*.md"), FOLDER / "lecture.html"]:
            pattern = r"\]\(([^)]+)\)" if page.suffix == ".md" else r'href="([^"]+)"'
            for ref in re.findall(pattern, page.read_text()):
                if not ref.startswith("https://"):
                    self.assertTrue((page.parent / ref.split("#")[0]).is_file(), ref)


if __name__ == "__main__":
    unittest.main()
