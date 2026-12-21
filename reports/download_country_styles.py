"""H42. Archive chaque pays séparément. N'affiche aucune observation boursière."""

import hashlib
import io
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data/country_styles"
NOTE = ROOT / "reports/lab_2026-11/country_styles/sources.json"
COUNTRIES = [
    "aus",
    "aut",
    "bel",
    "can",
    "che",
    "deu",
    "dnk",
    "esp",
    "fin",
    "fra",
    "gbr",
    "grc",
    "hkg",
    "irl",
    "ita",
    "jpn",
    "nld",
    "nor",
    "nzl",
    "prt",
    "swe",
    "sgp",
    "usa",
]
FACTORS = ["ret_12_1", "ope_be", "be_me", "mkt"]
RF = ROOT / "data/global_factors/us_factors.csv"


def sha(content):
    return hashlib.sha256(content).hexdigest()


def read_slice(pair):
    country, name = pair
    market = name == "mkt"
    weight = "vw" if market else "vw_cap"
    prefix = "" if market else "portfolios/"
    parts = "_".join(f"%5B{v}%5D" for v in [country, name, "monthly", weight])
    url = f"https://data.jkpfactors.com/public/{prefix}{parts}.parquet"
    with requests.Session() as session:
        session.mount(
            "https://",
            HTTPAdapter(
                max_retries=Retry(
                    total=3,
                    backoff_factor=0.6,
                    status_forcelist=[429, 500, 502, 503, 504],
                    allowed_methods=["GET"],
                )
            ),
        )
        resp = session.get(url, timeout=60)
        resp.raise_for_status()
    buf = io.BytesIO(resp.content)
    frame = pd.read_parquet(
        buf,
        filters=[
            ("date", "<=", pd.Timestamp("2024-12-31").date()),
            ("date", ">=", pd.Timestamp("1991-01-01").date()),
        ],
    )
    if frame.empty or not all(
        set(frame[k]) == {v}
        for k, v in (
            ("freq", "monthly"),
            ("name", name),
            ("weighting", weight),
            ("location", country),
        )
    ):
        raise ValueError(f"{country} / {name} : identité du fichier")
    if market:
        frame = frame.rename(columns={"n_stocks": "n"}).assign(pf=0)
    frame["month"] = pd.to_datetime(frame.date).dt.to_period("M").astype(str)
    frame = frame[["location", "month", "name", "pf", "n", "ret"]].sort_values(
        ["month", "pf"]
    )
    if (
        frame.duplicated(["month", "pf"]).any()
        or frame.isna().any().any()
        or set(frame.pf) != ({0} if market else {1, 2, 3})
    ):
        raise ValueError(f"{country} / {name} : valeurs manquantes ou répétées")
    return frame, {
        "url": url,
        "full_archive_sha256": sha(resp.content),
        "slice_rows": len(frame),
    }


def main():
    if (OUT / "terciles.csv").exists() or (OUT / "sources.json").exists():
        raise FileExistsError("Photographie locale déjà présente")
    with ThreadPoolExecutor(5) as pool:
        frames, metadata = zip(
            *pool.map(read_slice, [(c, n) for c in COUNTRIES for n in FACTORS]),
            strict=True,
        )
    data = (
        pd.concat(frames, ignore_index=True)
        .to_csv(index=False, float_format="%.17g", lineterminator="\n")
        .encode()
    )
    manifest = {
        "source": "Jensen, Kelly et Pedersen, Global Factor Data, https://jkpfactors.com/data",
        "licence": "https://creativecommons.org/licenses/by-nc/4.0/",
        "date": "2026-12-21",
        "period": "1991-01 to 2024-12",
        "slice_sha256": sha(data),
        "us_factors_sha256": sha(RF.read_bytes()),
        "files": metadata,
    }
    if NOTE.exists():
        frozen = json.loads(NOTE.read_text())
        if any(frozen[k] != manifest[k] for k in ("slice_sha256", "us_factors_sha256")):
            raise ValueError("La série historique diffère de la version figée.")
    OUT.mkdir(exist_ok=True, parents=True)
    (OUT / "terciles.csv").write_bytes(data)
    (OUT / "sources.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
    )
    print(
        len(metadata),
        "fichiers par pays,",
        sum(len(f) for f in frames),
        "observations de 1991 à 2024",
    )


if __name__ == "__main__":
    main()
