"""Étendre les clôtures S&P 500 jusqu'à fin 2024, sans indicateur ni rendement."""

import hashlib
import re
import subprocess
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
import requests

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data/dated_caps/gspc_long.parquet"
EARLY = OUT.parent / "gspc.parquet"
FF = ROOT / "data/french/factors_data.parquet"
EARLY_SHA = "811e216af1e798e262c3dfa76b88a9bce41328d1f369f6cc4533f30ec46efc20"
POSIT = (
    "https://raw.githubusercontent.com/posit-dev/great-tables/175ddecfb6c4fa8c91fdae5a4863bf88b558e61e/great_tables/data/04-sp500.csv",
    "4b8dc86d688e195c4da5f8d3b5e898cfac5aac9ac5a28fcc9cd65cc9cc886698",
)
OPENINTRO = (
    "https://www.openintro.org/data/csv/sp500_1950_2018.csv",
    "71835dbbd3b35058dc673db07b6500b9146034dde765225120a203ef1b2ae667",
)
YAHOO = (
    "https://raw.githubusercontent.com/fja05680/dow-sp500-100-years/f50e4612d69cf14e4ac8a20b7a42d29f0f081825/SP500.csv",
    "6836bc88f522e1e204c1c703baff5667ea2b3586c8711052deb689c52e2c6d17",
)
FRED = "https://fred.stlouisfed.org/data/SP500"
CBOE = "https://cdn.cboe.com/api/global/us_indices/daily_prices/SPX_History.csv"
FRED_SHA = "6f5d63c33981b7b26fa01cf76b548b06a872353e41ec13b7223cf05b97bf841a"
CBOE_SHA = "64b42c2fbb3d848adda06d089b87be8363688bf3c01fb661d8b3c4e7e1d80dea"

# Les dates sont reconnues avant les cours. Les bornes s'appliquent aux octets
# avant toute conversion numérique, y compris pour les contrôles de concordance.
CSV_ROW = re.compile(
    rb"^((?:19[789]\d|20[01]\d|202[0-4])-\d\d-\d\d),(?:[^,\r\n]*,){3}([^,\r\n]*)",
    re.MULTILINE,
)
CBOE_ROW = re.compile(
    rb"^(\d\d/\d\d/(?:19[789]\d|20[01]\d|202[0-4])),([^\r\n]*)",
    re.MULTILINE,
)
FRED_DAY = rb"(20(?:1[89]|2[0-4])-\d\d-\d\d)"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def calendar():
    table = pq.read_table(
        FF,
        columns=["date"],
        filters=[
            ("date", ">=", datetime(1970, 1, 1)),
            ("date", "<=", datetime(2024, 12, 31)),
        ],
        use_threads=False,
    )
    idx = pd.DatetimeIndex(table.column("date").to_pandas(), name="date")
    if len(idx) != 13871 or not idx.is_unique or not idx.is_monotonic_increasing:
        raise ValueError("Calendrier de contrôle invalide")
    return idx


def series(rows, fmt="%Y-%m-%d"):
    idx = pd.to_datetime([d.decode("ascii") for d, _ in rows], format=fmt)
    values = np.asarray([float(v) for _, v in rows], dtype=np.float64)
    if (
        not len(idx)
        or not idx.is_unique
        or not np.isfinite(values).all()
        or (values <= 0).any()
    ):
        raise ValueError("Clôture absente, dupliquée ou invalide")
    return pd.Series(values, index=idx, name="close").sort_index().rename_axis("date")


def archive(url, expected):
    raw = subprocess.check_output(
        ["curl", "-fsSL", "--retry", "2", "--max-time", "40", url]
    )
    if sha(raw) != expected:
        raise ValueError(f"Version inattendue de {url}")
    header = raw[: raw.index(b"\n")].strip().lower().split(b",")
    if header[0] != b"date" or header[4] != b"close":
        raise ValueError("Colonnes Date et Close attendues")
    return series(CSV_ROW.findall(raw))


def fred_rows(raw):
    # La page publie le début en table HTML, la suite sous forme #date|valeur.
    rows = re.findall(
        rb"<th [^>]+>" + FRED_DAY + rb"</th>\s*<td [^>]+>\s*([0-9.]+)</td>", raw
    )
    rows += re.findall(rb"#" + FRED_DAY + rb"\|\s*([0-9.]+)", raw)
    return [(day, value) for day, value in rows if value != b"."]


def live(url, expected, parser, fmt):
    r = requests.get(url, timeout=40)
    r.raise_for_status()
    x = series(parser(r.content), fmt)
    if sha(x.to_csv(header=False, float_format="%.2f").encode()) != expected:
        raise ValueError(
            f"Le segment de contrôle a changé ou n'est plus disponible sur {url}"
        )
    return x


def check_dates(prices, index):
    if not prices.index.equals(index):
        raise ValueError("Dates différentes du calendrier French")


def compare(label, left, right, require_equal=False):
    a, b = left.align(right, join="inner")
    if a.empty:
        raise ValueError("Aucune séance commune")
    gaps = (a.round(2) - b.round(2)).abs()
    count = int((gaps > 0).sum())
    if require_equal and count:
        raise ValueError(f"Discordance au centième pour {label}")
    print(
        label,
        len(a),
        "séances,",
        count,
        "écarts au centième, maximum",
        round(float(gaps.max()), 2),
        "point(s)",
    )
    return gaps


def main():
    if OUT.exists():
        raise FileExistsError(OUT)
    if sha(EARLY.read_bytes()) != EARLY_SHA:
        raise ValueError("Version de la première période modifiée")
    idx = calendar()
    old = pd.read_parquet(EARLY)
    early = old.set_index("date").close
    posit = archive(*POSIT)
    intro = archive(*OPENINTRO)
    yahoo = archive(*YAHOO)
    fred = live(FRED, FRED_SHA, fred_rows, "%Y-%m-%d")
    cboe = live(CBOE, CBOE_SHA, CBOE_ROW.findall, "%m/%d/%Y")
    check_dates(early, idx[idx.year <= 1996])
    check_dates(posit, idx)
    check_dates(intro, idx[idx <= "2018-12-07"])
    check_dates(yahoo, idx[idx <= "2019-12-23"])
    check_dates(fred, idx[idx.year >= 2018])
    compare("Préfixe / OpenIntro", early, intro, True)
    compare("Préfixe / Posit", early, posit, True)
    compare("OpenIntro / Posit", intro, posit, True)
    compare("Yahoo / Posit", yahoo, posit, True)
    discrepancy = compare("Posit / FRED", posit, fred)
    print(
        "Différences Posit et FRED",
        discrepancy[discrepancy > 0].index.strftime("%Y-%m-%d").tolist(),
    )
    print(
        "Cboe hors calendrier", cboe.index.difference(idx).strftime("%Y-%m-%d").tolist()
    )
    print(
        "Cboe absent",
        idx[idx.year >= 1975].difference(cboe.index).strftime("%Y-%m-%d").tolist(),
    )
    middle = posit.loc["1997":"2017"]
    full = pd.concat([early, middle, fred])
    check_dates(full, idx)
    for label, seg in (
        ("préfixe", early),
        ("milieu", middle),
        ("fin", fred),
        ("ensemble", full),
    ):
        compare(f"Cboe / {label}", cboe, seg)
    # Diagnostic d'une éventuelle date décalée, sans substitution de cours.
    ref = full.round(2)
    other = cboe.reindex(idx).round(2)
    different = other.notna() & other.ne(ref)
    previous = different & other.eq(ref.shift(1))
    print(
        "Cboe identique à la clôture précédente",
        idx[previous].strftime("%Y-%m-%d").tolist(),
    )
    frame = full.reset_index()
    pd.testing.assert_frame_equal(old, frame.iloc[: len(old)], check_exact=True)
    frame.to_parquet(OUT, index=False, compression="zstd")
    pd.testing.assert_frame_equal(pd.read_parquet(OUT), frame, check_exact=True)
    print("SHA-256", sha(OUT.read_bytes()))


if __name__ == "__main__":
    main()
