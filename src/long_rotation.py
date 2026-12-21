"""H55. Raccord des archives historiques sans rupture de portefeuille en 1996."""

from pathlib import Path

import numpy as np
import pandas as pd

from public_account import Scenario
from public_rules import Market, contemporaneous_symbol

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "reports/lab_2026-11"
HERE = LAB / "long_rotation"
DATA = ROOT / "data"
EARLY = DATA / "historical_members"
RECENT = DATA / "dated_members"
STUDY53 = LAB / "early_rotation/results"
STUDY50 = LAB / "rotation_publique/results"
SPTR = DATA / "rotation_publique/SP500TR.parquet"
GSPC = DATA / "dated_caps/gspc_long.parquet"
ARCHIVED_GSPC = DATA / "dated_caps/gspc.parquet"
FF = DATA / "french/factors_data.parquet"
SOURCES = (
    *(
        folder / file
        for folder in (EARLY, RECENT)
        for file in ("prices.parquet", "membership.parquet")
    ),
    FF,
    SPTR,
    GSPC,
    ARCHIVED_GSPC,
    EARLY / "benchmark.csv",
    STUDY53 / "decisions.csv.gz",
    STUDY53 / "daily.csv.gz",
    STUDY53 / "trades.csv.gz",
    STUDY50 / "decisions.csv.gz",
)
WINDOWS = {
    "full": (1972, 2024),
    "post": (1997, 2024),
    "historical": (1997, 2017),
    "design": (2018, 2024),
}
CASES = {
    "base": Scenario(cost=2),
    "half": Scenario(cost=1),
    "fees_x2": Scenario(cost=4),
    "delay": Scenario(cost=2, delay=2),
    "separate": Scenario(cost=2, separate=True),
    "no_haircut": Scenario(cost=2, haircut=0),
    "total_loss": Scenario(cost=2, haircut=1),
    "initial": Scenario(cost=2),
    "renewed": Scenario(cost=2),
}


def compose(dates, names, cutoff, coverage, early, recent):
    """Aligner prix et appartenance, vérifier la zone commune avant de concaténer."""
    shares = {key: j for j, key in enumerate(names)}
    if (
        not dates.is_unique
        or not dates.is_monotonic_increasing
        or len(shares) != len(names)
    ):
        raise ValueError("Étiquettes ou dates invalides")
    i0, i1 = dates.searchsorted(pd.DatetimeIndex(coverage))
    cut = dates.searchsorted(cutoff)
    if not 0 < i0 < cut < i1 < len(dates):
        raise ValueError("Fenêtre de raccord incorrecte")
    masks = []
    values = []
    for table, (first, last) in zip(
        (early, recent), [(0, i1), (i0, len(dates))], strict=True
    ):
        history, prices = table
        scope = dates[first:last]
        member = np.zeros((len(scope), len(shares)), dtype=bool)
        for row in history.itertuples(index=False):
            end = len(scope) if pd.isna(row.end) else scope.searchsorted(row.end)
            begin = scope.searchsorted(row.start)
            if member[begin:end, shares[row.ticker]].any():
                raise ValueError("Intervalle de membre superposé")
            member[begin:end, shares[row.ticker]] = True
        clean = prices[(prices.source != "carried-patch") & prices.adj_close.gt(0)]
        frame = clean.pivot(index="date", columns="ticker", values="adj_close")
        values.append(frame.reindex(index=scope, columns=names).to_numpy())
        masks.append(member)
    before, after = masks[0][i0:], masks[1][: i1 - i0]
    if not np.array_equal(before, after):
        raise ValueError("Identités différentes au raccord")
    old, new = values[0][i0:], values[1][: i1 - i0]
    # Toutes les lignes de membres et les prix de deux côtés de la transition doivent concorder.
    if not np.array_equal(old[before], new[before], equal_nan=True):
        raise ValueError("Prix ajustés des membres incompatibles")
    both = np.isfinite(old) & np.isfinite(new)
    if not np.array_equal(old[both], new[both]):
        raise ValueError("Unités différentes entre les extraits")
    prices = np.concatenate((values[0][:cut], values[1][cut - i0 :]))
    members = np.concatenate((masks[0][:cut], masks[1][cut - i0 :]))
    return (
        prices,
        members,
        {
            "overlap": int(before.sum()),
            "both": int(both.sum()),
            "members": int(members.sum()),
            "no_price": int((members & ~np.isfinite(prices)).sum()),
        },
    )


def inputs():
    ff = pd.read_parquet(FF, columns=["Mkt-RF", "RF"]).loc["1970":"2024"]
    if not np.isfinite(ff.to_numpy()).all():
        raise ValueError("Facteurs de marché manquants")
    days = ff.index.as_unit("us")
    close = pd.read_parquet(GSPC).set_index("date").close
    prefix = pd.read_parquet(ARCHIVED_GSPC).set_index("date").close
    if (
        not close.index.equals(days)
        or len(days) != 13871
        or not prefix.equals(close.loc[:"1996"])
    ):
        raise ValueError("Calendrier ou historique antérieur modifié")

    def archive(folder, start, end):
        return (
            pd.read_parquet(folder / "membership.parquet"),
            pd.read_parquet(
                folder / "prices.parquet",
                columns=["date", "ticker", "adj_close", "source"],
                filters=[
                    ("date", ">=", pd.Timestamp(start)),
                    ("date", "<", pd.Timestamp(end)),
                ],
            ),
        )

    first = archive(EARLY, "1970-01-01", "2016-01-01")
    second = archive(RECENT, "1992-01-01", "2025-01-01")

    def intervals(history):
        selected = history.loc[
            (history.start < "2016-01-01")
            & (history.end.isna() | (history.end > "1992-01-01"))
        ].copy()
        selected.start = selected.start.clip(lower=pd.Timestamp("1992-01-01"))
        end = pd.Timestamp("2016-01-01")
        selected.end = selected.end.fillna(end).clip(upper=end)
        return selected.sort_values(["ticker", "start", "end"], ignore_index=True)

    overlap = intervals(first[0])
    if len(overlap) != 1103 or not overlap.equals(intervals(second[0])):
        raise ValueError("Intervalles historiques incompatibles")
    names = tuple(sorted(set(first[0].ticker) | set(second[0].ticker)))
    pr, mem, quality = compose(
        days,
        names,
        pd.Timestamp("1997-01-01"),
        ("1992-01-01", "2016-01-01"),
        first,
        second,
    )
    if len(names) != 1707 or set(names) & {"SPY", "DIA", "QQQ"}:
        raise ValueError("Univers inadéquat")
    market = Market(days, names, pr, mem, close.to_numpy())
    sp = pd.read_parquet(SPTR, columns=["Close"]).Close.loc["1996-12-31":"2024"]
    if not sp.index.as_unit("us").equals(days[days >= sp.index[0]]) or sp.index[
        0
    ] != pd.Timestamp("1996-12-31"):
        raise ValueError("S&P 500 TR incomplet")
    if not np.isfinite(sp).all() or sp.min() <= 0:
        raise ValueError("Indice de rendement total invalide")
    sp.index = sp.index.as_unit("us")
    annual = pd.read_csv(EARLY / "benchmark.csv", index_col="year").sp500_percent / 100
    yearly = benchmark(annual, sp)
    french = (1 + ff["Mkt-RF"] + ff.RF).cumprod()
    return market, yearly, sp, french, quality


def benchmark(annual, sp):
    before = pd.concat([pd.Series({1971: 1.0}), 1 + annual.loc[1972:1996]]).cumprod()
    after = sp.groupby(sp.index.year).last()
    if (
        list(before.index) != list(range(1971, 1997))
        or list(after.index) != list(range(1996, 2025))
        or not np.isfinite(before).all()
        or not (before > 0).all()
        or not np.isfinite(after).all()
        or after.isna().any()
        or not (after > 0).all()
    ):
        raise ValueError("Référence annuelle incomplète")
    return pd.concat([before, before.iloc[-1] * after.iloc[1:] / after.iloc[0]])


def pick_record(market, choices, period):
    """Le libellé rétrospectif est une clé de contrôle. Les alias connus sont indiqués séparément."""
    rows = []
    for item in choices:
        day = market.days[item.decision]
        rows.append(
            {
                "period": period,
                "decision": day.date().isoformat(),
                "execution": market.days[item.decision + 1].date().isoformat(),
                "admissible": len(item.eligible),
                "ranked": "|".join(market.names[j] for j in item.ranked[:40]),
                "scores": "|".join(f"{r:.10f}" for r in item.scores[:40]),
                "selected": "|".join(market.names[j] for j in item.active),
                "labels": "|".join(
                    contemporaneous_symbol(market.names[j], day) for j in item.active
                ),
            }
        )
    return pd.DataFrame(rows)


def prior_agreement(picks, base_daily, former, earlier, late):
    """Comparer aux anciennes décisions sur 25 ans et au signal alternatif sur 28 ans."""
    old = former.query('code=="H53" and period=="historical" and case=="base"')
    new = picks[(picks.period == "full") & (picks.decision < "1997")]
    fields = ["decision", "execution", "admissible", "ranked", "scores", "selected"]
    if len(old) != 100 or not old[fields].reset_index(drop=True).equals(
        new[fields].reset_index(drop=True)
    ):
        raise ValueError("Les décisions de H53 ont changé")
    old = earlier.query('code=="H53" and period=="historical"')
    new = base_daily[(base_daily.period == "full") & (base_daily.date < "1997")]
    if old.date.tolist() != new.date.tolist():
        raise ValueError("Historique quotidien modifié")
    # La liquidation de H53 au 31 décembre n'a pas lieu dans le compte continu.
    np.testing.assert_allclose(
        old.net.iloc[:-1], new.net.iloc[:-1], rtol=1e-10, atol=1e-6
    )
    d = late.query('code=="H50" and period=="full"')[["decision", "asset_ids"]]
    e = picks[picks.period == "post"][["decision", "selected"]].merge(
        d, on="decision", validate="one_to_one"
    )
    if len(e) != 112:
        raise ValueError("Comparaison incomplète avec H50")
    e["in_common"] = [
        len(set(a.split("|")) & set(b.split("|")))
        for a, b in zip(e.selected, e.asset_ids, strict=True)
    ]
    return e.rename(columns={"selected": "h55", "asset_ids": "h50"})
