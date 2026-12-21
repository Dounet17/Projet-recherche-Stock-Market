"""Contrôles H44. Seuls des dépôts, cours et enchères artificiels sont utilisés."""

import json
import sys
import tempfile
import unittest
import zipfile
from datetime import date
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "reports")]

import run_stock_styles as runner
import stock_styles_data as store

from stock_styles import (
    TAGS,
    allocations,
    dated_names,
    decision,
    facts_by_accession,
    latest,
    snapshot,
    statement,
)


def raw_facts():
    data = {"facts": {}}
    for key, (namespace, label, unit) in TAGS.items():
        first = {
            "filed": "2020-02-20",
            "end": "2019-12-28",
            "form": "10-K",
            "accn": "current",
            "val": {"equity": 60, "operating": -12, "shares": 52, "shares_fy": 50}[key],
        }
        if key == "operating":
            first["start"] = "2018-12-30"
        if key == "shares":
            first["end"] = "2020-01-20"
        lines = [
            first,
            dict(first),
            dict(first, val=27, form="10-K/A"),
            dict(first, accn="elsewhere", val=400),
            dict(first, filed="2025-01-01", end="future", val=777),
            dict(first, filed="2020-02-19", val=-450),
            dict(first, filed=None, val=85),
        ]
        data["facts"].setdefault(namespace, {})[label] = {"units": {unit: lines}}
    return json.dumps(data).encode()


def split(symbol="A", day="2020-06-05", new=4, old=1, recorded=None):
    return {
        "symbol": symbol,
        "ex_date": pd.Timestamp(day),
        "process_date": pd.Timestamp(recorded or day),
        "new_rate": new,
        "old_rate": old,
    }


def synthetic():
    dates = pd.bdate_range("2019-12-01", "2021-01-04")
    day = pd.Timestamp("2020-12-31")
    syms = list("ABCDEFG")
    names = pd.DataFrame(
        {"symbol": syms, "symbol_key": syms, "cik": np.arange(7)},
        index=pd.Index([s + "#0" for s in syms], name="security_id"),
    )
    raw = pd.DataFrame(
        100 + np.arange(len(dates))[:, None] * np.linspace(0.06, 0.0, 7)[None, :],
        index=dates,
        columns=names.index,
    )
    volume = pd.DataFrame(200e6, index=dates, columns=names.index)
    annual = pd.DataFrame(
        {
            "cik": np.arange(7),
            "accession": [str(x) for x in range(7)],
            "filed": pd.Timestamp("2020-02-20"),
            "fiscal_end": pd.Timestamp("2019-12-28"),
            "shares_date": pd.Timestamp("2020-01-20"),
            "equity": [90, 80, 70, 40, 30, 20, 10],
            "shares": np.ones(7),
            "operating": [90, -40, 70, 75, 1, 1, -1],
            "status": "ok",
        }
    )
    return [day, names, annual, pd.DataFrame([split("ABSENT")]), raw.copy(), raw, volume, raw.lt(0)]


class Facts(unittest.TestCase):
    filed = date(2020, 2, 20)
    period = date(2019, 12, 31)

    def setUp(self):
        self.items = facts_by_accession(raw_facts())["current"]

    def calculate(self):
        return statement(self.items, self.filed, self.period)

    def test_exact_filing_cutoff_amendments_and_units(self):
        result = self.calculate()
        self.assertEqual((result["equity"], result["operating"], result["shares"]), (60, -12, 52))
        self.assertEqual(result["fiscal_end"], date(2019, 12, 28))
        self.assertEqual(result["shares_date"], date(2020, 1, 20))
        self.assertEqual(result["status"], "ok")
        self.assertEqual(statement({}, self.filed, None)["status"], "no_dated_instance")

    def test_dates_conflicts_and_comparatives(self):
        self.items["operating"].append((self.filed, date(2018, 12, 29), 134))
        self.assertEqual(self.calculate()["operating"], -12)
        self.items["equity"].append((self.filed, date(2019, 12, 28), 61))
        self.assertNotEqual(self.calculate()["status"], "ok")
        self.items["equity"] = [(self.filed, date(2019, 12, 28), -100)]
        self.assertNotEqual(self.calculate()["status"], "ok")
        self.items["equity"] = [
            (self.filed, date(2019, 12, 28), 100),
            (self.filed, date(2019, 12, 31), 101),
        ]
        self.assertEqual(self.calculate()["status"], "ambiguous_fiscal_end")

    def test_scaling_error_and_missing_cover(self):
        self.items["shares"] = [(self.filed, date(2020, 1, 20), 52_000)]
        self.assertEqual(self.calculate()["status"], "inconsistent_share_units")
        self.items["shares"] = [(self.filed, date(2019, 1, 1), 50)]
        self.assertNotEqual(self.calculate()["status"], "ok")

    def test_reject_quarterly_duration_and_other_unit(self):
        content = json.loads(raw_facts())
        lines = content["facts"]["us-gaap"]["OperatingIncomeLoss"]["units"]["USD"]
        for row in lines:
            row["start"] = "2019-10-01"
        values = facts_by_accession(json.dumps(content))["current"]
        self.assertNotIn("operating", values)
        content["facts"]["us-gaap"]["StockholdersEquity"]["units"] = {"EUR": lines}
        self.assertNotIn("equity", facts_by_accession(json.dumps(content))["current"])

    def test_zip_reader_original_and_missing(self):
        table = pd.DataFrame(
            {
                "cik": [1, 2],
                "accession": ["current", "absent"],
                "filed": [self.filed] * 2,
                "period": [self.period] * 2,
            }
        )
        with tempfile.TemporaryDirectory() as folder, patch.object(store, "DATA", Path(folder)):
            path = Path(folder) / store.ARCHIVE
            path.parent.mkdir(parents=True)
            with zipfile.ZipFile(path, "w") as archive:
                archive.writestr("CIK0000000001.json", raw_facts())
            processed = store.company_statements(table)
        self.assertEqual(processed.status.tolist(), ["ok", "no_original_facts"])

    def test_newest_incomplete_blocks_preceding(self):
        day, _, annual, *_ = synthetic()
        addition = annual.iloc[[0]].copy()
        addition["filed"] = day
        addition["status"] = "incomplete"
        annual = pd.concat([annual, addition])
        self.assertIn(0, latest(annual, day).index)
        self.assertNotIn(0, latest(annual, day + pd.Timedelta(days=1)).index)
        self.assertTrue(latest(annual, day + pd.Timedelta(days=300)).empty)
        duplicates = pd.concat([annual, annual.iloc[[1]]])
        self.assertNotIn(1, latest(duplicates, day).index)


class Sorting(unittest.TestCase):
    def test_dated_issuer_rejects_multiple_classes(self):
        day, names, *_ = synthetic()
        pairs = names.reset_index().assign(date=day)
        proof = pairs[["symbol_key", "cik"]].assign(filed=day - pd.Timedelta(days=50))
        proof.loc[1, "cik"] = 0
        proof.loc[6, "filed"] = day
        available = dated_names(day, pairs, proof.assign(allowed=True), proof)
        self.assertEqual(available.symbol.tolist(), list("CDEF"))

    def test_terciles_and_dates(self):
        args = synthetic()
        day, raw = args[0], args[5]
        q, n = snapshot(*args)
        self.assertEqual((n["eligible"], n["tercile"]), (7, 3))
        self.assertTrue(q.momentum_from.eq(pd.Timestamp("2019-12-31")).all())
        self.assertTrue(q.momentum_to.eq(pd.Timestamp("2020-11-30")).all())
        self.assertEqual(q[q.pick_momentum].symbol.tolist(), list("ABC"))
        self.assertEqual(q[q.pick_profitability].symbol.tolist(), list("ACD"))
        self.assertEqual(q[q.pick_book_market].symbol.tolist(), list("ABC"))
        self.assertAlmostEqual(q.weight.sum(), 1)
        self.assertAlmostEqual(q.iloc[0].weight, 1 / 3)
        self.assertAlmostEqual(q.iloc[0].capitalization, raw.loc[day, "A#0"])
        self.assertEqual(q.iloc[1].profitability, -0.5)

    def test_excludes_last_month_of_return_but_current_raw_price_matters(self):
        args = synthetic()
        original, _ = snapshot(*args)
        args[4].loc[args[0], "G#0"] *= 1.8
        args[5].loc[args[0], "G#0"] *= 1.8
        updated, _ = snapshot(*args)
        np.testing.assert_array_equal(original.momentum, updated.momentum)
        self.assertAlmostEqual(original.iloc[-1].book_market / updated.iloc[-1].book_market, 1.8)

    def test_no_future_requirements_or_adjusted_level_use(self):
        args = synthetic()
        original, _ = snapshot(*args)
        day = args[0]
        args[4]["D#0"] *= 16
        for frame in args[4:7]:
            frame.loc[frame.index > day, :] = np.nan
        args[3] = pd.DataFrame([split(day="2021-01-04")])
        args[2] = pd.concat([args[2], args[2].assign(filed=day, operating=9000)])
        actual, _ = snapshot(*args)
        pd.testing.assert_frame_equal(actual, original)

    def test_split_date_process_and_disagreement(self):
        args = synthetic()
        args[5].loc["2020-06-05":, "A#0"] /= 4
        args[3] = pd.DataFrame([split(), split()])
        q, _ = snapshot(*args)
        self.assertEqual(q.iloc[0].split_multiplier, 4)
        self.assertAlmostEqual(q.iloc[0].capitalization, args[4].at[args[0], "A#0"])
        args[3] = pd.DataFrame([split(recorded="2021-01-04")])
        self.assertNotIn("A", snapshot(*args)[0].symbol.to_list())
        args[3] = pd.DataFrame([split(), split(new=7)])
        self.assertNotIn("A", snapshot(*args)[0].symbol.to_list())

    def test_reverse_split_and_prior_cover(self):
        args = synthetic()
        args[5].loc["2020-06-05":, "C#0"] *= 8
        args[3] = pd.DataFrame([split("C", new=1, old=8), split("C", day="2020-01-17")])
        q, _ = snapshot(*args)
        self.assertEqual(q.loc[q.symbol.eq("C"), "split_multiplier"].item(), 1 / 8)

    def test_quality_and_missing_or_large_jump(self):
        args = synthetic()
        args[4].loc["2020-03-10", "C#0"] = np.nan
        args[4].loc["2020-03-10", "E#0"] *= 4
        args[6].loc[args[0], "A#0"] = 99e6
        args[5].loc[args[0], "D#0"] = 4.99
        q, _ = snapshot(*args)
        self.assertEqual(q.symbol.tolist(), list("BFG"))

    def test_uncertain_units_and_confirmed_dividend(self):
        args = synthetic()
        args[4].loc["2020-04-02":, "E#0"] *= 1.06
        self.assertNotIn("E", snapshot(*args)[0].symbol.to_list())
        args[7].loc["2020-04-02", "E#0"] = True
        self.assertIn("E", snapshot(*args)[0].symbol.to_list())

    def test_held_baskets_use_only_initial_weights(self):
        q, _ = snapshot(*synthetic())
        later = q.assign(decision=pd.Timestamp("2021-01-29")).copy()
        later["weight"] = later.weight.iloc[::-1].to_numpy()
        initial = q.decision.iloc[0]
        plans = allocations(pd.concat([q, later]), initial)
        self.assertEqual(len(plans["H44"]), 2)
        self.assertEqual(len(plans["mix_held"]), 1)
        self.assertEqual(plans["mix_held"][initial], plans["H44"][initial])
        self.assertEqual(set(plans["winners_held"][initial]), {"A#0", "B#0", "C#0"})
        self.assertEqual(len(plans["initial"][initial]), 7)


class Accounting(unittest.TestCase):
    def test_artificial_archive_months_and_accounting(self):
        days = pd.date_range("2017-12-29", "2024-12-31", freq="BME")
        openings = pd.date_range("2018-01-01", "2024-12-31", freq="BMS").to_series(index=None)
        openings.iloc[0] = pd.Timestamp("2018-01-02")
        openings.iloc[60] = pd.Timestamp("2023-01-03")
        dates = days.union(pd.DatetimeIndex(openings.to_numpy())).sort_values()
        scores, counts = snapshot(*synthetic())
        ids = [*scores.security_id, "SPY#0", "QQQ#0"]
        levels = pd.DataFrame(
            100 * np.exp(np.random.default_rng(44).normal(0, 0.01, (len(dates), len(ids))).cumsum(axis=0)),
            index=dates,
            columns=ids,
        )
        no = levels.lt(0)
        tape = SimpleNamespace(
            opens=levels,
            closes=levels,
            raw_open=levels,
            bar_opens=levels,
            bar_closes=levels,
            liquidity=levels * 2e6,
            from_auction=~no,
            alerts=no,
            gap_bps=levels * 0,
            symbol_changed=no,
            dividend=no,
            unsettled_jump=no,
            exits=pd.DataFrame(np.nan, index=ids, columns=["base", "pessimistic", "optimistic"]),
        )
        portfolio = pd.concat(
            [
                scores.assign(
                    decision=d,
                    filed=d - pd.Timedelta(days=1),
                    shares_date=d - pd.Timedelta(days=12),
                    fiscal_end=d - pd.Timedelta(days=30),
                )
                for d in days[:-1]
            ],
            ignore_index=True,
        )
        tables = runner.run_accounts(tape, portfolio, pd.Series(0.0, index=dates))
        tables.update(scores=portfolio, counts=pd.DataFrame([{**counts, "decision": d} for d in days[:-1]]))
        runner.validate(tables)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            (path / "artificial").write_bytes(b"synthetic")
            with patch.multiple(
                runner,
                LAB=path,
                OUTPUT=path / "results",
                INPUTS={},
                DATA=path,
                CODE=[],
                ARCHIVE=Path("artificial"),
            ):
                runner.publish(tables, {"id": "test"})
                self.assertEqual(len(tables["accounts"]), 126)
                self.assertEqual(len(tables["comparisons"]), 18)
                self.assertTrue((path / "results" / "manifest.json").is_file())

    def test_replacement_is_local_and_nonduplicating(self):
        dates = pd.bdate_range("2018-04-16", periods=4)
        raw = pd.DataFrame({"A": [50.0, 60.0, 20.0, 30.0]}, index=dates)
        adj = raw.copy()
        adj.loc[dates[2] :] *= 0.5
        tape = SimpleNamespace(
            closes=adj.copy(),
            opens=adj.copy(),
            bar_closes=adj.copy(),
            bar_opens=adj.copy(),
            raw_close=raw,
            dividend=raw.lt(0),
        )
        result = store.apply_distribution(tape, dates[2], "A", 40.0, False)
        self.assertEqual(result["open_before"], 0.5)
        self.assertEqual(result["open_after"], 3.0)
        self.assertEqual(tape.closes.A.tolist(), [50.0, 60.0, 60.0, 90.0])
        self.assertEqual(tape.raw_close.A.tolist(), [50.0, 60.0, 20.0, 30.0])
        self.assertFalse(tape.dividend.at[dates[2], "A"])

    def test_registered_gate_and_no_overwrite(self):
        with (
            patch.object(runner, "OUTPUT") as folder,
            patch.object(runner, "require", side_effect=RuntimeError("gate")),
        ):
            folder.exists.return_value = False
            with self.assertRaisesRegex(RuntimeError, "gate"):
                runner.main()
            folder.exists.return_value = True
            with self.assertRaises(FileExistsError):
                runner.main()

    def test_decision_requires_both_passives_and_penalty(self):
        groups = [
            ("primary", label)
            for label in ["central", "double_cost", "pessimistic_exit", "deferred_exit", "no_alert"]
        ]
        groups.append(("recent", "central"))
        accounts = pd.DataFrame(
            [
                (p, s, g, 10001.0 if g == "H44" else 10000.0)
                for p, s in groups
                for g in ("H44", "SPY", "initial")
            ],
            columns=["period", "spec", "portfolio", "final_usd"],
        )
        tests = pd.DataFrame(
            {"control": ["SPY", "initial"], "block_months": [3, 3], "p_one_sided": [0.001, 0.004]}
        )
        outcome = decision(accounts, tests).iloc[0]
        self.assertAlmostEqual(outcome.bonferroni_13, 0.052)
        self.assertEqual(outcome.status, "nulle")
        tests.loc[1, "p_one_sided"] = 0.002
        self.assertEqual(decision(accounts, tests).status.item(), "lancee")
        accounts.loc[0, "final_usd"] = 10000.0
        self.assertEqual(decision(accounts, tests).status.item(), "echec")


if __name__ == "__main__":
    unittest.main()
