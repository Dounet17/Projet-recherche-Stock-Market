"""Note imprimable du contrôle de décembre. Lire le catalogue, sans données brutes."""

import math
import sqlite3
from contextlib import closing
from pathlib import Path
from string import Template

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
DATABASE = HERE.parent / "web/hypotheses.sqlite"
OUT = HERE / "lab_2026-11/controle_2026-12-21/BILAN.pdf"


def fmt(x, digits=0):
    return f"{x:,.{digits}f}".replace(",", " ").replace(".", ",").replace("-", "−")


def signed(x, digits=0):
    return ("+" if x > 0 else "") + fmt(x, digits)


def curve(books):
    """Séries mensuelles en dollars, échelle linéaire commune depuis zéro."""
    view = [
        '<svg viewBox="0 0 684 218" xmlns="http://www.w3.org/2000/svg" aria-label="Capital de fin de mois en dollars">'
    ]
    left, right = 48, 666

    def x(i):
        return left + (right - left) * i / 84

    def y(v):
        return 192 - 178 * v / 60000

    for v in range(0, 60001, 10000):
        view.append(
            f'<path d="M{left} {y(v)} H{right}" stroke="#d9e3e1" stroke-width="1"/><text x="40" y="{y(v) + 4}" text-anchor="end">{fmt(v)}</text>'
        )
    for i in range(0, 85, 12):
        view.append(f'<path d="M{x(i)} 14 V192" stroke="#e1e9e7" stroke-width=".8"/>')
        if i:
            view.append(
                f'<text x="{x(i - 6)}" y="210" text-anchor="middle">{2017 + i // 12}</text>'
            )
    for levels, color, width, dash in books:
        if (
            len(levels) != 85
            or not math.isclose(levels[0], 10000)
            or min(levels) < 0
            or max(levels) > 60000
        ):
            raise ValueError("Échelle ou tracé hors période")
        path = " ".join(f"{x(i):.2f},{y(v):.2f}" for i, v in enumerate(levels))
        view.append(
            f'<polyline points="{path}" stroke="{color}" stroke-width="{width}" stroke-dasharray="{dash}" fill="none" stroke-linecap="round" stroke-linejoin="round"/><circle cx="{right}" cy="{y(levels[-1])}" r="3" fill="{color}"/>'
        )
    return "".join(view) + "</svg>"


def account(db, code, start, end):
    rows = db.execute(
        "SELECT * FROM comparaison WHERE serie=? AND debut=? AND fin=?",
        (code, f"{start}-01", f"{end}-12"),
    ).fetchall()
    if len(rows) != 1:
        raise ValueError((code, start, end))
    return rows[0]


def data(db):
    n = db.execute("SELECT count(*) FROM hypothese").fetchone()[0]
    successes = db.execute(
        "SELECT hypothese_id FROM comparaison WHERE test_reussi ORDER BY hypothese_id"
    ).fetchall()
    if (
        n != 53
        or [h[0] for h in successes] != ["H42", "H43", "H53"]
        or db.execute("SELECT 1 FROM hypothese WHERE verdict='confirmee'").fetchone()
    ):
        raise ValueError("Réexaminer les conclusions de la note datée")
    books = {}
    series = {}
    for name in ("base", "delay", "spy"):
        b = account(db, "h51-" + name, 2018, 2024)
        books[name] = b
        series[name] = [
            r[0]
            for r in db.execute(
                "SELECT capital FROM solde WHERE compte_id=? ORDER BY mois",
                (b["compte_id"],),
            )
        ]
    idx = [
        r[0]
        for r in db.execute(
            "SELECT niveau FROM indice WHERE nom='monthly' AND mois BETWEEN '2017-12' AND '2024-12' ORDER BY mois"
        )
    ]
    idx = [r * 10000 / idx[0] for r in idx]
    b = books["delay"]
    if not math.isclose(idx[-1], b["sp500"]):
        raise ValueError("Indice incohérent")
    values = {
        "courbe": curve(
            [
                (idx, "#182f3e", 2.3, "6 4"),
                (series["base"], "#8561ab", 2, "none"),
                (series["delay"], "#067963", 2.8, "none"),
            ]
        ),
        "solde": fmt(b["final"], 2),
        "gain": fmt(b["benefice"], 2),
        "ecart": signed(b["avance"], 2),
        "avancebase": signed(b["final"] - books["base"]["final"], 2),
        "ratio": fmt(b["final"] / b["sp500"], 2),
        "indice": fmt(b["sp500"], 2),
        "centrale": fmt(books["base"]["final"], 2),
        "spy": fmt(books["spy"]["final"], 2),
        "recul": fmt(b["baisse_max_pct"], 2),
    }
    key = b["compte_id"]
    for row in db.execute(
        "SELECT * FROM comparaison_passive WHERE compte_id=?", (key,)
    ):
        values[row["reference"] + "_ans"] = row["annees"]
        values[row["reference"] + "_suite"] = row["suite"]
    for row in db.execute(
        "SELECT * FROM comparaison_passive_bloc WHERE compte_id=? AND bloc_mois=6",
        (key,),
    ):
        values[row["reference"] + "_p"] = fmt((row["p_min"] + row["p_max"]) / 2, 3)
    nvda = db.execute(
        "SELECT contribution_usd FROM attribution WHERE compte_id=? AND poste='NVDA'",
        (key,),
    ).fetchone()[0]
    values["nvidia"] = fmt(nvda, 2)
    values["part"] = fmt(100 * nvda / b["avance"], 1)
    values["table"] = ""
    for name, code, start, end in [
        ("H42 · 18 pays", "international", 1991, 2024),
        ("H43 · 16 autres pays", "international-16", 2005, 2024),
        ("H53 · 20 actions américaines", "h53-early-base", 1972, 1996),
        ("H55 · départ de 1997", "h55-base", 1997, 2024),
        ("H55 · départ de 2018", "h55-base", 2018, 2024),
    ]:
        item = account(db, code, start, end)
        style = "good" if item["avance"] > 0 else "bad"
        values["table"] += (
            f'<tr><td>{name}</td><td>{start}–{end}</td><td>{fmt(item["final"], 2)}</td><td>{fmt(item["sp500"], 2)}</td><td class="{style}">{signed(item["avance"], 2)}</td></tr>'
        )
    count = db.execute("""SELECT count(*),sum(final>sp500),sum(p_seule<.05),sum(p_maximum<.05),count(distinct hypothese_id)
                        FROM diagnostic JOIN comparaison USING(compte_id) WHERE reference='sp500' AND bloc_mois=6""").fetchone()
    if tuple(count) != (528, 270, 44, 0, 33):
        raise ValueError("Diagnostic différent")
    long = account(db, "h55-base", 1972, 2024)
    old = db.execute(
        "SELECT avance FROM segment_rotation WHERE compte_id=? AND fin=1996",
        (long["compte_id"],),
    ).fetchone()[0]
    values["part_long"] = fmt(100 * old / long["avance"], 2)
    return values


def main():
    with closing(sqlite3.connect(DATABASE.as_uri() + "?mode=ro", uri=True)) as db:
        db.row_factory = sqlite3.Row
        html = Template((HERE / "audit_brief.html").read_text()).substitute(data(db))
    with sync_playwright() as pw, pw.chromium.launch(headless=True) as browser:
        page = browser.new_page(locale="fr-FR", offline=True)
        page.emulate_media(media="print")
        page.set_content(html)
        page.evaluate("document.fonts.ready")
        sizes = page.eval_on_selector_all(
            "article",
            "s=>s.map(p=>[p.scrollWidth-p.clientWidth,p.scrollHeight-p.clientHeight,p.querySelector('footer').getBoundingClientRect().top-p.querySelector('main').getBoundingClientRect().bottom])",
        )
        if len(sizes) != 2 or any(w > 1 or h > 1 or gap < 8 for w, h, gap in sizes):
            raise ValueError(f"Vérifier la composition des pages {sizes}")
        binary = page.pdf(print_background=True, prefer_css_page_size=True, tagged=True)
        OUT.write_bytes(binary)
        print(OUT, len(binary), sizes)


if __name__ == "__main__":
    main()
