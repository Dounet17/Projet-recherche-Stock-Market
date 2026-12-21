"""Contrôle des besoins de trésorerie et des actions fractionnaires, à ordres publiés fixes."""

import argparse
import csv
import gzip
import io
import itertools
import json
import math
import sys
from collections import Counter, defaultdict
from hashlib import file_digest
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "reports/lab_2026-11"
HERE = LAB / "controle_2026-12-21/financement"
SLOTS = {"H47": 1, "H48": 3, "H49": 3, "H50": 20, "H52": 1, "H53": 20, "H55": 20}
TOL = 0.01


def check(ok, *message):
    if not ok:
        raise ValueError(*message)


def groups(folder, file):
    directory = LAB / folder / "results"
    path = directory / (file + ".csv.gz")
    with path.open("rb") as f:
        digest = file_digest(f, "sha256").hexdigest()
    check(
        json.loads((directory / "manifest.json").read_text())["outputs"][path.name]
        == digest,
        "Empreinte",
        path,
    )
    result = defaultdict(list)
    with gzip.open(path, "rt") as f:
        for r in csv.DictReader(f):
            if r.get("case", "base") != "base" or r.get("code") == "H54":
                continue
            result[r.get("code", "H55"), r["period"]].append(r)
    return result


def lookup(rows, field):
    result = {r[field]: r for r in rows}
    check(len(result) == len(rows), "Doublon", field)
    return result


def financing(cash, transactions):
    """Les pertes sur retrait sont déjà retirées du montant produit par la vente."""
    demand, proceeds = 0.0, 0.0
    for t in transactions:
        kind = t["side"]
        amount, fee = float(t["amount"]), float(t["fees"])
        check(
            math.isfinite(amount) and math.isfinite(fee) and fee >= 0,
            "Montant ou frais",
        )
        if kind == "buy":
            check(amount > 0, "Achat")
            demand += amount + fee
        elif kind in {"sell", "exit", "final"}:
            check(amount <= 0 and -amount >= fee, "Cession")
            proceeds += -amount - fee
        else:
            check(kind == "blocked" and amount == fee == 0, "Blocage")
    missing = max(0.0, demand - max(cash, 0.0))
    check(missing <= proceeds + TOL, "Fonds absents")
    return demand, proceeds, missing, cash + proceeds - demand


def audit_book(code, period, daily, trades, decisions):
    slots = SLOTS[code]
    dates = lookup(daily, "date")
    actions = lookup(decisions, "execution")
    ordered = list(dates)
    check(ordered == sorted(ordered) and ordered[-1] <= "2024-12-31", "Calendrier")
    check(set(actions) <= set(ordered[1:]), "Date d’ordre")
    grouped = defaultdict(list)
    for t in trades:
        grouped[t["date"]].append(t)
    check(set(grouped) <= set(ordered[1:]), "Date de transaction")
    cash = float(daily[0]["cash"])
    check(abs(cash - 10000) < TOL, "Non démarré en espèces")
    held = set()
    observations = []
    counts = Counter()
    for previous, day in itertools.pairwise(ordered):
        lines = grouped.get(day, [])
        current = actions.get(day)
        desired = None
        if current:
            check(current["decision"] == previous, "Date du choix", code, day)
            symbols = current.get("asset_ids", current["selected"])
            target = symbols.split("|") if symbols else []
            desired = set(target)
            check(len(desired) == len(target) <= slots, "Titres en double")
        demand, proceeds, missing, after = financing(cash, lines)
        balance = float(dates[day]["cash"])
        net = float(dates[day]["net"])
        check(
            math.isfinite(balance)
            and math.isfinite(net)
            and abs(after - balance) < TOL
            and min(cash, balance) > -TOL,
            "Espèces",
            code,
            period,
            day,
            after,
            balance,
        )
        blocked, exited, seen = set(), set(), set()
        for t in lines:
            ident = t.get("id") or t.get("asset")
            check(ident and ident not in seen, "Double opération", day, ident)
            seen.add(ident)
            k = t["side"]
            t["ajustement"] = k
            if k == "blocked":
                blocked.add(ident)
            elif k in {"exit", "final"}:
                check(
                    ident in held and (k == "exit" or day == ordered[-1]),
                    "Retrait",
                    day,
                    ident,
                )
                held.remove(ident)
                exited.add(ident)
            elif k == "buy":
                check(
                    desired is not None and ident in desired,
                    "Titre acheté hors sélection",
                    code,
                    period,
                    day,
                    ident,
                )
                t["ajustement"] = "renfort" if ident in held else "entree"
                if ident in held:
                    counts["renforts"] += 1
                else:
                    counts["entrees"] += 1
                    if abs(float(t["amount"]) - net / slots) <= TOL:
                        counts["part_cloture"] += 1
                    held.add(ident)
            elif k == "sell":
                check(desired is not None and ident in held, "Vente", code, day, ident)
                t["ajustement"] = "reduction" if ident in desired else "cession"
                if ident in desired:
                    counts["reductions"] += 1
                else:
                    counts["cessions"] += 1
                    held.remove(ident)
        if current:
            check(
                not ((held ^ desired) - blocked - exited),
                "Cible non atteinte sans blocage",
                code,
                day,
                held ^ desired,
            )
        if demand > 0:
            observations.append((day, cash, demand, proceeds, missing))
        cash = balance
    check(not held, "Position finale", code, period, held)
    kinds = Counter(t["side"] for t in trades)
    check(
        counts["renforts"] + counts["entrees"] == kinds["buy"]
        and counts["reductions"] + counts["cessions"] == kinds["sell"],
        "Recensement des ordres",
    )
    total = sum(a[2] for a in observations)
    financed = [a for a in observations if a[-1] > TOL]
    summary = {
        "id": code,
        "periode": period,
        "debut": ordered[1],
        "fin": ordered[-1],
        "decisions": len(decisions),
        "ecritures": len(trades),
        "blocages": kinds["blocked"],
        "entrees": counts["entrees"],
        "part_cloture": counts["part_cloture"],
        "renforts": counts["renforts"],
        "reductions": counts["reductions"],
        "cessions": counts["cessions"],
        "retraits": kinds["exit"],
        "liquidations": kinds["final"],
        "jours_achat": len(observations),
        "jours_vente_necessaire": len(financed),
        "cout_achats": format(total, ".2f"),
        "montant_meme_jour": format(sum(a[-1] for a in financed), ".2f"),
        "part_meme_jour_pct": format(100 * sum(a[-1] for a in financed) / total, ".4f")
        if total
        else "",
    }
    sample = []
    for tag, a in [
        ("premier_achat", observations[:1]),
        ("premier_besoin", financed[:1]),
    ]:
        if not a:
            continue
        day, before, cost, received, part = a[0]
        sample.append(
            {
                "id": code,
                "periode": period,
                "cas": tag,
                "date": day,
                "solde_veille": format(before, ".2f"),
                "deboursement": format(cost, ".2f"),
                "ventes_nettes": format(received, ".2f"),
                "besoin": format(part, ".2f"),
            }
        )
    return summary, sample


def fractions(frame, tape):
    """Recouper l’échelle nominale et les quantités. Ne substituer aucun ordre."""
    keys = ["period", "date", "ticker", "side"]
    t = tape.rename(columns={"id": "ticker"})
    selected = t[t.date.ge("2016-01-01") & t.side.isin(["buy", "sell", "final"])]
    joined = selected.merge(frame, how="outer", on=keys, validate="1:1", indicator=True)
    check(joined["_merge"].eq("both").all(), "Cotation sans ordre ou inversement")
    check(
        joined["nominal"].gt(0).all() and joined["quantity"].gt(0).all(),
        "Prix ou quantité",
    )
    check(
        (joined.amount.abs() - joined.quantity * joined.nominal).abs().le(1e-6).all(),
        "Montant et quantité non concordants",
    )
    check(joined.quote.isin(["enchere", "barre"]).all(), "Nature du prix")
    joined["ecart"] = (
        joined.amount.abs() - joined.nominal * joined.quantity.round()
    ).abs()
    joined["petit"] = joined.amount.abs() + TOL < joined.nominal
    joined["fraction"] = joined.petit | (joined.ecart > TOL)
    tables = []
    for period, rows in joined.groupby("period", sort=True):
        subsets = list(rows.loc[rows.side.ne("final")].groupby("ajustement", sort=True))
        for kind, g in [
            ("ensemble", rows),
            *list(rows.groupby("side", sort=True)),
            *subsets,
        ]:
            firm = g[(g.identity != "incertaine") & (g.quote == "enchere")]
            tables.append(
                {
                    "periode": period,
                    "ordre": kind,
                    "lignes": len(g),
                    "encheres": int(g.quote.eq("enchere").sum()),
                    "barres": int(g.quote.eq("barre").sum()),
                    "identite_incertaine": int(g.identity.eq("incertaine").sum()),
                    "moins_une_action": int(g.petit.sum()),
                    "incompatibles_entiers": int(g.fraction.sum()),
                    "encheres_identifiees": len(firm),
                    "moins_une_action_enchere": int(firm.petit.sum()),
                    "incompatibles_enchere": int(firm.fraction.sum()),
                    "moins_demi_action": int((g.quantity < 0.5).sum()),
                    "ecart_min_entier_usd": format(
                        (g.amount.abs() - g.nominal * g.quantity.round().clip(lower=1))
                        .abs()
                        .min(),
                        ".6f",
                    ),
                    "mediane_actions": format(g.quantity.median(), ".6f"),
                }
            )
    new = joined[
        joined.petit & joined.ajustement.eq("entree") & joined.period.eq("design")
    ].sort_values(["date", "ticker"])
    sample = [
        {
            "date": r.date,
            "symbole": r.symbol,
            "nominal_usd": format(r.nominal, ".4f"),
            "montant_usd": format(r.amount, ".4f"),
            "quantite": format(r.quantity, ".6f"),
            "origine": r.quote,
        }
        for r in new.itertuples()
    ]
    return tables, sample


def compute():
    all_counts, examples = [], []
    for folder in ("rotation_publique", "early_rotation", "long_rotation"):
        daily, trades, decisions = [
            groups(folder, f) for f in ("daily", "trades", "decisions")
        ]
        check(daily.keys() == trades.keys() == decisions.keys(), "Fenêtres")
        for key in sorted(trades):
            summary, first = audit_book(*key, daily[key], trades[key], decisions[key])
            all_counts.append(summary)
            examples.extend(first)
    check(
        len(all_counts) == 40 and sum(a["ecritures"] for a in all_counts) == 38293,
        "Journal partiel",
    )
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import audit_held_prices as quotes

    nominal, small = fractions(
        quotes.order_evidence(),
        pd.DataFrame([t for g in trades.values() for t in g]).astype({"amount": float}),
    )
    return {
        "comptes.csv": all_counts,
        "exemples.csv": examples,
        "quantites.csv": nominal,
        "entrees_sous_une_action.csv": small,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--publier", action="store_true", help="Écrire les rapprochements seuls"
    )
    options = parser.parse_args()
    for name, rows in compute().items():
        buf = io.StringIO()
        out = csv.DictWriter(buf, fieldnames=rows[0], lineterminator="\n")
        out.writeheader()
        out.writerows(rows)
        path = HERE / name
        expected = buf.getvalue().encode()
        if options.publier:
            path.write_bytes(expected)
        check(path.read_bytes() == expected, "Rapport non conforme", name)
        print(name, len(rows))


if __name__ == "__main__":
    main()
