"""Choix de H47 à H50 à la clôture. Les prix futurs et les noms actuels n'entrent pas dans les scores."""

from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class Market:
    days: pd.DatetimeIndex
    names: tuple[str, ...]
    price: np.ndarray
    member: np.ndarray
    sp: np.ndarray

    def __post_init__(self):
        shape = (len(self.days), len(self.names))
        if (
            self.price.shape != shape
            or self.member.shape != shape
            or self.sp.shape != (shape[0],)
            or not self.days.is_monotonic_increasing
            or not self.days.is_unique
            or len(set(self.names)) != shape[1]
            or self.member.dtype != bool
            or not np.isfinite(self.sp).all()
            or self.sp.min() <= 0
        ):
            raise ValueError("Panel mal aligné")
        if np.any((self.price <= 0) | np.isinf(self.price)):
            raise ValueError("Prix non valide")

    def interval(self, start: int, end: int) -> tuple[int, int]:
        base = self.days.searchsorted(pd.Timestamp(start, 1, 1)) - 1
        finish = self.days.searchsorted(pd.Timestamp(end + 1, 1, 1)) - 1
        if (
            base < 0
            or self.days[base].year != start - 1
            or self.days[finish].year != end
            or finish <= base
        ):
            raise ValueError("Fenêtre hors marché")
        return int(base), int(finish)

    def signals(self, start: int, end: int, quarterly=False):
        a, b = self.interval(start, end)
        months = self.days.month.to_numpy()
        indices = np.flatnonzero(months[:-1] != months[1:]) + 1
        indices = indices[(indices > a) & (indices < b)]
        if quarterly:
            indices = indices[months[indices] % 3 == 1]
        if len(indices) != (4 if quarterly else 12) * (end - start + 1):
            raise ValueError("Calendrier mensuel incomplet")
        return indices.astype(int).tolist()


@dataclass(frozen=True)
class Filing:
    as_of: pd.Timestamp
    filed: pd.Timestamp
    accession: str
    keys: tuple[int, ...]
    symbols: tuple[str, ...]
    source: str


@dataclass(frozen=True)
class Choice:
    decision: int
    eligible: tuple[int, ...]
    ranked: tuple[int, ...]
    active: tuple[int, ...]
    slots: int
    filing: Filing | None = None
    scores: tuple[float, ...] = ()
    above: tuple[bool, ...] = ()

    def weights(self) -> dict[int, float]:
        return {key: 1.0 / self.slots for key in self.active}


def disclosed(filings, signal, lag=0):
    """L'état publié pendant le mois de la décision est encore indisponible."""
    if lag < 0:
        raise ValueError("Impossible de lire un dépôt futur")
    cutoff = signal.to_period("M").start_time - pd.DateOffset(months=lag)
    lower = cutoff - pd.DateOffset(months=18)
    prior = (f for f in filings if lower <= f.filed < cutoff)
    return max(prior, key=lambda x: (x.as_of, -x.filed.value), default=None)


def contemporaneous_symbol(key, day):
    """Libellés pour l'affichage des lignes de SPY, jamais utilisés pour le classement."""
    if key == "XOM" and day < pd.Timestamp("1999-12-01"):
        return "XON"
    if key == "T" and day < pd.Timestamp("2005-11-21"):
        return "SBC"
    if key == "GOOGL" and day < pd.Timestamp("2014-04-03"):
        return "GOOG"
    if key == "META" and day < pd.Timestamp("2022-06-09"):
        return "FB"
    return {
        "T-200511": "T",
        "LU-200611": "LU",
        "EMC-201609": "EMC",
        "RDS-A": "RD",
        "BRK-B": "BRK.B",
    }.get(key, key)


def choose_published(market, decision, filing, code, exclude=frozenset()):
    """Sélection sur les premières lignes du document, jamais sur celles qui restent en fin d'étude."""
    count, slots = {"H47": (7, 1), "H48": (10, 3)}[code]
    if filing is None:
        return Choice(decision, (), (), (), slots)
    if (
        filing.filed >= market.days[decision].to_period("M").start_time
        or filing.as_of > filing.filed
    ):
        raise ValueError("État non publié à la date du choix")
    if len(set(filing.keys)) != len(filing.keys) or len(filing.keys) < count:
        raise ValueError("Palmarès incomplet")
    initial = tuple(
        j
        for j in filing.keys[:count]
        if market.member[decision, j] and j not in exclude
    )
    candidates = []
    if decision >= 199:
        for j in initial:
            prices = market.price[decision - 199 : decision + 1, j]
            if not np.isfinite(prices).all():
                continue
            ratio = round(float(prices[-1] / prices[-127]), 10)
            above = round(float(prices[-1] / prices.mean()), 10) > 1
            candidates.append((j, ratio, above))
    # Tri stable, donc en cas d'égalité priorité au rang du document.
    candidates.sort(key=lambda t: -t[1])
    active = tuple(j for j, r, ok in candidates[:slots] if r > 1 and ok)
    return Choice(
        decision,
        initial,
        tuple(t[0] for t in candidates),
        active,
        slots,
        filing,
        tuple(t[1] - 1 for t in candidates),
        tuple(t[2] for t in candidates),
    )


def choose_sectors(market, decision):
    if decision < 252:
        raise ValueError("Une année de cotations est requise pour le calcul sectoriel")
    ids = tuple(np.flatnonzero(market.member[decision]).tolist())
    entries = []
    for j in ids:
        path = market.price[decision - 252 : decision + 1, j]
        if not np.isfinite(path).all():
            continue
        score = round(
            float((np.log(path[-1] / path[0]) + np.log(path[-1] / path[-127])) / 2), 10
        )
        entries.append((j, score, round(float(path[-1] / path[0]), 10) > 1))
    entries.sort(key=lambda r: (-r[1], market.names[r[0]]))
    return Choice(
        decision,
        ids,
        tuple(e[0] for e in entries),
        tuple(e[0] for e in entries[:3] if e[2]),
        3,
        None,
        tuple(e[1] for e in entries),
        tuple(e[2] for e in entries),
    )


def residual_rank(series, member, index):
    """504 observations quotidiennes. Les 21 dernières ne servent qu'à l'admissibilité."""
    if len(series) != 505 or len(member) != 505 or len(index) != 505:
        raise ValueError("Le calcul exige 505 clôtures")
    keys = np.flatnonzero(member.all(axis=0) & np.isfinite(series).all(axis=0))
    path = series[:, keys]
    ratios = path[1:] / path[:-1]
    sane = ((ratios > 0.5) & (ratios < 2)).all(axis=0)
    keys = keys[sane]
    daily = np.log(ratios[:483, sane])
    idx = np.log(index[1:484] / index[:483])
    x = idx[:252] - idx[:252].mean()
    denom = np.sum(x * x)
    if denom <= 1e-20:
        raise ValueError("Indice constant")
    beta = np.sum(x[:, None] * daily[:252], axis=0) / denom
    formation = daily[252:]
    residual = formation - idx[252:, None] * beta[None, :]
    std = residual.std(axis=0, ddof=1)
    valid = std > 1e-12
    scores = np.round(residual.mean(axis=0)[valid] / std[valid], 10)
    keys = keys[valid]
    positions = np.argsort(-scores, kind="stable")
    eq = np.flatnonzero(np.diff(scores[positions]) == 0)
    tied = set(eq.tolist() + (eq + 1).tolist())
    if not tied:
        return tuple(keys[positions].tolist()), tuple(scores[positions].tolist())
    # Les identifiants historiques peuvent annoncer une radiation. Ne jamais trancher par nom.
    extra = np.round(formation[:, valid], 10)

    def tie(i):
        return (scores[i], *extra[::-1, i])

    distinct = [
        i
        for k, i in enumerate(positions)
        if k not in tied or sum(tie(i) == tie(positions[other]) for other in tied) == 1
    ]
    order = sorted(distinct, key=tie, reverse=True)
    return tuple(keys[order].tolist()), tuple(scores[order].tolist())


def choose_residual(decision, ranked, scores, previous=()):
    held = set(previous)
    keep = [j for j in ranked[:40] if j in held][:20]
    rest = [j for j in ranked if j not in keep]
    chosen = tuple((keep + rest)[:20])
    return Choice(decision, ranked, ranked, chosen, 20, None, scores)


def plan(
    code, market, start, end, filings=(), lag=0, exclude=frozenset(), rank_cache=None
):
    """Seuls les scores, jamais les cibles précédentes, sont partageables entre redémarrages."""
    output = []
    rank_cache = {} if rank_cache is None else rank_cache
    for i in market.signals(start, end, code == "H50"):
        if code in ("H47", "H48"):
            filing = disclosed(filings, market.days[i], lag)
            choice = choose_published(market, i, filing, code, exclude)
        elif code == "H49":
            choice = choose_sectors(market, i)
        elif code == "H50":
            if i < 504:
                raise ValueError("Historique insuffisant à la décision")
            if i not in rank_cache:
                period = slice(i - 504, i + 1)
                rank_cache[i] = residual_rank(
                    market.price[period], market.member[period], market.sp[period]
                )
            # Une ligne éligible a 505 séances continues de présence, au-delà d'un trimestre.
            choice = choose_residual(
                i, *rank_cache[i], output[-1].active if output else ()
            )
        else:
            raise ValueError(code)
        output.append(choice)
    return output


def targets(code, choices, control="strategy"):
    if control == "strategy":
        return {x.decision: x.weights() for x in choices}
    if control not in ("initial", "renewed"):
        raise ValueError(control)
    rows = choices[:1] if control == "initial" else choices
    out = {}
    for choice in rows:
        names = (
            choice.active if code == "H50" and control == "initial" else choice.eligible
        )
        n = {
            "H47": 7,
            "H48": 10,
            "H49": 9,
            "H50": 20 if control == "initial" else len(names),
        }[code]
        out[choice.decision] = {j: 1 / n for j in names}
    return out
