"""Pièces et journal d’écritures fictif pour les contrôles de retrait de H53 et H55."""

import csv
import sys
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "reports"))
import audit_exit_evidence as exits


class Sorties(unittest.TestCase):
    def setUp(self):
        self.days = pd.date_range("2019-01-07", periods=5)
        self.members = pd.DataFrame(
            [["TEST", self.days[0], self.days[3]]], columns=["ticker", "start", "end"]
        )
        self.bars = pd.DataFrame(
            {
                "date": self.days[:3],
                "close": [25.0, 20.0, 20.0],
                "adj_close": [25.0, 20.0, 20.0],
                "volume": [1000, 900, None],
                "source": ["test", "test", "carried-patch"],
            }
        )
        self.tape = pd.DataFrame(
            [
                [
                    "TEST",
                    self.days[0],
                    "buy",
                    Decimal(250),
                    Decimal(0),
                    Decimal("0.25"),
                ],
                [
                    "TEST",
                    self.days[1],
                    "sell",
                    Decimal(-40),
                    Decimal(0),
                    Decimal("0.04"),
                ],
                ["TEST", self.days[2], "blocked", Decimal(0), Decimal(0), Decimal(0)],
            ],
            columns=["id", "date", "side", "amount", "loss", "fees"],
        )
        self.row = SimpleNamespace(
            id="TEST",
            date=self.days[3],
            amount=Decimal(-144),
            fees=Decimal("0.144"),
            loss=Decimal(16),
        )

    def verify(self):
        return exits.audit_row(
            self.row,
            self.tape,
            {"TEST": self.bars},
            {exits.RECENT: self.members},
            self.days,
        )

    def test_payments_before_and_after_costs(self):
        r = self.verify()
        self.assertEqual(r["cession_avant_frais_usd"] + r["decote_usd"], 160)
        self.assertEqual(r["seances_ecoulees"], 2)
        self.assertEqual(r["seances_sans_ligne"], 1)
        self.assertEqual(r["lignes_reportees_ecartees"], 1)
        self.assertEqual(r["ordre_bloque"], "2019-01-09")
        for field in ("amount", "loss", "fees"):
            with (
                self.subTest(field=field),
                patch.object(
                    self.row, field, getattr(self.row, field) + Decimal("0.01")
                ),
                self.assertRaisesRegex(ValueError, "montants"),
            ):
                self.verify()

    def test_no_haircut_when_fresh_close(self):
        self.bars.loc[3] = [self.days[3], 20.0, 20.0, 1000.0, "test"]
        with self.assertRaisesRegex(ValueError, "présence de cours"):
            self.verify()
        self.row.amount = Decimal(-160)
        self.row.loss = Decimal(0)
        self.row.fees = Decimal("0.16")
        self.tape = self.tape.iloc[:2]
        self.assertEqual(self.verify()["seances_ecoulees"], 0)

    def test_unavailable_close_and_blocked_movement(self):
        self.bars.loc[1, "adj_close"] = 19
        with self.assertRaisesRegex(ValueError, "unité terminale"):
            self.verify()
        self.bars.loc[1, "adj_close"] = 20
        self.tape.loc[2, "amount"] = Decimal(1)
        with self.assertRaisesRegex(ValueError, "blocage"):
            self.verify()
        self.tape.loc[2, "amount"] = Decimal(0)
        self.bars.loc[3] = [self.days[4], 20.0, 20.0, 900.0, "test"]
        with self.assertRaisesRegex(ValueError, "cotation après retrait"):
            self.verify()

    def test_check_boundaries_and_sign(self):
        self.tape.loc[0, "amount"] = Decimal(-250)
        with self.assertRaisesRegex(ValueError, "sens"):
            self.verify()
        self.members.loc[0, "end"] = self.days[-1]
        with self.assertRaisesRegex(ValueError, "borne"):
            self.verify()

    def test_archive_has_one_evidence_per_unpriced_exit(self):
        facts = exits.facts()
        with (exits.HERE / "retraits.csv").open() as stream:
            missing = {
                r["id"] for r in csv.DictReader(stream) if float(r["decote_usd"]) > 0
            }
        self.assertEqual(set(facts), missing)
        self.assertTrue({"FOX-201903", "FOXA-201903"} <= missing)
        self.assertEqual(len(facts), 46)

    def test_broken_evidence(self):
        records = list(exits.facts().values())
        with (
            tempfile.TemporaryDirectory() as temp,
            patch.object(exits, "HERE", Path(temp)),
        ):
            for key, bad in [
                ("id", records[1]["id"]),
                ("contrepartie", "?"),
                ("preuve", "sans cote"),
                ("date_operation", "inconnue"),
                ("lien_1", "file:///sans_piece"),
                ("reserve", ""),
                ("operation", "absent|corrompu"),
            ]:
                with self.subTest(field=key):
                    with (exits.HERE / "pieces.csv").open("w", newline="") as stream:
                        writer = csv.DictWriter(stream, fieldnames=list(records[0]))
                        writer.writeheader()
                        writer.writerows([{**records[0], key: bad}, *records[1:]])
                    with self.assertRaises(ValueError):
                        exits.facts()


if __name__ == "__main__":
    unittest.main()
