"""Relecture des journaux signés et des contributions à l'écart de capital."""

import csv
import json
import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "reports"))
import check_value_contributions as audit


def order(side, amount, fee=0, loss=0):
    return {"id": "X", "side": side, "amount": amount, "fees": fee, "loss": loss}


class Cash(unittest.TestCase):
    def test_orders_reproduce_notional_and_fees(self):
        held = {}
        self.assertEqual(audit.movement(held, order("buy", 20, 1), 2), (-21, 1, 0))
        self.assertEqual(held["X"].units, 10)
        held["X"] = held["X"].mark(3)
        self.assertEqual(audit.movement(held, order("sell", -9, 1), 3), (8, 1, 0))
        self.assertEqual(held["X"].value, 21)
        self.assertEqual(audit.movement(held, order("final", -21, 1), 3), (20, 1, 0))
        self.assertEqual(held, {})

    def test_preserve_last_known_price_and_exit(self):
        held = {"X": audit.Holding(10, 4)}
        held["X"] = held["X"].mark(math.nan)
        self.assertEqual(held["X"].value, 40)
        self.assertEqual(audit.movement(held, order("blocked", 0), math.nan), (0, 0, 0))
        self.assertEqual(
            audit.movement(held, order("exit", -36, 0.4, 4), math.nan), (35.6, 0.4, 4)
        )
        self.assertFalse(held)

    def test_fail_inconsistent_movement(self):
        for raw, trade in (
            (math.nan, order("buy", 12)),
            (math.nan, order("exit", -40)),
            (5, order("exit", -45, 0, 5)),
            (5, order("sell", -51)),
            (5, order("final", -40)),
            (5, order("blocked", 0)),
        ):
            with self.assertRaises(ValueError):
                audit.movement({"X": audit.Holding(10, 5)}, trade, raw)

    def test_daily_countercheck(self):
        local = []
        record = {
            "ticker": "X",
            "previous": "2000-01-03",
            "historical": "1",
            "archived": 1.1,
            "reference": 1.2,
            "basis": "exemple",
            "gap_bp": -1000,
        }
        prior = {"net": "500", "date": "2000-01-03"}
        audit.amount(
            local,
            "historical",
            record,
            {"X": audit.Holding(10, 10)},
            {"X": audit.Holding(10, 11)},
            prior,
            "2000-01-04",
        )
        self.assertAlmostEqual(local[0]["difference_jour_usd"], -10)
        self.assertAlmostEqual(local[0]["difference_jour_pb"], -200)
        with self.assertRaises(ValueError):
            audit.amount(local, "historical", record, {}, {}, prior, "2000-01-04")

    def test_lead_shrinks_despite_gain(self):
        early = audit.linked(100, 135, 100, 110, 132, 40, 2, 3)
        late = audit.linked(135, 145, 110, 132, 132, 15, 3, 2)
        self.assertAlmostEqual(early["avance"], 30)
        self.assertAlmostEqual(late["avance"], -17)
        self.assertAlmostEqual(early["avance"] + late["avance"], 145 - 132)
        self.assertAlmostEqual(early["frais"], -2.4)
        self.assertAlmostEqual(early["indice"], -12)
        with self.assertRaisesRegex(ValueError, "Variation"):
            audit.linked(100, 135, 100, 110, 132, 40, 0, 3)


class Evidence(unittest.TestCase):
    def table(self, key):
        with (audit.HERE / (key + ".csv")).open() as stream:
            return list(csv.DictReader(stream))

    def test_completeness(self):
        annual = self.table("annees")
        amounts = self.table("bilans")
        segments = self.table("segments")
        self.assertEqual(len(annual), 134)
        self.assertEqual(sum(int(r["soldes"]) for r in amounts), 33779)
        self.assertEqual(sum(int(r["ecritures"]) for r in amounts), 15845)
        for item in amounts:
            for table in (annual, segments):
                rows = [r for r in table if r["compte"] == item["compte"]]
                self.assertAlmostEqual(
                    sum(float(r["avance"]) for r in rows),
                    float(item["solde"]) - float(item["reference"]),
                    places=4,
                )
        self.assertLess(
            float(
                next(
                    r["avance"]
                    for r in segments
                    if r["compte"] == "H55_97" and r["debut"] == "2018"
                )
            ),
            0,
        )

    def test_local_effects_are_not_cumulative(self):
        facts = self.table("ecarts")
        self.assertEqual(len(facts), 205)
        self.assertEqual(len({(r["date"], r["symbole"]) for r in facts}), 69)
        source = json.loads((audit.HERE.parent / "classements/ford.json").read_text())
        for r in facts:
            if r["symbole"] == "F":
                key = audit.LOGS[r["compte"]]
                self.assertAlmostEqual(
                    float(r["difference_jour_usd"]),
                    float(source["expositions"][key]["difference_jour_usd"]),
                    delta=0.002,
                )


if __name__ == "__main__":
    unittest.main()
