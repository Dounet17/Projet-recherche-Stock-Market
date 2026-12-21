"""Chronologie des observations et des preuves de prêt des derniers calculs."""

import runpy
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "reports"))
from remaining_identity import identify
from remaining_loan_records import attach
from run_remaining_monthly import event_means
from settle_remaining_night import execution_price

from night_study import basket_account, night_account


def fake_sessions(path):
    # Le lanceur historique charge un calendrier au moment de son import.
    # Les exercices sur les barres aux séances 40 et 47 exigent seulement des horaires.
    if path.name != "calendar.parquet":
        raise AssertionError(f"Lecture inattendue {path}")
    days = pd.bdate_range("2018-01-02", periods=60)
    return pd.DataFrame(
        {"date": days, "open": days + pd.Timedelta("9h30min"), "close": days + pd.Timedelta("16h")}
    )


with patch.object(pd, "read_parquet", side_effect=fake_sessions):
    _exercise = runpy.run_path(str(ROOT / "reports/run_remaining_bad_news.py"))
CLOSE, OPEN, MINUTE, measures, ms = (_exercise[k] for k in ("CLOSE", "OPEN", "MINUTE", "measures", "ms"))


class RemainingStudiesTest(unittest.TestCase):
    def test_protection_uses_next_bar_after_delay_and_same_close_as_shareholder(self):
        j = 40
        stamp = OPEN[j] - 7 * MINUTE + 10_000_000_000
        ticks = [OPEN[j] - 2 * MINUTE, OPEN[j] - MINUTE, OPEN[j], CLOSE[j] - MINUTE, CLOSE[j]]
        b = ms.Bars(ticks, [100, 80, 40, 44, 100], [100, 80, 40, 44, 100])
        h14 = measures(b, stamp, j, "H14")
        h20 = measures(b, stamp, j, "H20")
        assert h14["entry_adj"] == 80 and h20["entry_adj"] == 40
        assert h14["exit_adj"] == h20["exit_adj"] == 44
        assert h14["net_difference"] == ((1 - 0.0015) / (1 + 0.0005) - 44 / 80)
        assert h20["net_difference"] < 0

    def test_no_fills_from_stale_or_postmarket_price(self):
        j = 47
        b = ms.Bars([OPEN[j] + 6 * MINUTE, CLOSE[j]], [10, 20], [10, 20])
        assert not measures(b, OPEN[j] - 12 * MINUTE, j, "H20")["priced"]

    def test_news_available_one_second_after_close_go_to_following_month(self):
        hours = pd.to_datetime(["2023-01-03T21:00Z", "2023-02-01T21:00Z"])
        rows = pd.DataFrame(
            {
                "security_id": ["A"] * 3,
                "available_at": [hours[0], hours[0] + pd.Timedelta(seconds=1), hours[1] + pd.Timedelta(seconds=1)],
                "v": [2, 4, 8],
            }
        )
        assert event_means(rows, hours, ["A"], "v")[:, 0].tolist() == [2, 4]

    def test_asset_type_evidence_starts_on_its_effective_date(self):
        df = pd.DataFrame(
            {"symbol": ["A"] * 3, "date": pd.to_datetime(["2025-01-01", "2025-01-02", "2025-01-03"])}
        )
        evidence = pd.DataFrame(
            {"symbol": ["A"], "effective": [pd.Timestamp("2025-01-02")], "security_id": ["CIK-11"]}
        )
        parsed = identify(df, evidence)
        assert pd.isna(parsed.security_id.iloc[0])
        assert parsed.security_id.iloc[1:].tolist() == ["CIK-11"] * 2

    def test_loan_cannot_use_an_afternoon_or_expired_quote(self):
        e = pd.DataFrame(
            {"symbol": ["A"], "session": [pd.Timestamp("2025-01-03")], "priced": [True], "net_difference": [0.02]}
        )
        loans = pd.DataFrame(
            {
                "symbol": ["A"] * 3,
                "recorded_at": ["2025-01-02 19:00Z", "2025-01-03 14:29Z", "2025-01-03 15:00Z"],
                "annual_fee_pct": [0, 3.6, 100],
                "available_shares": [100, 2, 200],
                "file": ["old", "known", "future"],
            }
        )
        row = attach(e, loans).iloc[0]
        assert row.loan_source == "known" and row.available_shares == 2
        assert np.isclose(row.net_one_day_at_quoted_fee, 0.0199)
        assert np.isnan(row.net_after_documented_loan)
        loans.loc[1, "available_shares"] = 0
        assert np.isnan(attach(e, loans).iloc[0].net_one_day_at_quoted_fee)
        loans["valid_until"] = ["2025-01-03 14:31Z", "2025-01-03 14:29Z", None]
        assert attach(e, loans).iloc[0].loan_source == "old"

    def test_ticker_before_rename_never_enters_history_of_successor(self):
        from remaining_identity import prices_by_identity

        dates = pd.to_datetime(["2025-01-02", "2025-01-02", "2025-01-03"])
        raw = pd.DataFrame(
            {
                "symbol": ["OLD", "NEW", "NEW"],
                "date": dates,
                "ts_utc": dates.tz_localize("America/New_York").tz_convert("UTC"),
                "volume": [1000] * 3,
                "close": [100.0, 4.0, 100.0],
                "open": [100.0, 4.0, 100.0],
            }
        )
        mapping = pd.DataFrame(
            {
                "symbol": ["OLD", "NEW"],
                "effective": pd.to_datetime(["2024-10-01", "2025-01-03"]),
                "security_id": ["OLD#0"] * 2,
                "security_type": ["common"] * 2,
                "cik": [1, 1],
                "evidence": ["dec_2024"] * 2,
            }
        )
        adjusted = raw.copy()
        adjusted["close"] = [50.0, 2.0, 100.0]
        _, identified, conflict = prices_by_identity(raw, adjusted, mapping)
        assert identified.symbol.tolist() == ["OLD", "NEW"]
        assert identified.ret_adj.iloc[1] == 0.0
        assert conflict.empty

    def test_cash_merger_stays_frozen_through_orders_on_payable_date(self):
        days = pd.bdate_range("2025-01-02", periods=5)
        prices = pd.DataFrame(
            {
                "A": [10.0, np.nan, np.nan, np.nan, np.nan],
                "B": [10.0, 10.0, 10.0, 100.0, 100.0],
                "C": [10.0, 10.0, 10.0, 10.0, 20.0],
            },
            index=days,
        )
        members = pd.DataFrame(
            [[s == target for s in prices] for target in ("A", "B", "B", "C", "C")],
            index=days,
            columns=prices.columns,
        )
        pay = pd.DataFrame(np.nan, index=days, columns=["A"])
        pay.loc[days[2], "A"] = 12
        fallback = pd.Series({"A": -1.0})
        night = night_account(prices, prices, members, fallback, slots=1, settlements=pay).returns
        held = basket_account(prices, members, fallback, slots=1, settlements=pay)
        for daily in (night, held):
            np.testing.assert_allclose((1 + daily).cumprod(), [1.0, 1.0, 1.2, 1.2, 2.4])

    def test_position_sold_before_a_settlement_cannot_receive_it(self):
        days = pd.bdate_range("2025-01-02", periods=4)
        prices = pd.DataFrame({"A": [10.0, 11.0, np.nan, np.nan]}, index=days)
        members = pd.DataFrame({"A": [True, False, False, False]}, index=days)
        pay = pd.DataFrame({"A": [np.nan, np.nan, np.nan, 12.0]}, index=days)
        for daily in (
            night_account(prices, prices, members, settlements=pay).returns,
            basket_account(prices, members, settlements=pay),
        ):
            np.testing.assert_allclose((1 + daily).cumprod(), [1.0, 1.1, 1.1, 1.1])

    def test_missing_official_auction_uses_the_matching_side_of_the_daily_bar(self):
        auctions = {"A": {"open_price": 110.0, "close_price": np.nan}}
        bars = {"A": {"o": 80.0, "c": 90.0}}
        self.assertEqual(execution_price("A", "close", auctions, bars), (90.0, "bar"))
        self.assertEqual(execution_price("A", "open", auctions, bars), (110.0, "auction"))
        self.assertEqual(execution_price("B", "open", auctions, bars), (None, "missing"))
