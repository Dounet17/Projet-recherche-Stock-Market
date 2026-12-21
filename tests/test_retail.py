"""Entrées, contrôle horaire et réconciliation H51 sur une archive fictive uniquement."""

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "reports"), str(ROOT / "src")]
import run_retail as run

from retail import Tape
from retail_inputs import raw_auctions


def synthetic():
    # 1 761 séances sur sept ans et un jour de référence, sans calendrier de marché.
    previous = pd.bdate_range(end="2017-12-29", periods=400)
    recent = pd.bdate_range("2018-01-02", "2024-12-31")
    sample = recent[np.linspace(0, len(recent) - 1, 1761, dtype=int)]
    days = previous.append(sample)
    names = ("A", "B", "C", "D", "E", "TSLA", "NVDA", "SPY", "")
    size = (len(days), len(names))
    time = np.arange(len(days))[:, None]
    offset = np.arange(len(names))[None, :] * 20
    marks = np.rint(10000 * (100 + 5 * np.sin((time + offset) / 22))).astype(np.int64)
    marks[:, -1] = 0
    income = np.zeros_like(marks)
    income[500::33, :-1] = 110_010
    market = Tape(
        days,
        names,
        marks,
        marks.copy(),
        np.full(size, 500_000),
        np.ones_like(marks),
        income,
        np.ones(size, dtype=bool),
    )
    docs = {}
    rows = []
    for i in np.flatnonzero((days.year >= 2018) & ~days.to_period("M").duplicated()):
        before = days[i].to_period("M").start_time
        doc = pd.Series(
            {
                "as_of": before - pd.Timedelta(days=70),
                "filed": before - pd.Timedelta(days=10),
                "accession": "SAMPLE",
            }
        )
        docs[i] = doc, names[:7]
        rows.append(
            {
                "period": "design",
                "code": "H47",
                "decision": market.date(i),
                "accession": "SAMPLE",
                "candidates": "|".join(names[:7]),
                "selected": names[i % 7],
            }
        )
    return (
        market,
        docs,
        np.linspace(100, 111, len(days)),
        {"no_mark": 0, "exits": 0},
    ), pd.DataFrame(rows)


class Retail(unittest.TestCase):
    def test_no_future_changes_to_clock(self):
        day = pd.Timestamp("2020-07-07")
        # La majorité sur tout le tableau diffère de la majorité de référence.
        rows = pd.DataFrame(
            [
                {
                    "security_id": s + "#0",
                    "symbol": s,
                    "date": day,
                    "close_time": f"2020-07-07T{hour:02d}:00:00Z",
                    "close_price": 101.125,
                    "bar_close": 100.1225,
                    "close_size": 20,
                    "matched": True,
                }
                for s, hour in zip("ABCDE", [20, 20, 17, 17, 17], strict=True)
            ]
        )
        marks, price, size, quality = raw_auctions(
            rows, pd.DatetimeIndex([day]), (*"ABCDE", ""), ("A", "B")
        )
        self.assertEqual(quality["clock_disagreement"], 5)
        self.assertEqual(quality["rejected_time"], 3)
        self.assertEqual(price.tolist(), [[1011250, 1011250, 0, 0, 0, 0]])
        self.assertEqual(size.tolist(), [[20, 20, 0, 0, 0, 0]])
        self.assertEqual(marks[0, 2], 1001225)
        rows.loc[0, "symbol"] = "FB"
        with self.assertRaises(ValueError):
            raw_auctions(rows, pd.DatetimeIndex([day]), (*"ABCDE", ""), ("A", "B"))

    def test_future_and_unrelated_issues_do_not_affect_a_decision(self):
        (market, docs, _, _), archive = synthetic()
        original = run.decisions(market, docs, archive)[-1]
        cut = list(docs)[43]
        market.marks[cut + 1 :, :-1] *= 7
        market.splits[cut + 1 :, 0] = 1
        market.splits[cut + 1, 0] = 4
        market.members[cut + 1 :, 0] = False
        market.marks[:, -2] *= 4
        changed = run.decisions(market, docs, archive)[-1]
        pd.testing.assert_frame_equal(original.iloc[:44], changed.iloc[:44])
        archive.loc[2, "candidates"] = "B|A|C|D|E|TSLA|NVDA"
        with self.assertRaises(ValueError):
            run.decisions(market, docs, archive)

    def test_archive_roundtrip(self):
        market, archive = synthetic()
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            data = out / "sample.csv"
            archive.to_csv(data, index=False)
            with (
                patch.object(run, "market", return_value=market),
                patch.object(run, "COUNT", 43),
                patch.object(run, "H47", data),
            ):
                run.measure(out)
                manifest = {"outputs": {f.name: run.digest(f) for f in out.iterdir()}}
                (out / "manifest.json").write_text(json.dumps(manifest))
                accounts = run.verify(out)
                self.assertGreater(accounts.loc["base", "income"], 0)
                self.assertEqual(accounts.loc["spy", "orders"], 2)
                self.assertEqual(
                    accounts.loc["no_income", "net"],
                    round(
                        accounts.loc["base", "net"] - accounts.loc["base", "income"], 2
                    ),
                )
                (out / "accounts.csv").write_text("fichier modifié")
                with self.assertRaises(ValueError):
                    run.verify(out)


if __name__ == "__main__":
    unittest.main()
