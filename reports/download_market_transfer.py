"""H43. Photographie des marchés extérieurs à la population de H42."""

import io
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "reports"))
import download_country_styles as national

OUT = ROOT / "data/market_transfer"
NOTE = ROOT / "reports/lab_2026-11/market_transfer/sources.json"


def coverage(catalog):
    locations = {
        item["value"]
        for group in catalog["dropdown_options"]["regions"]
        if group["group"] == "Countries"
        for item in group["options"]
        if len(item["value"]) == 3
    }
    others = locations - set(national.COUNTRIES)
    codes = sorted(
        c
        for c in others
        if set(national.FACTORS[:-1]).issubset(catalog["portfolios"].get(c, []))
        and "mkt" in catalog["factors"].get(c, [])
    )
    return codes, sorted(others - set(codes))


def main():
    if (OUT / "terciles.csv").exists() or (OUT / "sources.json").exists():
        raise FileExistsError("Photographie locale déjà présente")
    r = requests.get("https://data.jkpfactors.com/public/availability.json", timeout=30)
    r.raise_for_status()
    codes, excluded = coverage(r.json())
    if NOTE.exists():
        frozen = json.loads(NOTE.read_text())
        codes, excluded = frozen["codes"], frozen["series_unavailable"]
    with ThreadPoolExecutor(5) as pool:
        parts = list(
            pool.map(
                national.read_slice, [(c, n) for c in codes for n in national.FACTORS]
            )
        )
    frames, metadata = zip(*parts, strict=True)
    for info, frame in zip(metadata, frames, strict=True):
        info["source_rows_1991_2024"] = info["slice_rows"]
        info["slice_rows"] = int((frame.month >= "2004-01").sum())
    data = pd.concat(frames, ignore_index=True)
    data = data.loc[data.month >= "2004-01"].copy()
    raw = data.to_csv(index=False, float_format="%.17g", lineterminator="\n").encode()
    manifest = {
        "source": "Jensen, Kelly et Pedersen, Global Factor Data, https://jkpfactors.com/data",
        "licence": "https://creativecommons.org/licenses/by-nc/4.0/",
        "date": "2026-12-21",
        "period": "2004-01 to 2024-12",
        "codes": codes,
        "series_unavailable": excluded,
        "catalog_sha256": national.sha(r.content),
        "slice_sha256": national.sha(raw),
        "us_factors_sha256": national.sha(national.RF.read_bytes()),
        "files": metadata,
    }
    if NOTE.exists() and any(
        frozen[k] != manifest[k] for k in ("slice_sha256", "us_factors_sha256")
    ):
        raise ValueError("Écart aux données figées")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "terciles.csv").write_bytes(raw)
    (OUT / "sources.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
    )
    counts = pd.read_csv(io.BytesIO(raw), usecols=["location", "month", "name", "pf"])
    months = (
        counts.groupby(["location", "month"])
        .size()
        .unstack()
        .reindex(
            index=codes,
            columns=pd.period_range("2004-01", "2024-12", freq="M").astype(str),
        )
        .eq(10)
    )
    detail = pd.DataFrame(
        {
            "n2004": months.iloc[:, :12].sum(axis=1),
            "n2005_2024": months.iloc[:, 12:].sum(axis=1),
        }
    )
    print(len(metadata), "fichiers nationaux")
    print(detail.loc[(detail.n2004 == 12) | (detail.n2005_2024 == 240)].to_string())


if __name__ == "__main__":
    main()
