"""H56. Extraire uniquement les prix nominaux de 2006-2017 et les scissions utiles.

La version des cours est déjà identifiée pour l'étude H52. Les identifiants
servent au seul raccord de prix. Aucun rendement du fichier source n'est extrait.
"""

import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path
from xml.etree import ElementTree

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "reports"))
import collect_dated_caps as caps
from collect_h51_extension import CACHE, SHEET, DISTRIBUTIONS

OUT = ROOT / "data/rotation_apprise"
SPIN = caps.BASE + "spinoffs.csv"
SPIN_SHA = "af7eb38d1d428bed6b9dd6f66118b2c0f7a12c63e19eef4cfa5887f6925944b6"
PERMNO = {
    "AAPL": 14593,
    "AMZN": 84788,
    "BAC": 59408,
    "BRK-B": 83443,
    "C": 70519,
    "CVX": 14541,
    "GE": 12060,
    "GOOGL": 90319,
    "IBM": 12490,
    "JNJ": 22111,
    "JPM": 47896,
    "META": 13407,
    "MSFT": 10107,
    "PFE": 21936,
    "PG": 18163,
    "T": 66093,
    "WFC": 38703,
    "XOM": 11850,
    "SPY": 84398,
}
# Les scissions retenues recouvrent le calendrier des sept lignes ou leurs 200 clôtures.
SPINS = {
    ("GOOGL", "2014-04-03"),
    ("C", "2002-08-21"),
    ("LU-200611", "2000-10-02"),
    ("T-200511", "1996-10-01"),
    ("T-200511", "1997-01-02"),
}


def project(path):
    if caps.sha(path) != caps.ARCHIVE_HASH:
        raise ValueError("Empreinte de l'archive de prix")
    with zipfile.ZipFile(path) as z:
        if z.namelist() != [caps.ENTRY]:
            raise ValueError("Contenu de l'archive de prix")
    ids = " ".join(str(p) for p in PERMNO.values())
    query = r"""
    BEGIN {OFS=","; split(names,list," "); for(i in list) ok[list[i]]=1}
    NR==1 {
        if(NF!=8 || $1!="PERMNO" || $2!="date" || $5!="PRC") exit 2
        print $1,$2,$5
        next
    }
    ($1 in ok) && $2 >= "2006-12-29" && $2 <= "2017-12-29" {
        if(NF!=8) exit 3
        print $1,$2,$5
    }"""
    with subprocess.Popen(["unzip", "-p", str(path), caps.ENTRY], stdout=subprocess.PIPE) as stream:
        out = subprocess.run(
            ["awk", "-F,", "-v", "names=" + ids, query],
            stdin=stream.stdout,
            stdout=subprocess.PIPE,
            env={**os.environ, "LC_ALL": "C"},
            check=True,
        )
        stream.stdout.close()
        if stream.wait() != 0:
            raise ValueError("Décompression ou CRC")
    import io

    d = pd.read_csv(io.BytesIO(out.stdout))
    d["ticker"] = d.PERMNO.map({n: t for t, n in PERMNO.items()})
    if set(d.ticker) != set(PERMNO) or d.duplicated(["date", "ticker"]).any():
        raise ValueError("Identifiants ou dates de prix")
    return d.sort_values(["ticker", "date"])


def spy_rates():
    with zipfile.ZipFile(CACHE / SHEET) as book:
        strings = [
            "".join(el.itertext())
            for el in ElementTree.fromstring(book.read("xl/sharedStrings.xml"))
        ]
        rows = ElementTree.fromstring(book.read("xl/worksheets/sheet1.xml")).find("{*}sheetData")

    def read(cell):
        val = cell.findtext("{*}v", "")
        return strings[int(val)] if cell.get("t") == "s" else val

    rates = []
    for row in rows:
        if len(row) < 7 or read(row[1]) != "SPY" or read(row[2]) != "78462F103":
            continue
        if "2007" <= read(row[3])[-4:] <= "2017":
            if any(float(read(cell) or 0) for cell in row[7:9]):
                raise ValueError("Distribution supplémentaire de SPY")
            rates.append((pd.to_datetime(read(row[3]), format="%m/%d/%Y"), float(read(row[6]))))
    d = pd.DataFrame(rates, columns=["date", "rate"]).sort_values("date")
    if (
        list(d.date.dt.to_period("Q")) != list(pd.period_range("2007Q1", "2017Q4", freq="Q"))
        or not np.isfinite(d.rate).all()
    ):
        raise ValueError("Détachements de SPY")
    return d


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, help="ZIP Kaggle déjà téléchargé")
    arg = parser.parse_args()
    if OUT.exists():
        raise FileExistsError(OUT)
    with tempfile.TemporaryDirectory(dir=OUT.parent) as tmp:
        tmp = Path(tmp)
        raw = arg.archive or tmp / "prices.zip"
        if arg.archive is None:
            caps.acquire(caps.ARCHIVE, raw, caps.ARCHIVE_HASH)
        caps.acquire(SPIN, tmp / "spinoffs.csv", SPIN_SHA)
        spin = pd.read_csv(tmp / "spinoffs.csv")
        spin = spin[[k in SPINS for k in zip(spin.ticker, spin.ex_date, strict=True)]]
        if len(spin) != 6 or spin.cash.notna().any():
            raise ValueError("Vérifier les six composantes en titres")
        files = {
            "spin.csv": spin.drop(columns=["note", "cash"]),
            "spy.csv": spy_rates(),
            "prices.csv": project(raw),
        }
        directory = tmp / "H56"
        directory.mkdir()
        sources = {
            "prices": [caps.ARCHIVE, caps.ARCHIVE_HASH],
            "spin": [SPIN, SPIN_SHA],
            "spy": [DISTRIBUTIONS, caps.sha(CACHE / SHEET)],
        }
        for name, frame in files.items():
            frame.to_csv(directory / name, index=False, lineterminator="\n")
        meta = {"sources": sources, "files": {f: caps.sha(directory / f) for f in files}}
        (directory / "sources.json").write_text(json.dumps(meta, indent=2, sort_keys=True) + "\n")
        directory.rename(OUT)
    print({name: len(df) for name, df in files.items()})


if __name__ == "__main__":
    main()
