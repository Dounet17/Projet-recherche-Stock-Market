"""Rejeu de 53 ans, 44 départs glissants et passage par la classe commune sur données fictives."""

import csv
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "reports"), str(ROOT / "src")]
import run_long_rotation as run

import registry
from hypotheses import Hypothese
from long_rotation import benchmark, pick_record
from public_account import account
from public_rules import Market, plan, targets


def fake():
    rng = np.random.default_rng(855)
    dates = pd.bdate_range("1970-01-01", "2024-12-31")
    names = tuple(f"X{i:04d}" for i in range(44))
    bars = 100 * np.exp(
        np.cumsum(rng.normal(0.0001, 0.013, (len(dates), len(names))), axis=0)
    )
    sp = 1000 * np.exp(np.cumsum(rng.normal(0.00015, 0.01, len(dates))))
    market = Market(dates, names, bars, np.ones_like(bars, dtype=bool), sp)
    tr = pd.Series(sp, index=dates).loc["1996-12-31":]
    annual = pd.Series(rng.normal(0.035, 0.07, 25), index=range(1972, 1997))
    french = pd.Series(
        100 * np.exp(np.cumsum(rng.normal(0.0002, 0.011, len(dates)))), index=dates
    )
    return market, benchmark(annual, tr), tr, french, {"estimation": "artificiel"}


def prior(market, folder):
    before = folder / "H53"
    recent = folder / "H50"
    before.mkdir()
    recent.mkdir()
    picked = plan("H50", market, 1972, 1996)
    old = pick_record(market, picked, "historical").assign(case="base", code="H53")
    acct = account(
        market, targets("H50", picked), 1972, 1996, run.CASES["base"], record=True
    )
    daily = pd.DataFrame(
        {"date": acct.days, "period": "historical", "code": "H53", "net": acct.equity}
    )
    log = pd.DataFrame(
        acct.journal, columns=["date", "id", "side", "amount", "fees", "loss"]
    ).assign(period="historical", code="H53")
    for frame, file in [
        (old, "decisions.csv.gz"),
        (log, "trades.csv.gz"),
        (daily, "daily.csv.gz"),
    ]:
        frame.to_csv(before / file, index=False)
    new = pick_record(market, plan("H50", market, 1997, 2024), "full").assign(
        code="H50"
    )
    new.rename(columns={"selected": "asset_ids"}).to_csv(
        recent / "decisions.csv.gz", index=False
    )
    return before, recent


class Historical(unittest.TestCase):
    def test_market_and_archive(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            data = fake()
            before, recent = prior(data[0], root)
            protocol = root / "rule.md"
            protocol.write_text("Exemple")
            registry_path = root / "registry.csv"
            with registry_path.open("w") as stream:
                out = csv.DictWriter(stream, fieldnames=registry.COLUMNS)
                out.writeheader()
                out.writerow(
                    {
                        "id": "H55",
                        "inscrite_le": "2026-01-01",
                        "famille": "heuristique",
                        "titre": "Test sur titres artificiels",
                        "variantes_max": "1",
                        "inspiree_de_resultats_vus": "non",
                        "statut": "protocole_fige",
                        "protocole": "rule.md",
                    }
                )
            h = Hypothese.charger("H55", registre=registry_path, racine=root)
            study = run.LongStudy()
            study.protocole = protocol
            with (
                patch.object(run, "inputs", return_value=data) as reader,
                patch.object(run, "STUDY53", before),
                patch.object(run, "STUDY50", recent),
            ):
                report = h.tester(study, code=[Path(__file__)], sources=[])
                self.assertEqual(report, h.verifier(study))
                self.assertEqual(reader.call_count, 1)
            overlap = pd.read_csv(h.archive / "overlap_h50.csv")
            self.assertTrue(overlap.in_common.eq(20).all())
            self.assertEqual(len(pd.read_csv(h.archive / "ten_years.csv")), 44)


if __name__ == "__main__":
    unittest.main()
