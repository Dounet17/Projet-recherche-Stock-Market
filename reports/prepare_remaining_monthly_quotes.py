"""Complète les cotations sous 100 M USD, pour la population plus large de H17."""

import json
from concurrent.futures import ThreadPoolExecutor

import prepare_remaining_universe as market


def main():
    folder = market.CACHE / "market_h17"
    folder.mkdir(exist_ok=True, parents=True)
    broad = market.candidate_symbols(1e6)
    covered = json.loads((market.FOLDER / "symbols.json").read_text())
    extra = sorted(set(broad) - set(covered))
    market.FOLDER = folder
    market.json_dump(folder / "symbols.json", extra)
    results = {}
    print(len(extra), flush=True)
    for kind in ("raw", "all"):
        jobs = [(kind, extra[i : i + 18]) for i in range(0, len(extra), 18)]
        with ThreadPoolExecutor(5) as pool:
            results[kind] = [r for batch in pool.map(market.verified_batch, jobs) for r in batch]
        print(kind, sum(x["rows"] for x in results[kind]), flush=True)
    market.json_dump(folder / "manifest.json", results)


if __name__ == "__main__":
    main()
