"""Contrôles du comparateur hors ligne, sans accès aux données de marché brutes."""

import csv
import json
import math
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "reports/lab_2026-11"


def month(s):
    return int(s[:4]) * 12 + int(s[5:]) - 1


class Overview(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.page = (ROOT / "web/toutes_hypotheses.html").read_text()
        cls.payload = cls.page.split('id="payload">', 1)[1].split("</script>", 1)[0]
        cls.data = json.loads(cls.payload)
        cls.rows = cls.data["series"]

    def test_self_contained_and_current_template(self):
        template = (ROOT / "reports/overview_template.html").read_text()
        template = template.replace(
            "/* REPLAY_JS */", (ROOT / "reports/overview_replay.js").read_text()
        )
        self.assertNotIn("<", self.payload)
        self.assertNotRegex(self.page, r"<script[^>]+\bsrc\s*=")
        self.assertNotIn("fetch(", self.page)
        self.assertEqual(self.page, template.replace("OVERVIEW_DATA", self.payload))

    def test_registry(self):
        with (LAB / "registre_hypotheses.csv").open() as f:
            expected = {r["id"]: r["titre"] for r in csv.DictReader(f)}
        self.assertEqual(expected, {r["id"]: r["title"] for r in self.data["registry"]})
        no_capital = {r["id"] for r in self.data["registry"] if r["info"]}
        self.assertEqual(no_capital, {"H09", "H14", "H16", "H20", "H26"})
        self.assertEqual(set(expected) - no_capital, {r["id"] for r in self.rows})
        self.assertEqual(len([r for r in self.rows if r["id"] == "H03"]), 244)
        self.assertEqual(len([r for r in self.rows if r.get("country")]), 34)
        self.assertEqual(len({r["key"] for r in self.rows}), len(self.rows))
        self.assertEqual(len({(r["id"], r["name"]) for r in self.rows}), len(self.rows))

    def test_validation(self):
        with (LAB / "registre_hypotheses.csv").open() as f:
            archive = {r["id"]: r for r in csv.DictReader(f)}
        studies = self.data["registry"]
        tested = {h["id"]: h["testedKey"] for h in studies if "testedKey" in h}
        self.assertEqual(
            tested,
            {
                "H42": "international",
                "H43": "international-16",
                "H53": "h53-early-base",
            },
        )
        for h in studies:
            r = archive[h["id"]]
            self.assertEqual((h["status"], h["result"]), (r["statut"], r["resultat"]))
            if h["status"] == "reussie":
                self.assertEqual(h["verdict"], "historique")
                self.assertIn(h["id"], tested)
            else:
                self.assertNotIn(h["id"], tested)
                self.assertEqual(h["verdict"], h["status"])
        ref = self.data["sp"]["monthly"]
        for row in self.rows:
            if row["key"] == tested.get(row["id"]):
                if row["id"] == "H53":
                    self.assertEqual(round(row["values"][-1]), 589081)
                    a = self.data["sp"]["annual"]
                    self.assertEqual(
                        round(10000 * a[1996 - 1927] / a[1972 - 1928]), 189257
                    )
                    continue
                offset = month(row["start"]) - month("1991-01")
                self.assertLess(row["values"][-1], 10000 * ref[-1] / ref[offset])

    def test_coverage(self):
        for row in self.rows:
            self.assertLessEqual(row["end"], "2024-12")
            self.assertNotIn("holdout", row["source"].lower())
            self.assertNotEqual("values" in row, "final" in row)
            if "final" in row:
                self.assertGreater(row["final"], 0)
                self.assertNotIn("origins", row)
                continue
            for start, values in {
                row["start"]: row["values"],
                **row.get("origins", {}),
            }.items():
                self.assertGreaterEqual(start, row["start"])
                self.assertEqual(len(values), month(row["end"]) - month(start) + 2)
                self.assertEqual(values[0], 10000)
                self.assertTrue(all(math.isfinite(x) and x > 0 for x in values))

    def test_public_restarts(self):
        for row in self.rows:
            for dates, values in row.get("spans", {}).items():
                start, end = dates.split("/")
                self.assertLessEqual(row["start"], start)
                self.assertLess(end, row["end"])
                self.assertEqual(len(values), month(end) - month(start) + 2)
                self.assertEqual(values[0], 10000)
                self.assertTrue(all(math.isfinite(x) and x > 0 for x in values))
        keys = {r["key"]: r for r in self.rows}
        long = keys["h55-base"]
        self.assertAlmostEqual(long["values"][-1], 8699084.10, places=2)
        self.assertAlmostEqual(long["origins"]["2018-01"][-1], 20320.77, places=2)
        self.assertAlmostEqual(long["spans"]["1997-01/2017-12"][-1], 73392.89, places=2)
        ref = self.data["sp"]["long"]
        self.assertAlmostEqual(10000 * ref[-1] / ref[1972 - 1928], 2509144.70, places=2)
        self.assertEqual(len(keys["h53-early-base"]["spans"]), 5)

    def test_public_journal(self):
        d = self.data["public"]
        self.assertEqual(len(d["links"]), 45)
        for key, n, limit in (("H51", 84, 1), ("H47", 336, 1), ("H48", 336, 3)):
            self.assertEqual(len(d[key]), n)
            for (
                day,
                trade,
                as_of,
                filed,
                source,
                candidates,
                rank,
                scores,
                above,
                chosen,
            ) in d[key]:
                self.assertLess(as_of, filed)
                self.assertLess(filed, day[:7] + "-01")
                self.assertLess(day, trade)
                self.assertTrue(
                    d["links"][source].startswith("https://www.sec.gov/Archives/")
                )
                self.assertCountEqual(candidates.split("|"), rank.split("|"))
                valid = [
                    name
                    for i, (name, score, ma) in enumerate(
                        zip(
                            rank.split("|"),
                            scores.split("|"),
                            above.split("|"),
                            strict=True,
                        )
                    )
                    if i < limit and float(score) > 0 and ma == "1"
                ]
                self.assertEqual(chosen, "|".join(valid))
        orders = [o for events in d["orderBooks"]["base"].values() for o in events]
        self.assertEqual(len(orders), 54)
        self.assertAlmostEqual(sum(o["fee"] for o in orders), 529.78)
        for o in orders:
            self.assertLess(o["placed"], o["date"])
            self.assertEqual(o["result"], "filled")
            if o["side"] == "buy":
                self.assertLess(o["price"], o["limit"])
        self.assertEqual(orders[0]["symbol"], "MSFT")
        self.assertEqual(orders[0]["qty"], 110)

    def test_benchmark(self):
        sp = self.data["sp"]
        m = sp["monthly"]
        a = sp["annual"]
        self.assertEqual(len(m), 1 + 34 * 12)
        self.assertEqual(len(a), 1 + 97)
        self.assertAlmostEqual(m[-1], 351217.804342, places=4)
        self.assertEqual(round(10000 * m[-1] / m[-85]), 24770)
        for start, end, expected in [(1951, 1990, 812833), (1971, 2015, 838048)]:
            self.assertEqual(round(10000 * a[end - 1927] / a[start - 1928]), expected)

    def test_archived_starts(self):
        keyed = {r["key"]: r for r in self.rows}
        self.assertEqual(round(keyed["us"]["values"][-1]), 548591)
        self.assertEqual(round(keyed["international"]["values"][-1]), 321703)
        with (LAB / "style_windows/project.csv").open() as f:
            for r in csv.DictReader(f):
                key = r["country"]
                if key == "group":
                    key = "international" if r["study"] == "H42" else "international-16"
                elif key == "usa":
                    key = "us"
                match = keyed[key]["origins"][r["start"]]
                self.assertAlmostEqual(match[-1], float(r["selection"]), delta=0.0001)
        for code, expected in (
            ("H32", 38572),
            ("H33", 36577),
            ("H36", 41309),
            ("H44", 21959),
        ):
            row = next(r for r in self.rows if r["id"] == code and not r.get("extra"))
            self.assertEqual(
                round(row.get("origins", {}).get("2018-01", row["values"])[-1]),
                expected,
            )

    def test_rotation(self):
        rotation = self.data["rotation"]
        self.assertEqual(len(rotation["orders"]), 7)
        self.assertEqual(len(rotation["stats"]), 3)
        for key, entries in rotation["orders"].items():
            self.assertEqual(len(entries), 84)
            for date, ticker, names in entries:
                self.assertEqual(len(set(names.split("|"))), 7)
                self.assertIn(ticker, ["CASH", *names.split("|")])
                self.assertLess(date, "2025")
        self.assertEqual(rotation["orders"]["cap_rolling"][37][1], "AAPL")
        self.assertNotIn("BGNE", str(rotation["orders"]["cap_rolling"]))
        self.assertEqual(sum(r[1] == "TSLA" for r in rotation["orders"]["mega"]), 26)
        with (LAB / "price/megacap_top1_positions.csv").open() as f:
            orders = [(r["execution"], r["symbol"]) for r in csv.DictReader(f)]
        self.assertEqual(
            orders,
            [
                (date, "META" if symbol == "FB" else symbol)
                for date, symbol, _ in rotation["orders"]["mega"]
            ],
        )
        bykey = {q["key"]: q for q in self.rows}
        for key, value in [
            ("cap_rolling", 81251),
            ("cap_equal", 46080),
            ("cap_fixed", 24805),
            ("momentum_fixed", 8598),
            ("liquidity_fixed", 66438),
        ]:
            self.assertEqual(round(bykey[key]["values"][-1]), value)
        for row in rotation["stats"]:
            self.assertEqual(row["n"], 20000)
            self.assertAlmostEqual(
                row["band"]["active_p50"][-1], row["median"], delta=0.006
            )
            self.assertEqual(row["neither"]["wins_h03"], 0)
        first = rotation["stats"][0]
        self.assertEqual(first["wins_both"], 11517)
        self.assertEqual(first["survivors"]["n"], 14860)

    def test_corrected_orders(self):
        source = LAB / "rotation_univers"
        with (source / "results/orders.csv").open() as f:
            archived = [r for r in csv.DictReader(f) if r["portfolio"] == "cap_rolling"]
        with (source / "corrected/orders.csv").open() as f:
            corrected = list(csv.DictReader(f))
        changes = []
        selections = []
        for old, new in zip(archived, corrected, strict=True):
            self.assertEqual(old, {k: new[k] for k in old})
            if old["ids"] != new["corrected_ids"]:
                changes.append(old["trade"])
                self.assertIn("BGNE", old["symbols"].split("|"))
                self.assertNotIn("BGNE", new["corrected_symbols"].split("|"))
            if old["order"] != new["corrected_order"]:
                # L’identifiant permanent ONC#0 porte le symbole BGNE en 2021.
                symbols = dict(
                    zip(old["ids"].split("|"), old["symbols"].split("|"), strict=True)
                )
                selections.append(
                    (old["trade"], symbols[old["order"]], new["corrected_order"])
                )
        self.assertEqual(len(changes), 5)
        self.assertEqual(selections, [("2021-02-02", "BGNE", "AAPL#0")])

    def test_default_period(self):
        start = "2018-01"
        amounts = []
        for r in self.rows:
            if r["end"] != "2024-12" or r["start"] > start:
                continue
            if "values" in r:
                if start in r.get("origins", {}):
                    amounts.append(r["origins"][start][-1])
                else:
                    amounts.append(10000 * r["values"][-1] / r["values"][-85])
            elif r["start"] == start:
                amounts.append(r["final"])
        ref = self.data["sp"]["monthly"]
        self.assertEqual(len(amounts), 575)
        self.assertEqual(round(max(amounts)), 711559)
        self.assertEqual(sum(v > 10000 * ref[-1] / ref[-85] for v in amounts), 275)


if __name__ == "__main__":
    unittest.main()
