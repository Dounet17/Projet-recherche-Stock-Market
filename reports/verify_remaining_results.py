"""Recalcule les totaux publiés depuis les journaux versionnés, sans accès réseau."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

from remaining_protocol import check_registered

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports/lab_2026-11/remaining"


def read(hypothesis, file):
    return json.loads((OUT / hypothesis / file).read_text())


def check_book(hypothesis, file, expected):
    daily = pd.read_csv(OUT / hypothesis / file, index_col="date", parse_dates=True)
    assert daily.index.is_unique and daily.index.is_monotonic_increasing
    assert daily[list(expected)].notna().all().all()
    actual = 10000 * (1 + daily[list(expected)]).prod()
    np.testing.assert_allclose(actual, list(expected.values()), rtol=1e-10)


def check_baskets(hypothesis, file, dates, slots):
    frame = pd.read_csv(OUT / hypothesis / file)
    assert not frame.duplicated([frame.columns[0], "security_id"]).any()
    sizes = frame.groupby(frame.columns[0]).size()
    assert len(sizes) == dates and sizes.eq(slots).all()


def check_news(sample):
    raw = []
    for name in ("H14", "H20"):
        summary = read(name, sample + ".json")
        trades = pd.read_csv(OUT / name / (sample + "_events.csv.gz"))
        priced = trades[trades.priced]
        per_session = priced.groupby("session").net_difference.mean()
        np.testing.assert_allclose(100 * per_session.mean(), summary["mean_session_pct"])
        interval = stats.t.interval(
            0.95, len(per_session) - 1, loc=per_session.mean(), scale=stats.sem(per_session)
        )
        np.testing.assert_allclose(100 * np.asarray(interval), summary["interval95_pct"])
        assert len(trades) == summary["announcements"] and len(priced) == summary["priced"]
        assert priced.symbol.nunique() == summary["issuers"]
        assert len(per_session) == summary["active_sessions"]
        if name == "H20":
            np.testing.assert_allclose(priced.break_even_loan_bps_per_roundtrip, 1e4 * priced.net_difference)
        raw.append((stats.ttest_1samp(per_session, 0).pvalue, summary["p_holm"]))
    ((lower, adjusted_lower), (higher, adjusted_higher)) = sorted(raw)
    np.testing.assert_allclose(
        [adjusted_lower, adjusted_higher], [min(1, 2 * lower), min(1, max(2 * lower, higher))]
    )


def main():
    check_registered("H14", "H17", "H18", "H19", "H20", "H23", "H24", "H25")
    for sample in ("development", "validation"):
        check_news(sample)
    for name in ("H17", "H18", "H23", "H24", "H25"):
        check_book(name, "daily.csv", read(name, "summary.json")["capital"])
    check_book("H17", "holdout_daily.csv", read("H17", "holdout_summary.json")["capital"])
    for name in ("H17", "H18"):
        check_baskets(name, "selections.csv", 24, 50)
    check_baskets("H17", "holdout_selections.csv", 22, 50)
    check_baskets("H23", "baskets.csv", 23, 10)
    for name in ("H24", "H25"):
        check_baskets(name, "selections.csv.gz", 753, 10)
    h19 = read("H19", "summary.json")
    intraday = pd.read_csv(OUT / "H19/windows.csv.gz")
    bought = intraday[intraday.probability.gt(0.5)]
    assert len(intraday) == h19["test_windows"] and len(bought) == h19["trades"]
    np.testing.assert_allclose(bought.net.mean() * 1e4, h19["mean_trade_bp"])
    wealth = pd.read_csv(OUT / "H19/equity.csv")
    np.testing.assert_allclose(wealth.SPY + wealth.QQQ + wealth.DIA, wealth.total)
    np.testing.assert_allclose(wealth.total.iloc[-1], h19["final_usd"])
    receipts = pd.read_csv(OUT / "H23/settlements.csv")
    terminal = pd.read_csv(OUT / "H23/terminal_members.csv")
    assert set(receipts.security_id) == set(terminal.security_id) and receipts.security_id.is_unique
    assert (receipts.booked_after_orders >= receipts.payable_date).all()
    assert (receipts.payable_date >= receipts.last_trade).all()
    cover = pd.read_csv(OUT / "H23/coverage.csv")
    formation = cover[cover.formation.between("2024-11-29", "2026-09-30")]
    assert len(formation) == 23 and formation.unknown_type_or_identity.eq(0).all()
    prospective = OUT / "H24/prospective"
    for path in sorted(prospective.glob("2???-??-??.json")):
        decision = json.loads(path.read_text())
        ref = json.loads((prospective / ("reference-" + path.stem[:7] + ".json")).read_text())
        assert decision["model_sha256"] == read("H24", "training.json")["sha256"]
        for item in (decision, ref):
            assert pd.Timestamp(item["created_utc"]) < pd.Timestamp(decision["deadline_utc"])
            assert item["max_input_session"] < path.stem and len(set(item["ranked_symbols"])) == 10
    print("Huit hypothèses vérifiées depuis les journaux de rendements, de sélections et d’annonces.")


if __name__ == "__main__":
    main()
