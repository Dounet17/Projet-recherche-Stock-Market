"""Comptes des règles H32/H33 et contrôles de faisabilité et d'attribution."""

import numpy as np
import pandas as pd

from liquid_fusion import SEED, STARTS, targets
from literature_account import AccountPrices, transact
from literature_portfolios import END, allocated

SPECS = {
    "central": {},
    "double_cost": {"cost_factor": 2},
    "optimistic_exit": {"scenario": "optimistic"},
    "pessimistic_exit": {"scenario": "pessimistic"},
    "deferred_exit": {"defer": True},
    "no_alert": {},
    "bar_open": {},
}
RECORDS = [
    "entry",
    "realization",
    "ret",
    "equity",
    "fees",
    "turnover",
    "exposure",
    "blocked",
    "delisted",
    "terminal_mark",
    "receivable",
]


def book(tape, names, spec):
    opening = tape.opens[names]
    closing = tape.closes[names]
    if spec == "bar_open":
        opening, closing = tape.bar_opens[names], tape.bar_closes[names]
    elif spec == "no_alert":
        opening = opening.mask(tape.alerts[names])
        closing = closing.mask(tape.alerts[names])
    return AccountPrices(opening, closing, tape.liquidity[names], tape.exits)


def trade(positions, cash, weights, quoted, costs, raw, round_targets):
    """Le budget total inclut les frais. Arrondir les positions cibles laisse le reliquat en espèces."""
    total = cash + positions.sum()
    filled, left, fee, turnover, blocked = transact(positions, cash, weights, quoted, costs)
    if round_targets:
        if not (raw[quoted] > 0).all():
            raise ValueError("Cours brut requis pour les lots")
        filled[quoted] = np.floor(filled[quoted] / raw[quoted]) * raw[quoted]
        volume = np.abs(filled - positions)
        fee = float(costs @ volume)
        left = total - filled.sum() - fee
        turnover = float(volume.sum() / total)
        if left < -1e-8:
            raise ValueError("Ordre non financé")
    return filled, max(0.0, left), fee, turnover, blocked


def replay(panel, tape, choices, start, end, spy, *, rounding=False):
    """Recomposer les positions et répartir exactement l'écart de capital net avec SPY."""
    a, b = panel.dates.get_indexer(pd.to_datetime([start, end]))
    n = len(panel.names)
    orders = {}
    for day, allocations in choices.items():
        weights = pd.Series(allocations).reindex(panel.names, fill_value=0.0)
        if abs(weights.sum() - 1) > 1e-10:
            raise ValueError("Cible absente")
        orders[panel.dates.get_loc(day) + 1] = weights.to_numpy()
    if min(orders) != a or max(orders) >= b:
        raise ValueError("Date d'ordre incorrecte")
    raw, auction, alerts, dividends, jumps, gap_bps, symbol_changed = (
        frame[panel.names].to_numpy()
        for frame in (
            tape.raw_open,
            tape.from_auction,
            tape.alerts,
            tape.dividend,
            tape.unsettled_jump,
            tape.gap_bps,
            tape.symbol_changed,
        )
    )
    exit_rates = panel.exits.base.to_numpy(dtype=float)
    settlement = panel.settlement_scale * (1 + exit_rates)
    positions = np.zeros(n)
    gross_gain = np.zeros(n)
    relative = np.zeros(n)
    held, alerted, credited, uncertain, renamed = np.zeros((5, n), dtype=int)
    cash = 10_000.0
    spare = fee_effect = 0.0
    rows, lines = [], []
    # Un écart à la date k+1 est transporté au terme au taux de SPY des intervalles suivants.
    spy = np.asarray(spy)
    after_spy = np.cumprod(np.r_[1.0, 1 + spy[:0:-1]])[::-1]
    if len(spy) != b - a:
        raise ValueError("Longueur du témoin incorrecte")

    def record_order(k, target):
        old = positions.copy()
        fill = trade(old, cash, target, panel.executable[k], panel.costs[k], raw[k], rounding)
        new = fill[0]
        for j in np.flatnonzero((old > 0) | (target > 0)):
            lines.append(
                {
                    "execution": panel.dates[k],
                    "security_id": panel.names[j],
                    "target_weight": target[j],
                    "raw_open": raw[k, j],
                    "prior_usd": old[j],
                    "filled_usd": new[j],
                    "amount_usd": abs(new[j] - old[j]),
                    "fee_usd": abs(new[j] - old[j]) * panel.costs[k, j],
                    "auction": auction[k, j],
                    "bar_gap_bps": gap_bps[k, j],
                    "symbol_changed": symbol_changed[k, j],
                    "executable": panel.executable[k, j],
                }
            )
        return fill

    for k in range(a, b):
        before = cash + positions.sum()
        fee = terminal_fee = terminal_mark = turnover = 0.0
        blocked = 0
        if k in orders:
            positions, cash, fee, turnover, blocked = record_order(k, orders[k])
        exposure = positions.sum() / (cash + positions.sum())
        active = positions > 0
        retire = (k == panel.last) & np.isfinite(exit_rates) & active
        change = np.where(retire, settlement, panel.factors[k])
        gain = positions * (change - 1)
        held += active
        alerted += active & (alerts[k] | (alerts[k + 1] & ~retire))
        credited += active & ~retire & dividends[k + 1]
        uncertain += active & ~retire & jumps[k + 1]
        renamed += active & ~retire & symbol_changed[k + 1]
        r, carry = spy[k - a], after_spy[k - a]
        gross_gain += gain
        relative += (gain - positions * r) * carry
        spare -= cash * r * carry
        fee_effect -= fee * (1 + r) * carry
        positions = positions * change
        cash += positions[retire].sum()
        positions[retire] = 0.0
        if k == b - 1:
            terminal_mark = positions[~panel.executable[b]].sum()
            positions, cash, terminal_fee, volume, failures = record_order(b, np.zeros(n))
            turnover += volume
            blocked += failures
            fee_effect -= terminal_fee
        after = cash + positions.sum()
        rows.append(
            (
                panel.dates[k],
                panel.dates[k + 1],
                after / before - 1,
                after,
                fee + terminal_fee,
                turnover,
                exposure,
                blocked,
                int(retire.sum()),
                terminal_mark,
                0.0,
            )
        )
    daily = pd.DataFrame(rows, columns=RECORDS)
    attr = pd.DataFrame(
        {
            "security_id": [*panel.names, "_cash", "_fees"],
            "contribution_usd": np.r_[gross_gain, 0.0, -daily.fees.sum()],
            "excess_vs_spy_usd": np.r_[relative, spare, fee_effect],
            "intervals": np.r_[held, 0, 0],
            "alert_intervals": np.r_[alerted, 0, 0],
            "dividend_intervals": np.r_[credited, 0, 0],
            "unresolved_intervals": np.r_[uncertain, 0, 0],
            "symbol_change_intervals": np.r_[renamed, 0, 0],
        }
    )
    np.testing.assert_allclose(
        [attr.contribution_usd.sum(), attr.excess_vs_spy_usd.sum()],
        [after - 10_000, after - 10_000 * (1 + spy).prod()],
        rtol=0,
        atol=1e-6,
    )
    return (
        daily,
        pd.DataFrame(lines),
        attr.loc[attr.intervals.gt(0) | attr.security_id.isin(["_cash", "_fees"])],
    )


def simulate(tape, scores, riskfree):
    daily, executions, attributions, random, exceptional = [], [], [], [], []
    dates = tape.opens.index
    for period, start in STARTS.items():
        decisions = targets(scores, dates[dates.get_loc(start) - 1])
        panels = {}
        all_names = sorted(
            {sid for orders in decisions.values() for basket in orders.values() for sid in basket}
        )
        for spec in ("central", "no_alert", "bar_open"):
            panels[spec] = book(tape, all_names, spec)
        central = panels["central"]
        spy = central.simulate(decisions["SPY"], start, END)[0].ret.to_numpy()
        for name, orders in decisions.items():
            ident = {"period": period, "portfolio": name}
            for spec, options in SPECS.items():
                panel = panels.get(spec, central)
                simulated, unusual = panel.simulate(orders, start, END, **options)
                path = simulated[RECORDS]
                daily.append(path.assign(spec=spec, **ident))
                if spec == "central":
                    exceptional.extend((period, name, *event) for event in unusual)
                    checked, lines, attr = replay(central, tape, orders, start, END, spy)
                    pd.testing.assert_frame_equal(path, checked, check_exact=False, rtol=1e-10, atol=1e-9)
                    executions.append(lines.assign(spec="central", **ident))
                    attributions.append(attr.assign(**ident))
            rounded, lines, _ = replay(central, tape, orders, start, END, spy, rounding=True)
            executions.append(lines.assign(spec="whole_targets", **ident))
            daily.append(rounded.assign(spec="whole_targets", **ident))

        rng = np.random.default_rng(SEED)
        for draw in range(100):
            lottery = {
                day: allocated(rng.choice(list(names), size=10, replace=False))
                for day, names in decisions["monthly_50"].items()
            }
            path, _ = central.simulate(lottery, start, END)
            random.append(
                (
                    period,
                    draw,
                    path.equity.iloc[-1],
                    path.fees.sum(),
                    path.turnover.sum(),
                )
            )

    trajectories = pd.concat(daily, ignore_index=True)
    trajectories["rf"] = trajectories.realization.map(riskfree)
    if trajectories.rf.isna().any():
        raise ValueError("Taux RF absent")
    return {
        "daily": trajectories,
        "executions": pd.concat(executions, ignore_index=True),
        "attribution": pd.concat(attributions, ignore_index=True),
        "random": pd.DataFrame(random, columns=["period", "draw", "final_usd", "fees_usd", "turnover"]),
        "exceptions": pd.DataFrame(
            exceptional,
            columns=[
                "period",
                "portfolio",
                "entry",
                "security_id",
                "factor",
                "prior_weight",
            ],
        ),
    }
