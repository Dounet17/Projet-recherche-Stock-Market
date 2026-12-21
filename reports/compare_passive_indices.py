"""Repères d'achat-conservation. Lecture seule des simulations H42 et H43 déjà publiées."""

import argparse
import hashlib
import io
import json
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "reports")]
from download_global_factors import HOST, download, monthly_csv

from index_rotation import PATCHES, total_return_levels

LAB = ROOT / "reports/lab_2026-11"
WORK = LAB / "passive_indices"
SOURCE = ROOT / "data/passive_indices"
TARGET = pd.period_range("1990-12", "2024-12", freq="M", name="month")
FRENCH = HOST + "Developed_5_Factors_CSV.zip"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def fetch():
    import yfinance as yf

    if SOURCE.exists():
        raise FileExistsError(SOURCE)
    sp = (
        yf.Ticker("^SP500TR")
        .history(
            start="1990-12-01",
            end="2025-01-01",
            interval="1mo",
            auto_adjust=False,
            actions=False,
            repair=False,
        )
        .Close
    )
    sp.index = sp.index.tz_localize(None).to_period("M")
    if not sp.index.equals(TARGET) or not (sp > 0).all():
        raise ValueError("S&P 500 Total Return incomplet")
    result = sp.iloc[-1] / sp.iloc[-13] - 1
    if round(100 * result, 2) != 25.02:
        raise ValueError(f"Vérifier 2024, rendement de {result:.4%}")
    archive = download(FRENCH)
    with zipfile.ZipFile(io.BytesIO(archive)) as z:
        names = [n for n in z.namelist() if n.lower().endswith(".csv")]
        if len(names) != 1:
            raise ValueError("Marché développé ambigu")
        with z.open(names[0]) as stream:
            developed, _ = monthly_csv(stream, "factors", 6)
    raw = (
        sp.rename("level")
        .to_csv(index_label="month", float_format="%.17g", lineterminator="\n")
        .encode()
    )
    prepared = {"sp500.csv": raw, "developed.csv": developed}
    if (WORK / "sources.json").exists():
        fingerprints = json.loads((WORK / "sources.json").read_text())["sha256"]
        if any(sha(buf) != fingerprints[key] for key, buf in prepared.items()):
            raise ValueError("Archive révisée")
    SOURCE.mkdir(parents=True)
    for name, payload in prepared.items():
        (SOURCE / name).write_bytes(payload)


def histories():
    paths = {
        "sp500.csv": SOURCE / "sp500.csv",
        "developed.csv": SOURCE / "developed.csv",
        "ex_us": ROOT / "data/global_factors/ex_us_factors.csv",
        "em": ROOT / "data/global_factors/em_factors.csv",
        **{x: ROOT / f"data/index_rotation/{x}.parquet" for x in ("DIA", "QQQ")},
    }
    manifest = {
        "sp500": "https://finance.yahoo.com/quote/%5ESP500TR/history/",
        "developed": FRENCH,
        "etfs": "../index_rotation/sources.json",
        "regions": "../global_factors/sources.json",
        "sha256": {k: sha(path.read_bytes()) for k, path in paths.items()},
    }
    note = WORK / "sources.json"
    if note.exists() and manifest != json.loads(note.read_text()):
        raise ValueError("Révision de série, vérifier les sources")
    frames = {}
    sp = pd.read_csv(paths["sp500.csv"], float_precision="round_trip")
    sp.index = pd.PeriodIndex(sp.month, freq="M")
    if (
        not sp.index.equals(TARGET)
        or not sp.level.gt(0).all()
        or round(100 * (sp.level.iloc[-1] / sp.level.iloc[-13] - 1), 2) != 25.02
    ):
        raise ValueError("Historique américain incorrect")
    frames["SP500TR"] = sp.level
    for name, key in [("developed", "developed.csv"), ("ex_us", "ex_us"), ("em", "em")]:
        table = pd.read_csv(paths[key])
        table.index = pd.PeriodIndex(table.month.astype(str), freq="M")
        factors = table.loc[TARGET, ["Mkt-RF", "RF"]]
        if (
            factors.isna().any().any()
            or (factors <= -99).any().any()
            or not factors.index.equals(TARGET)
        ):
            raise ValueError(f"Marché {name} incomplet")
        frames[name] = (1 + factors.sum(axis=1) / 100).cumprod()
    for symbol in ("DIA", "QQQ"):
        table = pd.read_parquet(paths[symbol])
        for day, amount in PATCHES[symbol].items():
            table.loc[pd.Timestamp(day), "Dividends"] = amount
        if (
            not table.index.is_unique
            or not table.index.is_monotonic_increasing
            or not table["Capital Gains"].eq(0).all()
        ):
            raise ValueError(f"Fonds {symbol} non conforme")
        level = total_return_levels(table.Close, table.Dividends)
        frames[symbol] = level.groupby(level.index.to_period("M")).last()
    levels = pd.DataFrame(frames, index=TARGET)
    if not np.isfinite(levels.loc["2004-12":]).all().all():
        raise ValueError("Références incomplètes")
    if not note.exists():
        note.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    return levels


def report(levels):
    summary, curves, bridge = [], [], []
    for study, signal, region in [
        ("country_styles", "H42", "ex_us"),
        ("market_transfer", "H43", "em"),
    ]:
        root = LAB / study / "results"
        amounts = pd.read_csv(root / "capital.csv")
        records = pd.read_csv(root / "monthly.csv")
        for code in ["group", "usa"] if signal == "H42" else ["group"]:
            snap = records.loc[records.country == code].set_index("month")
            for name in (signal, "market", "neutral", "hold"):
                bridge.append(
                    {
                        "study": signal,
                        "country": code,
                        "rule": name,
                        "start_2017_12": snap.loc["2017-12", name],
                        "end_2024_12": snap.loc["2024-12", name],
                        "multiple": snap.loc["2024-12", name]
                        / snap.loc["2017-12", name],
                    }
                )
        for window in ("full", "recent"):
            row = amounts.query(
                "window==@window and scale==1 and country=='group'"
            ).iloc[0]
            series = [region, "developed", "SP500TR"] + (
                ["DIA", "QQQ"] if row.start >= "2005-01" else []
            )
            close = levels.loc[pd.Period(row.start, freq="M") - 1 : row.end, series]
            if (
                len(close) != row.months + 1
                or not np.isfinite(close).all().all()
                or (close <= 0).any().any()
            ):
                raise ValueError("Calendrier de référence incorrect")
            wealth = 10000 * close.iloc[1:] / close.iloc[0]
            for label, value in {
                "selection": row[signal],
                "market": row.market,
                "neutral": row.neutral,
                "hold": row.hold,
                **wealth.iloc[-1].to_dict(),
            }.items():
                summary.append(
                    {
                        "study": signal,
                        "window": window,
                        "first": row.start,
                        "last": row.end,
                        "rule": label,
                        "final": value,
                        "cagr": (value / 10000) ** (12 / row.months) - 1,
                        "gap_usd": row[signal] - value,
                    }
                )
            if window == "full":
                curves.append(
                    wealth.assign(study=signal).rename_axis("month").reset_index()
                )
    return {
        "summary": pd.DataFrame(summary),
        "monthly": pd.concat(curves, ignore_index=True),
        "bridge": pd.DataFrame(bridge),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--download", action="store_true")
    if parser.parse_args().download:
        fetch()
    for key, table in report(histories()).items():
        table.to_csv(WORK / (key + ".csv"), index=False, float_format="%.15g")
        if key == "summary":
            print(
                table.pivot(index=["study", "window"], columns="rule", values="final")
                .round()
                .to_string()
            )
