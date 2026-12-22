"""Imprimer le comparatif de H56 à partir des comptes archivés, sans simulation."""

import csv
import hashlib
import json
from pathlib import Path
from string import Template

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
LAB = HERE / "lab_2026-11" / "rotation_apprise"
SRC = LAB / "results"
WINDOWS = ("2018-2024", "2025-01_2026-11")
KEYS = ("ridge", "base", "sp500", "inertia")


def read(name):
    path = SRC / name
    frozen = json.loads((SRC / "manifest.json").read_text())["outputs"]
    if hashlib.sha256(path.read_bytes()).hexdigest() != frozen[name]:
        raise ValueError(f"Archive modifiée {name}")
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def fmt(n, digits=0, signed=False):
    sign = "+" if signed and n > 0 else ""
    return sign + f"{n:,.{digits}f}".replace(",", " ").replace(".", ",").replace("-", "−")


def accounts(window):
    rows = [r for r in read("monthly.csv") if r["window"] == window]
    ends = {r["case"]: r for r in read("accounts.csv") if r["window"] == window}
    book = {}
    dates = [r["month"] for r in rows if r["case"] == "ridge"]
    assert len(dates) == (85 if window == WINDOWS[0] else 24)
    assert sorted(set(dates)) == dates
    for key in ("ridge", "base", "inertia"):
        levels = [r for r in rows if r["case"] == key]
        assert [r["month"] for r in levels] == dates
        book[key] = [float(r["net"]) for r in levels]
        index = [float(r["benchmark"]) for r in levels]
        assert book.setdefault("sp500", index) == index
        assert book[key][0] == index[0] == 10000
        assert book[key][-1] == float(ends[key]["net"])
        assert index[-1] == float(ends[key]["benchmark"])
    return book


def chart(book):
    """Les deux axes couvrent des durées et des amplitudes différentes."""
    n = len(book["ridge"]) - 1
    early = n == 84
    ticks = range(0, 60001, 15000) if early else range(8000, 14001, 1000)
    years = [(12 * i, str(2018 + i)) for i in range(7)] if early else [(0, "2025"), (12, "2026")]
    left, right, top, bottom = 49, 460, 12, 161

    def x(i):
        return left + (right - left) * i / n

    def y(v):
        assert ticks[0] <= v <= ticks[-1]
        return bottom - (v - ticks[0]) * (bottom - top) / (ticks[-1] - ticks[0])

    svg = ['<svg viewBox="0 0 468 186" role="img" aria-label="Capital mensuel en dollars">']
    for v in ticks:
        svg.append(
            f'<path d="M{left},{y(v)} H{right}" stroke="#dce2ed"/>'
            f'<text x="{left-8}" y="{y(v)+4}" text-anchor="end">{fmt(v)}</text>'
        )
    for i, label in years:
        span = min(12, n - i)
        svg.append(
            f'<path d="M{x(i)} {top} V{bottom}" stroke="#e6ebf3"/>'
            f'<text x="{x(i + span / 2)}" y="180" text-anchor="middle">{label}</text>'
        )
    for k in ("base", "sp500", "ridge"):
        points = " ".join(f"{x(i):.2f},{y(v):.2f}" for i, v in enumerate(book[k]))
        svg.append(
            f'<g class="{k}"><polyline points="{points}"/>'
            f'<circle cx="{right}" cy="{y(book[k][-1])}" r="3.6"/></g>'
        )
    return "".join(svg) + "</svg>"


def render():
    a, b = map(accounts, WINDOWS)
    assert b["inertia"] == b["ridge"]
    data = {"early": chart(a), "late": chart(b)}
    for k in KEYS:
        for i, book in enumerate((a, b)):
            final = book[k][-1]
            data[f"{k}{i}"] = (
                f'<td>{fmt(final, 2)} $</td><td>{fmt((final/10000-1)*100, 2, True)} %</td>'
            )
    for i, book in enumerate((a, b)):
        data[f"gap{i}"] = fmt(book["ridge"][-1] - book["base"][-1], 2)
    return Template((HERE / "brief_h56.html").read_text()).substitute(data)


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(offline=True)
        page.emulate_media(media="print")
        page.set_content(render())
        page.evaluate("document.fonts.ready")
        page.evaluate("""() => {
            const box = document.querySelector("article").getBoundingClientRect();
            const bottom = document.querySelector("footer").getBoundingClientRect().top;
            if (document.querySelector("main").getBoundingClientRect().bottom + 8 > bottom)
                throw Error("Le texte déborde sur le pied de page");
            if (Array.from(document.querySelectorAll("article *")).some(e =>
                e.getBoundingClientRect().right > box.right + 1)) throw Error("Largeur de page");
        }""")
        page.pdf(
            path=LAB / "H56.pdf",
            prefer_css_page_size=True,
            print_background=True,
            tagged=True,
        )
        browser.close()
    print(LAB / "H56.pdf")
