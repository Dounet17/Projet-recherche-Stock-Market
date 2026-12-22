"""H56. Prix de classement historiques et prix d'exécution gardés séparés."""

from pathlib import Path

import numpy as np
import pandas as pd

from hold_switch import TrainingPrices, check
from public_inputs import identifier
from retail import Tape
from retail_inputs import BENCH, MEMBERS, STATES, publications

ROOT = Path(__file__).resolve().parents[1]
AUX = ROOT / "data/rotation_apprise"
HIST = MEMBERS.parent
# Les trois séries en prix nominaux. Les raccords crsp-patch ont l'unité de la série Yahoo.
RAW = ("LU-200611", "RDS-A", "T-200511")
START = pd.Timestamp("2006-12-29")
END = pd.Timestamp("2017-12-29")
HISTORICAL = (
    HIST / "prices.parquet",
    HIST / "calendar.csv",
    MEMBERS,
    STATES,
    BENCH,
    AUX / "prices.csv",
    AUX / "spin.csv",
    AUX / "spy.csv",
    AUX / "sources.json",
)


def universe():
    days = pd.DatetimeIndex(pd.read_csv(HIST / "calendar.csv", parse_dates=["date"]).date)
    days = days[(days.year >= 1996) & (days <= END)].as_unit("us")
    dates = np.flatnonzero((days.year >= 1997) & ~days.to_period("M").duplicated()).tolist()
    check(
        len(dates) == 252 and days[-1] == END and days[dates[120] - 1] == START,
        "Calendrier historique",
    )
    holdings = pd.read_csv(STATES, parse_dates=["as_of", "filed"])
    holdings = holdings[holdings.filed < END].copy()
    holdings["symbol"] = [identifier(r.symbol, r.as_of) for r in holdings.itertuples()]
    docs = publications(holdings, days, dates)
    names = (*sorted({s for _, syms in docs.values() for s in syms}), "SPY", "")
    members = np.zeros((len(days), len(names)), bool)
    members[:, -2:] = True
    for row in pd.read_parquet(MEMBERS).itertuples():
        if row.ticker in names:
            members[
                days.searchsorted(row.start) : days.searchsorted(row.end)
                if pd.notna(row.end)
                else len(days),
                names.index(row.ticker),
            ] = True
    # Masques de couverture pour l'audit uniquement. La sélection est propre à chaque dépôt.
    needed = np.zeros_like(members)
    trade = np.zeros_like(members)
    for k, i in enumerate(dates):
        jj = [names.index(s) for s in docs[i][1]]
        stop = dates[k + 1] + 2 if k + 1 < len(dates) else len(days)
        check(members[i, jj].all(), "Contrôler la présence des titres historiques")
        needed[i - 199 : stop, jj] = True
        if days[i] > START:
            trade[i:stop, jj] = True
    trade[days >= START, -2] = True
    return days, docs, names, members, needed, trade


def column(df, name, days, names, fill=0.0):
    return (
        df.pivot(index="date", columns="ticker", values=name)
        .reindex(index=days, columns=names)
        .fillna(fill)
        .to_numpy(float)
    )


def history():
    """Construire le panneau historique et vérifier les changements d'unité."""
    days, docs, names, members, needed, trade = universe()
    df = pd.read_parquet(
        HIST / "prices.parquet",
        filters=[
            ("ticker", "in", list(names[:-2])),
            ("date", ">=", days[0]),
            ("date", "<=", days[-1]),
        ],
        columns=["date", "ticker", "close", "adj_close", "stock_splits", "dividends", "source"],
    )
    check(
        set(df.loc[df.ticker.isin(RAW), "source"]) == {"crsp"}
        and set(df.loc[~df.ticker.isin(RAW), "source"]) == {"yahoo", "crsp-patch"},
        "Convention d'unité inconnue",
    )
    check(df[["dividends", "stock_splits"]].notna().all().all(), "Opération inconnue")
    close, adj, cash, split = (
        column(df, c, days, names) for c in ("close", "adj_close", "dividends", "stock_splits")
    )
    check(
        (close[needed] > 0).all() and (adj[needed] > 0).all() and (cash[needed] >= 0).all(),
        "Cours requis absent",
    )
    split[split == 0] = 1
    units = np.ones_like(close)
    raw = [names.index(s) for s in RAW]
    units[:, raw] = split[:, raw]
    # Le signal garde les prix hors distributions. Pour l'étiquette et le compte,
    # valoriser séparément les titres distribués et les conserver en espèces.
    accounting = units.copy()
    spins = pd.read_csv(AUX / "spin.csv", parse_dates=["ex_date"])
    for (name, date), block in spins.groupby(["ticker", "ex_date"]):
        i, j = days.get_loc(date), names.index(name)
        check(
            cash[i, j] == 0 and units[i, j] == 1 and block.parent_shares.eq(1).all(),
            "Scission avec cumul",
        )
        if name == "GOOGL":
            check(abs(split[i, j] - 1.998) < 1e-8, "Ratio de la classe C")
            accounting[i, j] = 1 / split[i, j]
        cash[i, j] = (
            close[i, j]
            * float((block.ratio * block.spinco_close).sum())
            / block.parent_close.iloc[0]
        )
    # adj_close est indépendant des décisions. Contrôle comptable des facteurs du fournisseur.
    i, j = np.where(needed[1:] & needed[:-1])
    residual = np.abs(
        (adj[i + 1, j] / close[i + 1, j]) / (adj[i, j] / close[i, j])
        - accounting[i + 1, j] * (1 + cash[i + 1, j] / close[i + 1, j])
    )
    check(
        np.isfinite(residual).all() and residual.max() < 1e-5,
        f"Raccord à vérifier {days[i[residual.argmax()] + 1]} {names[j[residual.argmax()]]} {residual.max()}",
    )
    info = {
        "months": len(docs),
        "filings": len({d.accession for d, _ in docs.values()}),
        "stock_days": int(needed.sum()),
        "factor_checks": len(i),
        "max_factor_error": float(residual.max()),
        "spin_events": spins.groupby(["ticker", "ex_date"]).ngroups,
        "splits_in_windows": int(((split != 1) & needed).sum()),
    }
    signal = Tape(days, names, close, None, None, units, None, members)
    terms = TrainingPrices(close, accounting, cash)
    trading, more = nominal(signal, terms, split, trade, docs)
    sp = pd.read_parquet(BENCH, columns=["Close"]).Close.loc[days[0] : END]
    check(sp.index.as_unit("us").equals(days) and sp.gt(0).all(), "Calendrier du S&P 500 TR")
    return signal, docs, terms, trading, sp.to_numpy(), {**info, **more}


def nominal(signal, terms, split, trade, docs):
    """Les cours PRC restent dans les unités cotées, sans division rétroactive."""
    days, names = signal.days, signal.names
    first = days.get_loc(START)
    df = pd.read_csv(AUX / "prices.csv", parse_dates=["date"])
    check(
        df.date.min() == START
        and df.date.max() == END
        and not df.duplicated(["PERMNO", "date"]).any(),
        "Domaine des clôtures nominales",
    )
    price = column(df, "PRC", days, names)
    check(
        np.isfinite(price[trade]).all() and (price[trade] > 0).all(),
        "Clôture nominale absente ou cotation négative",
    )
    check(signal.members[trade].all(), "Sortie à traiter dans les prix historiques")
    check(np.all(np.abs(price[trade] - np.round(price[trade], 5)) < 1e-8), "Précision inattendue")
    # Vérifier les correspondances à l'aide des valeurs des lignes de SPY déjà datées.
    holdings = pd.read_csv(STATES, parse_dates=["as_of", "filed"])
    accs = {doc.accession for i, (doc, _) in docs.items() if i > first}
    rows = holdings[holdings.accession.isin(accs) & holdings["rank"].le(7)]
    checks = []
    for r in rows.itertuples():
        i = days.searchsorted(r.as_of, side="right") - 1
        if i < first:
            continue
        j = names.index(identifier(r.symbol, r.as_of))
        diff = abs(price[i, j] / (r.value_usd / r.shares) - 1)
        checks.append(diff)
    check(max(checks) < 0.01, "Permuter ou vérifier les identifiants de prix nominaux")
    # Contrôler aussi les changements d'échelle quotidiens entre les deux séries.
    coverage = trade.copy()
    coverage[:, -2:] = False
    i, j = np.where(coverage[1:] & coverage[:-1])
    scale = price[i, j] / signal.marks[i, j]
    ratio = (price[i + 1, j] / signal.marks[i + 1, j]) * split[i + 1, j] / scale
    check(np.abs(ratio - 1).max() < 0.02, "Changement d'unité non expliqué")
    # Une unité d'archive au détachement vaut le rapport des deux cours du même jour.
    amounts = np.zeros_like(price)
    amounts[coverage] = terms.cash[coverage] * price[coverage] / signal.marks[coverage]
    spy = pd.read_csv(AUX / "spy.csv", parse_dates=["date"])
    check(len(spy) == 44 and spy.date.isin(days).all(), "Distributions de SPY")
    amounts[days.get_indexer(spy.date), -2] = spy.rate
    factors = np.ones_like(price, dtype=np.int64)
    for i, j in zip(*np.where((split != 1) & coverage), strict=True):
        if names[j] == "GOOGL" and days[i] == pd.Timestamp("2014-04-03"):
            check(abs(amounts[i, j] - 569.74) < 0.001, "Distribution Google")
        else:
            check(names[j] == "AAPL" and split[i, j] == 7, "Division non prévue")
            factors[i, j] = 7
    # PRC a cinq décimales. Comme H51, garder quatre décimales y compris les demi-centimes.
    fifth = np.rint(np.where(trade, price, 0) * 100_000).astype(np.int64)
    marks = (fifth + 5) // 10
    size = np.where(marks > 0, 1_000_000_000, 0)
    income = np.rint(amounts * 1e6).astype(np.int64)
    tape = Tape(days, names, marks, marks, size, factors, income, signal.members)
    info = {
        "nominal_days": int(trade.sum()),
        "nominal_issues": int(np.any(trade, axis=0).sum()),
        "filing_price_checks": len(checks),
        "max_filing_gap_bps": float(max(checks) * 1e4),
        "max_scale_jump_bps": float(np.abs(ratio - 1).max() * 1e4),
        "spy_dividends": len(spy),
        "equity_distributions": int((income[:, :-2] > 0).sum()),
    }
    return tape, info
