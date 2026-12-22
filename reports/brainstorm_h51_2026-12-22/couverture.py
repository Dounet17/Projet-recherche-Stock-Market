"""Compter les observations utilisables, sans recalculer de signal ni de rendement."""

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
LAB = ROOT / "reports/lab_2026-11"
HIST = LAB / "rotation_publique/results"
DATA = ROOT / "data/dated_members"


def listes_historiques():
    dates = pd.DatetimeIndex(pd.read_csv(DATA / "calendar.csv", parse_dates=["date"]).date)
    dates = dates[dates.year <= 2017]
    assert dates.is_monotonic_increasing and dates.is_unique
    first = dates[(dates.year >= 1997) & ~dates.to_period("M").duplicated()]
    cols = ["code", "period", "decision", "execution", "accession", "as_of", "filed"]
    d = pd.read_csv(
        HIST / "decisions.csv.gz",
        keep_default_na=False,
        usecols=cols + ["candidates", "ranked", "scores", "filter", "asset_ids"],
        parse_dates=["decision", "execution", "as_of", "filed"],
    )
    d = d[(d.code == "H47") & (d.period == "historical")].sort_values("decision")
    assert len(first) == len(d) == 252 and (d.decision.to_numpy() == first).all()
    assert (d.execution.to_numpy() == dates[dates.get_indexer(first) + 1]).all()
    links = pd.read_csv(HIST / "links.csv", parse_dates=["as_of", "filed"])
    links = links[links["rank"] <= 7].sort_values("rank")
    deposits = links[links["rank"] == 1]
    mem = pd.read_parquet(DATA / "membership.parquet")
    ids = {}
    for m in d.itertuples():
        start = m.decision.replace(day=1)
        recent = deposits[
            deposits.filed.between(start - pd.DateOffset(months=18), start, inclusive="left")
        ]
        last = recent.sort_values(["as_of", "filed"], ascending=[False, True]).iloc[0]
        assert (m.accession, m.as_of, m.filed) == (last.accession, last.as_of, last.filed)
        assert m.as_of < m.filed < start
        doc = links[links.accession == m.accession]
        assert doc["rank"].tolist() == list(range(1, 8)) and doc.id.is_unique
        members = mem[(mem.start <= m.decision) & ((mem.end > m.decision) | mem.end.isna())]
        assert set(doc.id) <= set(members.ticker)
        ids[m.decision] = doc.id.tolist()
    return dates, d, ids


def presence(dates, ids):
    """Les fenêtres de 200 séances se recouvrent. On compte les fenêtres et non les événements."""
    assets = sorted({asset for group in ids.values() for asset in group})
    px = pd.read_parquet(
        DATA / "prices.parquet",
        filters=[
            ("ticker", "in", assets),
            ("date", ">=", dates[dates.get_loc(min(ids)) - 199]),
            ("date", "<=", dates[-1]),
        ],
        columns=["date", "ticker", "source", "close", "adj_close", "stock_splits"],
    )
    c = px[["close", "adj_close"]]
    px["present"] = (
        (np.isfinite(c) & c.gt(0)).all(axis=1) & px.source.notna() & px.source.ne("carried-patch")
    )
    px["split"] = px.stock_splits.gt(0) & px.stock_splits.ne(1)
    panel = px.pivot(index="date", columns="ticker", values=["present", "split", "source"]).reindex(
        dates
    )
    valid = panel["present"].eq(True)
    complete = changes = splits = 0
    sources = set()
    for day, members in ids.items():
        window = dates[dates.get_loc(day) - 199 : dates.get_loc(day) + 1]
        complete += int(valid.loc[window, members].all().sum())
        origin = panel["source"].loc[window, members]
        sources.update(origin.stack().unique())
        changes += int(origin.nunique().gt(1).sum())
        # Une division lors de la toute première clôture n'affecte aucun cours antérieur de la fenêtre.
        splits += int(panel["split"].loc[window[1:], members].eq(True).any().sum())
    print(f"{len(assets)} identifiants, {complete}/{len(ids) * 7} fenêtres complètes")
    print(f"{sorted(sources)}, {changes} fenêtres multisources, {splits} avec division signalée")
    return valid


def indicateurs_h47(part, ids):
    """Approximation de la taille avec les seuls choix et scores déjà archivés de H47."""
    active = pairs = 0
    for m in part.itertuples():
        names = dict(zip(m.candidates.split("|"), ids[m.decision], strict=True))
        assert len(names) == 7
        assert set(m.ranked.split("|")) == set(names)
        eligible = {
            names[name]
            for name, gain, above in zip(
                m.ranked.split("|"), m.scores.split("|"), m.filter.split("|"), strict=True
            )
            if above == "1" and float(gain) > 0
        }
        if m.asset_ids:
            assert m.asset_ids in eligible
            active += int(len(eligible) >= 2)
            pairs += len(eligible) - 1
    return active, pairs


def archives():
    dates, d, ids = listes_historiques()
    print(f"H47, {len(d)} dates, {d.accession.nunique()} dépôts")
    valid = presence(dates, ids)
    for a, b in [(1997, 2006), (2007, 2017), (1997, 2017)]:
        part = d[d.decision.dt.year.between(a, b)]
        # Les deux trajectoires supposent des prix entre J+1 (vente) et J'+1, dont J+4 (achat).
        # Le dernier mois de chaque bloc nécessite des données hors du bloc et reste exclu.
        covered = 0
        for day, entry, end in zip(
            part.decision.iloc[:-1], part.execution.iloc[:-1], part.execution.iloc[1:], strict=True
        ):
            assert entry < dates[dates.get_loc(day) + 4] < end
            covered += int(valid.loc[entry:end, ids[day]].all().sum())
        n = len(part) - 1
        active, pairs = indicateurs_h47(part.iloc[:-1], ids)
        print(
            f"{a}–{b} | {n} horizons | {covered}/{7 * n} séries complètes | "
            f"H47 indicatif {active} mois, {pairs} comparaisons"
        )


def deja_observe():
    for sub in ["retail", "retail/extension_2026-12-21"]:
        path = LAB / sub / "results"
        d = pd.read_csv(
            path / "decisions.csv",
            keep_default_na=False,
            usecols=["decision", "candidates", "passes", "choice"],
        )
        assert (
            d.decision.is_unique and d.candidates.str.split("|", regex=False).str.len().eq(7).all()
        )
        active = d.choice.ne("")
        counts = d.passes.map(lambda s: len(s.split("|")) if s else 0)
        assert all(
            not target or target in pool.split("|")
            for target, pool in zip(d.choice, d.passes, strict=True)
        )
        daily = pd.read_csv(
            path / "daily.csv.gz",
            keep_default_na=False,
            usecols=lambda col: col in ["date", "symbol", "case", "window"],
        )
        daily = daily[daily.case.eq("base")]
        if "window" in daily:
            daily = daily[daily.window.eq("2025-01_2026-11")]
        assert daily.date.is_unique
        # Le compte central fournit ici sa position avant l'ordre. Un autre compte aurait sa propre position.
        held = daily.set_index("date").symbol.loc[d.decision].replace({"FB": "META"})
        target = d.choice.replace({"FB": "META"})
        pools = d.passes.map(lambda s: {"META" if t == "FB" else t for t in s.split("|")})
        possible = [
            s
            for s, h, tgt, pool in zip(d.decision, held, target, pools, strict=True)
            if h and tgt and h != tgt and h in pool
        ]
        print(
            f"{d.decision.iloc[0]} – {d.decision.iloc[-1]} | {len(d)} décisions | "
            f"{(~active).sum()} cash | {(active & (counts == 1)).sum()} choix forcés | "
            f"{(active & (counts > 1)).sum()} arbitrages larges | {len(possible)} conservations possibles"
        )
        print(", ".join(possible))


if __name__ == "__main__":
    archives()
    deja_observe()
