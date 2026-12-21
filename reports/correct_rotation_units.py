"""Rectification H46 limitée à l'unité d'un ADS de BeiGene, sans écrasement du calcul initial."""

import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "reports")]
import run_rotation_control as study

import rotation_control as rc
import rotation_lists as lists
from universe_data import load_universe

DEST = study.HERE / "corrected"
SOURCES = {"0001651308-20-000020": 1007975711, "0001651308-21-000039": 1190821941}


def correct(frame):
    result = frame.copy()
    mask = result.symbol.eq("BGNE") & result.cik.eq(1651308)
    sec = result.loc[mask]
    if (
        set(sec.accession) != set(SOURCES)
        or not sec.shares.eq(sec.accession.map(SOURCES)).all()
    ):
        raise ValueError("Nombre d’actions de couverture de BeiGene à vérifier")
    if not (pd.to_datetime(sec.filed) < pd.to_datetime(sec.decision)).all():
        raise ValueError("Rapport non disponible à la date du tri")
    result.loc[mask, "capitalization"] /= 13
    return result


def code(s):
    return s.split("#")[0]


def run():
    if DEST.exists():
        raise FileExistsError("Correction déjà archivée")
    orig = (
        pd.read_csv(study.OUTPUT / "orders.csv")
        .query("portfolio=='cap_rolling'")
        .copy()
        .reset_index(drop=True)
    )
    data = pd.read_csv(study.PATHS["sec"])
    adjusted = correct(data)
    tables = {}
    for month, block in adjusted.groupby("decision"):
        tables[month] = block.sort_values(
            ["capitalization", "liquidity", "symbol", "cik"],
            ascending=[False, False, True, True],
        ).head(7)
    sets = [tables[date].security_id.tolist() for date in orig.list_date]
    alias = [tables[date].symbol.tolist() for date in orig.list_date]
    changed = orig.ids.ne(["|".join(s) for s in sets])
    assert changed.sum() == 5 and changed.equals(
        orig.symbols.str.contains("BGNE", regex=False)
    )
    market = load_universe(
        benchmarks=(), symbols=sorted({code(k) for ids in sets for k in ids})
    )
    d = market.data
    dates, signal, _ = lists._calendar(d.dates)
    score, ok = lists._signals(d.close, signal)
    assert np.array_equal(dates, pd.to_datetime(orig.decision))
    groups = np.array([lists._positions(d.close.columns, k) for k in sets])
    order = rc.choices(score, ok, groups[:, None, :])
    book = rc.Book(d.open, d.close, d.cost_bps, market.exits, dates, "2024-12-31")
    orig["corrected_ids"] = ["|".join(s) for s in sets]
    orig["corrected_symbols"] = ["|".join(s) for s in alias]
    orig["corrected_order"] = [
        "CASH" if j == book.cash else book.names[j] for j in order[:, 0]
    ]
    assert (
        not orig.loc[~changed, "order"].ne(orig.loc[~changed, "corrected_order"]).any()
    )
    assert orig.corrected_order.ne(orig.order).any()
    levels = {"month": book.days[book.month_ends].strftime("%Y-%m")}
    records = []
    saved = (
        pd.read_csv(study.OUTPUT / "accounts.csv")
        .query("portfolio=='cap_rolling'")
        .set_index("case")
    )
    for case in rc.CASES:
        active, track, retired, blocked = book.rotate(order, case, paths=True)
        held, passive = book.hold(groups[:1], case, paths=True)
        np.testing.assert_allclose(held[0], saved.loc[case, "held"], rtol=1e-10)
        error = study.audit(
            market,
            {"dates": dates},
            book,
            groups[0],
            order[:, 0],
            case,
            track[:, 0],
            passive[:, 0],
        )
        neutral = study.daily(market, dates, groups, case)
        records.append(
            {
                "case": case,
                "active": active[0],
                "hold": held[0],
                "equal": neutral[-1],
                "max_error": error,
                "exited": retired[0],
                "blocked": blocked[0],
            }
        )
        if case == "base":
            levels["cap_rolling"] = track[:, 0]
            levels["cap_equal"] = neutral
    with tempfile.TemporaryDirectory(dir=study.HERE) as tmp:
        folder = Path(tmp) / "corrected"
        folder.mkdir()
        for key, frame in [
            ("accounts", pd.DataFrame(records)),
            ("orders", orig),
            ("monthly", pd.DataFrame(levels)),
        ]:
            frame.to_csv(folder / (key + ".csv"), index=False, float_format="%.14g")
        folder.rename(DEST)
    print(pd.DataFrame(records).to_string(index=False))
    print(
        orig.loc[
            changed, ["list_date", "corrected_symbols", "order", "corrected_order"]
        ].to_string(index=False)
    )


if __name__ == "__main__":
    run()
