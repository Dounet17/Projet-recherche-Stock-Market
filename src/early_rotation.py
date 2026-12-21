"""Transfert antérieur à 1997. Sélection, partage initial et inférence annuelle."""

from dataclasses import dataclass

import numpy as np
import pandas as pd

from public_account import Account, Scenario
from public_rules import choose_published
from public_statistics import bootstrap, holm

SCENARIOS = {
    "base": Scenario(cost=2),
    "fees_x2": Scenario(cost=4),
    "free": Scenario(cost=0),
    "delay": Scenario(cost=2, delay=2),
    "separate": Scenario(cost=2, separate=True),
    "no_haircut": Scenario(cost=2, haircut=0),
    "total_loss": Scenario(cost=2, haircut=1),
}
WINDOWS = {
    "historical": (1972, 1996),
    "first": (1972, 1983),
    "second": (1984, 1996),
    **{f"five_{y}": (y, y + 4) for y in range(1972, 1997, 5)},
}
CODES = ("H52", "H53", "H54")


@dataclass(frozen=True)
class Snapshot:
    as_of: pd.Timestamp
    keys: tuple[int, ...]
    start: pd.Timestamp
    missing: int

    @property
    def filed(self):
        # Adaptateur pour le garde-fou de H47. La date réelle de publication est inconnue.
        return self.start - pd.Timedelta(days=1)


def snapshots(market, caps, months=6):
    """Les quantités ne sont utilisables qu'après un ou deux semestres complets."""
    if (
        months not in (6, 12)
        or caps.duplicated(["date", "PERMNO"]).any()
        or caps.duplicated(["date", "ticker"]).any()
    ):
        raise ValueError("Arrêtés ou délai incorrects")
    keys = {k: j for j, k in enumerate(market.names)}
    table = {}
    for date, block in caps.groupby("date", sort=True):
        i = market.days.get_indexer([date])[0]
        if (
            date.month not in (6, 12)
            or i < 0
            or (i + 1 < len(market.days) and market.days[i + 1].month == date.month)
            or set(block.ticker)
            != {market.names[j] for j in np.flatnonzero(market.member[i])}
            or block.PERMNO.isna().any()
        ):
            raise ValueError("Vérifier la date, les membres ou les identifiants")
        cap = block.PRC.abs() * block.SHROUT
        valid = cap.gt(0) & np.isfinite(cap)
        available = (
            block.assign(value=cap)
            .loc[valid]
            .sort_values(["value", "PERMNO"], ascending=[False, True])
        )
        if len(available) < 7:
            raise ValueError("Moins de sept capitalisations observées")
        order = tuple(keys[n] for n in available.ticker.iloc[:7])
        start = (date.to_period("M") + months + 1).start_time
        if start in table:
            raise ValueError("Date d'activation en double")
        table[start] = Snapshot(date, order, start, len(block) - len(available))
    return table


def rotation(market, table, start, end):
    selected = []
    for i in market.signals(start, end):
        d = market.days[i]
        key = pd.Timestamp(d.year, 1 if d.month <= 6 else 7, 1)
        if key not in table or table[key].start != key or table[key].as_of >= key:
            raise ValueError("Impossible d'employer une liste absente ou future")
        selected.append(choose_published(market, i, table[key], "H47"))
    return selected


def combine(left, right):
    """Deux comptes normalisés à 10 000. Tous les coûts sont proportionnels."""
    if (
        not left.days.equals(right.days)
        or left.equity[0] != 10_000
        or right.equity[0] != 10_000
    ):
        raise ValueError("Départs différents")
    # Les frais et les soldes sont divisés par deux. Les nombres d’ordres s’ajoutent.
    return Account(
        left.days,
        (left.equity + right.equity) / 2,
        (left.funds + right.funds) / 2,
        (left.fees + right.fees) / 2,
        np.nan,
        left.orders + right.orders,
        left.blocked + right.blocked,
        left.forced + right.forced,
        (left.loss + right.loss) / 2,
        [],
    )


def year_levels(dates, capital):
    dates = pd.DatetimeIndex(dates)
    return (
        pd.Series(capital, index=dates).groupby(dates.year).last().rename_axis("year")
    )


def annual_test(levels, reference, block=3):
    left, right = np.asarray(levels, dtype=float), np.asarray(reference, dtype=float)
    if left.ndim != 1 or left.shape != right.shape or len(left) < block + 1:
        raise ValueError("Vérifier les bornes annuelles")
    if (
        min(left.min(), right.min()) <= 0
        or not np.isfinite(left).all()
        or not np.isfinite(right).all()
    ):
        return {
            "n": len(left) - 1,
            "block": block,
            "log_gap": np.nan,
            "lower": np.nan,
            "upper": np.nan,
            "p": 1.0,
        }
    # Le module commun multiplie une moyenne par 12. Ramener en unités d’une année.
    diff = np.diff(np.log(left)) - np.diff(np.log(right))
    stats = bootstrap(diff, block=block, draws=49_999, seed=5254)
    for k in ("lower", "upper", "log_gap"):
        stats[k] /= 12
    return stats


def evaluate(accounts, annual):
    """Chaque stratégie doit devancer les deux références. Holm porte sur les trois règles."""
    inference = []
    verdicts = []
    summary = accounts.set_index(["code", "period", "case"])
    for length in (3, 1, 5):
        group = []
        for code in CODES:
            a = annual[(annual.period == "historical") & (annual.code == code)]
            if a.year.tolist() != list(range(1971, 1997)):
                raise ValueError("Années de la contre-épreuve incomplètes")
            stats = [annual_test(a.net, a[col], length) for col in ("sp500", "french")]
            joint = max(s["p"] for s in stats)
            group.append(joint)
            inference.extend(
                {"code": code, "ref": ref, **s, "joint": joint}
                for ref, s in zip(("sp500", "french"), stats, strict=True)
            )
        adjusted = holm(group)
        for code, p, corrected in zip(CODES, group, adjusted, strict=True):
            for row in inference[-6:]:
                if row["code"] == code:
                    row["holm3"] = corrected
            if length != 3:
                continue

            def ahead(case="base", period="historical", code=code):
                line = summary.loc[code, period, case]
                return line.net > max(line.sp500, line.french)

            center = summary.loc[code, "historical", "base"]
            success = (
                all(
                    ahead(case=k)
                    for k in ("base", "fees_x2", "delay", "separate", "data")
                )
                and ahead(period="first")
                and ahead(period="second")
                and center.net > summary.loc[code, "historical", "renewed"].net
            )
            status = (
                "echec"
                if center.net <= center.sp500
                else "reussie"
                if corrected < 0.05 and success
                else "nulle"
            )
            verdicts.append(
                {
                    "code": code,
                    "economic": success,
                    "joint": p,
                    "holm3": corrected,
                    "status": status,
                }
            )
    return pd.DataFrame(inference), pd.DataFrame(verdicts)
