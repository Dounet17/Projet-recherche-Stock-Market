"""Étude H55. Préparer les choix aux dates prévues puis tester les comptes sans les reclasser."""

import argparse
import json
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from early_rotation import annual_test, year_levels
from hypotheses import Hypothese
from long_rotation import (
    CASES,
    HERE,
    SOURCES,
    STUDY50,
    STUDY53,
    WINDOWS,
    inputs,
    pick_record,
    prior_agreement,
)
from public_account import account
from public_rules import Market, plan, targets

OUTPUT = HERE / "results"
PROTOCOL = HERE / "PROTOCOLE.md"
TRACKED = (
    Path(__file__).resolve(),
    PROTOCOL,
    *(
        ROOT / "src" / n
        for n in (
            "long_rotation.py",
            "early_rotation.py",
            "public_rules.py",
            "public_account.py",
            "public_statistics.py",
        )
    ),
)


@dataclass
class Selection:
    market: Market
    portfolios: dict
    rolling: dict
    yearly: pd.Series
    tr: pd.Series
    french: pd.Series
    quality: dict


def select(market, yearly, tr, french, quality):
    cache = {}

    def restart(start, end):
        return plan("H50", market, start, end, rank_cache=cache)

    portfolios = {key: restart(start, end) for key, (start, end) in WINDOWS.items()}
    rolling = {y: restart(y, y + 9) for y in range(1972, 2016)}
    return Selection(market, portfolios, rolling, yearly, tr, french, quality)


def scale(values):
    return 10000 * (values / values.iloc[0])


def inference(annual):
    rows = []
    for period in ("post", "full"):
        a = annual[annual.period == period]
        for block in (3, 1, 5):
            for ref in ("sp500", "french"):
                stats = annual_test(a.net, a[ref], block)
                rows.append(
                    {
                        "period": period,
                        "ref": ref,
                        **stats,
                        "bonferroni53": min(1.0, stats["p"] * 53),
                    }
                )
    return pd.DataFrame(rows)


def conclusion(accounts):
    a = accounts[accounts.case == "base"].set_index("period")
    conditions = a.net > a.sp500
    return pd.DataFrame(
        [
            {
                "code": "H55",
                "primary": bool(conditions.post),
                "continuity": bool(
                    conditions.post and conditions.historical and conditions.design
                ),
                "status": "nulle" if conditions.post else "echec",
            }
        ]
    )


def evaluate(s):
    summaries, trajectories, yearly, decisions, days, orders, rolling = (
        [],
        [],
        [],
        [],
        [],
        [],
        [],
    )
    for key, (start, end) in WINDOWS.items():
        choices = s.portfolios[key]
        decisions.append(pick_record(s.market, choices, key))
        a, b = s.market.interval(start, end)
        dates = s.market.days[a : b + 1]
        french = scale(s.french.loc[dates])
        ref = scale(s.yearly.loc[start - 1 : end])
        index_daily = scale(s.tr.loc[dates]) if start >= 1997 else None
        if index_daily is not None:
            np.testing.assert_allclose(
                year_levels(dates, index_daily.to_numpy()), ref, rtol=1e-10
            )
        for case, scenario in CASES.items():
            save = case == "base"
            control = case if case in ("initial", "renewed") else "strategy"
            weights = targets("H50", choices, control)
            result = account(s.market, weights, start, end, scenario, record=save)
            y = year_levels(dates, result.equity).to_frame("net")
            y["french"] = year_levels(dates, french.to_numpy())
            y["sp500"] = ref
            summary = {
                "period": key,
                "case": case,
                "start": start,
                "end": end,
                **result.stats(),
                "years_ahead": int((y.net.pct_change() > y.sp500.pct_change()).sum()),
                "sp500": ref.iloc[-1],
                "french": french.iloc[-1],
                "index_drawdown": np.nan
                if index_daily is None
                else float((index_daily / index_daily.cummax() - 1).min()),
            }
            summaries.append(summary)
            monthly = result.monthly()
            trajectories.append(
                pd.DataFrame(
                    {
                        "period": key,
                        "case": case,
                        "month": monthly.index.astype(str),
                        "net": monthly.to_numpy(),
                    }
                )
            )
            if save:
                yearly.append(y.reset_index().assign(period=key))
                days.append(
                    pd.DataFrame(
                        {
                            "date": dates.strftime("%Y-%m-%d"),
                            "period": key,
                            "net": result.equity,
                            "cash": result.funds,
                            "index": np.nan
                            if index_daily is None
                            else index_daily.to_numpy(),
                        }
                    )
                )
                orders.extend(
                    {
                        "period": key,
                        "date": day,
                        "id": label,
                        "side": side,
                        "amount": amount,
                        "fees": fees,
                        "loss": loss,
                    }
                    for day, label, side, amount, fees, loss in result.journal
                )
    for start, choices in s.rolling.items():
        end = start + 9
        result = account(s.market, targets("H50", choices), start, end, CASES["base"])
        reference = 10000 * s.yearly.loc[end] / s.yearly.loc[start - 1]
        rolling.append(
            {"start": start, "end": end, "sp500": reference, **result.stats()}
        )
    annual = pd.concat(yearly, ignore_index=True)
    accounts = pd.DataFrame(summaries)
    return {
        "accounts.csv": accounts,
        "annual.csv": annual,
        "monthly.csv.gz": pd.concat(trajectories),
        "decisions.csv.gz": pd.concat(decisions, ignore_index=True),
        "daily.csv.gz": pd.concat(days, ignore_index=True),
        "trades.csv.gz": pd.DataFrame(orders),
        "ten_years.csv": pd.DataFrame(rolling),
        "inference.csv": inference(annual),
        "verdicts.csv": conclusion(accounts),
    }


def compare(tables):
    previous = [
        pd.read_csv(p, keep_default_na=False)
        for p in (
            STUDY53 / "decisions.csv.gz",
            STUDY53 / "daily.csv.gz",
            STUDY50 / "decisions.csv.gz",
        )
    ]
    tables["overlap_h50.csv"] = prior_agreement(
        tables["decisions.csv.gz"], tables["daily.csv.gz"], *previous
    )
    old_orders = pd.read_csv(STUDY53 / "trades.csv.gz", keep_default_na=False)
    old_orders = old_orders[
        (old_orders.code == "H53")
        & (old_orders.period == "historical")
        & (old_orders.date < "1996-12-31")
    ]
    trades = tables["trades.csv.gz"]
    new = trades[(trades.period == "full") & (trades.date < "1996-12-31")]
    cols = ["date", "id", "side", "amount", "fees", "loss"]

    def ordered(frame):
        return frame[cols].sort_values(cols[:3], ignore_index=True)

    pd.testing.assert_frame_equal(
        ordered(old_orders),
        ordered(new),
        check_dtype=False,
        check_exact=False,
        rtol=1e-9,
        atol=1e-6,
    )


def check(folder):
    def read(name):
        return pd.read_csv(folder / name, float_precision="round_trip")

    accounts = read("accounts.csv")
    months = read("monthly.csv.gz")
    orders = read("trades.csv.gz")
    days = read("daily.csv.gz")
    picks = read("decisions.csv.gz")
    annual = read("annual.csv")
    assert (
        len(accounts) == len(CASES) * len(WINDOWS)
        and not accounts.duplicated(["period", "case"]).any()
    )
    assert (picks.decision < picks.execution).all()
    for period, (start, end) in WINDOWS.items():
        cases = accounts[accounts.period == period].set_index("case")
        assert set(cases.index) == set(CASES)
        time = months[months.period == period].pivot(
            index="month", columns="case", values="net"
        )
        assert (
            time.index.tolist()
            == pd.period_range(f"{start - 1}-12", f"{end}-12", freq="M")
            .astype(str)
            .tolist()
        )
        np.testing.assert_allclose(time.iloc[0], 10000)
        np.testing.assert_allclose(time.iloc[-1], cases.loc[time.columns, "net"])
        tape = days[days.period == period]
        cal = annual[annual.period == period]
        assert (
            tape.date.is_unique
            and tape.date.is_monotonic_increasing
            and tape.cash.min() >= -1e-6
        )
        np.testing.assert_allclose(
            tape.groupby(tape.date.str[:7]).net.last(), time.base
        )
        np.testing.assert_allclose(tape.groupby(tape.date.str[:4]).net.last(), cal.net)
        np.testing.assert_allclose(cal.sp500.iloc[-1], cases.sp500)
        assert len(picks[picks.period == period]) == 4 * (end - start + 1)
        log = orders[orders.period == period]
        central = cases.loc["base"]
        assert log.side.ne("blocked").sum() == central.orders
        np.testing.assert_allclose(
            10000 - log.amount.sum() - log.fees.sum(), central.net, rtol=1e-9, atol=1e-5
        )
        np.testing.assert_allclose(log.fees.sum(), central.fees, rtol=1e-9)
    assert read("ten_years.csv").start.tolist() == list(range(1972, 2016))
    assert len(read("overlap_h50.csv")) == 112
    for name, predicted in [
        ("inference.csv", inference(annual)),
        ("verdicts.csv", conclusion(accounts)),
    ]:
        pd.testing.assert_frame_equal(
            read(name),
            predicted,
            check_dtype=False,
            check_exact=False,
            rtol=1e-8,
            atol=1e-9,
        )
    return conclusion(accounts).iloc[0].to_dict()


class LongStudy:
    type_resultat = "portefeuille"
    variantes = 1
    protocole = PROTOCOL

    def resoudre(self):
        return select(*inputs())

    def tester(self, selection, folder):
        tables = evaluate(selection)
        compare(tables)
        for name, table in tables.items():
            table.to_csv(
                folder / name,
                index=False,
                float_format="%.17g",
                compression={"method": "gzip", "mtime": 0}
                if name.endswith(".gz")
                else None,
            )
        (folder / "coverage.json").write_text(
            json.dumps(selection.quality, indent=2) + "\n"
        )
        return tables["verdicts.csv"].status.iloc[0]

    def verifier(self, folder):
        return check(folder)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument(
        "--verify", action="store_true", help="Vérifier les archives sans relancer"
    )
    args = cli.parse_args()
    hypothesis = Hypothese.charger("H55")
    study = LongStudy()
    verdict = (
        hypothesis.verifier(study)
        if args.verify
        else hypothesis.tester(study, sources=SOURCES, code=TRACKED)
    )
    print(verdict)
