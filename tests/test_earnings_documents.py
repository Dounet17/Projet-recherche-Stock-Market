"""Contrôles préalables de H26 avec cours, dépêches et communiqués synthétiques."""

import sys
import tempfile
import unittest
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from scipy import sparse
from sklearn.feature_extraction.text import TfidfTransformer

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "reports"))
from run_earnings_documents import attach_forecasts

from earnings_document_models import (
    MODELS,
    fit_on_train,
    fit_probabilities,
    paired_test,
    predict_fitted,
)
from earnings_document_prices import event_returns, load_marks, market_windows
from earnings_documents import (
    candidate_pairs,
    document_metadata,
    first_pairs,
    sec_utc,
    session_windows,
    word_counts,
)


def utc(value):
    return pd.Timestamp(value, tz="UTC")


class TestSources(unittest.TestCase):
    def test_exact_sources_and_causal_pairing(self):
        time = utc("2020-03-03 14:15")
        wires = pd.DataFrame(
            {
                "cik": [1, 1, 2],
                "id": [7, 8, 9],
                "wire_at": [time, time + pd.Timedelta(minutes=2), time],
                "quarter": [1, 1, 1],
            }
        )
        filings = pd.DataFrame(
            {
                "cik": [1, 1, 2],
                "accession": ["one", "later", "too_far"],
                "sec_at": [
                    time - pd.Timedelta(hours=2),
                    time + pd.Timedelta(minutes=1),
                    time + pd.Timedelta(hours=24, seconds=1),
                ],
            }
        )
        pairs = candidate_pairs(wires, filings)
        self.assertNotIn("too_far", pairs.accession.tolist())
        pairs["doc_hash"] = pairs.accession
        selected = first_pairs(pairs)
        self.assertEqual(list(selected.id), [7])
        self.assertEqual(selected.accession.iloc[0], "one")
        self.assertEqual(selected.available.iloc[0], time)
        earlier = first_pairs(pairs[pairs.available.le(time)])
        pd.testing.assert_frame_equal(earlier, selected)

    def test_reject_revisions_and_reused_body_across_split(self):
        dates = pd.to_datetime(
            ["2021-12-20", "2022-01-05", "2022-03-15", "2022-05-01", "2022-12-22"],
            utc=True,
        )
        pairs = pd.DataFrame(
            {
                "id": range(5),
                "accession": list("abcde"),
                "doc_hash": ["a", "b", "c", "a", "e"],
                "cik": [1] * 5,
                "quarter": [4, 4, 4, 1, 4],
                "available": dates,
                "gap": pd.Timedelta(0),
            }
        )
        self.assertEqual(first_pairs(pairs).id.tolist(), [0, 4])

    def test_exhibit_quality_and_passage_provenance(self):
        text = (
            "Quarterly revenues fell. " * 22
            + "We expect better margins after restructuring."
        )
        item = {
            "text": text,
            "types": ["EX-99.1"],
            "status": "ok",
            "bytes": 80000,
            "accession": "a",
        }
        meta = document_metadata(item)
        self.assertEqual(meta["passage_kind"], "guidance")
        self.assertEqual(
            text[meta["passage_start"] : meta["passage_end"]], meta["passage"]
        )
        self.assertEqual(
            document_metadata(dict(item, text=text.swapcase()))["doc_hash"],
            meta["doc_hash"],
        )
        for bad in (
            {"types": ["8-K"]},
            {"bytes": 30_000_000},
            {"text": "Q1" + " " * 499998},
            {"status": "failed"},
            {"text": "a" * 800},
        ):
            self.assertIsNone(document_metadata(dict(item, **bad)))

    def test_availability_in_new_york_and_calendar_cutoffs(self):
        converted = sec_utc(pd.Series(["20240308091500", "20240311091500"]))
        self.assertEqual(
            list(converted), [utc("2024-03-08 14:15"), utc("2024-03-11 13:15")]
        )
        dates = pd.bdate_range("2024-03-07", "2024-03-21")
        calendar = pd.DataFrame(
            {"date": dates, "open": dates + pd.Timedelta(hours=9, minutes=30)}
        )
        inputs = pd.Series(
            [
                converted.iloc[0],
                converted.iloc[0] + pd.Timedelta(seconds=1),
                converted.iloc[1],
            ]
        )
        window = session_windows(inputs, calendar)
        self.assertEqual(
            list(window.entry_day),
            list(pd.to_datetime(["2024-03-08", "2024-03-11", "2024-03-11"])),
        )
        self.assertEqual(window.end_day.iloc[0], pd.Timestamp("2024-03-15"))
        self.assertEqual(window.prior_day.iloc[1], pd.Timestamp("2024-03-08"))

    def test_purge_unmatured_labels_and_truncated_calendar(self):
        dates = pd.bdate_range("2021-12-13", "2022-01-10")
        calendar = pd.DataFrame(
            {"date": dates, "open": dates + pd.Timedelta(hours=9, minutes=30)}
        )
        times = pd.Series(
            [utc(d) for d in ["2021-12-20", "2021-12-29", "2022-01-03", "2022-01-11"]]
        )
        window = session_windows(times, calendar)
        self.assertEqual(window.split.tolist(), ["train", "", "calibration", ""])
        self.assertTrue(pd.isna(window.entry_day.iloc[-1]))


class TestReturns(unittest.TestCase):
    def test_exact_prices_trade_flags_and_exit_scenarios(self):
        dates = pd.bdate_range("2023-02-01", periods=7)
        ids = [
            "still",
            "delisted",
            "suspended",
            "bad_prior",
            "unbought",
            "never_marked",
        ]
        rows = []
        for security in ids:
            for k, day in enumerate(dates):
                row = {
                    "security_id": security,
                    "ts_utc": day.tz_localize("America/New_York").tz_convert("UTC"),
                    "open": 10.0,
                    "close": 10.0,
                    "adj_close": 10.0,
                    "traded": True,
                    "suspect_print": False,
                    "volume": 100_000,
                }
                if k == 0 and security == "bad_prior":
                    row["suspect_print"] = True
                if k == 1 and security == "unbought":
                    row["traded"] = False
                if k > 3 and security in ["delisted", "suspended", "never_marked"]:
                    continue
                if k == 3 and security == "never_marked":
                    row["suspect_print"] = True
                if k == 6 and security == "still":
                    row.update(open=5.0, close=5.0, adj_close=10.0)  # split sans perte
                rows.append(row)
        events = pd.DataFrame(
            {
                "security_id": ids,
                "prior_day": dates[0],
                "entry_day": dates[1],
                "end_day": dates[6],
                "last_day": [
                    dates[6],
                    dates[3],
                    dates[6],
                    dates[6],
                    dates[6],
                    dates[3],
                ],
                "alive_at_end": [True, False, True, True, True, False],
                "exit_return_base": -0.3,
                "exit_return_optimistic": 0.0,
                "exit_return_pessimistic": -1.0,
            }
        )
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "p.parquet"
            pd.DataFrame(rows).to_parquet(path, index=False)
            req = events[
                ["security_id", "entry_day", "end_day", "last_day", "prior_day"]
            ].melt(id_vars="security_id", value_name="day")
            marks = load_marks(path, req)
        result = event_returns(events, marks).set_index("security_id")
        self.assertEqual(result.loc["still", "ret_base"], 0.0)
        self.assertAlmostEqual(result.loc["delisted", "ret_base"], -0.3)
        self.assertEqual(result.loc["delisted", "ret_pessimistic"], -1.0)
        self.assertEqual(result.loc["delisted", "ret_optimistic"], 0.0)
        self.assertTrue(result.loc["delisted", "exit_imputed"])
        self.assertFalse(result.loc["bad_prior", "liquid"])
        self.assertFalse(result.loc["unbought", "observed_entry"])
        self.assertTrue(
            result.loc[["suspended", "never_marked", "unbought"], "ret_base"]
            .isna()
            .all()
        )

    def test_market_regime_cannot_use_current_close(self):
        dates = pd.bdate_range("2022-01-03", periods=223)
        calendar = pd.DataFrame({"date": dates[205:]})
        market = pd.DataFrame(
            {
                "adjusted_open": np.full(223, 10.0),
                "adjusted_close": np.arange(223.0) + 10,
            },
            index=dates,
        )
        events = pd.DataFrame({"entry_day": [dates[208]], "end_day": [dates[213]]})
        first = market_windows(events, market, calendar)
        self.assertFalse(first.prior_weak_spy.iloc[0])
        market.loc[dates[208] :, "adjusted_close"] = 1.0
        second = market_windows(events, market, calendar)
        pd.testing.assert_frame_equal(first, second)
        market.loc[dates[207], "adjusted_close"] = 1.0
        self.assertTrue(market_windows(events, market, calendar).prior_weak_spy.iloc[0])


class TestFit(unittest.TestCase):
    def test_fitting_and_calibration_ignore_other_test_inputs(self):
        n = 16
        frame = pd.DataFrame(
            {
                "split": ["train"] * 8 + ["calibration"] * 5 + ["test"] * 3,
                "eps": np.arange(n) - 5.0,
                "eps_estimate": 0.1,
                "sales_ok": True,
                "sales": np.arange(n) + 20.0,
                "sales_estimate": 24.0,
                "basis": "gaap",
                "headline": ["Profit falls", "Revenue increases"] * 8,
                "p_positive": [0.1, 0.9] * 8,
                "p_negative": [0.9, 0.1] * 8,
                "body_positive": [0.3, 0.6] * 8,
                "body_negative": [0.5, 0.3] * 8,
            }
        )
        texts = ["Quarterly net revenue", "Net sales fell"] * 8
        train_y, cal_y = [0, 1] * 4, [0, 1, 0, 1, 0]
        scores, fitted = fit_probabilities(
            frame, word_counts(texts, headline=False), train_y, cal_y
        )
        test = frame.split.eq("test")
        with tempfile.TemporaryDirectory() as folder:
            checkpoint = Path(folder) / "predictors.joblib"
            joblib.dump(fitted, checkpoint, compress=3)
            saved = predict_fitted(
                frame[test],
                word_counts(texts, headline=False)[test.to_numpy()],
                joblib.load(checkpoint),
            )
        pd.testing.assert_frame_equal(saved, scores)
        exported = attach_forecasts(frame, saved)
        pd.testing.assert_series_equal(exported.headline, scores.headline)
        self.assertEqual(exported.wire_headline.tolist(), frame[test].headline.tolist())
        with self.assertRaises(ValueError):
            attach_forecasts(frame, saved.iloc[::-1])
        frame.loc[n - 1, ["eps", "sales", "headline"]] = [
            -1e9,
            np.nan,
            "Previously unseen words",
        ]
        texts[-1] = "quasar " * 1000
        changed, _ = fit_probabilities(
            frame, word_counts(texts, headline=False), train_y, cal_y
        )
        np.testing.assert_array_equal(scores.iloc[:-1], changed.iloc[:-1])
        np.testing.assert_array_equal(scores.prior, [0.5] * 3)
        self.assertTrue(scores.apply(lambda col: col.between(0, 1).all()).all())
        counts = sparse.csr_matrix([[1, 0], [1, 1], [1, 500]])
        weights = fit_on_train(
            TfidfTransformer(sublinear_tf=True), counts, np.array([True, True, False])
        )
        self.assertGreater(weights[1, 1], weights[1, 0])

    def test_cluster_test_sign_and_family(self):
        n = 24
        frame = pd.DataFrame(
            {
                "entry_day": pd.date_range("2023-01-01", periods=n, freq="MS"),
                "ret_base": [-0.1, 0.1] * (n // 2),
            }
        )
        for key in MODELS:
            frame[key] = 0.5
        equal = paired_test(frame)
        self.assertTrue(equal.p_holm.eq(1).all())
        frame["document"] = np.where(frame.ret_base < 0, 0.9, 0.1)
        fit = paired_test(frame)
        np.testing.assert_allclose(fit.delta_brier, -0.24)
        self.assertTrue(fit.high95.lt(0).all())
        self.assertTrue(fit.p_holm.lt(0.05).all())


if __name__ == "__main__":
    unittest.main()
