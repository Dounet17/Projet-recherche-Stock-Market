"""Contrôles des fenêtres et distributions de H38, avant tout calcul de performance."""

import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "reports"))
from download_factor_etfs import CACHE, END, ISSUER, SPDR, START, SYMBOLS, sessions

OUTPUT = ROOT / "reports/lab_2026-11/factor_etfs"
FUNDS = [*SYMBOLS, "SPY"]


def check(condition, message):
    if not condition:
        raise ValueError(message)


def daily(calendar):
    frame = pd.read_parquet(
        ROOT / "data/universe_clean/prices_dev.parquet",
        columns=["security_id", "symbol", "ts_utc", "close", "traded", "suspect_print"],
        filters=[("security_id", "in", [f"{s}#0" for s in FUNDS])],
    )
    frame["date"] = frame.ts_utc.dt.tz_convert("America/New_York").dt.tz_localize(None).dt.normalize()
    frame = frame[frame.date.between(START, END)]
    check((frame.security_id == frame.symbol + "#0").all(), "Identité ambiguë")
    check(frame.traded.all() and not frame.suspect_print.any(), "Clôture absente ou suspecte")
    closes = frame.pivot(index="date", columns="symbol", values="close")[FUNDS]
    check(closes.index.equals(calendar) and closes.gt(0).all().all(), "Calendrier des clôtures incorrect")
    actions = pd.read_parquet(
        ROOT / "data/universe/corporate_actions_dev.parquet",
        columns=["symbol", "ex_date", "kind"], filters=[("symbol", "in", FUNDS)],
    )
    check(not actions.ex_date.between(START, END).any(), "Opération sur titres à examiner")
    return closes.reset_index()


def distributions(calendar):
    """Les distributions iShares sont exprimées dans l'unité d'après novembre 2026."""
    source = pd.read_parquet(CACHE / "distributions.parquet")
    source["rate"] *= np.where(source.symbol.isin(["MTUM", "QUAL"]), 4, 1)
    actual = pd.read_parquet(
        ROOT / "data/universe/cash_dividends_dev.parquet",
        columns=["symbol", "ex_date", "rate", "payable_date"], filters=[("symbol", "in", SYMBOLS)],
    )
    actual = actual[actual.ex_date.between(START, END)].copy()
    actual["payable_date"] = pd.to_datetime(actual.payable_date)
    # Deux composantes sur IMTM le 13 décembre 2021.
    grouped = actual.groupby(["symbol", "ex_date"], as_index=False).agg(
        rate=("rate", "sum"), payable_date=("payable_date", "max")
    )
    joined = source.merge(grouped, on=["symbol", "ex_date"], how="outer", validate="1:1",
                          suffixes=("_issuer", "_raw"))
    gap = (joined.rate_issuer - joined.rate_raw).abs()
    check(gap.le(0.0000021).all(), "Écart de montant ou de date iShares / Alpaca")
    check((joined.payable_date_raw.isna() | joined.payable_date_raw.eq(joined.payable_date_issuer)).all(),
          "Date de paiement iShares incohérente")
    # Montant en dollars historiques d'Alpaca plus précis après la division par quatre.
    ish = joined[["symbol", "ex_date", "rate_raw", "payable_date_issuer"]].rename(
        columns={"rate_raw": "rate", "payable_date_issuer": "payable_date"}
    )
    spy = pd.read_parquet(CACHE / "spy.parquet")
    yahoo = pd.read_parquet(ROOT / "data/index_rotation/SPY.parquet", columns=["Dividends"]).loc[START:END]
    audit = spy.set_index("ex_date").rate.sort_index() - yahoo.Dividends[yahoo.Dividends.gt(0)]
    check(len(audit) == 28 and audit.abs().lt(0.005).all(), "Écart SPY inattendu")
    dividends = pd.concat([ish, spy], ignore_index=True).sort_values(["symbol", "ex_date"])
    check(dividends.ex_date.isin(calendar).all() and (dividends.payable_date > dividends.ex_date).all()
          and dividends.rate.gt(0).all(), "Montants ou dates des paiements invalides")
    return dividends, {"ishares_gap_max": float(gap.max()), "spy_gap_yahoo_max": float(audit.abs().max())}


def raw_windows(dates):
    short = pd.read_parquet(CACHE / "minutes_30.parquet")
    data = pd.read_parquet(CACHE / "minutes_150.parquet")
    data["date"] = data.ts_utc.dt.tz_convert("America/New_York").dt.tz_localize(None).dt.normalize()
    ny = data.ts_utc.dt.tz_convert("America/New_York")
    data["step"] = (ny.dt.hour - 10) * 60 + ny.dt.minute
    check(ny.dt.second.eq(0).all() and data.step.between(0, 149).all() and data.date.isin(dates).all(),
          "Minute hors plage")
    check(not data.duplicated(["symbol", "date", "step"]).any(), "Doublon minute")
    check(set(data.symbol) == set(FUNDS) and np.isfinite(data[["volume", "vwap"]]).all().all()
          and data[["volume", "vwap"]].gt(0).all().all(), "Prix ou volume invalides")
    order = ["symbol", "ts_utc"]
    sample = data.loc[data.step.lt(30), short.columns].sort_values(order).reset_index(drop=True)
    pd.testing.assert_frame_equal(short.sort_values(order).reset_index(drop=True), sample)
    return data


def aggregate_minutes(data, dates):
    """Prix et volume dans l'intervalle de vente, d'achat ou d'entrée/sortie."""
    names = pd.MultiIndex.from_product([dates, FUNDS], names=["date", "symbol"])
    tables = []
    for phase, block in (("all", data), ("sell", data[data.step < 75]), ("buy", data[data.step >= 75])):
        frame = block.assign(dollars=block.volume * block.vwap)
        grouped = frame.groupby(["date", "symbol"])[["volume", "dollars"]].sum().reindex(names, fill_value=0)
        grouped["price"] = grouped.dollars / grouped.volume.where(grouped.volume > 0)
        grouped["phase"] = phase
        tables.append(grouped[["phase", "volume", "price"]].reset_index())
    result = pd.concat(tables, ignore_index=True)
    check(result.loc[result.phase == "all", "volume"].gt(0).all(), "Fenêtre complète absente")
    return result


def availability(dates, minutes, windows):
    original = pd.read_parquet(CACHE / "auctions.parquet")
    spy = pd.read_parquet(
        ROOT / "data/night/auction_prices.parquet", columns=["symbol", "date", "open_price"],
        filters=[("symbol", "==", "SPY")],
    )
    opens = pd.concat([original[spy.columns], spy]).pivot(index="date", columns="symbol", values="open_price")
    monthly = opens.reindex(index=dates[:-1], columns=FUNDS)
    known = minutes.groupby(["date", "symbol"]).size()
    early = minutes[minutes.step.lt(30)].groupby(["date", "symbol"]).size().reindex(known.index, fill_value=0)
    return {
        "opening_auctions_missing": monthly.isna().sum().to_dict(),
        "first_30_min_missing": early.eq(0).groupby("symbol").sum().to_dict(),
        "windows_missing": windows.volume.eq(0).groupby(windows.phase).sum().to_dict(),
        "minutes": len(minutes), "days": len(dates),
        "first_volume": windows.loc[(windows.phase == "all") & (windows.date == dates[0])].set_index("symbol").volume.to_dict(),
        "last_volume": windows.loc[(windows.phase == "all") & (windows.date == dates[-1])].set_index("symbol").volume.to_dict(),
    }


def main():
    calendar = sessions()
    dates = calendar[~calendar.to_period("M").duplicated()].union(calendar[-1:])
    closes = daily(calendar)
    dividends, audit = distributions(calendar)
    minutes = raw_windows(dates)
    windows = aggregate_minutes(minutes, dates)
    rf = pd.read_csv(ROOT / "data/global_factors/us_factors.csv", usecols=["month", "RF"])
    rf = rf[rf.month.between(201801, 202412)]
    check(len(rf) == 84 and not rf.RF.isna().any(), "Taux sans risque incomplet")
    tables = {"closes": closes, "distributions": dividends, "windows": windows, "rates": rf}
    meta = {
        "sources": {**{k: "https://www.ishares.com/us/products/" + v for k, v in ISSUER.items()},
                    "SPY": SPDR, "minutes": "Alpaca SIP 1Min, asof=-, adjustment=raw, America/New_York",
                    "marks": "data/universe_clean/prices_dev.parquet",
                    "rates": "data/global_factors/us_factors.csv", "calendar": "data/french/factors_data.parquet"},
        "from": str(calendar[0].date()), "to": str(calendar[-1].date()), "sessions": len(calendar),
        "distributions": dividends.groupby("symbol").size().to_dict(), "reconciliation": audit,
        "coverage": availability(dates, minutes, windows), "sha256": {},
    }
    packed = {}
    for key, frame in tables.items():
        payload = frame.to_csv(index=False, float_format="%.12g").encode()
        meta["sha256"][key] = hashlib.sha256(payload).hexdigest()
        packed[key] = payload
    reference = OUTPUT / "sources.json"
    if reference.exists():
        check(json.loads(reference.read_text()) == meta, "La photographie de référence a changé")
    for key, payload in packed.items():
        (CACHE / f"{key}.csv").write_bytes(payload)
    if not reference.exists():
        reference.write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps({k: v for k, v in meta.items() if k != "sources"}, indent=2))


if __name__ == "__main__":
    main()
