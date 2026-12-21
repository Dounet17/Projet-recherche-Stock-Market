"""H51, rapprochement en centimes des deux comptes déjà publiés.

Exécuter sans argument depuis le dépôt. Imprime les tableaux de DECALAGE.md.
N'ouvre que des résultats archivés dans retail/results. Aucun moteur de calcul.
"""

import hashlib
import json
import math
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent / "lab_2026-11/retail/results"
CASES = ("base", "delay")
START, END = "2017-12-29", "2024-12-31"
PARTS = ["entree", "commun", "sortie", "distribution", "frais"]


def check(ok, *where):
    if not ok:
        raise ValueError("Écart " + " ".join(map(str, where)))


def load():
    manifest = json.loads((ROOT / "manifest.json").read_text())["outputs"]

    def read(name):
        path = ROOT / name
        check(hashlib.sha256(path.read_bytes()).hexdigest() == manifest[name], name)
        frame = pd.read_csv(path, keep_default_na=False)
        return frame[frame.case.isin(CASES)] if "case" in frame else frame

    return (
        read("daily.csv.gz"),
        read("monthly.csv"),
        read("orders.csv"),
        read("decisions.csv"),
        read("accounts.csv").set_index("case"),
    )


def calendars(days, choices):
    check(
        days.is_unique and days.is_monotonic_increasing and len(days) == 1762,
        "séances",
    )
    check((days[0], days[-1]) == (START, END), "période")
    first = days[1:].to_series().groupby(days[1:].str[:7]).first()
    check(len(first) == 84 and list(first) == list(choices.decision), "décisions")
    # Les changements de cible sont lus dans le journal, jamais recalculés.
    expected = []
    previous = ""
    for row in choices.itertuples():
        if row.choice == previous:
            continue
        if previous:
            expected.append((row.decision, "sale", previous, row.choice, 1))
        if row.choice:
            wait = 4 if previous else 1
            expected.append((row.decision, "buy", row.choice, row.choice, wait))
        previous = row.choice
    expected.append(("", "sale", previous, "", 0))
    check(len(expected) == 54, "ordres")
    return expected


def ledger(daily, months, orders, account, expected, delay):
    days = daily.index
    check(len(orders) == len(expected) and orders.date.is_unique, "ordres")
    check(orders.outcome.eq("filled").all() and (orders.price % 100 == 0).all(), "prix")
    check(orders.date.is_monotonic_increasing, "chronologie")
    for target, row in zip(expected, orders.itertuples(), strict=True):
        check((row.signal, row.side, row.symbol, row.goal) == target[:4], row.date)
        i = days.get_loc(row.signal) + target[-1] + delay if row.signal else -1
        check((row.prepared, row.date) == (days[i - 1], days[i]), row.date)
        sign = -1 if row.side == "buy" else 1
        check(row.flow == sign * row.quantity * (row.price // 100) - row.fee, row)
        if row.side == "buy":
            check(daily.at[row.date, "mark"] == row.price, row.date, "achat")

    def booked(key):
        return orders.set_index("date")[key].reindex(days, fill_value=0)

    check((daily.cash == 1_000_000 + booked("flow").cumsum()).all(), "espèces")
    check((daily.income == daily.distribution.cumsum()).all(), "distributions")
    check((daily.fees == booked("fee").cumsum()).all(), "frais")
    check(daily.shares.eq(0).equals(daily.symbol.eq("")), "espèces ou position")
    check(daily.shares.eq(0).equals(daily.mark.eq(0)), "valorisation")
    value = (daily.shares * daily.mark + 50) // 100
    check((daily.net == daily.cash + daily.income + value).all(), "soldes")
    month_ends = daily.net.groupby(days.str[:7]).last()
    check(
        len(month_ends) == 85 and list(month_ends.index) == list(months.month), "mois"
    )
    check(list(month_ends) == list((months.net * 100).round().astype(int)), "mensuels")
    check(daily.net.iloc[0] == 1_000_000 and daily.shares.iloc[-1] == 0, "bornes")
    for key in ["net", "income", "fees"]:
        check(daily.iloc[-1][key] == round(account[key] * 100), "compte", key)
    check(account.orders == len(orders) and account.failed == 0, "exécutions")
    check(account.exposed == daily.shares.gt(0).sum(), "exposition")
    return daily.net.diff().fillna(0).astype(int) + booked("fee") - daily.distribution


def lots(book, buy, sale):
    rows = book.loc[buy.date : sale.date]
    check(buy.side == "buy" and sale.side == "sale" and buy.symbol == sale.symbol, buy)
    check(rows.symbol.iloc[:-1].eq(buy.symbol).all(), "ligne détenue", buy.date)
    shares = buy.quantity * rows.factor.cumprod()
    check(rows.shares.iloc[:-1].equals(shares.iloc[:-1]), "nombre de titres", buy.date)
    check(rows.shares.iloc[-1] == 0 and shares.iloc[-1] == sale.quantity, sale.date)
    check(rows.distribution.iloc[0] == 0, "distribution à l’achat", buy.date)
    return rows.factor.prod(), rows.distribution.sum()


def explain():
    daily, monthly, orders, choices, accounts = load()
    b, d = (daily[daily.case == key].set_index("date") for key in CASES)
    days = b.index
    check(days.equals(d.index) and b.benchmark.equals(d.benchmark), "témoins")
    check((b.factor == d.factor).all(), "divisions")
    check(b.loc[b.factor.ne(1), "factor"].to_dict() == {"2024-06-10": 10}, "division")
    expected = calendars(days, choices)
    bo, do = (orders[orders.case == key].reset_index(drop=True) for key in CASES)
    gross = []
    for lag, (case, book, trades) in enumerate(
        zip(CASES, (b, d), (bo, do), strict=True)
    ):
        gross.append(
            ledger(
                book,
                monthly[monthly.case == case],
                trades,
                accounts.loc[case],
                expected,
                lag,
            )
        )

    # Deuxième lecture de l'écart, indépendante des prix des ordres.
    # La variation entre deux marques revient aux porteurs de la veille.
    same = b.shares.gt(0) & d.shares.gt(0)
    check(b.loc[same, "symbol"].equals(d.loc[same, "symbol"]), "titres communs")
    check(b.loc[same, "mark"].equals(d.loc[same, "mark"]), "marques communes")
    before = b.shares.shift(fill_value=0).gt(0)
    later = d.shares.shift(fill_value=0).gt(0)
    gross_gap = gross[1] - gross[0]
    bridge = pd.DataFrame(
        {
            "entree": gross_gap.where(before & ~later, 0),
            "commun": gross_gap.where(before & later, 0),
            "sortie": gross_gap.where(later & ~before, 0),
            "distribution": d.distribution - b.distribution,
            "frais": (b.fees - d.fees).diff().fillna(0).astype(int),
        }
    )
    gap = d.net - b.net
    check(bridge.sum(axis=1).cumsum().equals(gap), "écart quotidien")
    check(
        (before & ~later).sum() == 27 and (later & ~before).sum() == 26, "intervalles"
    )

    records = []
    prev = START
    for i in range(0, len(bo), 2):
        buy, sale = bo.iloc[i], bo.iloc[i + 1]
        late, end = do.iloc[i], do.iloc[i + 1]
        check(prev < buy.date < late.date < sale.date <= end.date, "séquence", buy.date)
        factor, inc = lots(b, buy, sale)
        other, extra = lots(d, late, end)
        check(factor == other and b.at[late.date, "mark"] == late.price, late.date)
        if end.date != sale.date:
            check(d.at[sale.date, "mark"] == sale.price, sale.date)
        else:
            check(end.date == END and sale.price == end.price, "liquidation")
        # Tous les prix d'ordre archivés sont des centimes entiers.
        entry = buy.quantity * ((buy.price - late.price) // 100)
        overlap = (late.quantity - buy.quantity) * (
            (factor * sale.price - late.price) // 100
        )
        exit_move = end.quantity * ((end.price - sale.price) // 100)
        fees = buy.fee + sale.fee - late.fee - end.fee
        pieces = [entry, overlap, exit_move, extra - inc, fees]
        check(
            bridge.loc[buy.date : end.date].sum().tolist() == pieces,
            "attribution",
            buy.date,
        )
        base_profit = buy.flow + sale.flow + inc
        delayed_profit = late.flow + end.flow + extra
        check(base_profit == b.net[end.date] - b.net[prev], buy.date, "central")
        check(delayed_profit == d.net[end.date] - d.net[prev], buy.date, "retard")
        check(sum(pieces) == delayed_profit - base_profit, buy.date, "flux")
        records.append(
            {
                "titre": buy.symbol,
                "debut": buy.date,
                "fin": sale.date,
                "achat_dec": late.date,
                "vente_dec": end.date,
                "q": buy.quantity,
                "r": late.quantity,
                "base": base_profit,
                "delay": delayed_profit,
                **dict(zip(PARTS, pieces, strict=True)),
                "ecart": sum(pieces),
                "cumul": gap[end.date],
                "log": 100
                * math.log(
                    (d.net[end.date] / d.net[prev]) / (b.net[end.date] / b.net[prev])
                ),
            }
        )
        prev = end.date
    result = pd.DataFrame(records)
    check(result.ecart.cumsum().equals(result.cumul), "cumul")
    check(result.ecart.sum() == gap[END] == 523_673, "solde final")
    check(
        math.isclose(result.log.sum(), 100 * math.log(d.net[END] / b.net[END])), "ratio"
    )
    return result, pd.DataFrame({"central": b.net, "retard": d.net, "ecart": gap})


def money(cents):
    return f"{cents / 100:,.2f}".replace(",", " ").replace(".", ",").replace("-", "−")


def report(episodes, history):
    print("| Année | Central | Décalé | Écart fin | Variation de l’écart |")
    print("|---|---:|---:|---:|---:|")
    years = history.groupby(history.index.str[:4]).last()
    years["variation"] = years.ecart.diff().fillna(0).astype(int)
    for yr, line in years.iloc[1:].iterrows():
        print(f"| {yr} | " + " | ".join(map(money, line)) + " |")
    print()
    print(
        "| Titre | Achat central / décalé | Vente centrale / décalée | Titres achetés | Entrée | Commun | Sortie | Div. | Frais | Écart | Cumul |"
    )
    print("|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|")
    for _, row in episodes.iterrows():
        print(
            f"| {row.titre} | {row.debut} / {row.achat_dec} | {row.fin} / {row.vente_dec} | {row.q} / {row.r} | "
            + " | ".join(money(row[k]) for k in PARTS + ["ecart", "cumul"])
            + " |"
        )
    print()
    print("Décomposition en centimes")
    print(episodes[PARTS + ["base", "delay", "ecart"]].sum().to_string())
    print("Par épisode, profits en centimes et écart logarithmique en centièmes")
    print(
        episodes[["titre", "debut", "base", "delay", "ecart", "log"]]
        .sort_values("ecart", ascending=False)
        .to_string(index=False)
    )
    print("Par symbole, en centimes")
    print(episodes.groupby("titre").ecart.sum().sort_values().to_string())
    print("Épisodes favorables, défavorables, trois principaux en centimes")
    print(episodes.groupby(episodes.ecart.gt(0)).ecart.agg(["count", "sum"]))
    leaders = episodes.nlargest(3, "ecart")
    print(leaders[["ecart", "log"]].sum())
    print("Trois premiers / total net puis / contributions positives")
    print(
        leaders.ecart.sum() / episodes.ecart.sum(),
        leaders.ecart.sum() / episodes.ecart.clip(lower=0).sum(),
    )
    print("Total logarithmique, contributions logarithmiques positives")
    print(episodes.log.sum(), episodes.log.clip(lower=0).sum())
    print("Nombre d'épisodes à quantités initiales différentes")
    print(episodes.q.ne(episodes.r).sum())
    gap = history.ecart.iloc[1:]
    print("Séances en tête, derrière, à égalité, dernier jour derrière")
    print(gap.gt(0).sum(), gap.lt(0).sum(), gap.eq(0).sum(), gap[gap.lt(0)].index[-1])
    for freq in (None, 7):
        values = history.ecart
        if freq:
            values = values.groupby(values.index.str[:freq]).last()
        delta = values.diff().dropna().astype(int)
        print("Variations mensuelles" if freq else "Variations quotidiennes")
        print(delta.idxmin(), delta.min(), delta.idxmax(), delta.max())
    print("Écart minimum et maximum", gap.idxmin(), gap.min(), gap.idxmax(), gap.max())


if __name__ == "__main__":
    if len(sys.argv) != 1:
        raise SystemExit("Analyse des deux comptes publiés, sans argument.")
    report(*explain())
