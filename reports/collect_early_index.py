"""Clôtures du S&P 500 de 1970 à 1996. Aucun signal, classement ou rendement."""

import hashlib
import re
import subprocess
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data/dated_caps/gspc.parquet"
FF = ROOT / "data/french/factors_data.parquet"
PRIMARY = (
    "https://www.openintro.org/data/csv/sp500_1950_2018.csv",
    "71835dbbd3b35058dc673db07b6500b9146034dde765225120a203ef1b2ae667",
)
CONTROL = (
    (
        "https://raw.githubusercontent.com/fja05680/dow-sp500-100-years/"
        "f50e4612d69cf14e4ac8a20b7a42d29f0f081825/SP500.csv"
    ),
    "6836bc88f522e1e204c1c703baff5667ea2b3586c8711052deb689c52e2c6d17",
)
# Vérifier le préfixe de date avant de sélectionner la cinquième colonne.
ROW = re.compile(
    rb"^(19(?:[78][0-9]|9[0-6])-\d\d-\d\d),(?:[^,\r\n]*,){3}([^,\r\n]*)",
    re.MULTILINE,
)


def download(url, expected):
    data = subprocess.check_output(
        ["curl", "-fsSL", "--retry", "2", "--max-time", "40", url]
    )
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError(f"Version inattendue de {url}")
    return data


def calendar():
    table = pq.read_table(
        FF,
        columns=["date"],
        filters=[
            ("date", ">=", datetime(1970, 1, 1)),
            ("date", "<", datetime(1997, 1, 1)),
        ],
        use_threads=False,
    )
    dates = pd.DatetimeIndex(table.column("date").to_pandas(), name="date")
    if len(dates) != 6825 or not dates.is_unique or not dates.is_monotonic_increasing:
        raise ValueError("Calendrier French différent de l'archive attendue")
    return dates


def parse(data, expected):
    header = data[: data.index(b"\n")].strip().split(b",")
    if header[0] != b"Date" or header[4] != b"Close":
        raise ValueError("Colonnes Date et Close attendues")
    rows = ROW.findall(data)
    days = pd.to_datetime([d.decode("ascii") for d, _ in rows], format="%Y-%m-%d")
    if not days.is_unique or not days.equals(expected):
        raise ValueError("Les séances diffèrent du calendrier French")
    close = np.asarray([float(price) for _, price in rows], dtype=np.float64)
    if not np.isfinite(close).all() or np.any(close <= 0):
        raise ValueError("Clôture absente ou non positive")
    return close


def main():
    if OUT.exists():
        raise FileExistsError(OUT)
    expected = calendar()
    close = parse(download(*PRIMARY), expected)
    other = parse(download(*CONTROL), expected)
    gap = np.abs(close - other).max()
    if gap > 1e-6 or not np.array_equal(close.round(2), other.round(2)):
        raise ValueError("Incohérence entre les deux archives de Yahoo Finance")
    frame = pd.DataFrame({"date": expected, "close": close})
    OUT.parent.mkdir(exist_ok=True, parents=True)
    frame.to_parquet(OUT, index=False, compression="zstd")
    pd.testing.assert_frame_equal(pd.read_parquet(OUT), frame, check_exact=True)
    print(f"{len(frame)} séances, écart maximal des clôtures {gap:.10g} point")
    print(hashlib.sha256(OUT.read_bytes()).hexdigest())


if __name__ == "__main__":
    main()
