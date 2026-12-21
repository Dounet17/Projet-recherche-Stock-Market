"""Contrat de recherche sans aucun fichier financier."""

import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import registry
from hypotheses import Hypothese


class Forecast:
    type_resultat = "prevision"
    variantes = 1

    def __init__(self, path):
        self.protocole = path
        self.calls = []

    def resoudre(self):
        self.calls.append("resoudre")
        return [0.2, 0.75]

    def tester(self, choix, dossier):
        self.calls.append("tester")
        (dossier / "mesure.json").write_text(
            json.dumps(
                {
                    "brier": sum(
                        (a - b) ** 2 for a, b in zip(choix, [0, 1], strict=True)
                    )
                    / 2
                }
            )
        )
        return "nulle"

    def verifier(self, dossier):
        self.calls.append("verifier")
        return {
            "code": "H99",
            "status": "nulle",
            **json.loads((dossier / "mesure.json").read_text()),
        }


class Contract(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.file = self.root / "registry.csv"
        self.protocol = self.root / "protocol.md"
        self.protocol.write_text("Test fictif de Brier")
        self.signal = self.root / "signal.csv"
        self.signal.write_text("q")
        self.motor = Forecast(self.protocol)
        self.declare("protocole_fige")
        self.study = self.load()

    def declare(self, status):
        with self.file.open("w") as stream:
            out = csv.DictWriter(stream, fieldnames=registry.COLUMNS)
            out.writeheader()
            out.writerow(
                {
                    "id": "H99",
                    "inscrite_le": "2026-01-01",
                    "famille": "adaptative",
                    "titre": "Test de prévision",
                    "hypothese": "Prévision",
                    "variantes_max": "1",
                    "inspiree_de_resultats_vus": "non",
                    "statut": status,
                    "protocole": self.protocol.name,
                    "resultat": "résultat" if status in registry.DONE else "",
                }
            )

    def load(self):
        return Hypothese.charger("H99", registre=self.file, racine=self.root)

    def launch(self):
        return self.study.tester(
            self.motor, sources=[self.signal], code=[Path(__file__)]
        )

    def test_once_and_read_only(self):
        result = self.launch()
        self.assertAlmostEqual(result["brier"], 0.05125)
        self.assertEqual(self.motor.calls, ["resoudre", "tester", "verifier"])
        with self.assertRaises(FileExistsError):
            self.launch()
        self.declare("nulle")
        self.assertEqual(self.load().verifier(self.motor, sources=True), result)
        self.signal.unlink()
        self.assertEqual(self.study.verifier(self.motor), result)
        with self.assertRaises(RuntimeError):
            self.launch()
        self.assertEqual(self.motor.calls.count("resoudre"), 1)
        self.assertEqual(self.motor.calls.count("tester"), 1)

    def test_before_resolving(self):
        self.motor.variantes = 2
        with self.assertRaises(ValueError):
            self.launch()
        self.motor.variantes = 1
        self.motor.protocole = self.signal
        with self.assertRaises(ValueError):
            self.launch()
        self.motor.protocole = self.protocol
        (self.root / ".execution").touch()
        with self.assertRaises(FileExistsError):
            self.launch()
        self.assertFalse(self.motor.calls)
        self.assertFalse(self.study.archive.exists())

    def test_bad_evidence_does_not_change_verdict(self):
        self.launch()
        self.declare("echec")
        with self.assertRaises(ValueError):
            self.load().verifier(self.motor)
        self.signal.write_text("different")
        with self.assertRaises(ValueError):
            self.study.verifier(self.motor, sources=True)
        (self.study.archive / "mesure.json").write_text("{}")
        with self.assertRaises(ValueError):
            self.study.verifier(self.motor)

    def test_interruption_preserves_evidence(self):
        def stop(choix, dossier):
            (dossier / "temoin.txt").write_text("interruption")
            raise RuntimeError("interruption volontaire")

        self.motor.tester = stop
        with self.assertRaises(RuntimeError):
            self.launch()
        self.assertFalse(self.study.archive.exists())
        self.assertTrue((self.root / "interrompu" / "temoin.txt").exists())
        with self.assertRaises(FileExistsError):
            self.launch()
        self.assertEqual(self.motor.calls.count("resoudre"), 1)

    def test_all_entries_read_without_launch(self):
        table = registry.load()
        for code in table.id:
            self.assertEqual(Hypothese.charger(code).id, code)


if __name__ == "__main__":
    unittest.main()
