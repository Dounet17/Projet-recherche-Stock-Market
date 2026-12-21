"""Vérification de la conversion aux deux dates, sans accès à des cours."""

import sys
import unittest
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "reports"))
import translate_passive_eur as fx


class TranslationTests(unittest.TestCase):
    def test_constant_exchange_rate_and_round_trip_fees(self):
        rate = Decimal("1.2")
        self.assertEqual(fx.convert(Decimal(15000), rate, rate, 0), 15000)
        self.assertEqual(fx.convert(Decimal(10000), rate, rate, 100), 9801)
        with self.assertRaises(ValueError):
            fx.convert(Decimal(10000), rate, rate, 10000)

    def test_quote_direction_and_ties(self):
        rows = list(fx.translated("study", "r", {"C": Decimal(5000), "B": Decimal(10000),
                                                 "A": Decimal(10000)}, Decimal(2), Decimal(1)))
        self.assertEqual([x["rank"] for x in rows], [1, 1, 3])
        self.assertEqual(rows[0]["eur_0bp"], "20000.000000")
        self.assertEqual(rows[0]["fx_effect_eur"], "10000.000000")

    def test_only_exact_dates_and_unambiguous_balances(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "artificial.csv"
            path.write_text("KEY,TIME_PERIOD,OBS_VALUE,OBS_STATUS\n"
                            "EXR.D.USD.EUR.SP00.A,2018-01-03,1.2,A\n"
                            "EXR.D.USD.EUR.SP00.A,2024-12-31,1.0,A\n")
            with self.assertRaises(ValueError):
                fx.rates(path)
            for content in ("", "A,1\nA,2\n", "A,NaN\n"):
                path.write_text("key,value\n" + content)
                with self.assertRaises(ValueError):
                    fx.accounts(path, "key", "value", ("A",))


if __name__ == "__main__":
    unittest.main()
