"""Tester l'import des preuves avec des fichiers minuscules créés dans un dossier temporaire."""

import csv
import gzip
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "reports"))

from overview_native import archive


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class ImportArchives(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.folder = self.root / "rapports" / "results"
        self.folder.mkdir(parents=True)
        self.proto = self.folder.parent / "protocole.md"
        self.proto.write_text("Test unitaire des archives.")
        self.labels = self.folder.parent / "catalogue.json"
        self.record = {
            "id": "H55",
            "statut": "nulle",
            "titre": "Fichier synthétique",
            "protocole": self.proto.relative_to(self.root).as_posix(),
            "variantes_max": "1",
            "resultat": "Archive de test",
            "rapport": "",
        }
        self.monthly = "period,case,month,net\nfull,base,2017-12,10000\nfull,base,2018-01,9950\nfull,base,2018-02,9900\n"
        self.totals = "period,case,net,sp500,fees,orders,drawdown\nfull,base,9900,11000,7,2,-0.01\n"
        self.manifest = {
            "id": self.record["id"],
            "status": "nulle",
            "type_resultat": "portefeuille",
            "declaration": dict(self.record, statut="protocole_fige", resultat=""),
            "version": 1,
            "variantes": 1,
            "code": {self.record["protocole"]: sha(self.proto)},
            "inputs": {"sources_absentes.parquet": "sans lecture de données brutes"},
        }
        self.publish()

    def publish(self, files=None):
        if files is None:
            files = {"monthly.csv": self.monthly, "accounts.csv": self.totals}
        outputs = {}
        for name, content in files.items():
            dest = self.folder / name
            if name.endswith(".gz"):
                dest.write_bytes(gzip.compress(content.encode()))
            else:
                dest.write_text(content)
            outputs[name] = sha(dest)
        self.manifest["outputs"] = outputs
        self.save()

    def save(self):
        (self.folder / "manifest.json").write_text(json.dumps(self.manifest))

    def load(self):
        return archive(self.record, root=self.root)

    def test_entire_account(self):
        (r,) = self.load()["rows"]
        self.assertEqual(
            (r["key"], r["start"], r["end"]), ("h55-base", "2018-01", "2018-02")
        )
        self.assertEqual(r["values"], [10000, 9950, 9900])
        self.assertEqual(r["details"]["2018-01/2018-02"]["reference"], 11000)
        self.assertEqual(r["details"]["2018-01/2018-02"]["orders"], 2)

    def test_gzip_and_own_restart(self):
        self.labels.write_text(
            json.dumps({"scenarios": {"base": "Règle"}, "note": "archive"})
        )
        self.publish(
            {
                "monthly.csv.gz": self.monthly
                + "short,base,2018-01,10000\nshort,base,2018-02,10400\n",
                "accounts.csv": self.totals + "short,base,10400,10500,1,1,0\n",
            }
        )
        (r,) = self.load()["rows"]
        self.assertEqual((r["name"], r["note"]), ("Règle", "archive"))
        self.assertEqual(r["origins"], {"2018-02": [10000, 10400]})
        self.assertEqual(r["values"][-1], 9900)

    def test_non_financial_records(self):
        for kind in ("operation", "prevision", "evenement"):
            with self.subTest(kind=kind):
                self.manifest["type_resultat"] = kind
                self.publish(
                    {
                        "mesures.csv": "periode,indicateur,valeur,unite,decimales\n2019–2020,Nombre,45,cas,0\n"
                    }
                )
                study = self.load()
                self.assertEqual(study["rows"], [])
                self.assertEqual(study["kind"], kind)
                self.assertEqual(study["measures"][0]["valeur"], "45")
                self.assertEqual(study["measureSource"], "rapports/results/mesures.csv")
        for value in ("nan", "inf", ""):
            self.publish(
                {
                    "mesures.csv": f"periode,indicateur,valeur,unite,decimales\n2019–2020,Nombre,{value},cas,0\n"
                }
            )
            with self.assertRaises(ValueError):
                self.load()

    def test_manifest_and_output_tampering(self):
        for field, value in (
            ("id", "H51"),
            ("version", 10),
            ("variantes", 2),
            ("variantes", 0),
            ("status", "reussie"),
            ("type_resultat", "inconnu"),
            ("declaration", {"id": "H55"}),
        ):
            with self.subTest(field=field):
                old = self.manifest[field]
                self.manifest[field] = value
                self.save()
                with self.assertRaises(ValueError):
                    self.load()
                self.manifest[field] = old
        self.save()
        (self.folder / "accounts.csv").write_text(self.totals.replace("9900", "9901"))
        with self.assertRaisesRegex(ValueError, "sortie modifiée"):
            self.load()
        self.publish()
        self.proto.write_text("Après le test")
        with self.assertRaisesRegex(ValueError, "protocole modifié"):
            self.load()

    def test_symlinks(self):
        for path in (
            self.folder / "manifest.json",
            self.proto,
            self.folder / "accounts.csv",
            self.folder,
        ):
            with self.subTest(path=path):
                other = path.with_suffix(".autre")
                path.rename(other)
                path.symlink_to(other)
                with self.assertRaises(ValueError):
                    self.load()
                path.unlink()
                other.rename(path)
        self.record["protocole"] = "../sortie/protocole.md"
        with self.assertRaisesRegex(ValueError, "hors du projet"):
            self.load()

    def test_ambiguous_label_or_data(self):
        self.publish(
            {
                "monthly.csv": self.monthly,
                "monthly.csv.gz": self.monthly,
                "accounts.csv": self.totals,
            }
        )
        with self.assertRaisesRegex(ValueError, "seule série"):
            self.load()
        self.publish()
        for options in (
            {"titre": "inconnu"},
            {"notes": {"base": 1}},
            {"scenarios": {"autre": "erreur"}},
        ):
            with self.subTest(options=options):
                self.labels.write_text(json.dumps(options))
                with self.assertRaises(ValueError):
                    self.load()

    def test_errors_before_rounding(self):
        for old, new in (
            ("2018-02", "2018-04"),
            ("2018-01", "2017-12"),
            ("10000", "10000.00001"),
            ("9900", "9899"),
            ("9950", "nan"),
            ("9950", "-1"),
            ("9950", "inf"),
        ):
            with self.subTest(new=new):
                self.publish(
                    {
                        "monthly.csv": self.monthly.replace(old, new),
                        "accounts.csv": self.totals,
                    }
                )
                with self.assertRaises(ValueError):
                    self.load()
        for old, new in (
            ("11000", "0"),
            (",2,", ",1.3,"),
            (",7,", ",-1,"),
            ("-0.01", "0.1"),
            ("-0.01", "-1.1"),
            ("full", "autre"),
        ):
            with self.subTest(new=new):
                self.publish(
                    {
                        "monthly.csv": self.monthly,
                        "accounts.csv": self.totals.replace(old, new),
                    }
                )
                with self.assertRaises(ValueError):
                    self.load()

    def test_original_h55(self):
        with (ROOT / "reports/lab_2026-11/registre_hypotheses.csv").open() as stream:
            record = next(r for r in csv.DictReader(stream) if r["id"] == "H55")
        rows = archive(record)["rows"]
        self.assertEqual(len(rows), 9)
        (central,) = [r for r in rows if not r["extra"]]
        self.assertEqual(round(central["values"][-1]), 8699084)
        self.assertEqual(round(central["origins"]["2018-01"][-1]), 20321)
        self.assertEqual(round(central["spans"]["1997-01/2017-12"][-1]), 73393)


if __name__ == "__main__":
    unittest.main()
