"""Conserve les blocs mensuels de French arrêtés à 202412, sans calculer de rendement.

    venv/bin/python -I reports/download_global_factors.py

La commande refuse d'écraser les fichiers. Le manifeste rend détectables les
révisions rétrospectives de la bibliothèque. N'utilise aucun identifiant.
"""

import csv
import hashlib
import io
import json
import re
import time
import urllib.error
import urllib.request
import zipfile
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "data/global_factors"
HOST = "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/"
END = "202412"
FILES = {
    "us": {
        "momentum": "6_Portfolios_ME_Prior_12_2",
        "fundamentals": "32_Portfolios_ME_BEME_OP_2x4x4",
        "factors": "F-F_Research_Data_5_Factors_2x3",
    },
    "ex_us": {
        "momentum": "Developed_ex_US_6_Portfolios_ME_Prior_12_2",
        "fundamentals": "Developed_ex_US_32_Portfolios_ME_BE-ME_OP_2x4x4",
        "factors": "Developed_ex_US_5_Factors",
    },
    "em": {
        "momentum": "Emerging_Markets_6_Portfolios_ME_Prior_12_2",
        "fundamentals": "Emerging_Markets_4_Portfolios_BE-ME_OP",
        "factors": "Emerging_5_Factors",
    },
}


def download(url):
    """Les ZIP restent en mémoire, seuls les CSV tronqués sont archivés."""
    for attempt in range(4):
        try:
            with urllib.request.urlopen(url, timeout=40) as response:
                return response.read()
        except (urllib.error.URLError, TimeoutError):
            if attempt == 3:
                raise
            time.sleep(2**attempt)


def monthly_csv(stream, key, width):
    """Lit strictement la première table, sans parcourir le reste du flux."""
    table, dates, missing = [], [], []
    value_weighted = False
    for raw in stream:
        if not table:
            line = raw.decode("latin-1").strip()
            if "Average Value Weighted Returns -- Monthly" in " ".join(line.split()):
                value_weighted = True
            if not line.startswith(","):
                continue
            if key != "factors" and not value_weighted:
                raise ValueError(f"{key} – première section pondérée absente")
            columns = [" ".join(c.split()) for c in next(csv.reader([line]))[1:]]
            if len(columns) != width or len(set(columns)) != width:
                raise ValueError(f"{key} – en-tête mal formé")
            table.append(["month", *columns])
            continue

        month = raw.partition(b",")[0].strip()
        if re.fullmatch(rb"[0-9]{6}", month) is None or month > END.encode():
            raise ValueError(f"{key} – dates non conformes ou fin prématurée")
        stamp = month.decode()
        values = [c.strip() for c in next(csv.reader([raw.decode("latin-1")]))[1:]]
        if len(values) != width:
            raise ValueError(f"{key} {stamp} – largeur non conforme")
        dates.append(stamp)
        if any(c in {"-99.99", "-99.9900", "-999", "-999.00", "-999.0000", ""} for c in values):
            missing.append(stamp)
        table.append([stamp, *values])
        if stamp == END:
            break

    if not dates or dates[-1] != END:
        raise ValueError(f"{key} – dernier mois manquant")
    order = [int(s[:4]) * 12 + int(s[4:]) for s in dates if 1 <= int(s[4:]) <= 12]
    if len(order) != len(dates) or order != list(range(order[0], order[-1] + 1)):
        raise ValueError(f"{key} – lacune, doublon ou mois invalide")
    out = io.StringIO()
    csv.writer(out, lineterminator="\n").writerows(table)
    meta = {
        "first": dates[0], "last": dates[-1], "columns": width, "months": len(dates),
        "months_with_missing_values": missing,
    }
    return out.getvalue().encode(), meta


def prepare(region, key):
    url = HOST + FILES[region][key] + "_CSV.zip"
    payload = download(url)
    width = (4 if region == "em" else 32) if key == "fundamentals" else 6
    with zipfile.ZipFile(io.BytesIO(payload)) as archive:
        names = [name for name in archive.namelist() if name.lower().endswith(".csv")]
        if len(names) != 1:
            raise ValueError(f"CSV absent ou ambigu pour {url}")
        with archive.open(names[0]) as stream:
            csv_bytes, meta = monthly_csv(stream, key, width)
    meta.update({
        "url": url, "archive_sha256": hashlib.sha256(payload).hexdigest(),
        "csv_sha256": hashlib.sha256(csv_bytes).hexdigest(),
        "downloaded_utc": datetime.now(UTC).isoformat(),
    })
    return csv_bytes, meta


def main():
    CACHE.mkdir(parents=True, exist_ok=True)
    if any(CACHE.iterdir()):
        raise FileExistsError("data/global_factors existe déjà. Conserver cette photographie.")
    tables, manifest = {}, {}
    for region, files in FILES.items():
        for key in files:
            name = f"{region}_{key}.csv"
            tables[name], meta = prepare(region, key)
            manifest[name] = meta
            print(name, meta["first"], meta["last"], meta["months"], "mois, dont",
                  len(meta["months_with_missing_values"]), "avec absence(s)", flush=True)
    for name, payload in tables.items():
        (CACHE / name).write_bytes(payload)
    (CACHE / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")


if __name__ == "__main__":
    main()
