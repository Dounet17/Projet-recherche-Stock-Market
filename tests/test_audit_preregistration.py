"""L'antériorité doit suivre la filiation des révisions, y compris lors de fusions."""

import csv
import sys
import unittest
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "reports"))
import audit_preregistration as chronology


class Chronologie(unittest.TestCase):
    def setUp(self):
        self.graph = chronology.ancestry(
            [
                "origine",
                "avant origine",
                "parallele origine",
                "publication avant",
                "fin publication parallele",
            ]
        )

    def test_strict_ancestor(self):
        self.assertEqual(self.graph["publication"], {"origine", "avant"})
        self.assertEqual(
            self.graph["fin"], {"origine", "avant", "publication", "parallele"}
        )
        self.assertEqual(
            chronology.stage(self.graph, "publication", "avant", "avant"),
            "registre_et_protocole",
        )
        self.assertEqual(
            chronology.stage(self.graph, "publication", "avant", "parallele"),
            "protocole_seul",
        )
        self.assertEqual(
            chronology.stage(self.graph, "publication", "publication", "publication"),
            "meme_revision",
        )
        self.assertEqual(
            chronology.stage(self.graph, "publication", "parallele", "avant"),
            "sans_anteriorite",
        )

    def test_parallel_introductions(self):
        self.assertIsNone(chronology.oldest(self.graph, []))
        self.assertEqual(
            chronology.oldest(self.graph, ["origine", "avant", "parallele"]), "origine"
        )
        with self.assertRaises(ValueError):
            chronology.oldest(self.graph, ["avant", "parallele"])

    def test_code_and_protocol_hashes_only(self):
        sha = "9" * 64
        data = {
            "code": {"src/a.py": sha, "reports/b.md": sha},
            "data/file.parquet": sha,
            "report": "absent",
        }
        self.assertEqual(dict(chronology.extract_hashes(data)), data["code"])
        for bad in ("reports/../../secret.py", "/tmp/test.py", "data/recherche.py"):
            with self.assertRaisesRegex(ValueError, "Chemin inattendu"):
                dict(chronology.extract_hashes({bad: sha}))

    def test_archived_evidence(self):
        with (chronology.OUT / "registre.csv").open() as stream:
            records = {x["id"]: x for x in csv.DictReader(stream)}
        self.assertEqual(len(records), 53)
        self.assertEqual(
            Counter(x["niveau"] for x in records.values()),
            {"meme_revision": 9, "protocole_seul": 4, "registre_et_protocole": 40},
        )
        self.assertEqual(records["H03"]["protocole_avant"], "")
        self.assertEqual(records["H51"]["protocole_avant"][:7], "9bf94cc")
        self.assertEqual(records["H51"]["premier_resultat"][:7], "db40e58")
        self.assertEqual(
            records["H42"]["premier_resultat"],
            records["H42"]["premier_resultat_registre"],
        )
        self.assertNotEqual(
            records["H42"]["premier_resultat"], records["H42"]["premiere_archive"]
        )
        with (chronology.OUT / "empreintes.csv").open() as stream:
            checks = list(csv.DictReader(stream))
        self.assertEqual(len(checks), 100)
        self.assertTrue(
            all(
                line["revision_commune"]
                and line["revision_commune"] != line["premier_resultat"]
                for line in checks
            )
        )
        self.assertEqual(
            {line["fichier"] for line in checks if line["meme_a_publication"] == "0"},
            {"reports/run_public_rotation.py", "src/public_rules.py"},
        )


if __name__ == "__main__":
    unittest.main()
