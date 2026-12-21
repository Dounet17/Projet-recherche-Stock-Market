"""Contrôle du chemin complet de H52 à H54 sans lecture de cours de marché."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "reports"), str(ROOT / "src")]
import run_early_rotation as run

from early_rotation import rotation, snapshots
from public_rules import Market, plan


def fixture():
    rng = np.random.default_rng(6000)
    days = pd.bdate_range("1970-01-01", "1996-12-31")
    names = tuple(f"X{i:03}" for i in range(49))
    prices = 100 * np.exp(
        np.cumsum(rng.normal(0.00025, 0.014, (len(days), len(names))), axis=0)
    )
    sp = 1000 * np.exp(np.cumsum(rng.normal(0.00013, 0.009, len(days))))
    french = 1000 * np.exp(np.cumsum(rng.normal(0.00014, 0.009, len(days))))
    member = np.ones_like(prices, dtype=bool)
    ids = np.arange(len(names))
    member[days >= "1987-04-14", 0] = False
    prices[days >= "1987-04-14", 0] = np.nan
    active = Market(days, names, prices, member, sp)
    alternate = Market(days, names, prices, member, french)
    samples = []
    for year in range(1970, 1996):
        for month in (6, 12):
            i = np.flatnonzero((days.year == year) & (days.month == month))[-1]
            current = ids[member[i]]
            samples.append(
                pd.DataFrame(
                    {
                        "date": days[i],
                        "PERMNO": current * 10 + 8,
                        "ticker": np.array(names)[current],
                        "PRC": prices[i, current],
                        "SHROUT": rng.integers(10, 3000, len(current)),
                    }
                )
            )
    bench = pd.Series(rng.normal(0.05, 0.08, 25), index=range(1972, 1997))
    return active, alternate, pd.concat(samples, ignore_index=True), bench


def late_fixture(archive):
    archive.mkdir()
    monthly, daily, accounts = [], [], []
    for code, scale in [("H47", 2), ("H50", 5)]:
        for period, (start, end) in {
            "historical": (1997, 2017),
            "first": (1997, 2006),
            "second": (2007, 2017),
            "full": (1997, 2024),
            "design": (2018, 2024),
        }.items():
            for case in (
                ["base", "initial", "renewed"]
                if period in ("first", "second")
                else [*run.SCENARIOS, "initial", "renewed"]
            ):
                dates = pd.date_range(f"{start - 1}-12-31", f"{end}-12-31", freq="ME")
                p = pd.DataFrame(
                    {
                        "code": code,
                        "period": period,
                        "net": 10000 + scale * np.arange(len(dates)),
                        "index": 10000 + np.arange(len(dates)),
                    }
                )
                if case == "base":
                    daily.append(p.assign(date=dates))
                monthly.append(p.assign(month=dates.strftime("%Y-%m"), case=case))
                accounts.append(
                    p.iloc[[-1]].assign(
                        start=start, end=end, case=case, fees=12, orders=22
                    )
                )
    for file, items in [
        ("monthly.csv.gz", monthly),
        ("daily.csv.gz", daily),
        ("accounts.csv", accounts),
    ]:
        run.write(archive, file, pd.concat(items))
    (archive / "manifest.json").write_text(
        json.dumps({"outputs": {f.name: run.digest(f) for f in archive.iterdir()}})
    )


class Before(unittest.TestCase):
    def test_future_changes_and_renaming(self):
        market, _, caps, _ = fixture()
        pivot = market.days.get_loc(pd.Timestamp("1984-01-02"))
        first = rotation(market, snapshots(market, caps), 1972, 1996)
        second = plan("H50", market, 1972, 1996)
        future = caps.copy()
        future.loc[future.date > market.days[pivot], "PRC"] *= 4000
        market.price[pivot + 1 :, 1] *= 4000
        market.sp[pivot + 1 :] *= 30

        def past(choices):
            return [x for x in choices if x.decision <= pivot]

        self.assertEqual(
            past(first), past(rotation(market, snapshots(market, future), 1972, 1996))
        )
        self.assertEqual(past(second), past(plan("H50", market, 1972, 1996)))
        altered = Market(
            market.days,
            tuple(reversed(market.names)),
            market.price,
            market.member,
            market.sp,
        )
        future["ticker"] = future.ticker.map(
            dict(zip(market.names, altered.names, strict=True))
        )
        self.assertEqual(
            past(first), past(rotation(altered, snapshots(altered, future), 1972, 1996))
        )
        self.assertEqual(past(second), past(plan("H50", altered, 1972, 1996)))

    def test_archives_and_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive = Path(tmp) / "inputs"
            folder = Path(tmp) / "results"
            folder.mkdir()
            late_fixture(archive)
            run.measure_early(folder, *fixture())
            run.descriptive(folder, archive)
            (folder / "manifest.json").write_text(
                json.dumps(
                    {"outputs": {f.name: run.digest(f) for f in folder.iterdir()}}
                )
            )
            self.assertEqual(run.verify(folder).code.tolist(), list(run.CODES))
            with self.assertRaises(ValueError):
                (folder / "accounts.csv").write_text("corruption")
                run.verify(folder)


if __name__ == "__main__":
    unittest.main()
