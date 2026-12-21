"""Synthèse imprimable. Python 3, Playwright et Chromium. Lit les seules sorties publiées."""

import base64
import csv
from html import escape
from pathlib import Path

from playwright.sync_api import sync_playwright

LAB = Path(__file__).resolve().parent / "lab_2026-11"
OUTPUT = LAB / "SYNTHESE_PASSIVE.pdf"
CSS = """
@page{size:A4;margin:0}
*{box-sizing:border-box;print-color-adjust:exact;-webkit-print-color-adjust:exact}
body{margin:0;color:#153542;font:14.2px/1.415 'Liberation Sans',sans-serif;font-variant-numeric:tabular-nums}
article{width:210mm;height:296.8mm;border-top:8px solid #00675e;padding:34px 49px 32px;break-after:page;position:relative}
article:last-of-type{break-after:auto}
header,footer{display:flex;align-items:center;justify-content:space-between}
header,.over{font-size:11.5px;letter-spacing:1.55px;font-weight:700;color:#00675e;text-transform:uppercase}
header span+span{color:#5d737d;letter-spacing:1.1px}
footer{position:absolute;bottom:31px;left:49px;right:49px;border-top:1px solid #b5c7c9;padding-top:10px;font-size:12px;color:#4f6770}
h1{font:normal 40px/1.08 'Liberation Serif',serif;letter-spacing:-.7px;margin:22px 0 13px}
h1.cover{font-size:46px;line-height:1.02}
h2{font-size:19.2px;letter-spacing:-.2px;line-height:1.2;margin:20px 0 8px}
p{margin:7px 0 10px}
.lead{font-size:16.5px;line-height:1.37;margin:0 0 15px}
table{width:100%;border-collapse:collapse;font-size:14px;line-height:1.3}
td,th{padding:8px 8px;text-align:right;border-bottom:1px solid #d5e0e1}
td:first-child,th:first-child{text-align:left}
th{font-size:12.4px;color:#48616b;background:#eff4f3}
.highlight{font-weight:bold;background:#e4f2ee;color:#005c53}
.call{background:#e8f4f0;border-left:3px solid #00675e;padding:13px 15px;margin-top:14px}
.alert{border-left-color:#a44c22;background:#fbf0e7}
.note{font-size:12.4px;line-height:1.4;color:#516872}
.stats{display:grid;grid-template-columns:repeat(3,1fr);margin:15px 0}
.stats div+div{padding-left:17px;border-left:1px solid #c7d7d9}
.stats b{display:block;color:#00675e;font-size:28px;line-height:1.1}
.stats span{display:block;color:#415c65;font-size:13px;margin:4px 10px 0 0}
.two{display:grid;grid-template-columns:1fr 1fr;gap:25px}
.two h2{margin-top:13px}
.two p{margin-bottom:5px;font-size:14.1px}
.graph{width:100%;display:block;margin:12px auto 0}
table.compact td{font-size:13.2px;padding:6px 6px}table.compact th{padding:8px 6px}table.compact tr>*{white-space:nowrap}
table.left tr>*:nth-child(2){text-align:left}
a{color:#00675e;text-decoration:underline}
ol{padding-left:21px;margin:9px auto}
li{padding-left:3px;margin:5px 0}
.caption{margin:8px 0;font-size:13px;color:#4b606a}
"""
NAMES = [
    "Tendance régulière et sommet annuel",
    "Tendance et réactions aux dépôts SEC",
    "Gagnants et sociétés rentables bon marché",
    "Pondérations par régression adaptative",
    "Nasdaq et secteurs défensifs",
    "Rotation Dow Jones et Nasdaq",
    "Trois styles en fonds cotés",
    "Transfert sectoriel avant la bulle Internet",
    "Classement strict des membres du S&P",
    "Conservation élargie des gagnants",
    "Trois critères dans 18 pays",
    "Transfert à 16 autres pays",
    "Sélection américaine sur dossiers SEC",
    "États-Unis avant 1991",
]
PERIODS = (
    ["2018–2024"] * 2
    + ["1991–2024"] * 2
    + ["2000–2024"] * 2
    + [
        "2018–2024",
        "1928–1998",
        "1971–2015",
        "1971–2015",
        "1991–2024",
        "2005–2024",
        "2018–2024",
        "1951–1990",
    ]
)
STATUS = {
    "echec": "Échec",
    "nulle": "Non concluant",
    "reussie": "Réussite¹",
    "lancee": "En observation",
}


def read(path):
    with (LAB / path).open() as stream:
        return list(csv.DictReader(stream))


def money(v):
    return f"{float(v):,.0f}".replace(",", " ")


def frame(page, category, body):
    return f"""<article><header><span>Laboratoire ASI &nbsp; / &nbsp; {category}</span><span>21 décembre 2026</span></header>
    <main>{body}</main>
    <footer><span>Études boursières &nbsp; · &nbsp; Simulations historiques, hors fiscalité</span><strong>{page} / 4</strong></footer></article>"""


def table(head, rows, marked=(), styles=""):
    def cells(values, tag):
        return "".join(f"<{tag}>{escape(x)}</{tag}>" for x in values)

    data = "".join(
        '<tr class="'
        + ("highlight" if i in marked else "")
        + '">'
        + cells(row, "td")
        + "</tr>"
        for i, row in enumerate(rows)
    )
    return f'<table class="{styles}"><thead><tr>{cells(head, "th")}</tr></thead><tbody>{data}</tbody></table>'


def pages():
    info = {
        (r["study"], r["window"], r["rule"]): r["final"]
        for r in read("passive_indices/summary.csv")
    }
    comparison = table(
        ["10 000 USD au départ", "18 pays · 1991–2024", "16 pays · 2005–2024"],
        [
            [label, *[money(info[rule, "full", key]) for rule in ("H42", "H43")]]
            for label, key in [
                ("Trois critères, rééquilibrage mensuel", "selection"),
                ("Marchés locaux conservés", "market"),
                ("Panier neutre conservé", "neutral"),
                ("Mêmes groupes sans rééquilibrage", "hold"),
                ("Tous pays développés, États-Unis inclus", "developed"),
                ("S&P 500 avec dividendes", "SP500TR"),
            ]
        ],
        (0,),
    )
    graph = base64.b64encode((LAB / "style_checks/pays.png").read_bytes()).decode()
    cover = frame(
        1,
        "Résultat principal",
        f"""
    <h1 class="cover">Peut-on battre<br>l’achat-conservation&#8239;?</h1>
    <p class="lead">Oui, face aux marchés locaux de deux études internationales. La même sélection reste derrière le S&amp;P 500 sur ces deux périodes, et sa mise en œuvre sur actions américaines échoue entre 2018 et 2024.</p>
    <div class="stats"><div><b>34 sur 34</b><span>pays devant leur marché parmi les historiques continus</span></div><div><b>25 sur 34</b><span>pays encore devant avec un départ en 2017</span></div><div><b>−60,8 %</b><span>perte maximale depuis un sommet de fin de mois, sur 18 pays</span></div></div>
    <h2>La règle qui a passé les deux tests historiques</h2>
    <p>Retenir les groupes supérieurs de trois classements par pays. Les seuils des tiers sont fixés hors microcapitalisations, puis appliqués à tous les titres.</p>
    <ol><li><b>50 % sur les gagnants récents.</b> Mesurer la performance des onze mois précédant le dernier mois.</li><li><b>25 % sur les entreprises rentables.</b> Diviser le résultat avant impôts et amortissements, intérêts déduits, par les capitaux propres ajustés.</li><li><b>25 % sur les titres bon marché.</b> Rechercher des capitaux propres élevés au regard du prix en Bourse.</li></ol>
    <p>Répartir le capital également entre pays au départ. Rétablir ces trois proportions chaque mois dans chaque pays. Laisser évoluer le poids des pays.</p>
    <h2>La règle gagne 10,75 % et 9,62 % par an, frais déduits</h2>
    {comparison}
    <p class="caption">Soldes en USD. Marchés locaux pondérés par capitalisation, à 8,24 % et 7,50 % par an. Le panier neutre achète tous les tiers. Frais de 0,10 % par achat ou vente et de 0,50 % à 1 % par an selon le groupe. Marchés locaux sans frais internes et indices externes sans courtage.</p>
    <div class="call"><b>Les gagnants apportent près des deux tiers de l’avance annuelle moyenne avant frais spécifiques.</b> Les groupes conservés finissent devant la règle. Leurs titres changent. Le choix des séries complètes après coup retient 18 pays sur 22 et 16 sur 44.</div>
    """,
    )
    geography = frame(
        2,
        "Épreuve géographique",
        f"""
    <h1>Que reste-t-il du gain depuis 2017&#8239;?</h1>
    <p class="lead">Sur les huit dernières années étudiées, la règle garde une avance dans 12 des 18 premiers pays et 13 des 16 suivants. Elle passe derrière le marché en France, en Allemagne et au Japon, entre autres.</p>
    <img class="graph" src="data:image/png;base64,{graph}">
    <div class="two"><div><h2>Deux tests sur le pays moyen</h2>
    <p>La croissance logarithmique annuelle dépasse celle du marché local de 2,18 points en moyenne dans le premier groupe et 1,94 point dans le second. Avec les corrections prévues, les valeurs p sont de 0,0066 et 0,00026. Les pays ne sont pas traités comme indépendants.</p></div>
    <div><h2>Les coûts peuvent réduire la marge</h2>
    <p>Un scénario plus sévère double les coûts de la sélection et supprime ceux des témoins. Les deux portefeuilles internationaux finissent encore devant leurs deux références, mais seules 23 des 34 comparaisons nationales restent favorables.</p></div></div>
    <h2>Cinq ans à partir de chaque mois possible</h2>
    <p>Les portefeuilles devancent leurs références locales pour <b>316 départs sur 349</b> et <b>181 sur 181</b>. Face au S&amp;P 500, ils ne gagnent que 124 et 51 fois. Deux périodes voisines ont 59 mois en commun. Ces résultats ne sont donc pas indépendants.</p>
    <div class="call alert"><b>Ces paniers restent théoriques.</b> Le fournisseur exige que le rendement du mois suivant soit renseigné avant de classer les titres. Cela peut modifier la sélection. Les études partagent la source et vingt années. Rien ne garantit que ces gains étaient réalisables en Bourse.</div>
    """,
    )

    accounts = {
        (r["study"], r["region"], r["account"]): r
        for r in read("change_eur/capitaux.csv")
    }

    def row(study, account, label):
        r = accounts[study, "us", account]
        return [label, money(r["usd_10000"]), money(r["eur_0bp"])]

    practical = table(
        ["Compte américain · 2018–2024", "Départ 10 000 $", "Départ 10 000 €"],
        [
            row("H44", "H44", "Trois critères appliqués chaque mois · H44"),
            row("H44", "initial", "Les 168 actions admissibles du départ conservées"),
            row("H44", "SPY", "SPY conservé · S&P 500"),
            row(
                "H44", "mix_held", "La sélection initiale des trois critères conservée"
            ),
            row("H44", "QQQ", "QQQ conservé · Nasdaq-100"),
        ],
        (0,),
    )
    study = frame(
        3,
        "Mise en œuvre américaine",
        f"""
    <h1>Que donnent les ordres simulés&#8239;?</h1>
    <p class="lead">Avec les cours du projet et les rapports annuels déjà publiés, la règle manque ses deux objectifs. Sur sept ans, elle termine 1 988 USD derrière le panier initial et 2 682 USD derrière le fonds SPY.</p>
    {practical}
    <p class="caption">Deux capitaux de départ distincts. Pour les euros, les taux de référence de la BCE passent de 1,2065 à 1,0389 dollar par euro. Le change augmente chaque solde de 16,13 % sans frais de conversion.</p>
    <h2>Pourquoi la transposition est difficile</h2>
    <p>H44 sélectionne en moyenne 150 titres par mois. Les ordres sont simulés à l’ouverture suivante, avec frais et fractions d’actions. Sans fractions, le capital final tombe à 13 133 USD. Le pays, la période, les titres et les pondérations diffèrent des portefeuilles internationaux. Le test ne permet pas d’isoler une cause unique.</p>
    <p>Une autre approximation utilise trois fonds américains axés sur les gagnants, la qualité et les prix bas. Rééquilibrer chaque mois donne 20 572 USD, conserver les fonds donne 20 601 USD. Les deux restent derrière SPY dans cette étude, à 24 438 USD.</p>
    <h2>Deux gains qui méritent une vérification</h2>
    <div class="two">
      <div><p><b>Les dix actions en tendance.</b> Parmi les 50 émetteurs liquides, retenir chaque mois les dix meilleures progressions rapportées à leurs fluctuations sur 125 séances donne <b>47 663 USD</b> contre 32 772 USD pour les 50 actions du départ. Nvidia, Tesla et Zoom expliquent 65,9 % de l’avance sur SPY. Ce témoin exploratoire n’a pas été validé.</p></div>
      <div><p><b>Le filtre Nasdaq.</b> Sortir de QQQ quand sa tendance est négative et que les secteurs défensifs le dépassent donne <b>41 309 USD</b> contre 34 637 USD pour QQQ sur sept ans. Sur 2000–2024, le filtre ne gagne que dans 55 des 241 fenêtres de cinq ans. La protection pendant l’éclatement de la bulle Internet pèse lourd.</p></div>
    </div>
    <div class="call"><b>Et sur une période ancienne&#8239;?</b> De 1951 à 1990, les trois critères théoriques américains transforment 10 000 USD en 2 674 223 USD, contre 812 833 USD pour le S&amp;P historique. Conserver les trois groupes donne 2 795 712 USD. Le test corrigé reste non concluant (p = 0,131). Le S&amp;P 500 moderne date de 1957.</div>
    <p class="note">Les prix d’exécution, les frais et les séries de dividendes diffèrent selon l’étude. Les montants des fonds de référence ne sont donc pas strictement identiques.</p>
    """,
    )
    registry = {r["id"]: r["statut"] for r in read("registre_hypotheses.csv")}
    tests = read("sensibilite_quatorze.csv")

    def probability(value):
        return f"{float(value):.5f}".rstrip("0").rstrip(".").replace(".", ",")

    if [t["id"] for t in tests] != [f"H{i}" for i in range(32, 46)]:
        raise ValueError("Identifiants ou ordre des études")
    grid = table(
        ["ID", "Hypothèse", "Période", "p brute", "Holm 14", "Verdict"],
        [
            [
                t["id"],
                name,
                period,
                probability(t["p_joint"]),
                probability(t["holm14"]),
                STATUS[registry[t["id"]]],
            ]
            for name, period, t in zip(NAMES, PERIODS, tests, strict=True)
        ],
        (10, 11),
        "compact left",
    )
    methods = frame(
        4,
        "Méthode et contrôles",
        f"""
    <h1>Quatorze hypothèses examinées</h1>
    <p class="lead">Une même règle réussit deux tests historiques. Dans les douze autres études, cinq règles manquent leur objectif financier et sept restent non concluantes.</p>
    {grid}
    <p class="caption">¹ Réussite face aux deux références locales dans les séries académiques. Les années et les fournisseurs se recoupent. Les deux réussites correspondent à une seule règle.</p>
    <h2>Comment lire les tests</h2>
    <p>La valeur p mesure à quel point un tel écart serait inhabituel si la règle n’avait aucun avantage, dans le modèle statistique retenu. Quand plusieurs références sont exigées, la plus grande valeur p décide. Les résultats se lisent avec un seuil de 5 % et les conditions financières propres à chaque protocole.</p>
    <p>La colonne « Holm 14 » applique après coup une correction commune aux quatorze tests. Les verdicts suivent les règles fixées avant chaque calcul. H42 et H43 évaluent l’écart de croissance moyen entre pays, en gardant les mois alignés. Leur test ne porte ni sur le S&amp;P 500 ni sur le bénéfice des arbitrages mensuels.</p>
    <div class="call alert"><b>La suite décisive.</b> Il faudrait disposer de titres internationaux, y compris les sociétés disparues, de bilans horodatés et de prix d’exécution observables. Une évaluation sur des dates encore inconnues permettrait de vérifier le résultat sans corriger la règle après coup.</div>
    <p class="note">Sources principales · <a href="https://jkpfactors.com/data">Jensen, Kelly et Pedersen</a> (<a href="https://creativecommons.org/licenses/by-nc/4.0/">CC BY-NC 4.0</a>), <a href="https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html">Kenneth French</a>, <a href="https://pages.stern.nyu.edu/~adamodar/New_Home_Page/datafile/histretSP.html">Damodaran</a>, <a href="https://www.spglobal.com/spdji/en/documents/performance-reports/dashboard-us-2024-12.pdf">S&amp;P Dow Jones Indices</a>, cours et enchères Alpaca, rapports SEC, fournisseurs de fonds et BCE. Les protocoles, limites et données dérivées sont indexés dans COMPARAISON_PASSIVE.md.</p>
    """,
    )
    return [cover, geography, study, methods]


def main():
    content = (
        '<!doctype html><html lang="fr"><meta charset="utf-8"><title>Peut-on battre l’achat-conservation ? · Laboratoire ASI</title><style>'
        + CSS
        + "</style><body>"
        + "".join(pages())
        + "</body></html>"
    )
    with sync_playwright() as pw, pw.chromium.launch(headless=True) as browser:
        page = browser.new_page(offline=True)
        page.emulate_media(media="print")
        page.set_content(content)
        page.evaluate("document.fonts.ready")
        margins = page.locator("article").evaluate_all("""items=>items.map(article=>[
            article.querySelector('footer').getBoundingClientRect().top-article.querySelector('main').getBoundingClientRect().bottom,
            article.clientWidth-article.scrollWidth
        ])""")
        print(
            "Marges en pixels avant le pied de page et débordements horizontaux",
            margins,
        )
        if len(margins) != 4 or any(
            bottom < 8 or right < 0 for bottom, right in margins
        ):
            raise ValueError("Vérifier la mise en page")
        page.pdf(
            path=str(OUTPUT),
            prefer_css_page_size=True,
            print_background=True,
            tagged=True,
            outline=True,
        )


if __name__ == "__main__":
    main()
