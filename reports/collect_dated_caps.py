"""Contrôler et extraire sans classement les seules actions présentes aux 52 arrêtés."""

import hashlib
import io
import json
import os
import subprocess
import zipfile
from datetime import datetime
from pathlib import Path
from tempfile import NamedTemporaryFile

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
import requests

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data/dated_caps"
H40 = ROOT / "data/historical_members/membership.parquet"
FF = ROOT / "data/french/factors_data.parquet"
START = datetime(1970, 1, 1)
STOP = datetime(1996, 1, 1)
UNTIL = datetime(1996, 1, 2)
BASE = "https://raw.githubusercontent.com/Johnbrick123/sp500-data/snapshot-2026-12/"
INTERVALS = BASE + "pre1996/membership.csv"
ARCHIVE = "https://www.kaggle.com/api/v1/datasets/download/meliodaz/crsp-with-mkt-ret-68-24?datasetVersionNumber=1"
ENTRY = "crsp_data_dump_daily.csv"
H40_HASH = "eaee47be3e7d7c7ed364d06e7b0ec4fd60d2a319b1d2e74a3bd7eb4aa229b786"
INTERVALS_HASH = "5824e89f86d36f89d0b84a7ead19ba06f2c3f249233a11855d6e27614ac9eed6"
ARCHIVE_HASH = "0aaf4f22aca6525ddf8500314b019dda65f4a21649a0b57b602dc244d2985ecc"
KEY = ["date", "PERMNO"]


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def acquire(url, path, digest):
    if not path.exists():
        with requests.get(url, stream=True, timeout=180) as response:
            response.raise_for_status()
            with path.open("xb") as stream:
                for block in response.iter_content(chunk_size=1 << 20):
                    stream.write(block)
    if sha(path) != digest:
        raise ValueError(f"Téléchargement incomplet ou modifié pour {path.name}")


def schedule(sessions):
    index = pd.DatetimeIndex(sessions)
    if not index.is_unique or not index.is_monotonic_increasing:
        raise ValueError("Séances dupliquées ou non triées")
    idx = index[(index >= START) & (index < STOP)]
    selected = idx[
        idx.month.isin([6, 12]) & ~idx.to_period("M").duplicated(keep="last")
    ]
    if not selected.to_period("M").equals(
        pd.period_range("1970-06", "1995-12", freq="6M").asfreq("M", how="start")
    ):
        raise ValueError("Calendrier incomplet")
    return selected


def reconcile(mapping, members):
    """Exiger une bijection PERMNO-code et les mêmes intervalles que H40."""
    if mapping.isna().any().any() or mapping.ticker.isin(["SPY", "DIA", "QQQ"]).any():
        raise ValueError("Code, date ou identifiant invalide")
    pairs = mapping[["PERMNO", "ticker"]].drop_duplicates()
    if pairs.PERMNO.duplicated().any() or pairs.ticker.duplicated().any():
        raise ValueError("Correspondance des titres non bijective")
    members = members.loc[members.start.lt(STOP)].copy()
    members["end"] = members.end.fillna(UNTIL).clip(upper=UNTIL)

    def ordered(frame):
        return frame[["ticker", "start", "end"]].sort_values(
            ["ticker", "start"], ignore_index=True
        )

    if not ordered(mapping).equals(ordered(members)):
        raise ValueError("Intervalles différents de H40")


def required(mapping, dates, n=500):
    panels = []
    for day in dates:
        rows = mapping.loc[
            mapping.start.le(day) & mapping.end.gt(day), ["ticker", "PERMNO"]
        ]
        if len(rows) != n or not rows.PERMNO.is_unique:
            raise ValueError(f"Appartenance invalide le {day.date()}")
        panels.append(rows.assign(date=day))
    return pd.concat(panels, ignore_index=True)[["date", "ticker", "PERMNO"]]


# Le CSV numérique de cette version n'a pas de champs texte avec virgule.
# Décompresser en flux, ne projeter que les quatre champs des couples autorisés.
# Les autres valeurs de chaque ligne restent en dehors de Python.
PROJECT = r"""
BEGIN {
    OFS = ","
    while ((getline line < keys) > 0) {
        split(line, pair, ",")
        keep[pair[1], pair[2]] = 1
        dates[pair[2]] = 1
    }
    close(keys)
}
NR == 1 {
    if (NF != 8 || $1 != "PERMNO" || $2 != "date" || $5 != "PRC" || $7 != "SHROUT") exit 2
    print $1, $2, $5, $7
    next
}
($2 in dates) && (($1, $2) in keep) {
    if (NF != 8) exit 3
    print $1, $2, $5, $7
}
"""


def projection(path, wanted):
    with zipfile.ZipFile(path) as z:
        if z.namelist() != [ENTRY]:
            raise ValueError("Fichier CSV inattendu")
    with NamedTemporaryFile(dir=path.parent, mode="w") as keys:
        wanted[["PERMNO", "date"]].to_csv(
            keys, header=False, index=False, date_format="%Y-%m-%d"
        )
        keys.flush()
        with subprocess.Popen(
            ["unzip", "-p", str(path), ENTRY], stdout=subprocess.PIPE
        ) as unzip:
            result = subprocess.run(
                ["awk", "-F,", "-v", f"keys={keys.name}", PROJECT],
                env={**os.environ, "LC_ALL": "C"},
                stdin=unzip.stdout,
                stdout=subprocess.PIPE,
                check=False,
            )
            unzip.stdout.close()
            result.check_returncode()
            if unzip.wait() != 0:
                raise ValueError("Décompression incomplète ou CRC incorrect")
    return pd.read_csv(
        io.BytesIO(result.stdout),
        parse_dates=["date"],
        dtype={"PERMNO": "int64", "PRC": "float64", "SHROUT": "Int64"},
    )


def join(wanted, actual):
    """Conserver les lignes manquantes et l'unité d'origine, y compris les prix négatifs."""
    part = wanted.merge(
        actual, on=KEY, how="outer", validate="one_to_one", indicator=True
    )
    if part._merge.eq("right_only").any():
        raise ValueError("Donnée hors des membres et dates requis")
    if np.isinf(part.PRC).any():
        raise ValueError("Prix non fini")
    present = part._merge.eq("both")
    coverage = {
        "expected": len(part),
        "provided": int(present.sum()),
        "missing_prices": int(part.PRC.isna().sum()),
        "zero_prices": int(part.PRC.eq(0).sum()),
        "negative_prices": int(part.PRC.lt(0).sum()),
        "missing_quantities": int(part.SHROUT.isna().sum()),
        "nonpositive_quantities": int(part.SHROUT.le(0).sum()),
    }
    data = part.drop(columns="_merge").sort_values(
        ["date", "ticker"], ignore_index=True
    )
    return data, coverage


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    caps = OUT / "caps.parquet"
    if caps.exists():
        raise FileExistsError(caps)
    if sha(H40) != H40_HASH:
        raise ValueError("Version H40 inattendue")
    archive, intervals = OUT / ".caps.zip.part", OUT / "membership.csv"
    try:
        acquire(INTERVALS, intervals, INTERVALS_HASH)
        mapping = pd.read_csv(intervals, parse_dates=["start", "end"]).rename(
            columns={"label": "ticker", "permno": "PERMNO"}
        )
        members = pq.read_table(
            H40, filters=[("start", "<", STOP)], use_threads=False
        ).to_pandas()
        reconcile(mapping, members)
        cal = pq.read_table(
            FF,
            columns=["date"],
            filters=[("date", ">=", START), ("date", "<", STOP)],
            use_threads=False,
        )
        dates = schedule(cal.column("date").to_pandas())
        wanted = required(mapping, dates)
        acquire(ARCHIVE, archive, ARCHIVE_HASH)
        panel, coverage = join(wanted, projection(archive, wanted))
        panel.to_parquet(caps, index=False, compression="zstd")
    finally:
        archive.unlink(missing_ok=True)
    manifest = {
        "url": ARCHIVE,
        "sha256": ARCHIVE_HASH,
        "entry": ENTRY,
        "zip_size_bytes": 1124381503,
        "entry_size_bytes": 5263006843,
        "license_declared_by_uploader": "MIT",
        "intervals": INTERVALS,
        "h40_membership": H40_HASH,
        "calendar": {"file": str(FF.relative_to(ROOT)), "column": "date"},
        "dates": dates.strftime("%Y-%m-%d").tolist(),
        "coverage": coverage,
        "unique_members": int(panel.PERMNO.nunique()),
        "saved": {name.name: sha(name) for name in [caps, intervals]},
    }
    (OUT / "sources.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
