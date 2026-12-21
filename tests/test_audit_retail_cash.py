"""Contrôles de trésorerie H51 avec un journal minuscule et des montants entiers."""

import sys
import unittest
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "reports"))
import audit_retail_cash as audit


class DatesDeReglement(unittest.TestCase):
    def test_calendar_pre_and_post_t1(self):
        days = ["2024-05-23", "2024-05-24", "2024-05-28", "2024-05-29"]
        self.assertEqual(audit.due("2024-05-23", days), "2024-05-28")
        self.assertEqual(audit.due("2024-05-24", days), "2024-05-29")
        self.assertEqual(audit.due("2024-05-28", days), "2024-05-29")
        self.assertIsNone(audit.due("2024-05-29", days))

    def test_banking_holidays(self):
        for day in (
            "2024-10-14",
            "2024-11-11",
            "2018-11-12",
            "2022-06-20",
            "2022-11-12",
        ):
            self.assertFalse(audit.commercial(day))
        for day in ("2023-11-10", "2023-11-13", "2021-06-18", "2023-10-16"):
            self.assertTrue(audit.commercial(day))

    def test_cents(self):
        self.assertEqual(audit.fee(10000, False), 5)
        self.assertEqual(audit.fee(10001, False), 6)
        self.assertEqual(audit.fee(10001, True), 511)
        self.assertEqual(audit.half_up(Decimal("2480.5")), 2481)


class Journal(unittest.TestCase):
    def setUp(self):
        self.days = ["2024-12-27", "2024-12-30", "2024-12-31"]
        first, mid, last = self.days
        self.tape = {
            ("TEST", day): (Decimal(99), 100, "X", "16:00") for day in (mid, last)
        }
        buy = {
            "side": "buy",
            "symbol": "TEST",
            "case": "base",
            "signal": first,
            "date": mid,
            "prepared": first,
            "budget": 1000000,
            "quantity": 95,
            "price": 990000,
            "size": 100,
            "limit": 10500,
            "last": 1000000,
            "flow": -940971,
            "fee": 471,
            "outcome": "filled",
        }
        self.orders = {
            mid: buy,
            last: dict(
                buy,
                side="sale",
                prepared=mid,
                date=last,
                limit=0,
                budget=59029,
                flow=940029,
            ),
        }
        common = {
            "symbol": "",
            "shares": 0,
            "mark": 0,
            "factor": 1,
            "fees": 0,
            "cash": 1000000,
            "net": 1000000,
            "distribution": 0,
            "income": 0,
        }
        self.rows = [
            dict(common, date=first),
            dict(
                common,
                date=mid,
                symbol="TEST",
                shares=95,
                mark=990000,
                cash=59029,
                fees=471,
                net=999529,
            ),
            dict(
                common,
                date=last,
                cash=999058,
                fees=942,
                distribution=1425,
                income=1425,
                net=1000483,
            ),
        ]
        self.rates = {
            ("TEST", mid): (Decimal(1), last),
            ("TEST", last): (Decimal("0.15"), "2025-01-08"),
        }

    def book(self):
        return audit.reconcile(
            "base", self.rows, self.orders, self.tape, self.rates, self.days
        )

    def test_right_belongs_to_previous_close(self):
        deals, income, balance = self.book()
        self.assertEqual(len(income), 1)
        self.assertEqual(income[0]["detachement"], self.days[-1])
        self.assertEqual(deals[-1]["reglement_estime"], "après période")
        self.assertEqual(balance["vente_a_recevoir"], 940029)
        self.assertEqual(balance["dividendes_a_recevoir"], 1425)
        self.assertEqual(balance["solde_hors_dividendes"], 59029)
        self.assertEqual(balance["valeur_centimes"], 1000483)

    def test_unavailable_money_cannot_fund_buy(self):
        self.orders[self.days[1]]["budget"] += 1
        with self.assertRaisesRegex(ValueError, "Budget"):
            self.book()

    def test_budget_not_exceeded_at_limit_even_with_fees(self):
        self.orders[self.days[1]].update(quantity=96, fee=476, flow=-950876)
        with self.assertRaisesRegex(ValueError, "Quantité"):
            self.book()

    def test_insufficient_auction_volume(self):
        self.tape[("TEST", self.days[1])] = Decimal(99), 94, "X", "16:00"
        self.orders[self.days[1]]["size"] = 94
        with self.assertRaisesRegex(ValueError, "volume"):
            self.book()

    def test_wrong_date_or_price_caught(self):
        sale = self.orders[self.days[-1]]
        sale["prepared"] = self.days[-1]
        with self.assertRaisesRegex(ValueError, "Préparation"):
            self.book()
        sale.update(prepared=self.days[1], price=989999)
        with self.assertRaisesRegex(ValueError, "Prix"):
            self.book()

    def test_sale_cannot_exceed_inventory(self):
        self.orders[self.days[-1]].update(quantity=94, fee=466, flow=930134)
        with self.assertRaisesRegex(ValueError, "Position"):
            self.book()


if __name__ == "__main__":
    unittest.main()
