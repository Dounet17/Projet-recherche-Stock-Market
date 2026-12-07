"""Chocs H15/H16. Lancement par phase : counts (sans gain de stratégie), design, validation."""

import argparse
import json
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import index_shocks as shocks
import lab
import minute_study as ms
import registry
from events import holm

OUT = lab.LAB_DIR / "index_shocks"
BARS = ROOT / "data/events/index_bars"
DESIGN_END = pd.Timestamp("2021-12-31")
VALIDATION_START = pd.Timestamp("2022-01-01")
EXPECTED = {
    "data/events/index_bars": "216157627e4de2d795c86c68e7cf7fef19903bd173c76bd3b54c4efbfc509cd8",
    "data/calendar.parquet": "87d0bbb94b61e3f5d48d45bf5065ba921f45c5506bf2b03ebf683bf80cc76f03",
}


def sessions():
    calendar = pd.read_parquet(ROOT / "data/calendar.parquet")
    if len(calendar) != 1761 or calendar.date.max() > ms.LAST_DAY:
        raise ValueError("Le calendrier ne correspond pas au protocole")
    return ms.session_table(calendar)


def design_counts(scores):
    rows = []
    for k in (8, 10, 12, 16):
        mask = np.abs(scores) >= k
        rows.append({"k": k, "up": int((scores >= k).sum()), "down": int((scores <= -k).sum()),
                     "simultaneous_minutes": int((mask.sum(axis=1) >= 2).sum())})
    table = pd.DataFrame(rows)
    # Empreinte méthodologique disponible au gel, indépendante de tout rendement de stratégie.
    expected = [[658, 832, 459], [223, 362, 186], [92, 165, 80], [31, 52, 27]]
    np.testing.assert_array_equal(table[["up", "down", "simultaneous_minutes"]].to_numpy(), expected)
    return table


def describe(trades, labels):
    """Ventilations secondaires, heures locales mesurées depuis 9 h 30."""
    parts = []
    for group, values in [("ETF", trades.symbol), ("year", pd.to_datetime(trades.date).dt.year),
                          ("scheduled", trades.shock_min.map({30: "10:00", 270: "14:00", 300: "14:30"}).fillna("other"))]:
        for level, frame in trades.groupby(values):
            parts.append({**labels, "group": group, "level": level, **shocks.summarize(frame)})
    return parts


def evaluate(panel, scores, variants, start, folder):
    summaries, secondary, records = [], [], []
    for hyp, k, h in variants:
        for version in ("long", "symmetric"):
            labels = {"hypothesis": hyp, "k": k, "h": h, "version": version}
            trades = shocks.execute(panel, scores, hyp, k, h, start, symmetric=(version == "symmetric"))
            summaries.append({**labels, **shocks.summarize(trades)})
            secondary.extend(describe(trades, labels))
            records.append(trades.assign(**labels))
    summary = pd.DataFrame(summaries)
    summary.to_csv(folder / "variants.csv", index=False)
    pd.DataFrame(secondary).to_csv(folder / "breakdowns.csv", index=False)
    records = pd.concat(records, ignore_index=True)
    records.to_csv(folder / "trades.csv.gz", index=False, compression={"method": "gzip", "mtime": 0})
    return summary, records


def design(calendar, folder):
    panel = shocks.read_sessions(calendar.loc[calendar.date <= DESIGN_END], BARS)
    scores = shocks.shock_scores(panel)
    design_counts(scores).to_csv(folder / "shock_counts.csv", index=False)
    grid = [(hyp, k, h) for hyp in shocks.SIGN for k, h in shocks.GRID]
    summaries, _ = evaluate(panel, scores, grid, panel.dates[0], folder)
    selected = {hyp: shocks.select_variant(part) for hyp, part in summaries.groupby("hypothesis")}
    (folder / "selection.json").write_text(json.dumps(selected, indent=2) + "\n")
    print(json.dumps(selected, indent=2))


def validation_variants():
    # Le fichier de sélection doit reproduire le choix calculable depuis les douze essais publiés.
    folder = OUT / "design"
    design_rows = pd.read_csv(folder / "variants.csv")
    stored = json.loads((folder / "selection.json").read_text())
    finalists = []
    for hyp in shocks.SIGN:
        rows = design_rows[design_rows.hypothesis == hyp]
        chosen = shocks.select_variant(rows)
        if any(stored[hyp][key] != chosen[key] for key in ("k", "h", "passes")):
            raise ValueError(f"{hyp} : sélection incohérente avec les résultats de conception")
        if chosen["passes"]:
            finalists.append((hyp, chosen["k"], chosen["h"]))
    return finalists


def news_near_shocks(scores, calendar, k, start, news):
    """Part descriptive, choc brut par ETF (et minute de choc unique)."""
    mask = (np.abs(scores) >= k) & (calendar.date.to_numpy() >= start.to_datetime64())[:, None, None]
    day, _, minute = np.where(mask)
    times = calendar.open_ns.to_numpy()[day] + (minute + 1) * ms.MINUTE
    out = {}
    for unit, values in [("etf_shocks", times), ("unique_minutes", np.unique(times))]:
        left = news.searchsorted(values - 5 * ms.MINUTE, side="right")
        right = news.searchsorted(values + 5 * ms.MINUTE, side="left")
        out[unit] = {"total": len(values), "near": int((right > left).sum())}
    return out


def validation(calendar, finalists, folder):
    previous = calendar.loc[calendar.date < VALIDATION_START].tail(shocks.HISTORY)
    test = calendar.loc[calendar.date >= VALIDATION_START]
    calendar = pd.concat([previous, test], ignore_index=True)
    panel = shocks.read_sessions(calendar, BARS)
    scores = shocks.shock_scores(panel)
    summary, records = evaluate(panel, scores, finalists, VALIDATION_START, folder)
    primary = summary[summary.version == "long"].set_index("hypothesis").copy()
    primary["p_holm"] = holm(primary.p_two_sided.to_numpy()).to_numpy()
    primary.to_csv(folder / "primary.csv")
    dates = pd.DatetimeIndex(test.date)
    equities, placebo_rows = {}, []
    articles = pd.read_parquet(ROOT / "data/news/news_articles.parquet", columns=["available_at"])
    news = np.sort(articles.available_at.dropna().dt.as_unit("ns").astype("int64").to_numpy())
    near = {}
    for hyp, k, h in finalists:
        trades = records[(records.hypothesis == hyp) & (records.version == "long")]
        equity = shocks.portfolio(trades, dates)
        for key in equity:
            equities[f"{hyp}_{key}"] = equity[key]
        controls = shocks.placebo(panel, scores, trades, k, h)
        placebo_rows.append(controls.assign(hypothesis=hyp))
        near[k] = news_near_shocks(scores, calendar, k, VALIDATION_START, news)
    b = pd.read_parquet(lab.DATA_FILE, columns=["symbol", "date", "open", "close"], filters=[
        ("symbol", "in", ["SPY", "QQQ"]), ("date", ">=", dates[0]), ("date", "<=", dates[-1])])
    for symbol, part in b.groupby("symbol"):
        part = part.set_index("date").loc[dates]
        fee = shocks.FEE_BPS[symbol] / 10_000
        levels = 10_000 * part.close / (part.open.iloc[0] * (1 + fee))
        levels.iloc[-1] *= 1 - fee
        equities[symbol] = levels
    equities["cash"] = 10_000
    pd.DataFrame(equities, index=dates).to_csv(folder / "equity.csv", index_label="date")
    pd.concat(placebo_rows, ignore_index=True).to_csv(folder / "placebo.csv", index=False)
    (folder / "news.json").write_text(json.dumps(near, indent=2) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=["counts", "design", "validation"])
    phase = parser.parse_args().phase
    finalists = validation_variants() if phase == "validation" else None
    if finalists == []:
        print("Aucune hypothèse admissible. Données de validation non ouvertes pour les stratégies.")
        return
    for hyp in (shocks.SIGN if finalists is None else [x[0] for x in finalists]):
        registry.require(hyp)
    if phase != "counts" and (OUT / phase).exists():
        raise SystemExit(f"La phase {phase} a déjà été publiée.")
    ms.check_hashes(EXPECTED, ROOT)
    calendar = sessions()
    if phase == "counts":
        panel = shocks.read_sessions(calendar.loc[calendar.date <= DESIGN_END], BARS)
        print(design_counts(shocks.shock_scores(panel)).to_string(index=False))
        return
    OUT.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=OUT) as tmp:
        folder = Path(tmp) / phase
        folder.mkdir()
        if phase == "design":
            design(calendar, folder)
        else:
            validation(calendar, finalists, folder)
        folder.rename(OUT / phase)


if __name__ == "__main__":
    main()
