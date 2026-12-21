"""Adaptateur de dates pour H51. Aucun calcul de performance ni choix de titre."""

import json
import sys
import zipfile
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from xml.etree import ElementTree

import numpy as np
import pandas as pd
from lxml import etree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import collect_h51_extension as c
from collect_h51_extension import check, sec
from verify_retail_actions import CUSIPS

import auction
import retail_inputs as inp
from retail import Tape

CUSIP = {**CUSIPS, "AVGO": "11135F101"}
CLOCK = ("AAPL", "MSFT", "META", "AMZN", "BRK.B", "JNJ", "XOM", "SPY")
STOCKS = sorted(set(c.TICKERS) - {"SPY"})
NAMES = (*STOCKS, "SPY", "")
NY = "America/New_York"
SHORT = {
    "2024-07-03",
    "2024-11-29",
    "2024-12-24",
    "2025-07-03",
    "2025-11-28",
    "2025-12-24",
    "2026-11-27",
}


def frozen():
    sources = json.loads(c.LEGACY.read_text())["code"]
    check(
        set(sources)
        == {
            "src/retail.py",
            "src/retail_inputs.py",
            "reports/run_retail.py",
            "reports/lab_2026-11/retail/PROTOCOLE.md",
        },
        "Manifeste initial",
    )
    for path, digest in sources.items():
        check(c.sha(c.ROOT / path) == digest, f"Changement du fichier {path}")
    before = pd.read_csv(c.LEGACY.parent / "decisions.csv", nrows=1).iloc[0]
    check(
        before.decision == "2018-01-02"
        and (*map(inp.name, before.candidates.split("|")), "SPY") == CLOCK,
        "Horloge de 2018",
    )
    return sources


def document(row, kind):
    item = c.record(row, kind)
    data = (c.CACHE / (item["accessionNumber"] + ".txt")).read_bytes()
    sec.validate_header(data, item)
    return data


def crosscheck(row, leaders):
    """Le NPORT-P est un contrôle documentaire et ne fournit aucun signal."""
    data = document(row, "NPORT-P")
    doc = data.partition(b"<XML>")[2].partition(b"</XML>")[0]
    xml = etree.fromstring(
        doc.strip(), parser=etree.XMLParser(resolve_entities=False, no_network=True)
    )
    check(
        xml.findtext(".//{*}repPdDate") == row[0]
        and int(xml.findtext(".//{*}regCik")) == sec.CIK,
        "Identité du fonds NPORT-P",
    )
    entries = sorted(
        xml.findall(".//{*}invstOrSec"), key=lambda e: -Decimal(e.findtext("{*}valUSD"))
    )
    check(490 <= len(entries) <= 520, "Nombre de lignes NPORT-P")
    for line, entry in zip(leaders, entries[:7], strict=True):
        name = entry.findtext("{*}name")
        isin = entry.find(".//{*}isin").get("value")
        shares = Decimal(entry.findtext("{*}balance"))
        price = Decimal(entry.findtext("{*}valUSD")) / shares
        original = Decimal(line["value_usd"]) / line["shares"]
        check(
            sec._nport_name(name) == sec._nport_name(line["name"])
            and len(isin) == 12
            and isin[2:-1] == CUSIP[line["symbol"]]
            and entry.findtext("{*}units") == "NS"
            and shares == int(shares)
            and abs(price - original) < Decimal(".01"),
            f"Rang {line['rank']} dans {row[5]}",
        )
        line["isin"] = isin


def states(last_signal):
    leaders, control = [], []
    for row in c.EDGAR:
        day, filed, acc, _, nfiled, nacc = row
        as_of, holdings, total, count = sec.parse(document(row, "N-30D"), acc)
        check(day == as_of and day < filed and count == len(holdings), f"État {acc}")
        check(holdings[6].value > holdings[7].value, "Égalité au septième rang")
        top = [
            {
                "as_of": day,
                "filed": filed,
                "accession": acc,
                "rank": k,
                "symbol": sec.symbol(p.name, filed),
                "name": p.name,
                "value_usd": p.value,
                "shares": p.shares,
                "line": p.line,
            }
            for k, p in enumerate(holdings[:7], 1)
        ]
        crosscheck(row, top)
        control.append(
            {
                "as_of": day,
                "filed": filed,
                "accession": acc,
                "lines": count,
                "total_stocks": total,
                "comparison": nacc,
                "comparison_filed": nfiled,
            }
        )
        leaders.extend(top)
    # En-tête seulement. Ne pas lire le portefeuille publié en fin de novembre.
    document(c.NEXT, "N-30D")
    check(
        pd.Timestamp(c.NEXT[1]) >= last_signal.to_period("M").start_time,
        "Revoir le dernier dépôt disponible",
    )
    df = pd.DataFrame(leaders)
    for col in ("as_of", "filed"):
        df[col] = pd.to_datetime(df[col])
    return df, pd.DataFrame(control)


def calendar():
    market = c.load_api("calendar")
    days = pd.DatetimeIndex([r["date"] for r in market]).as_unit("us")
    check(
        len(days) == 731
        and days.is_unique
        and days.is_monotonic_increasing
        and days[0] == pd.Timestamp(c.FIRST)
        and days[-1] == pd.Timestamp(c.END)
        and all(
            r["open"] == "09:30" and r["close"] in ("16:00", "13:00") for r in market
        )
        and {r["date"] for r in market if r["close"] == "13:00"} == SHORT,
        "Calendrier de marché",
    )
    idx = np.flatnonzero(
        (days > pd.Timestamp(c.BASELINE)) & ~days.to_period("M").duplicated()
    ).tolist()
    check(
        len(idx) == 23
        and days[idx[0] - 1] == pd.Timestamp(c.BASELINE)
        and idx[0] >= 199
        and days[idx[0]] == pd.Timestamp("2025-01-02")
        and days[idx[-1] - 1] == pd.Timestamp("2026-10-30")
        and days[idx[-1]] == pd.Timestamp("2026-11-02")
        and len(days) - idx[-1] == 20,
        "Bornes des mesures",
    )
    return days, idx


def benchmark(days):
    values = pd.read_csv(
        c.CACHE / c.INDEX,
        parse_dates=["date"],
        index_col="date",
        float_precision="round_trip",
    ).Close
    need = days[days >= pd.Timestamp(c.BASELINE)]
    check(
        values.index.as_unit("us").equals(need)
        and values.gt(0).all()
        and np.isfinite(values).all(),
        "Série S&P Total Return incomplète",
    )
    anchor = pd.read_parquet(inp.BENCH, columns=["Close"], filters=None).Close.loc[
        c.BASELINE
    ]
    check(abs(values.iloc[0] - anchor) < 0.01, "Raccord de l’indice en 2024")
    return values.reindex(days).to_numpy()


def auction_rows(days):
    batches, bars = c.load_api("auctions"), c.load_api("bars")
    check(set(batches) == set(bars) == set(c.TICKERS), "Symboles de prix")
    prints = pd.DataFrame(
        auction.parse_auction_day(key, p)
        for key, batch in batches.items()
        for p in batch
    )
    stray = prints.loc[~prints.date.isin(days)]
    check(
        len(stray) == len(c.TICKERS)
        and stray.date.eq("2024-07-20").all()
        and set(stray.symbol) == set(c.TICKERS)
        and stray.close_price.isna().all(),
        "Entrées d'enchères hors calendrier",
    )
    check(not prints.duplicated(["symbol", "date"]).any(), "Enchères dupliquées")
    daily = pd.DataFrame(
        {
            "security_id": key + "#0",
            "date": p["t"],
            "bar_open": p["o"],
            "bar_close": p["c"],
        }
        for key, batch in bars.items()
        for p in batch
    )
    daily.date = (
        pd.to_datetime(daily.date, utc=True)
        .dt.tz_convert(NY)
        .dt.tz_localize(None)
        .dt.normalize()
    )
    check(
        daily.date.isin(days).all()
        and not daily.duplicated(["security_id", "date"]).any()
        and daily.bar_close.gt(0).all(),
        "Barres incompatibles",
    )
    keys = pd.DataFrame(
        {"security_id": s + "#0", "symbol": s, "own_symbol": True} for s in c.TICKERS
    )
    # Comme en 2018, la jointure ne conserve que les dates couvertes par les barres.
    return auction.match_to_bars(prints, daily, keys), len(stray)


def prices(days, docs, idx):
    rows, skipped = auction_rows(days)
    marks, execution, sizes, quality = inp.raw_auctions(rows, days, NAMES, CLOCK)
    for signal in [idx[0], idx[-1]]:
        alt = inp.raw_auctions(rows, days, NAMES, (*docs[signal][1], "SPY"))
        check(
            all(
                np.array_equal(a, b)
                for a, b in zip((marks, execution, sizes), alt[:3], strict=True)
            ),
            "Horloge de clôture discordante",
        )
    local = pd.to_datetime(rows.close_time, format="mixed", utc=True).dt.tz_convert(NY)
    minutes = (local.dt.tz_localize(None) - rows.date).dt.total_seconds() / 60
    expected = rows.date.isin(pd.to_datetime(sorted(SHORT)))
    available = (
        (minutes - np.where(expected, 780, 960)).between(0, 30)
        & rows.close_size.gt(0)
        & rows.close_price.gt(0)
    )
    check(
        np.array_equal(
            available.to_numpy(),
            execution[
                days.get_indexer(rows.date), pd.Index(NAMES).get_indexer(rows.symbol)
            ]
            > 0,
        ),
        "Calendrier et horloges incompatibles",
    )
    check(
        quality["no_mark"] == 0 and quality["early_closes"] == len(SHORT),
        "Couverture des signaux",
    )
    quality.update(
        off_calendar_no_close=skipped,
        bar_different=int((available & rows.close_price.ne(rows.bar_close)).sum()),
    )
    return marks, execution, sizes, quality


def spy_payments():
    """Lire le classeur de State Street, limité aux détachements étudiés."""
    with zipfile.ZipFile(c.CACHE / c.SHEET) as workbook:
        strings = [
            "".join(el.itertext())
            for el in ElementTree.fromstring(workbook.read("xl/sharedStrings.xml"))
        ]
        rows = ElementTree.fromstring(workbook.read("xl/worksheets/sheet1.xml")).find(
            "{*}sheetData"
        )

    def read(cell):
        val = cell.findtext("{*}v")
        if val is None:
            return ""
        return strings[int(val)] if cell.get("t") == "s" else val

    def date(cell):
        return datetime.strptime(read(cell), "%m/%d/%Y").date().isoformat()

    check(
        [read(r) for r in rows[0]][:7]
        == [
            "FUND NAME",
            "TICKER",
            "CUSIP",
            "EX-DATE",
            "RECORD DATE",
            "PAYABLE DATE",
            "DIVIDEND ($)",
        ],
        "Schéma du classeur State Street",
    )
    rows_spy = []
    for row in rows:
        if len(row) < 7 or read(row[1]) != "SPY" or read(row[2]) != CUSIP["SPY"]:
            continue
        ex = date(row[3])
        if c.BASELINE < ex <= c.END:
            check(
                all(Decimal(read(v) or "0") == 0 for v in row[7:9]),
                "Plus-value à contrôler",
            )
            rows_spy.append(
                {
                    "symbol": "SPY",
                    "ex_date": ex,
                    "record_date": date(row[4]),
                    "payable_date": date(row[5]),
                    "rate": read(row[6]),
                }
            )
    frame = pd.DataFrame(rows_spy).sort_values("ex_date", ignore_index=True)
    check(
        pd.to_datetime(frame.ex_date).dt.to_period("Q").to_list()
        == list(pd.period_range("2025Q1", "2026Q3", freq="Q")),
        "Détachements SPY",
    )
    return frame


def period_actions(raw, official, days):
    check(
        set(raw)
        == {
            "cash_dividends",
            "forward_splits",
            "cash_mergers",
            "stock_mergers",
            "name_changes",
        },
        "Nature d'opération à contrôler",
    )
    # Les acquéreurs ne reçoivent pas les montants versés aux cibles.
    for event in raw["stock_mergers"] + raw["cash_mergers"]:
        check(
            event["acquiree_symbol"] not in c.TICKERS
            and event["acquirer_symbol"] in {"XOM", "JNJ"},
            "Opération sur une cible",
        )
    (change,) = raw["name_changes"]
    check(
        change["old_symbol"] == change["new_symbol"] == "XOM"
        and change["process_date"] == "2026-07-02"
        and change["old_cusip"] == CUSIP["XOM"]
        and change["new_cusip"] == "30233Q108",
        "Identité de l’horloge XOM",
    )
    div = pd.DataFrame(raw["cash_dividends"])
    div = div.loc[div.ex_date.between(c.FIRST, c.END)].copy()
    split = pd.DataFrame(raw["forward_splits"])
    split = split.loc[split.ex_date.between(c.FIRST, c.END)].copy()
    for item in [*div.itertuples(), *split.itertuples()]:
        cusip = (
            "30233Q108"
            if item.symbol == "XOM" and item.ex_date >= change["process_date"]
            else CUSIP[item.symbol]
        )
        check(item.cusip == cusip, f"Identité {item.symbol}")
    check(
        split.ex_date.eq(split.process_date).all()
        and set(zip(split.symbol, split.ex_date, strict=True))
        == {("AVGO", "2024-07-15"), ("NVDA", "2024-06-10")},
        "Date d’effet d’une division",
    )
    witness = div.loc[(div.symbol == "SPY") & (div.ex_date > c.BASELINE)]
    matched = official.merge(
        witness,
        on=["symbol", "ex_date", "record_date", "payable_date"],
        validate="one_to_one",
    )
    check(
        len(matched) == len(official) == len(witness),
        "Calendrier State Street et Alpaca",
    )
    difference = (matched.rate_x.astype(float) - matched.rate_y.astype(float)).abs()
    stats = {
        "spy_rates_different": int((difference > 1e-8).sum()),
        "spy_rate_max_abs": float(difference.max()),
        "detached_processed_later": sorted(
            div.loc[div.process_date.gt(c.END), "symbol"].tolist()
        ),
    }
    rates = pd.concat([div[div.symbol != "SPY"], official], ignore_index=True)
    rates["rate"] = pd.to_numeric(rates.rate)
    rates["ex_date"] = pd.to_datetime(rates.ex_date)
    split["ex_date"] = pd.to_datetime(split.ex_date)
    for k in ("old_rate", "new_rate"):
        split[k] = pd.to_numeric(split[k])
    ratios, payments = inp.distributions(days, NAMES, rates, split)
    check((ratios[ratios > 1] == 10).all(), "Facteur de division")
    return ratios, payments, stats


def membership(days):
    intervals = pd.read_parquet(
        c.CACHE / c.MEMBERS[0], filters=[("start", "<=", days[-1])]
    )
    spelling = ["BRK-B" if name == "BRK.B" else name for name in STOCKS]
    # Inclure le dernier relevé antérieur pour connaître la composition au début.
    observations = pd.read_parquet(
        c.CACHE / c.MEMBERS[1], filters=[("date", "<=", days[-1])]
    )
    prior = observations[observations.date <= days[0]].date.max()
    check(pd.notna(prior), "État initial manquant")
    observations = observations[observations.date >= prior]
    dates = pd.DatetimeIndex(observations.date.drop_duplicates().sort_values())
    expected = observations.loc[observations.ticker.isin(spelling)]
    check(not expected.duplicated(["date", "ticker"]).any(), "Appartenance dupliquée")
    dense = np.full((len(days), len(NAMES)), False)
    for j, key in enumerate(spelling):
        present = np.zeros(len(dates), dtype=bool)
        for seg in intervals[intervals.ticker == key].itertuples():
            dense[:, j] |= (days >= seg.start) & (pd.isna(seg.end) | (days < seg.end))
            present |= (dates >= seg.start) & (pd.isna(seg.end) | (dates < seg.end))
        check(
            np.array_equal(
                present, dates.isin(expected.loc[expected.ticker == key, "date"])
            ),
            f"Relevés et intervalles discordants pour {key}",
        )
    dense[:, -2:] = True
    check(dense.all(), "Une sortie dans la période doit être vérifiée")
    return dense, len(dates)


def market():
    """Renvoyer le même objet Tape et les deux tables d'audit, sans faire de choix."""
    frozen()
    days, idx = calendar()
    top, states_table = states(days[idx[-1]])
    docs = inp.publications(top, days, idx)
    check(
        {s for _, syms in docs.values() for s in syms}.union(CLOCK) == set(c.TICKERS)
        and {doc.accession for doc, _ in docs.values()} == set(states_table.accession),
        "Domaine de collecte",
    )
    marks, execution, sizes, quality = prices(days, docs, idx)
    official = spy_payments()
    splits, div, stats = period_actions(c.load_api("corporate_actions"), official, days)
    members, n_dates = membership(days)
    index = benchmark(days)
    quality.update(
        stats,
        calendar=len(days),
        index_days=int(np.isfinite(index).sum()),
        signals=len(idx),
        nport_ranks=len(top),
        membership_dates=n_dates,
        exits=int((members[:-1] & ~members[1:]).sum()),
        splits=int((splits > 1).sum()),
        dividends_stocks=int((div[idx[0] :, :-2] > 0).sum()),
        dividends_spy=int((div[idx[0] :, -2] > 0).sum()),
        excluded_filing=list(c.NEXT),
    )
    tape = Tape(days, NAMES, marks, execution, sizes, splits, div, members)
    states_table["signals"] = [
        sum(doc.accession == acc for doc, _ in docs.values())
        for acc in states_table.accession
    ]
    return (
        tape,
        docs,
        index,
        quality,
        {"states": states_table, "holdings": top, "spy_distributions": official},
    )
