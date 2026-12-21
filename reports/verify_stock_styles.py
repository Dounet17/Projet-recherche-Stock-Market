"""Vérification H44, limitée aux archives publiées et au calendrier des séances.

    venv/bin/python -I reports/verify_stock_styles.py

Aucun import métier. Aucun ordre envoyé, aucune simulation du cours des titres.
"""

import hashlib
import json
import math
from itertools import product
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports/lab_2026-11/stock_styles/results"
MANIFEST = "7b56801693055b97c6a942eef545a09fb4ad85194ef2f0cdfe14ba7908e0e972"
FIRST = {"primary": "2018-01-02", "recent": "2023-01-03"}
FUNDS = ["H44", "SPY", "initial", "QQQ", "winners_held", "mix_held", "monthly"]
CASES = [
    "central",
    "free",
    "double_cost",
    "whole_targets",
    "bar_open",
    "no_alert",
    "optimistic_exit",
    "pessimistic_exit",
    "deferred_exit",
]
BOOKS = ["period", "spec", "portfolio"]
CAPITAL = 10_000.0
DATES = [
    "decision",
    "filed",
    "fiscal_end",
    "shares_date",
    "momentum_from",
    "momentum_to",
    "execution",
    "entry",
    "realization",
]


def require(ok, message):
    if not ok:
        raise ValueError(message)


def close(actual, expected, tolerance=1e-7):
    np.testing.assert_allclose(
        actual, expected, atol=tolerance, rtol=0, equal_nan=False
    )


def checksum(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def keyed(frame, columns):
    output = frame.set_index(columns)
    require(output.index.is_unique, f"Clé en double {columns}")
    return output


def archive():
    file = OUT / "manifest.json"
    require(checksum(file) == MANIFEST, "Manifeste modifié")
    meta = json.loads(file.read_text())
    require(
        meta["git"].startswith("19270d5") and meta["registered"]["id"] == "H44", "Gel"
    )
    for path, digest in meta["code"].items():
        require(checksum(ROOT / path) == digest, path)
    calendar = ROOT / "data/calendar.parquet"
    require(
        checksum(calendar) == meta["inputs"]["calendar.parquet"], "Calendrier modifié"
    )
    sessions = pd.DatetimeIndex(pd.read_parquet(calendar, columns=["date"]).date)
    require(
        len(sessions) == 1761
        and sessions.is_unique
        and sessions.is_monotonic_increasing,
        "Calendrier incomplet",
    )
    require(
        sessions[0] == pd.Timestamp(FIRST["primary"])
        and sessions[-1] == pd.Timestamp("2024-12-31"),
        "Bornes inattendues",
    )
    frames = {}
    for name, digest in meta["outputs"].items():
        require(checksum(OUT / name) == digest, name)
        frame = pd.read_csv(
            OUT / name,
            keep_default_na=False,
            na_values=[""],
            float_precision="round_trip",
        )
        for field in set(frame) & set(DATES):
            frame[field] = pd.to_datetime(frame[field]).dt.as_unit("ns")
        frames[name.split(".")[0]] = frame
    print(
        len(meta["code"]),
        "fichiers du gel,",
        len(frames),
        "sorties et calendrier intacts",
    )
    return sessions, frames


def rankings(tables, calendar):
    scores = tables["scores"].copy()
    filings = tables["filings"].copy()
    filings["period"] = pd.to_datetime(filings.period)
    scores["period"] = pd.to_datetime(scores.period)
    filings["unique"] = ~filings.duplicated(["cik", "filed"], keep=False)
    require(not filings.duplicated(["cik", "accession"]).any(), "Accession répétée")
    latest = pd.merge_asof(
        scores[["decision", "cik"]].sort_values("decision", kind="stable"),
        filings.sort_values("filed"),
        by="cik",
        left_on="decision",
        right_on="filed",
        allow_exact_matches=False,
    )
    scores = scores.sort_values("decision", kind="stable").reset_index(drop=True)
    require(
        latest.unique.all() and latest.status.eq("ok").all(),
        "Dernier dépôt inutilisable",
    )
    for col in filings.drop(columns="unique"):
        require((scores[col] == latest[col]).all(), col)
    require(
        (
            (scores.decision - scores.fiscal_end).dt.days.between(1, 550)
            & (scores.period - scores.fiscal_end).dt.days.abs().le(16)
            & scores.shares_date.between(scores.fiscal_end, scores.filed)
            & scores.filed.lt(scores.decision)
            & (scores.shares / scores.shares_fy).between(0.5, 2, inclusive="neither")
            & scores.shares.gt(0)
            & scores.equity.gt(0)
            & scores.split_multiplier.gt(0)
            & scores.price.ge(5)
            & scores.liquidity.ge(1e8)
        ).all(),
        "Date, unité ou seuil",
    )
    close(
        scores.price * scores.shares * scores.split_multiplier,
        scores.capitalization,
        1e-4,
    )
    close(scores.operating / scores.equity, scores.profitability, 1e-12)
    close(scores.equity / scores.capitalization, scores.book_market, 1e-12)
    for col in ["security_id", "symbol_key", "cik"]:
        require(not scores.duplicated(["decision", col]).any(), col)
    counts = keyed(tables["counts"], "decision")
    month = calendar.to_period("M")
    opens = calendar[~month.duplicated()]
    ends = calendar[~month.duplicated(keep="last")]
    warm = pd.date_range("2016-12-30", "2017-12-29", freq="BME")
    ends = warm.append(ends)
    require(len(opens) == 84 and counts.index.equals(ends[12:-1]), "Fins de mois")
    require(set(scores.decision) == set(counts.index), "Mois de classement")
    lists = {}
    for i, execution in enumerate(opens):
        day = ends[i + 12]
        group = scores[scores.decision == day].set_index("security_id")
        require(
            group.momentum_from.eq(ends[i]).all()
            and group.momentum_to.eq(ends[i + 11]).all(),
            "Période de performance",
        )
        n = len(group)
        size = math.ceil(n / 3)
        picks = pd.Series(0.0, index=group.index)
        for column, budget in [
            ("momentum", 0.50),
            ("profitability", 0.25),
            ("book_market", 0.25),
        ]:
            order = np.lexsort(
                (group.cik, group.symbol, -group.liquidity, -group[column])
            )
            chosen = group.index[order[:size]]
            require(
                set(chosen) == set(group.index[group["pick_" + column]]), (day, column)
            )
            picks.loc[chosen] += budget / size
            if column == "momentum":
                winners = pd.Series(1 / size, index=chosen)
        close(picks, group.weight, 1e-14)
        require(
            (n, size, int((picks > 0).sum()))
            == tuple(counts.loc[day, ["eligible", "tercile", "selected"]]),
            day,
        )
        neutral = pd.Series(1 / n, index=group.index)
        lists[execution] = {
            "H44": picks,
            "mix_held": picks,
            "monthly": neutral,
            "initial": neutral,
            "winners_held": winners,
            "SPY": pd.Series({"SPY#0": 1.0}),
            "QQQ": pd.Series({"QQQ#0": 1.0}),
        }
    print(
        len(filings),
        "dépôts,",
        len(scores),
        "titres-mois,",
        scores.accession.nunique(),
        "dépôts retenus,",
        scores.other_symbol.sum(),
        "écarts de symbole",
    )
    multi = scores.groupby("security_id").cik.nunique()
    reverse = scores.groupby("cik").security_id.nunique()
    print(
        "Identifiants liés à plusieurs CIK",
        multi[multi > 1].to_dict(),
        "CIK liés à plusieurs identifiants",
        reverse[reverse > 1].to_dict(),
    )
    return lists


def reports(tables, calendar):
    data = tables["daily"]
    accounts = keyed(tables["accounts"], BOOKS)
    years = keyed(tables["annual"], ["period", "portfolio", "year"])
    require(len(years) == 63 and len(accounts) == 126, "Nombre de comptes")
    require(data.groupby("realization").rf.nunique().eq(1).all(), "Taux différents")
    require(data.terminal_mark.eq(0).all(), "Position non liquidée")
    daily = {k: v.sort_values("entry") for k, v in data.groupby(BOOKS)}
    require(set(daily) == set(product(FIRST, CASES, FUNDS)), "Scénarios")
    monthly = {}
    error = 0.0
    for (period, spec, name), frame in daily.items():
        dates = calendar[calendar >= FIRST[period]]
        saved = accounts.loc[period, spec, name]
        require(
            pd.DatetimeIndex(frame.entry).equals(dates[:-1])
            and pd.DatetimeIndex(frame.realization).equals(dates[1:]),
            "Séances",
        )
        returns = frame.ret.to_numpy()
        values = CAPITAL * np.exp(np.r_[0.0, np.log1p(returns)].cumsum())
        close(values[1:], frame.equity)
        error = max(error, abs(values[-1] - saved.final_usd))
        require(
            saved.n == len(frame) and (frame.fees >= 0).all(), "Données quotidiennes"
        )
        duration = (dates[-1] - dates[0]).days / 365.25
        summary = {
            "final_usd": values[-1],
            "cagr": math.expm1(math.log(values[-1] / CAPITAL) / duration),
            "max_drawdown": (values / np.maximum.accumulate(values)).min() - 1,
            "fees_usd": math.fsum(frame.fees),
            "turnover_per_year": math.fsum(frame.turnover) / duration,
            "exposure": frame.exposure.mean(),
            "blocked": frame.blocked.sum(),
            "delisted": frame.delisted.sum(),
            "receivable_end": frame.receivable.iat[-1],
            "terminal_mark": 0.0,
            "volatility": returns.std(ddof=1) * math.sqrt(252),
        }
        excess = returns - frame.rf.to_numpy()
        summary["sharpe_rf"] = math.sqrt(252) * excess.mean() / excess.std(ddof=1)
        benchmark = daily[period, spec, "SPY"].ret.to_numpy() - frame.rf.to_numpy()
        x = np.column_stack((np.ones(len(frame)), benchmark))
        intercept, beta = np.linalg.lstsq(x, excess, rcond=None)[0]
        # La première ligne de la pseudoinverse donne le poids de chaque
        # observation dans l'estimation de la constante.
        score = np.linalg.pinv(x)[0] * (excess - intercept - beta * benchmark)
        var = score @ score + 2 * math.fsum(
            (1 - lag / 22) * (score[:-lag] @ score[lag:]) for lag in range(1, 22)
        )
        width = 1.96 * math.sqrt(max(var, 0))
        summary.update(
            beta_spy=beta,
            alpha_annual=252 * intercept,
            alpha_low95=252 * (intercept - width),
            alpha_high95=252 * (intercept + width),
        )
        close(list(summary.values()), saved[list(summary)].to_numpy(float))
        if spec == "central":
            path = pd.Series(values[1:], index=dates[1:])
            start = CAPITAL
            for year, part in frame.groupby(frame.realization.dt.year):
                last = path.loc[part.realization.iloc[-1]]
                row = years.loc[period, name, year]
                close(
                    [last, math.fsum(part.fees), last / start - 1],
                    [row.final_usd, row.fees_usd, row.net_return],
                )
                start = last
            if period == "primary":
                end = path[~path.index.to_period("M").duplicated(keep="last")]
                require(len(end) == 84, "Mois de réalisation")
                monthly[name] = np.diff(np.log(np.r_[CAPITAL, end]))
    print(
        len(daily),
        "comptes,",
        len(data),
        "intervalles, écart maximal au terme en USD",
        error,
    )
    return daily, accounts, monthly


def tests_and_verdict(tables, monthly, accounts):
    stats = keyed(tables["comparisons"], ["block_months", "control"])
    require(len(stats) == 18, "Tests attendus")
    refs = FUNDS[1:]
    series = np.column_stack([monthly["H44"] - monthly[k] for k in refs])
    observed = series.mean(0)
    for length in (3, 6, 12):
        rng = np.random.default_rng(3233)
        # Un bloc de mois entiers réutilise les dates pour tous les comptes.
        blocks = sum(np.roll(series, -k, axis=0) for k in range(length))
        starts = rng.integers(84, size=(19999, 84 // length))
        simulations = blocks[starts].sum(axis=1) / 84
        limits = np.percentile(simulations, [2.5, 97.5], axis=0)
        above = (simulations >= 2 * observed).sum(axis=0)
        p = (above + 1) / 20000
        for i, name in enumerate(refs):
            row = stats.loc[length, name]
            require(row.n_months == 84 and row.p_one_sided == p[i], (length, name))
            close(
                10000 * np.r_[observed[i], limits[:, i]],
                [row.monthly_log_bps, row.low95_bps, row.high95_bps],
                1e-9,
            )
        if length == 3:
            joint = max(p[0], p[1])
            print("Dépassements face à SPY et au panier initial", above[:2], "p", p[:2])

    def wins(period, case):
        end = accounts.loc[period, case].final_usd
        return end.H44 > max(end.SPY, end.initial)

    central = wins("primary", "central")
    stress = ["double_cost", "pessimistic_exit", "deferred_exit", "no_alert"]
    robust = (
        central
        and wins("recent", "central")
        and all(wins("primary", k) for k in stress)
    )
    corrected = min(1.0, joint * 13)
    result = (
        "echec"
        if not central
        else ("lancee" if robust and corrected < 0.05 else "nulle")
    )
    saved = tables["verdict"].iloc[0]
    require(
        saved.beats_both == central
        and saved.economic_gate == robust
        and saved.status == result,
        "Verdict",
    )
    close([saved.p_joint, saved.bonferroni_13], [joint, corrected], 1e-15)
    print("Verdict", result, "p conjointe", joint, "p corrigée", corrected)


def settlements(trades, attribution, expected):
    """Seules les sorties définitives nécessitent une recette hors du journal d'ordres.

    Pour une ligne disparue, règlement = achats nets cumulés + résultat brut.
    Une position entièrement soldée par ordre doit donner zéro. Les quantités
    cibles arrondies utilisent le même montant par dollar encore détenu.
    """
    attribution = keyed(attribution, "security_id")
    held = trades[(trades.prior_usd > 0) | (trades.filled_usd > 0)]
    last = held.groupby("security_id").tail(1).set_index("security_id")
    total = (held.filled_usd - held.prior_usd).groupby(held.security_id).sum()
    proceeds = total + attribution.loc[total.index, "contribution_usd"]
    closed = last.index[last.filled_usd == 0]
    removed = last.index[last.filled_usd > 0]
    close(proceeds.loc[closed], 0.0)
    require(
        len(removed) == expected and (proceeds.loc[removed] >= -1e-8).all(),
        "Disparitions",
    )
    return {
        (last.at[k, "execution"], k): max(proceeds[k], 0.0) / last.at[k, "filled_usd"]
        for k in removed
    }


def trade_values(order, target, total, whole):
    """Résoudre le montant investissable par dichotomie avant arrondi des cibles."""
    weight = target.reindex(order.index, fill_value=0.0).to_numpy(copy=True)
    require(set(target[target > 0].index) <= set(order.index), "Cible absente")
    close(weight, order.target_weight, 1e-13)
    prior = order.prior_usd.to_numpy()
    available = order.executable.to_numpy()
    require((prior[~available] == 0).all(), "Position bloquée à traiter")
    weight[~available] = 0.0
    # Les ventes hors du classement ne disposent pas du volume de la veille
    # dans le journal. Leur tranche est inférée et confrontée au barème.
    tiers = np.full(len(order), 5.0)
    selling = (weight == 0) & (prior > 0) & ~order.index.isin(["QQQ#0", "SPY#0"])
    tiers[selling] = np.rint(1e4 * order.fee_usd.to_numpy()[selling] / prior[selling])
    require(np.isin(tiers, [5, 15, 40, 100]).all(), "Tranche de frais")
    fees = tiers / 1e4
    low, high = 0.0, total
    for _ in range(55):
        budget = (low + high) / 2
        if budget + np.abs(weight * budget - prior) @ fees > total:
            high = budget
        else:
            low = budget
    post = weight * budget
    if whole:
        price = order.raw_open.to_numpy()[available]
        post[available] = np.floor(post[available] / price) * price
    volume = np.abs(post - prior)
    close(post, order.filled_usd)
    close(volume, order.amount_usd)
    close(fees * volume, order.fee_usd, 1e-9)
    return volume.sum() / total, fees @ volume


def reconcile_journal(trades, path, targets, factors, key):
    period, spec, name = key
    dates = [d for d in targets if d >= pd.Timestamp(FIRST[period])]
    if name not in ("H44", "monthly"):
        dates = dates[:1]
    terminal = path.realization.iat[-1]
    require(trades.execution.drop_duplicates().tolist() == [*dates, terminal], key)
    pending = {}
    retired = 0
    cash = CAPITAL
    before = pd.Series(np.r_[CAPITAL, path.equity.to_numpy()[:-1]], index=path.entry)
    fees = pd.Series(0.0, index=path.entry)
    turnover = fees.copy()
    blocked = fees.copy()
    for stamp, part in trades.groupby("execution"):
        order = keyed(part, "security_id")
        incoming = set(order.index[order.prior_usd > 0])
        require(incoming <= set(pending), "Position préalable inconnue")
        for sid in pending.keys() - incoming:
            last_day, amount = pending[sid]
            cash += amount * factors[(last_day, sid)]
            retired += 1
        wealth = cash + math.fsum(order.prior_usd)
        if stamp != terminal:
            close(wealth, before.at[stamp], 1e-6)
            target = targets[stamp][name]
            entry = stamp
        else:
            target = pd.Series(dtype=float)
            entry = path.entry.iat[-1]
        ratio, cost = trade_values(order, target, wealth, spec == "whole_targets")
        fees.at[entry] += cost
        turnover.at[entry] += ratio
        blocked.at[entry] += (~order.executable).sum()
        cash -= math.fsum(order.filled_usd - order.prior_usd) + cost
        require(cash >= -1e-6, "Espèces insuffisantes")
        pending = {
            k: (stamp, amount) for k, amount in order.filled_usd.items() if amount > 0
        }
    require(not pending and retired == path.delisted.sum(), "Règlements ou reliquats")
    close(fees, path.fees, 1e-8)
    close(turnover, path.turnover, 1e-9)
    close(blocked, path.blocked)
    return cash


def journals(tables, targets, daily):
    trades = tables["executions"].sort_values("execution")
    grouped = dict(iter(trades.groupby(BOOKS)))
    require(
        set(grouped) == set(product(FIRST, ("central", "whole_targets"), FUNDS)),
        "Ordres",
    )
    require(
        (trades[["prior_usd", "filled_usd", "amount_usd", "fee_usd"]] >= 0).all().all(),
        "Ordre",
    )
    require(trades.executable.eq(trades.raw_open.gt(0)).all(), "Disponibilité du cours")
    require(
        trades.groupby(["execution", "security_id"])
        .raw_open.nunique(dropna=False)
        .max()
        == 1,
        "Cours divergents entre portefeuilles",
    )
    attrs = tables["attribution"].groupby(["period", "portfolio"])
    error = 0.0
    for period, name in product(FIRST, FUNDS):
        key = (period, "central", name)
        path = daily[key]
        attr = attrs.get_group((period, name))
        end = path.equity.iat[-1]
        benchmark = daily[period, "central", "SPY"].equity.iat[-1]
        close(
            [attr.contribution_usd.sum(), attr.excess_vs_spy_usd.sum()],
            [end - CAPITAL, end - benchmark],
        )
        factors = settlements(grouped[key], attr, path.delisted.sum())
        for mode in ("central", "whole_targets"):
            trial = (period, mode, name)
            final = reconcile_journal(
                grouped[trial], daily[trial], targets, factors, trial
            )
            error = max(error, abs(daily[trial].equity.iat[-1] - final))
            close(final, daily[trial].equity.iat[-1], 1e-6)
    central = grouped["primary", "central", "H44"]
    backup = central[(central.amount_usd > 0) & ~central.auction]
    print(len(trades), "lignes,", len(grouped), "journaux, écart maximal en USD", error)
    print(
        "H44, achats bloqués",
        (~central.executable).sum(),
        "ordres réalisés sur barres",
        len(backup),
        "montant",
        backup.amount_usd.sum(),
    )


def operations(tables, daily):
    changes = tables["corrections"]
    expected = {
        "SPY#0": "2018-06-15",
        "RTX#0": "2020-04-03",
        "PFE#0": "2020-11-17",
        "IBM#0": "2021-11-04",
    }
    require(
        keyed(changes, "security_id").date.to_dict() == expected, "Opérations corrigées"
    )
    require(changes.cash.eq(changes.security_id.eq("SPY#0")).all(), "Type de droit")
    close(changes.loc[changes.cash, "distributed_usd"], 1.24557, 1e-12)
    for mode in ("open", "bar"):
        amount = (changes[mode + "_after"] - 1) * changes[mode + "_raw"]
        close(amount, changes.distributed_usd, 1e-12)
    jumps = tables["exceptions"]
    for event in jumps.itertuples():
        dates = daily[event.period, "central", event.portfolio].entry
        require(
            event.entry in set(dates)
            and (event.factor > 3 or event.factor < 1 / 3)
            and 0 < event.prior_weight <= 1,
            "Saut de prix",
        )
    print("Sauts signalés", jumps.groupby("security_id").size().to_dict())


def main():
    sessions, tables = archive()
    targets = rankings(tables, sessions)
    daily, accounts, monthly = reports(tables, sessions)
    tests_and_verdict(tables, monthly, accounts)
    journals(tables, targets, daily)
    operations(tables, daily)


if __name__ == "__main__":
    main()
