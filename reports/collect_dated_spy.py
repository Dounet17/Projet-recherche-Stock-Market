"""Reconstitue les premières lignes des états N-30D du trust SPDR, CIK 884394.

Collecte documentaire uniquement. Les montants sont ceux des tableaux de
placements, sans prix ou rendement extérieur. Dates limites incluses.
"""

import argparse
import hashlib
import json
import re
import time
import zipfile
from dataclasses import dataclass
from pathlib import Path

import pandas as pd
import requests
from lxml import etree, html

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/dated_spy"
OUT = ROOT / "reports/lab_2026-11/dated_spy"
CIK = 884394
MIRROR = f"https://edgar-mirror.sec-api.io/{CIK}"
SEC = f"https://www.sec.gov/Archives/edgar/data/{CIK}"
USER_AGENT = "Projet-recherche-Stock-Market (+https://github.com/Dounet17/Projet-recherche-Stock-Market)"
EARLIEST = "0000950130-96-000194"
WRONG_PERIOD = "0001193125-14-428689"


def filings():
    """N-30D et amendements, premier prospectus et contrôles NPORT-P aux mêmes dates."""
    with zipfile.ZipFile(ROOT / "data/sec/raw/submissions.zip") as archive:
        recent = json.loads(archive.read(f"CIK{CIK:010d}.json"))["filings"]["recent"]
    keys = ("filingDate", "reportDate", "accessionNumber", "form", "primaryDocument")
    rows = [
        {key: recent[key][i] for key in keys}
        for i, filed in enumerate(recent["filingDate"])
        if "1993-01-01" <= filed <= "2024-12-31"
        and (
            recent["form"][i] in ("N-30D", "N-30D/A")
            or recent["accessionNumber"][i] == EARLIEST
            or (
                recent["form"][i] == "NPORT-P"
                and recent["reportDate"][i].endswith(("-03-31", "-09-30"))
            )
        )
    ]
    return list(reversed(rows))


def location(row):
    accession = row["accessionNumber"]
    return f"{accession.replace('-', '')}/{accession}.txt"


def validate_header(data, row):
    head = data.partition(b"</SEC-HEADER>")[0].decode("latin-1")
    fields = {
        "ACCESSION NUMBER": row["accessionNumber"],
        "CENTRAL INDEX KEY": f"{CIK:010d}",
        "CONFORMED SUBMISSION TYPE": row["form"],
        "FILED AS OF DATE": row["filingDate"].replace("-", ""),
    }
    if row["accessionNumber"] != EARLIEST:
        fields["CONFORMED PERIOD OF REPORT"] = row["reportDate"].replace("-", "")
    for label, expected in fields.items():
        if not re.search(rf"(?m)^\s*{label}:\s*{re.escape(expected)}\s*$", head):
            raise ValueError(f"{row['accessionNumber']} incohérent pour {label}")
    accepted = re.search(r"<ACCEPTANCE-DATETIME>(\d{14})", head)
    if b"</SEC-DOCUMENT>" not in data:
        raise ValueError(f"Fichier tronqué {row['accessionNumber']}")
    return (
        ""
        if accepted is None
        else time.strftime(
            "%Y-%m-%d %H:%M:%S", time.strptime(accepted[1], "%Y%m%d%H%M%S")
        )
    )


def download(rows):
    RAW.mkdir(exist_ok=True, parents=True)
    with requests.Session() as session:
        session.headers["User-Agent"] = USER_AGENT
        for row in rows:
            path = RAW / (row["accessionNumber"] + ".txt")
            if path.exists():
                validate_header(path.read_bytes(), row)
                continue
            time.sleep(0.7)
            response = session.get(f"{MIRROR}/{location(row)}", timeout=45)
            response.raise_for_status()
            validate_header(response.content, row)
            path.write_bytes(response.content)
            print(row["filingDate"], path.name, len(response.content), flush=True)


@dataclass(frozen=True)
class Holding:
    name: str
    shares: int
    value: int
    line: int


def _money(token):
    return int(token.replace(",", ""))


def _clean(text):
    """Supprimer les points de conduite, astérisques et appels de note, conserver les classes."""
    text = " ".join(text.split())
    text = re.sub(r"(?:[. *]|\([a-z]\))+$", "", text)
    return re.sub(r"(?<=\.)(?=Class|\(Class)", " ", text)


def _text_rows(body):
    header = re.search(r"(?im)^\s*COMMON STOCKS?\s+SHARES\s+VALUE", body)
    trailer = re.search(r"(?im)^\s*Total (?:Investments|Common Stocks)", body)
    if not header or not trailer or trailer.start() <= header.end():
        raise ValueError("Tableau de placements en texte introuvable")
    block = body[header.end() : trailer.start()]
    # La dernière ligne donne le coût comptable entre parenthèses puis la valeur de marché.
    figures = re.findall(
        r"[0-9][0-9,]{7,}", body[trailer.start() : trailer.start() + 190]
    )
    total = _money(figures[1])
    line_number = 1 + body[: header.end()].count("\n")
    rows = []
    lines = block.splitlines()
    for i, line in enumerate(lines):
        if re.fullmatch(
            r"\s*(?:DECEMBER 31|SEPTEMBER 30),\s*\d{4}\s*", line, re.IGNORECASE
        ):
            continue
        match = re.fullmatch(
            r"(.*?\S)\s+([0-9][0-9,]+)\s+\$?\s*([0-9][0-9,]+)\s*", line
        )
        if match:
            name, shares, value = match.groups()
            if line.startswith("  "):
                name = lines[i - 1].strip() + " " + name.lstrip()
            rows.append(
                Holding(_clean(name), _money(shares), _money(value), line_number + i)
            )
    return rows, total


def _html_rows(tree):
    rows = []
    active = False
    for tr in tree.xpath("//tr"):
        cells = [" ".join(td.text_content().split()) for td in tr.xpath("./td|./th")]
        cells = [v.replace("$", "").strip() for v in cells if v and v != "$"]
        if not cells:
            continue
        if " ".join(cells).lower() == "common stocks shares value":
            active = True
        if not active:
            continue
        if re.match(r"Total (?:Investments|Common Stocks)", cells[0], re.IGNORECASE):
            return rows, _money(cells[-1])
        if len(cells) >= 3 and all(re.fullmatch(r"[\d,]+", v) for v in cells[-2:]):
            rows.append(
                Holding(
                    _clean(" ".join(cells[:-2])),
                    _money(cells[-2]),
                    _money(cells[-1]),
                    tr.sourceline,
                )
            )
    raise ValueError("Total des placements HTML introuvable")


def _reconcile(rows, total, accession):
    """Exiger l'égalité en dollars, avec l'unique répétition de bloc constatée en 2019."""
    if accession == "0001193125-19-302203":
        names = [
            "United Rentals, Inc",
            "United Technologies Corp",
            "UnitedHealth Group, Inc",
        ]
        starts = [
            i for i in range(len(rows)) if [r.name for r in rows[i : i + 3]] == names
        ]
        if len(starts) != 2 or starts[1] != starts[0] + 3:
            raise ValueError("Bloc répété de septembre 2019 introuvable")
        for i in range(starts[0], starts[1]):
            if (rows[i].shares, rows[i].value) != (
                rows[i + 3].shares,
                rows[i + 3].value,
            ):
                raise ValueError("Les deux blocs United ne sont pas identiques")
        rows = rows[: starts[1]] + rows[starts[1] + 3 :]
    if not 490 <= len(rows) <= 520 or sum(r.value for r in rows) != total:
        raise ValueError(
            f"{accession} : {len(rows)} lignes, écart de {sum(r.value for r in rows) - total} USD"
        )
    return sorted(rows, key=lambda x: -x.value)


def parse(data, accession):
    """La date du tableau est lue indépendamment du champ de période de l'en-tête SEC."""
    body = data.decode("latin-1").split("</DOCUMENT>", 1)[0]
    if re.search(r"<html", body, re.IGNORECASE):
        tree = html.fromstring(body)
        heading = tree.text_content()
        rows, total = _html_rows(tree)
    else:
        heading = body
        rows, total = _text_rows(body)
    # L'édition de 1999 écrit « SCEDULE » sans H.
    dates = re.findall(
        r"Sch?edule of Investments(?:\s*\(continued\))?\s*(March 31|September 30|December 31),\s*(\d{4})",
        " ".join(heading.split()),
        re.IGNORECASE,
    )
    periods = {
        year
        + {"MARCH 31": "-03-31", "SEPTEMBER 30": "-09-30", "DECEMBER 31": "-12-31"}[
            day.upper()
        ]
        for day, year in dates
    }
    if len(periods) != 1:
        raise ValueError(f"{accession} : date de situation ambiguë {periods}")
    return periods.pop(), _reconcile(rows, total, accession), total, len(rows)


# Les états donnent les noms des titres et leurs classes. Les symboles sont
# des annotations historiques explicites, distinctes des données extraites.
SYMBOLS = {
    "AT & T Corp": "T",
    "AT&T, Inc": "T",
    "Alphabet, Inc. Class A": "GOOGL",
    "Alphabet, Inc. Class C": "GOOG",
    "Altria Group, Inc": "MO",
    "Amazon.com, Inc": "AMZN",
    "American International Group, Inc": "AIG",
    "Apple, Inc": "AAPL",
    "Bank of America Corp": "BAC",
    "Berkshire Hathaway, Inc. (Class B)": "BRK.B",
    "Berkshire Hathaway, Inc. Class B": "BRK.B",
    "Broadcom, Inc": "AVGO",
    "Chevron Corp": "CVX",
    "Cisco Systems, Inc": "CSCO",
    "Citigroup, Inc": "C",
    "Coca Cola Co": "KO",
    "Coca-Cola Co. (The)": "KO",
    "EMC Corp": "EMC",
    "Eli Lilly & Co": "LLY",
    "Exxon Corp": "XON",
    "Exxon Mobil Corp": "XOM",
    "Facebook, Inc. (Class A)": "FB",
    "Facebook, Inc. Class A": "FB",
    "General Electric Co": "GE",
    "Intel Corp": "INTC",
    "International Business Machines Corp": "IBM",
    "JPMorgan Chase & Co": "JPM",
    "Johnson & Johnson": "JNJ",
    "Johnson & Johnson Co": "JNJ",
    "Johnson & Johnson Company": "JNJ",
    "Lucent Technologies, Inc": "LU",
    "Merck & Co. Inc": "MRK",
    "Merck & Co., Inc": "MRK",
    "Microsoft Corp": "MSFT",
    "NVIDIA Corp": "NVDA",
    "Oracle Corp": "ORCL",
    "Pfizer Inc": "PFE",
    "Pfizer, Inc": "PFE",
    "Philip Morris Companies Inc": "MO",
    "Philip Morris Cos., Inc": "MO",
    "Procter & Gamble Co": "PG",
    "Royal Dutch Petroleum Co": "RD",
    "SBC Communications, Inc": "SBC",
    "Tesla, Inc": "TSLA",
    "The Coca-Cola Co": "KO",
    "The Procter & Gamble Co": "PG",
    "UnitedHealth Group, Inc": "UNH",
    "Visa, Inc. Class A": "V",
    "Wal-Mart Stores, Inc": "WMT",
    "Wells Fargo & Co": "WFC",
}


def symbol(name, day):
    if name == "Google, Inc. (Class A)":
        return "GOOG" if day < "2014-04-03" else "GOOGL"
    if name == "Meta Platforms, Inc. Class A":
        return "FB" if day < "2022-06-09" else "META"
    return SYMBOLS[name]


def _nport_name(name):
    """Les rapports XML précisent la classe par l'identifiant au lieu du libellé."""
    base = re.sub(r"\s+(Class [ABC]|/The)$", "", name)
    return re.sub("[^a-z0-9]", "", base.removesuffix("/The").lower())


def _nport_check(rows, holdings):
    """Relecture des rangs sur le formulaire XML de même date, sans changer l'original."""
    records = []
    for row in rows:
        if row["form"] != "NPORT-P":
            continue
        acc, day = row["accessionNumber"], row["reportDate"]
        data = (RAW / (acc + ".txt")).read_bytes()
        validate_header(data, row)
        document = data.partition(b"<XML>")[2].partition(b"</XML>")[0]
        xml = etree.fromstring(
            document.strip(),
            parser=etree.XMLParser(resolve_entities=False, no_network=True),
        )
        if (
            xml.findtext(".//{*}repPdDate") != day
            or int(xml.findtext(".//{*}regCik")) != CIK
        ):
            raise ValueError(f"{acc} : état N-PORT incompatible")
        nport = sorted(
            xml.findall(".//{*}invstOrSec"),
            key=lambda x: -float(x.findtext("{*}valUSD")),
        )
        reported = [r for r in holdings if r["as_of"] == day]
        if len(reported) != 10 or len(nport) < 490:
            raise ValueError(f"{acc} : rapprochement impossible")
        for r, entry in zip(reported, nport[:10], strict=True):
            name = entry.findtext("{*}name")
            if _nport_name(name) != _nport_name(r["name"]):
                raise ValueError(f"{acc} : nom différent au même rang pour {name}")
            isin = entry.find(".//{*}isin").get("value")
            shares = float(entry.findtext("{*}balance"))
            amount = float(entry.findtext("{*}valUSD"))
            # Un prix implicite différent d'un centime signale une possible permutation de rang.
            diff = amount / shares - r["value_usd"] / r["shares"]
            if not (
                shares.is_integer()
                and abs(diff) < 0.01
                and entry.findtext("{*}units") == "NS"
            ):
                raise ValueError(f"{acc} : prix ou quantité incohérent pour {name}")
            if r["symbol"] in ("GOOG", "GOOGL"):
                expected = {"GOOG": "US02079K1079", "GOOGL": "US02079K3059"}
                if isin != expected[r["symbol"]]:
                    raise ValueError(f"{acc} : classe Alphabet incorrecte")
            records.append(
                {
                    "as_of": day,
                    "nport_filed": row["filingDate"],
                    "nport_accession": acc,
                    "rank": r["rank"],
                    "symbol": r["symbol"],
                    "nport_name": name,
                    "nport_isin": isin,
                    "nport_shares": int(shares),
                    "nport_value_usd": f"{amount:.2f}",
                    "relative_shares_gap": shares / r["shares"] - 1,
                    "unit_gap_usd": diff,
                    "source": f"{SEC}/{location(row)}",
                    "mirror": f"{MIRROR}/{location(row)}",
                    "sha256": hashlib.sha256(data).hexdigest(),
                }
            )
    if len(records) != 110 or len({r["as_of"] for r in records}) != 11:
        raise ValueError("Éditions N-PORT incomplètes")
    return records


def build(rows):
    holdings, manifest, annex = [], [], []
    originals = {}
    for item in rows:
        acc, filed, form = item["accessionNumber"], item["filingDate"], item["form"]
        if form == "NPORT-P":
            continue
        data = (RAW / (acc + ".txt")).read_bytes()
        accepted = validate_header(data, item)
        day, positions, total, count = parse(data, acc)
        if (
            acc != EARLIEST
            and day != item["reportDate"]
            and (acc, item["reportDate"], day)
            != (WRONG_PERIOD, "2013-09-30", "2014-09-30")
        ):
            raise ValueError(
                f"{acc} : vérifier la période du tableau et celle de l'en-tête"
            )
        if not day < filed <= "2024-12-31":
            raise ValueError(f"Chronologie invalide pour {acc}")
        values = [(r.name, r.shares, r.value) for r in positions]
        if form == "N-30D":
            if day in originals:
                raise ValueError(f"Deux originaux pour la même date {day}")
            originals[day] = values
        elif form == "N-30D/A":
            if values != originals.get(day):
                raise ValueError(f"L'amendement {acc} modifie les positions")
        elif acc != EARLIEST or day != "1994-12-31":
            raise ValueError(f"Formulaire inattendu {acc}")
        if any(positions[i].value == positions[i + 1].value for i in range(10)):
            raise ValueError(f"Égalité dans les dix premières lignes de {acc}")
        doc = item["primaryDocument"]
        source = (
            f"{SEC}/{acc.replace('-', '')}/{doc}" if doc else f"{SEC}/{location(item)}"
        )
        manifest.append(
            {
                "as_of": day,
                "filed": filed,
                "accession": acc,
                "form": form,
                "sec_report_date": item["reportDate"],
                "accepted_header_et": accepted,
                "raw_rows": count,
                "holdings": len(positions),
                "total_usd": total,
                "top10_usd": sum(p.value for p in positions[:10]),
                "tenth_usd": positions[9].value,
                "eleventh_usd": positions[10].value,
                "source": source,
                "mirror": f"{MIRROR}/{location(item)}",
                "sha256": hashlib.sha256(data).hexdigest(),
            }
        )
        if form == "N-30D/A":
            continue
        destination = annex if acc == EARLIEST else holdings
        seen = set()
        for rank, position in enumerate(positions[:10], 1):
            ticker = symbol(position.name, day)
            if ticker in seen:
                raise ValueError(f"Code ambigu pour {ticker} dans {acc}")
            seen.add(ticker)
            destination.append(
                {
                    "as_of": day,
                    "filed": filed,
                    "accession": acc,
                    "rank": rank,
                    "name": position.name,
                    "symbol": ticker,
                    "shares": position.shares,
                    "value_usd": position.value,
                    "weight": position.value / total,
                    "source": source,
                    "symbol_at_filing": symbol(position.name, filed),
                    "raw_line": position.line,
                }
            )
    expected = {"1995-12-31", "1996-12-31"} | {f"{y}-09-30" for y in range(1997, 2025)}
    expected |= {f"{y}-03-31" for y in range(2010, 2025)}
    if set(originals) != expected or len(manifest) != 48 or len(annex) != 10:
        raise ValueError("Éditions incomplètes")
    return {
        "holdings": holdings,
        "filings": manifest,
        "supplement_1994": annex,
        "nport_check": _nport_check(rows, holdings),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--download",
        action="store_true",
        help="Compléter le cache depuis le miroir public",
    )
    parser.add_argument(
        "--verify",
        action="store_true",
        help="Contrôler les CSV existants sans les modifier",
    )
    args = parser.parse_args()
    rows = filings()
    if args.download:
        download(rows)
    outputs = build(rows)
    if not args.verify:
        OUT.mkdir(exist_ok=True, parents=True)
    for key, records in outputs.items():
        path = OUT / (key + ".csv")
        payload = (
            pd.DataFrame(records)
            .to_csv(index=False, float_format="%.12f")
            .encode("utf-8")
        )
        if args.verify:
            if path.read_bytes() != payload:
                raise ValueError(f"Table différente de l'archive pour {path.name}")
        else:
            path.write_bytes(payload)
        print(f"{path.name} · {len(records)} lignes")


if __name__ == "__main__":
    main()
