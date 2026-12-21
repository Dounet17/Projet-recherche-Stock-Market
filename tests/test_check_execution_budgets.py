"""Contrôles des exigences de financement, sans exécuter de stratégie."""

import sys
import unittest
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "reports"))
import check_execution_budgets as control


def line(side, amount, fees, day="2020-01-03", asset="X"):
    return {"date": day, "id": asset, "side": side, "amount": amount, "fees": fees}


class Financing(unittest.TestCase):
    def test_requires_sale_after_fees(self):
        demand, paid, need, end = control.financing(
            12, [line("buy", 20, 2), line("sell", -11, 1)]
        )
        self.assertEqual((demand, paid, need, end), (22, 10, 10, 0))

    def test_cannot_use_unavailable_amounts(self):
        for order in [
            line("buy", 10, 2),
            line("sell", 3, 2),
            line("blocked", 1, 0),
            line("unknown", 0, 0),
        ]:
            with self.assertRaises(ValueError):
                control.financing(10, [order])

    def test_exit_already_reduced(self):
        self.assertEqual(control.financing(10, [line("exit", -19, 1)]), (0, 18, 0, 28))

    def test_track_changes_and_next_close(self):
        timing = ["2020-01-02", "2020-01-03", "2020-01-06", "2020-01-07"]
        daily = [
            {"date": d, "cash": c, "net": n}
            for d, c, n in zip(
                timing, [10000, 0, 0, 12000], [10000, 10000, 12000, 12000], strict=True
            )
        ]
        trades = [
            line("buy", 10000, 0),
            line("sell", -12000, 0, timing[2]),
            line("buy", 12000, 0, timing[2], "Y"),
            line("final", -12000, 0, timing[3], "Y"),
        ]
        choices = [
            {"decision": timing[i], "execution": timing[i + 1], "selected": name}
            for i, name in enumerate(["X", "Y"])
        ]
        row, examples = control.audit_book("H47", "sample", daily, trades, choices)
        self.assertEqual(row["jours_vente_necessaire"], 1)
        self.assertEqual(row["part_cloture"], 2)
        self.assertEqual(examples[1]["date"], timing[2])
        choices[0]["decision"] = timing[1]
        with self.assertRaisesRegex(ValueError, "Date du choix"):
            control.audit_book("H47", "sample", daily, trades, choices)


class Nominal(unittest.TestCase):
    def fixtures(self):
        d = pd.DataFrame(
            [
                {
                    "period": "design",
                    "date": "2018-01-03",
                    "ticker": k,
                    "symbol": k,
                    "side": "buy",
                    "quantity": v / 100,
                    "nominal": 100,
                    "quote": "barre" if k == "B" else "enchere",
                    "identity": "incertaine" if k == "C" else "directe",
                }
                for k, v in zip(
                    ["A", "B", "C", "D"], [10, 100.009, 200.02, 0.001], strict=True
                )
            ]
        )
        t = d[["date", "period", "ticker", "side"]].rename(columns={"ticker": "id"})
        t["amount"] = [10, 100.009, 200.02, 0.001]
        t["ajustement"] = "entree"
        return d, t

    def test_no_zero_shares_or_unverified_auctions(self):
        out, tiny = control.fractions(*self.fixtures())
        self.assertEqual(out[0]["lignes"], 4)
        self.assertEqual(out[0]["incompatibles_entiers"], 3)
        self.assertEqual(out[0]["moins_une_action"], 2)
        self.assertEqual(out[0]["encheres_identifiees"], 2)
        self.assertEqual(out[0]["moins_une_action_enchere"], 2)
        self.assertEqual(len(tiny), 2)

    def test_improper_quantity_or_matching(self):
        observations, tape = self.fixtures()
        with self.assertRaisesRegex(ValueError, "sans ordre"):
            control.fractions(observations.iloc[1:], tape)
        tape.loc[1, "amount"] += 0.01
        with self.assertRaisesRegex(ValueError, "Montant"):
            control.fractions(observations, tape)


if __name__ == "__main__":
    unittest.main()
