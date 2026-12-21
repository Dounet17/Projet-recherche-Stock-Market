"""H45. Extraire uniquement 1951–1990, sans calculer de rendement de portefeuille."""

import csv
import hashlib
import io
import json
import re
import zipfile
from datetime import date
from pathlib import Path
from urllib.parse import unquote

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
import requests
from bs4 import BeautifulSoup
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / "reports/lab_2026-11/us_transfer"
CACHE = ROOT / "data/us_transfer"
PREVIOUS = WORK.parent / "country_styles/sources.json"
RF_URL = "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/F-F_Research_Data_Factors_CSV.zip"
SP_URL = "https://pages.stern.nyu.edu/~adamodar/New_Home_Page/datafile/histretSP.html"
MONTHS = pd.period_range("1951-01", "1990-12", freq="M")
FACTORS = ("ret_12_1", "ope_be", "be_me", "mkt")


def sha(content):
    return hashlib.sha256(content).hexdigest()


def download(url):
    with requests.Session() as session:
        retry = Retry(
            total=3, backoff_factor=1, status_forcelist=[429, 500, 502, 503, 504]
        )
        session.mount("https://", HTTPAdapter(max_retries=retry))
        response = session.get(url, timeout=60)
        response.raise_for_status()
        return response.content


def us_portfolio(raw, name):
    data = pq.read_table(
        io.BytesIO(raw),
        filters=[("date", ">=", date(1951, 1, 1)), ("date", "<=", date(1990, 12, 31))],
        use_threads=False,
    ).to_pandas(use_threads=False)
    market = name == "mkt"
    expected = {
        "location": "usa",
        "freq": "monthly",
        "name": name,
        "weighting": "vw" if market else "vw_cap",
    }
    if any(set(data[k]) != {v} for k, v in expected.items()):
        raise ValueError(f"{name} – identité de l'archive")
    if market:
        data = data.rename(columns={"n_stocks": "n"}).assign(pf=0)
    data["month"] = pd.to_datetime(data.date).dt.to_period("M").astype(str)
    result = data[["location", "month", "name", "pf", "n", "ret"]].sort_values(
        ["month", "pf"]
    )
    keys = pd.MultiIndex.from_product(
        [MONTHS.astype(str), [0] if market else [1, 2, 3]]
    )
    if (
        not pd.MultiIndex.from_frame(result[["month", "pf"]]).equals(keys)
        or result.isna().any().any()
        or not np.isfinite(result.ret).all()
        or not result.n.gt(0).all()
    ):
        raise ValueError(f"{name} – dates, terciles ou effectifs incomplets")
    return result


def parse_rf(stream):
    """Lire le premier bloc mensuel seulement et s'arrêter dès décembre 1990."""
    header = False
    records = []
    for raw in stream:
        row = [x.strip() for x in next(csv.reader([raw.decode("latin-1")]))]
        if not header:
            header = row == ["", "Mkt-RF", "SMB", "HML", "RF"]
            continue
        if len(row) != 5 or not re.fullmatch(r"[0-9]{6}", row[0]) or row[0] > "199012":
            raise ValueError("Format des données mensuelles de French")
        if row[0] >= "195101":
            records.append((row[0][:4] + "-" + row[0][4:], row[4]))
        if row[0] == "199012":
            break
    data = pd.DataFrame(records, columns=["month", "RF_percent"])
    values = data.RF_percent.astype(float)
    if (
        list(data.month) != list(MONTHS.astype(str))
        or not np.isfinite(values).all()
        or values.isin([-99.99, -999]).any()
    ):
        raise ValueError("Taux mensuel absent ou répété")
    return data


def parse_sp(content):
    """Même colonne de Damodaran que H40, période strictement antérieure à 1991."""
    ready = False
    records = []
    for line in BeautifulSoup(content, "html.parser").find_all("tr"):
        cells = [
            c.get_text(strip=True)
            for c in line.find_all("td", recursive=False, limit=2)
        ]
        if cells == ["Year", "S&P 500 (includes dividends)"]:
            ready = True
        if not ready or len(cells) < 2 or not cells[0].isdigit():
            continue
        year = int(cells[0])
        if year > 1990:
            break
        if year >= 1951:
            if not cells[1].endswith("%"):
                raise ValueError("Format du S&P inattendu")
            records.append((year, cells[1][:-1]))
        if year == 1990:
            break
    data = pd.DataFrame(records, columns=["year", "sp_percent"])
    values = data.sp_percent.astype(float)
    if (
        list(data.year) != list(range(1951, 1991))
        or not np.isfinite(values).all()
        or not values.gt(-100).all()
    ):
        raise ValueError("Série annuelle S&P absente, invalide ou répétée")
    return data


def main():
    if CACHE.exists():
        raise FileExistsError("Photographie américaine déjà présente")
    archives = json.loads(PREVIOUS.read_text())["files"]
    us_files = [row for row in archives if "[usa]" in unquote(row["url"])]
    if len(us_files) != 4:
        raise ValueError("Quatre archives américaines attendues")
    metadata, frames = {}, {}
    for row in us_files:
        name = re.findall(r"\[([^\]]+)\]", unquote(row["url"]))[1]
        raw = download(row["url"])
        if sha(raw) != row["full_archive_sha256"]:
            raise ValueError(f"{name} – révision de l'archive depuis H42")
        frames[name] = us_portfolio(raw, name)
        metadata[name] = {
            "url": row["url"],
            "sha256": sha(raw),
            "rows": len(frames[name]),
        }
    if set(frames) != set(FACTORS):
        raise ValueError("Séries JKP incorrectes")
    monthly = pd.concat([frames[k] for k in FACTORS], ignore_index=True)
    raw = download(RF_URL)
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        (member,) = [n for n in archive.namelist() if n.lower().endswith(".csv")]
        with archive.open(member) as stream:
            rf = parse_rf(stream)
    metadata["rf"] = {"url": RF_URL, "sha256": sha(raw), "rows": len(rf)}
    raw = download(SP_URL)
    sp = parse_sp(raw)
    metadata["sp"] = {"url": SP_URL, "sha256": sha(raw), "rows": len(sp)}
    files = {"terciles.csv": monthly, "rates.csv": rf, "benchmark.csv": sp}
    payloads = {
        name: df.to_csv(index=False, float_format="%.17g", lineterminator="\n").encode()
        for name, df in files.items()
    }
    manifest = {
        "period": ["1951-01", "1990-12"],
        "source": "Global Factor Data (Jensen, Kelly et Pedersen), Kenneth French, Aswath Damodaran",
        "jkp_licence": "https://creativecommons.org/licenses/by-nc/4.0/",
        "archives": metadata,
        "saved": {name: sha(raw) for name, raw in payloads.items()},
    }
    note = WORK / "sources.json"
    if note.exists() and json.loads(note.read_text())["saved"] != manifest["saved"]:
        raise ValueError("Données différentes de la photographie figée")
    CACHE.mkdir(parents=True)
    WORK.mkdir(parents=True, exist_ok=True)
    for name, payload in payloads.items():
        (CACHE / name).write_bytes(payload)
    if not note.exists():
        note.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")
    print(len(monthly), "lignes JKP,", len(rf), "taux et", len(sp), "années S&P")


if __name__ == "__main__":
    main()
