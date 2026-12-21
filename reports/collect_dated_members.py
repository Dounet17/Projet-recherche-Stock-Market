"""Extraction des seuls membres historiques, bornée à 1992–2024, sans rendement."""

import argparse
import hashlib
import html
import json
import re
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.dataset as ds
import pyarrow.parquet as pq
import requests

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data/dated_members"
REPORT = ROOT / "reports/lab_2026-11/dated_members"
CALENDAR = ROOT / "data/french/factors_data.parquet"
BASE = "https://github.com/Johnbrick123/sp500-data/releases/download/snapshot-2026-12/"
SOURCES = {
    "membership_intervals.parquet": "c6397dfba383aa5eee97caaf6bed2f4a84d6f94224c1988915651086fbe8dd9a",
    "members.parquet": "d36206ec1565084529e4fd49021bdde403766699ad937d33746877a149975c10",
    "prices.parquet": "d078a56d7b1c36ebe5119023adc65dbce778eabf29304529607d8be417e6b395",
    "recycled_tickers.csv": "58cf35bc54c5c7d93c5ea60039965bc4293cf8fdfb29bedef0b8aac369c16375",
}
START = datetime(1992, 1, 1)
STOP = datetime(2024, 12, 31)
BOUNDS = [("date", ">=", START), ("date", "<=", STOP)]
EXCLUDED = {"SPY", "DIA", "QQQ"}
FIELDS = [
    "date",
    "ticker",
    "open",
    "high",
    "low",
    "close",
    "volume",
    "adj_close",
    "dividends",
    "stock_splits",
    "source",
]


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def acquire(name):
    """Les téléchargements complets sont temporaires. Rejeter toute révision."""
    path = OUT / f".{name}.part"
    if not path.exists():
        with requests.get(BASE + name, timeout=180, stream=True) as response:
            response.raise_for_status()
            with path.open("xb") as stream:
                for chunk in response.iter_content(chunk_size=1 << 20):
                    stream.write(chunk)
    if sha(path) != SOURCES[name]:
        raise ValueError(f"{name} modifié ou téléchargement incomplet")
    return path


def periods_from(path):
    periods = pq.read_table(
        path, filters=[("start", "<=", STOP)], use_threads=False
    ).to_pandas()
    periods = periods.loc[periods.end.isna() | periods.end.gt(START)].copy()
    periods["start"] = periods.start.clip(lower=START)
    periods["end"] = periods.end.where(periods.end.le(STOP))
    if (
        periods.ticker.isna().any()
        or periods.start.isna().any()
        or periods.ticker.isin(EXCLUDED).any()
        or periods.end.le(periods.start).any()
    ):
        raise ValueError("Intervalles invalides ou ETF de référence inclus")
    periods = periods.sort_values(["ticker", "start"], ignore_index=True)
    again = periods.ticker.eq(periods.ticker.shift())
    previous = periods.end.shift()
    if (again & (previous.isna() | periods.start.lt(previous))).any():
        raise ValueError("Intervalles superposés")
    return periods


def clip_prices(path, names, dest):
    """Appliquer les deux filtres dans Arrow avant toute exposition des cours."""
    if EXCLUDED.intersection(names) or not len(names):
        raise ValueError("Référence interdite ou aucun membre")
    filtered = (
        (ds.field("date") >= START)
        & (ds.field("date") <= STOP)
        & ds.field("ticker").isin(list(names))
    )
    scanner = ds.dataset(path, format="parquet").scanner(
        columns=FIELDS,
        filter=filtered,
        batch_size=100_000,
        batch_readahead=1,
        fragment_readahead=1,
        use_threads=False,
    )
    with pq.ParquetWriter(
        dest, scanner.projected_schema.remove_metadata(), compression="zstd"
    ) as writer:
        for batch in scanner.to_batches():
            if batch.num_rows:
                writer.write_batch(batch)


def extract():
    OUT.mkdir(exist_ok=True, parents=True)
    paths = {name: OUT / f".{name}.part" for name in SOURCES}
    try:
        for name in paths:
            acquire(name)
        if len(pd.read_csv(paths["recycled_tickers.csv"])):
            raise ValueError("Nouvelle table de réattributions à examiner")
        periods = periods_from(paths["membership_intervals.parquet"])
        names = periods.ticker.unique().tolist()
        snapshots = pq.read_table(
            paths["members.parquet"], filters=BOUNDS, use_threads=False
        )
        if not set(snapshots["ticker"].unique().to_pylist()) <= set(names):
            raise ValueError("Codes absents de la table des intervalles")
        cal = pq.read_table(
            CALENDAR, columns=["date"], filters=BOUNDS, use_threads=False
        )
        sessions = pd.DatetimeIndex(cal["date"].to_pandas())
        if not sessions.is_unique or not sessions.is_monotonic_increasing:
            raise ValueError("Calendrier de contrôle inexploitable")
        periods.to_parquet(OUT / "membership.parquet", index=False, compression="zstd")
        pq.write_table(snapshots, OUT / "members.parquet", compression="zstd")
        pd.Series(sessions, name="date").to_csv(OUT / "calendar.csv", index=False)
        clip_prices(paths["prices.parquet"], names, OUT / "prices.parquet")
    finally:
        for path in paths.values():
            path.unlink(missing_ok=True)


def membership_mask(sessions, names, periods):
    """Séances appartenant à [start, end), NaT pour une fin inconnue à la borne."""
    mask = np.zeros((len(sessions), len(names)), dtype=bool)
    for symbol, start, end in periods.itertuples(index=False):
        first = sessions.searchsorted(start)
        until = len(sessions) if pd.isna(end) else sessions.searchsorted(end)
        mask[first:until, names.get_loc(symbol)] = True
    return mask


def reconcile(sessions, names, active, snapshots):
    dates = pd.DatetimeIndex(snapshots.date.unique()).sort_values()
    rows = sessions.get_indexer(dates)
    i = dates.get_indexer(snapshots.date)
    j = names.get_indexer(snapshots.ticker)
    if np.any(rows < 0) or np.any(i < 0) or np.any(j < 0):
        raise ValueError("Instantané hors calendrier ou code inattendu")
    observed = np.zeros((len(dates), len(names)), dtype=bool)
    observed[i, j] = True
    if observed.sum() != len(snapshots) or not np.array_equal(active[rows], observed):
        raise ValueError("Instantanés incompatibles avec les intervalles")
    return len(dates)


def checks(frame):
    """Indicateurs de couverture seulement. Aucune sélection de titres ni imputation."""

    def positive(col):
        v = frame[col].to_numpy()
        return np.isfinite(v) & (v > 0)

    carried = frame.source.eq("carried-patch").to_numpy()
    opening = positive("open")
    closing = positive("close") & positive("adj_close")
    bounds = positive("low") & positive("high")
    outside = (frame.open.to_numpy() > frame.high.to_numpy()) | (
        frame.open.to_numpy() < frame.low.to_numpy()
    )
    return {
        "carried": carried,
        "valid_close": closing & ~carried,
        "valid_open": opening & closing & ~carried,
        "open_outside": opening & bounds & outside,
        "open_without_range": opening & ~bounds,
        "open_without_volume": opening & ~positive("volume"),
        "zero_volume": frame.volume.eq(0).to_numpy(),
        "unknown_volume": frame.volume.isna().to_numpy(),
        "dividend": positive("dividends"),
        "split": positive("stock_splits") & frame.stock_splits.ne(1).to_numpy(),
        "unknown_dividends": frame.dividends.isna().to_numpy(),
        "unknown_splits": frame.stock_splits.isna().to_numpy(),
    }


def count_by(labels, idx, member, flags):
    def count(mask):
        return np.bincount(idx[mask], minlength=len(labels))

    counts = {
        "all_rows": np.bincount(idx, minlength=len(labels)),
        "member_rows": count(member),
    }
    counts.update({key: count(member & flag) for key, flag in flags.items()})
    return pd.DataFrame(counts, index=labels)


def coverage():
    sessions = pd.DatetimeIndex(
        pd.read_csv(OUT / "calendar.csv", parse_dates=["date"]).date
    )
    periods = pd.read_parquet(OUT / "membership.parquet")
    snapshots = pd.read_parquet(OUT / "members.parquet")
    names = pd.Index(periods.ticker.unique(), name="ticker")
    active = membership_mask(sessions, names, periods)
    unique_dates = reconcile(sessions, names, active, snapshots)
    frame = pq.read_table(OUT / "prices.parquet", use_threads=False).to_pandas(
        categories=["ticker", "source"], use_threads=False
    )
    i = sessions.get_indexer(frame.date)
    j = names.get_indexer(frame.ticker)
    if np.any(i < 0) or np.any(j < 0) or frame.source.isna().any():
        raise ValueError("Séance, code ou source de prix invalide")
    present = np.zeros_like(active)
    present[i, j] = True
    if present.sum() != len(frame):
        raise ValueError("Plusieurs lignes pour un même titre à une date")
    member = active[i, j]
    flags = checks(frame)
    source = frame.source.cat
    sources = count_by(
        source.categories.rename("source"), source.codes.to_numpy(), member, flags
    )
    sources.sort_index().to_csv(REPORT / "by_source.csv")

    # J+1 après la première séance de chaque mois. Une sortie avant J+1
    # n'efface pas un éventuel besoin de vente le lendemain.
    first = np.flatnonzero(~sessions.to_period("M").duplicated())
    second = first + 1
    if not np.all(second < len(sessions)) or not np.all(
        sessions[second].month == sessions[first].month
    ):
        raise ValueError("Mois tronqué")
    needed = np.zeros_like(active)
    needed[second] = active[first]
    on_next = needed[i, j]
    labels = pd.Index(range(START.year, STOP.year + 1), name="year")
    yrs = sessions.year.to_numpy() - START.year
    year = count_by(labels, yrs[i], member, flags)
    symbols = count_by(names, j, member, flags)
    for label, valid in (
        ("open", flags["valid_open"]),
        ("close", flags["valid_close"]),
    ):
        available = np.zeros_like(active)
        available[i, j] = valid
        missed = needed & ~available
        symbols[f"missing_next_{label}"] = missed.sum(axis=0)
        year[f"missing_next_{label}"] = np.bincount(
            yrs, weights=missed.sum(axis=1)
        ).astype(int)
        if int(missed.sum()) + (on_next & valid).sum() != needed.sum():
            raise ValueError("Décompte J+1 incohérent")
    symbols["expected"] = active.sum(axis=0)
    symbols["needed_next"] = needed.sum(axis=0)
    year["sessions"] = np.bincount(yrs)
    year["expected"] = np.bincount(yrs, weights=active.sum(axis=1)).astype(int)
    year["needed_next"] = np.bincount(yrs, weights=needed.sum(axis=1)).astype(int)
    for result in (symbols, year):
        result["missing_rows"] = result.expected - result.member_rows
        result["missing_close"] = result.expected - result.valid_close
        result["missing_open"] = result.expected - result.valid_open
    symbols["intervals"] = periods.ticker.value_counts()
    symbols["root"] = symbols.index.str.replace(r"-\d{6}$", "", regex=True)
    symbols["same_root"] = symbols.root.duplicated(keep=False)
    span = frame.groupby("ticker", observed=True).date.agg(["min", "max"])
    symbols["first_price"], symbols["last_price"] = span["min"], span["max"]
    symbols["first_open"] = (
        frame.date.where(flags["valid_open"]).groupby(frame.ticker, observed=True).min()
    )
    symbols.to_csv(REPORT / "by_symbol.csv")
    year.to_csv(REPORT / "by_year.csv")
    return {
        "sessions": len(sessions),
        "first_session": sessions[0].date().isoformat(),
        "last_session": sessions[-1].date().isoformat(),
        "intervals": len(periods),
        "interval_symbols": len(names),
        "symbols_on_sessions": int(active.any(axis=0).sum()),
        "empty_symbols": names[~active.any(axis=0)].tolist(),
        "snapshots": unique_dates,
        "snapshot_rows": len(snapshots),
        "min_daily_members": int(active.sum(axis=1).min()),
        "max_daily_members": int(active.sum(axis=1).max()),
        "non_unique_roots": int(symbols.loc[symbols.same_root, "root"].nunique()),
        "year_totals": {str(k): int(n) for k, n in year.sum().items()},
    }


def report():
    REPORT.mkdir(exist_ok=True, parents=True)
    counts = coverage()
    manifest = {
        "release": BASE,
        "sources": SOURCES,
        "calendar": {"file": str(CALENDAR.relative_to(ROOT)), "column": "date"},
        "start": START.date().isoformat(),
        "stop_inclusive": STOP.date().isoformat(),
        "saved": {
            name: sha(OUT / name)
            for name in (
                "membership.parquet",
                "members.parquet",
                "prices.parquet",
                "calendar.csv",
            )
        },
        "software": {"pandas": pd.__version__, "pyarrow": pa.__version__},
        "coverage": counts,
    }
    raw = json.dumps(manifest, indent=2, ensure_ascii=False) + "\n"
    for folder in (OUT, REPORT):
        (folder / "sources.json").write_text(raw, encoding="utf-8")
    print(json.dumps(counts, indent=2, ensure_ascii=False))


def check_line(lines, row):
    """Relire les deux nombres et le nom sans recourir au parseur des états."""
    i = row.raw_line - 1
    if not 0 <= i < len(lines):
        raise ValueError(f"Numéro de ligne invalide {row.raw_line}")
    raw = lines[i]
    if "<tr" in raw.lower():
        block = " ".join(lines[i : i + 46])
        cells = re.split("</tr>", block, maxsplit=1, flags=re.IGNORECASE)
        if len(cells) != 2:
            raise ValueError(f"Ligne HTML incomplète à {row.raw_line}")
        raw = html.unescape(re.sub("<[^>]+>", " ", cells[0]))

    def normalized(text):
        return re.sub("[^a-z0-9]+", "", text.lower().replace("(a)", ""))

    numbers = re.findall(r"\b[\d,]*\d\b", raw)
    if [int(v.replace(",", "")) for v in numbers] != [row.shares, row.value_usd]:
        raise ValueError(f"Quantité ou valeur différente à {row.raw_line}")
    title = raw[: raw.index(numbers[0])]
    if i > 0 and normalized(title) != normalized(row.name):
        title = lines[i - 1] + title
    if normalized(title) != normalized(row.name):
        raise ValueError(f"Dénomination différente à {row.raw_line}")


def statement_label(symbol, name):
    """Clefs indépendantes limitées aux lignes présentes dans les états contrôlés."""
    if name == "AT & T Corp":
        return "T-200511"
    if name == "Google, Inc. (Class A)":
        return "GOOGL"
    return {
        "RD": "RDS-A",
        "LU": "LU-200611",
        "EMC": "EMC-201609",
        "XON": "XOM",
        "SBC": "T",
        "BRK.B": "BRK-B",
        "FB": "META",
    }.get(symbol, symbol)


def nominal_scale(frame):
    """Vérification d'unité a posteriori uniquement, sans emploi dans une décision."""
    data = frame.sort_values(["ticker", "date"], ascending=False).copy()
    core = data.loc[~data.source.str.endswith(("-patch", "-splice"))]
    basis = core.groupby("ticker").source.agg(lambda x: x.mode().iat[0])
    data["basis"] = data.ticker.map(basis)
    if not data.basis.isin(["yahoo", "crsp", "wiki", "tiingo"]).all():
        raise ValueError("Base de prix non reconnue")
    split = data.stock_splits.mask(data.stock_splits.eq(0), 1.0)
    if not np.isfinite(split).all() or split.le(0).any():
        raise ValueError("Facteur de division invalide")
    future = split.groupby(data.ticker).transform(
        lambda s: s.shift(1, fill_value=1.0).cumprod()
    )
    data["unit_factor"] = future.where(data.basis.eq("yahoo"), 1.0)
    return data


def check_statements():
    """Comparer deux mesures du prix des mêmes actions à la même date, sans rendement."""
    base = REPORT.parent / "dated_spy"
    tables = [base / f"{stem}.csv" for stem in ("supplement_1994", "holdings")]
    columns = [
        "as_of",
        "filed",
        "accession",
        "rank",
        "name",
        "symbol",
        "shares",
        "value_usd",
        "source",
        "raw_line",
    ]
    positions = pd.concat(
        [
            pd.read_csv(file, usecols=columns, parse_dates=["as_of", "filed"])
            for file in tables
        ],
        ignore_index=True,
    ).rename(columns={"source": "url"})
    if (
        len(positions) != 460
        or positions.as_of.lt(START).any()
        or positions.filed.gt(STOP).any()
        or positions.filed.le(positions.as_of).any()
        or positions.shares.le(0).any()
        or positions.value_usd.le(0).any()
        or not positions.accession.str.fullmatch(r"\d{10}-\d{2}-\d{6}").all()
    ):
        raise ValueError("Périmètre des états invalide")
    inputs = [
        *tables,
        OUT / "prices.parquet",
        OUT / "membership.parquet",
        OUT / "calendar.csv",
    ]
    for accession, group in positions.groupby("accession"):
        path = ROOT / "data/dated_spy" / (accession + ".txt")
        inputs.append(path)
        lines = path.read_text(encoding="latin-1").splitlines()
        if sorted(group["rank"]) != list(range(1, 11)):
            raise ValueError(f"Dix rangs distincts attendus pour {accession}")
        for row in group.itertuples(index=False):
            check_line(lines, row)
    cal = pd.DatetimeIndex(pd.read_csv(OUT / "calendar.csv", parse_dates=["date"]).date)
    positions["ticker"] = [
        statement_label(row.symbol, row.name)
        for row in positions.itertuples(index=False)
    ]
    positions["date"] = cal[cal.searchsorted(positions.as_of, side="right") - 1]
    h = positions.merge(
        pd.read_parquet(OUT / "membership.parquet"), on="ticker", how="left"
    )
    h = h[h.start.le(h.date) & (h.end.isna() | h.end.gt(h.date))]
    if len(h) != len(positions) or h.duplicated(["date", "ticker"]).any():
        raise ValueError(
            "Correspondance ambiguë ou absence de l'indice à la date d'arrêté"
        )
    prices = pq.read_table(
        OUT / "prices.parquet",
        columns=["date", "ticker", "source", "stock_splits", "close", "open"],
        filters=BOUNDS + [("ticker", "in", positions.ticker.unique().tolist())],
        use_threads=False,
    ).to_pandas()
    x = h.merge(
        nominal_scale(prices), on=["date", "ticker"], how="left", validate="one_to_one"
    )
    if not x.close.gt(0).all() or x.source.eq("carried-patch").any():
        raise ValueError("Clôture absente ou reconduite")
    x["statement_price"] = x.value_usd / x.shares
    x["comparable_close"] = x.close * x.unit_factor
    x["open_available"] = x.open.gt(0)
    x["price_gap_bps"] = (x.statement_price / x.comparable_close - 1).abs() * 10_000
    x = x.sort_values(["as_of", "rank"])
    x.to_csv(OUT / "statement_checks.csv", index=False, float_format="%.10f")
    publish = x.drop(
        columns=["start", "end", "open", "close", "stock_splits", "comparable_close"]
    )
    publish.to_csv(REPORT / "statement_checks.csv", index=False, float_format="%.8f")
    manifest = {
        "inputs": {str(path.relative_to(ROOT)): sha(path) for path in inputs},
        "saved": {
            str(path.relative_to(ROOT)): sha(path)
            for path in (OUT / "statement_checks.csv", REPORT / "statement_checks.csv")
        },
    }
    (REPORT / "statement_inputs.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(len(x), "lignes vérifiées,", x.ticker.nunique(), "codes distincts")
    print(x.price_gap_bps.describe())


def main():
    pa.set_cpu_count(1)
    pa.set_io_thread_count(1)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check-statements",
        action="store_true",
        help="Contrôle indépendant des états SPDR déjà archivés, sans nouvelle collecte",
    )
    if parser.parse_args().check_statements:
        check_statements()
        return
    if (OUT / "prices.parquet").exists():
        raise FileExistsError(
            "Archive déjà extraite. Vérifier les empreintes existantes."
        )
    extract()
    report()


if __name__ == "__main__":
    main()
