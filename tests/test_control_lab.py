"""Tester les garde-fous sur des doubles en mémoire uniquement."""

import os
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "reports"))
import control_lab as audits


class LectureBornee(unittest.TestCase):
    path = audits.ROOT / "data/lab_daily_adjusted.parquet"

    def test_filter_applied_before_dataframe(self):
        df = pd.DataFrame({"date": pd.to_datetime(["2019-01-03", "2024-12-31"])})
        reader = Mock(return_value=df)
        call = audits.lecteur_borne(reader)
        self.assertIs(call(self.path), df)
        reader.assert_called_once_with(
            self.path, filters=[("date", "<=", pd.Timestamp("2024-12-31"))]
        )
        with self.assertRaises(ValueError):
            call(self.path, filters=[])
        reader.assert_called_once()

    def test_broken_filter_or_missing_date(self):
        for v in ("2025-01-01", None):
            reader = Mock(return_value=pd.DataFrame({"date": pd.to_datetime([v])}))
            with self.assertRaises(ValueError):
                audits.lecteur_borne(reader)(self.path)

    def test_ordinary_file(self):
        reader = Mock()
        audits.lecteur_borne(reader)("synthetique.parquet", columns=["prix"])
        reader.assert_called_once_with("synthetique.parquet", columns=["prix"])

    def test_guards(self):
        for p in (
            ".env",
            "data/lab_holdout/aaa.parquet",
            "reports/lab_2026-11/remaining/H24/prospective/test.csv",
        ):
            with self.assertRaises(PermissionError):
                audits.controle_ouvertures("open", (audits.ROOT / p, "rb", os.O_RDONLY))
        with self.assertRaises(PermissionError):
            audits.controle_ouvertures("socket.connect", ())
        with self.assertRaises(PermissionError):
            audits.controle_ouvertures(
                "open", (audits.ROOT / "web/index.html", "w", os.O_WRONLY)
            )
        with self.assertRaises(ValueError):
            audits.programme("rotations", "inconnu")

    def test_no_run_without_verification(self):
        for program in audits.groupes()["rotations"]:
            if program.startswith("run_"):
                self.assertEqual(audits.arguments(program), ["--verify"])


if __name__ == "__main__":
    unittest.main()
