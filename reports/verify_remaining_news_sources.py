"""Contrôles de couverture de la source, indépendants du sens des mouvements de cours."""

from concurrent.futures import ThreadPoolExecutor
from collections import Counter
import json
import re
from xml.etree import ElementTree

import pandas as pd
import requests

from prepare_remaining_data import ROOT, request_market_data, collect


def row(d):
    end = min(d + pd.offsets.MonthEnd(), pd.Timestamp("2026-10-30"))
    u = f"https://www.benzinga.com/sitemap-benzinga.com/www/archive/{d:%Y/%m}.xml"
    response = requests.get(u, timeout=45)
    response.raise_for_status()
    loc = [el.text for el in ElementTree.fromstring(response.content).findall(".//{*}loc")]
    # Contrôle des titres courts du fil : un plan de site éditorial n'est pas le fil.
    pattern = r"q[1-4].{0,16}-(?:adj(?:usted)?|gaap)-eps-.{0,25}miss"
    examples = [v for v in loc if re.search(pattern, v)]
    params = dict(
        start=f"{d:%Y-%m-%d}T00:00:00Z",
        end=f"{end:%Y-%m-%d}T23:59:59Z",
        limit=50,
        sort="asc",
        include_content="false",
    )
    news = request_market_data(collect.ALPACA_DATA_URL + "/v1beta1/news", params)
    return {
        "month": str(d.date()),
        "public_sitemap": u,
        "public_urls": len(loc),
        "short_miss_slug_candidates": len(examples),
        "old_Tesla_wire_in_sitemap": any("43318749" in v for v in loc),
        "api_first_page_sources": dict(Counter(n.get("source", "unknown") for n in news["news"])),
        "api_has_next_page": bool(news.get("next_page_token")),
    }


if __name__ == "__main__":
    with ThreadPoolExecutor(4) as pool:
        result = list(pool.map(row, pd.date_range("2025-01-01", "2026-10-01", freq="MS")))
    out = ROOT / "reports/lab_2026-11/remaining/H14/source_coverage.json"
    out.write_text(json.dumps(result, indent=2))
    print(
        sum(r["public_urls"] for r in result),
        sum(r["short_miss_slug_candidates"] for r in result),
        Counter(s for r in result for s in r["api_first_page_sources"]),
        flush=True,
    )
