"""Opérations de quantité et paiements postérieurs pour les droits détachés avant le 30 octobre."""

from concurrent.futures import ThreadPoolExecutor

import pandas as pd
import prepare_remaining_data as source


def main():
    root = source.CACHE
    original = source.ACTION_TYPES
    for name, kinds, start, end in (
        ("quantity", ("spin_off", "unit_split"), "2024-10-01", "2026-10-30"),
        ("late_actions", (*original, "spin_off", "unit_split"), "2026-10-31", "2026-12-02"),
    ):
        source.CACHE = root / name
        source.ACTION_TYPES = kinds
        begin = pd.Timestamp(start)
        until = pd.Timestamp(end)
        starts = [begin, *pd.date_range(begin + pd.offsets.MonthBegin(), until, freq="MS")]
        jobs = [("actions", d, min(d + pd.offsets.MonthEnd(0), until)) for d in starts]
        with ThreadPoolExecutor(4) as pool:
            list(pool.map(source.month_job, jobs))


if __name__ == "__main__":
    main()
