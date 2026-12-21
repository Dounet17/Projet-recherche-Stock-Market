# Examiner les études hors ligne

Ouvrir directement [le catalogue](catalogue.html) ou [le comparateur](toutes_hypotheses.html). Les graphiques, filtres et données fonctionnent sans serveur. Pour naviguer entre les deux pages, les garder dans le même dossier. Les rapports locaux requièrent aussi le répertoire `reports/`. Les liens vers un dépôt SEC ou une annonce d’émetteur nécessitent une connexion.

[Bilan imprimable en deux pages](../reports/lab_2026-11/controle_2026-12-21/BILAN.pdf) · [Comment vérifier une règle existante](../reports/lab_2026-11/controle_2026-12-21/VALIDATION.md)

## Commencer par une question

- [Que savait-on avant un ordre de H51 ?](toutes_hypotheses.html?compte=h51-delay&debut=2018-01&fin=2024-12&journal=H51&scenario=delay&mois=2018-01&lecture=1#publications) « Lire pas à pas » masque la suite de chaque décision. Avancer de la publication à la sélection, puis au budget et à l’exécution. Ce mode utilise l’archive locale et reste rétrospectif. Le journal relie la date de composition de SPY, le dépôt public, le classement, la préparation, le prix d’enchère et le règlement estimé. Les décisions et les ordres sont exportables séparément.
- [D’où viennent les 46 408,91 $ de H51 décalée ?](catalogue.html#H51/h51-delay/verifications) Les contributions par poste et par année expliquent le même écart de 21 639,27 $ sur l’indice. La partie trésorerie sépare espèces, dividendes et ventes à recevoir. La règle centrale de H51 finit à 41 172,18 $. Dans la comparaison passive, basculer de l’indice au fonds SPY. Les 20 000 parcours tirés au hasard dans les listes mensuelles sont rattachés au compte central.
- [Que change une sortie sans cours dans H53 ?](catalogue.html#H53/verifications) Le bouton de perte intégrale ouvre le compte archivé. Le tableau précise quelles références changent le signe de l’avance. Les trois longueurs de bloc ne donnent pas la même conclusion.
- [La règle continue-t-elle de gagner après 1996 ?](catalogue.html#H55/h55-base/1997-01/2024-12/verifications) Changer la fenêtre pour examiner aussi les 53 ans, les 21 premières années à partir de 1997 et le départ de 2018. La contribution par période conserve les positions entre deux tranches. Le départ de 2018 repart en espèces.
- [Comment lire un modèle sans portefeuille ?](catalogue.html#H26) Les indicateurs conservent leur unité. La fiche de [H09](catalogue.html#H09) sépare les deux périodes d’événements.

## Ce que contient le catalogue

La base [hypotheses.sqlite](hypotheses.sqlite) relie les **53 études** du registre à 681 séries ou soldes et 2 118 comptes datés. H30 et H31 sont réservés. Au total, 47 études ont des trajectoires, H10 des soldes seuls et cinq des résultats en d’autres unités. On peut rechercher par code, idée ou réserve, filtrer par verdict, famille, format, antériorité du protocole ou contrôle disponible. Le bouton « CSV ↓ » exporte les études visibles avec chaque constat et sa limite. L’export des années concerne le seul compte choisi. Les 419 comptes des premières études distinguent les reconstitutions à partir des mouvements des 20 trajectoires de H03 dont les prévisions manquent. Le lecteur Python et les requêtes SQL se trouvent dans [l’interface des hypothèses](../reports/lab_2026-11/INTERFACE_HYPOTHESES.md).

Les verdicts restent ceux des tests prévus. **Aucune étude n’a franchi une validation indépendante contre le S&P 500.** Une relecture des mouvements peut retrouver au centime le résultat d’une hypothèse en échec. La section Vérifications distingue ce calcul, les informations disponibles à l’époque, les réserves et la mesure d’incertitude quand elle existe. Les [contrôles du 21 décembre 2026](../reports/lab_2026-11/controle_2026-12-21/RESULTATS.md) portent sur des résultats déjà connus.

## Comparer sur une même période

- [Toutes les hypothèses](toutes_hypotheses.html) inclut les essais exploratoires. Le filtre de validation concerne le graphique, le classement, le registre et l’export CSV. Les effectifs du menu portent sur les 53 études toutes dates confondues.
- [Réussites historiques](toutes_hypotheses.html?validation=historique) garde les règles jugées de H42, H43 et H53. Les deux premières ont battu leurs références locales et ont perdu face au S&P 500. [H53 sur sa période de test](toutes_hypotheses.html?validation=historique&debut=1972-01&fin=1996-12) bat le S&P 500 sur 1972–1996.
- [Sept actions avec listes datées](toutes_hypotheses.html?vue=rotation&datees=1) écarte les sept titres rétrospectifs de H03 et leur conservation dans H46. La [section des 60 000 listes aléatoires](toutes_hypotheses.html#rotation) explique le contrôle.
- [H42 aux États-Unis et dans 18 pays](toutes_hypotheses.html?debut=1991-01&fin=2024-12&vue=usa) compare les applications de la même règle.
- « Départ du compte » indique une origine archivée. « Base ajustée » ramène la valeur d’un compte déjà ouvert à 10 000 $ et conserve ses positions. « Déjà exposé » signale six trajectoires de nuit qui traversent le passage de 2017 à 2018. Un point isolé indique un solde sans trajectoire. Les 528 comptes du [diagnostic commun](../reports/lab_2026-11/controle_2026-12-21/selection/RESULTATS.md) sont un sous-ensemble des résultats affichables.

La référence mensuelle est le [S&P 500 Total Return](../reports/lab_2026-11/passive_indices/METHODE.md) depuis 1991. Pour les départs antérieurs, le graphe lit les fins d’année. Il emploie la série avec dividendes de Damodaran pour les fenêtres terminées en 2015 ou avant. Les fenêtres plus longues enchaînent cette série jusqu’en 1996 et l’indice de rendement total depuis 1997. Une fiche précise quand l’étude avait employé une autre référence sur les mêmes dates. La [relecture des indices](../reports/lab_2026-11/controle_2026-12-21/indice/RAPPORT.md) détaille les écarts. La convention des 10 000 $ concerne ce catalogue.

## Reconstruire sans simuler

Depuis la racine, la première commande reconstruit uniquement la base SQLite et le catalogue à partir du comparateur versionné, du registre et des tables de lecture. La seconde régénère les deux pages et la base à partir des archives locales, dont certaines ne sont pas distribuées. Chacune peut être exécutée seule.

```bash
venv/bin/python -IB reports/build_catalogue.py --depuis-export
venv/bin/python -IB reports/build_overview.py
```

Vérifier les données et le parcours de consultation. Les deux dernières commandes utilisent le Python disposant de Playwright et de Chromium.

```bash
venv/bin/python -IB tests/test_catalogue.py
venv/bin/python -IB tests/test_overview.py
venv/bin/python -IB tests/test_overview_native.py
python3 tests/test_catalogue_browser.py
python3 tests/test_overview_browser.py
```

Le parcours complet avec Chromium, Firefox et WebKit s’exécute avec `python3 tests/browser_matrix.py`, ou un moteur seul avec `--moteur firefox`. Les exécutables installés par Playwright sont utilisés par défaut. Les variables `PLAYWRIGHT_CHROMIUM_EXECUTABLE`, `PLAYWRIGHT_FIREFOX_EXECUTABLE` et `PLAYWRIGHT_WEBKIT_EXECUTABLE` permettent de les préciser. Les navigateurs ouvrent uniquement les pages locales et bloquent les requêtes HTTP et HTTPS.

Les [gabarits du catalogue](../reports/catalogue_template.html) et du [comparateur](../reports/overview_template.html) contiennent l’interface. Les sorties générées dans `web/` sont remplaçables. L’ouverture des deux pages ne lance aucune hypothèse.

## Première interface

Première version de l'interface : une page sans étape de compilation, qui présente les résultats déjà calculés.

```bash
venv/bin/python reports/build_web_data.py   # environ 1 minute, écrit web/site_data.js
```

Le script ne lance aucun test de stratégie et s'arrête si une courbe ne retombe pas sur le capital du journal. Rien n'y est lu après le 31/12/2024, sauf les chiffres de la validation 2025-2026 déjà publiés, recopiés à la main.

`index.html` suit le format des artefacts : il ne contient ni `<!doctype>`, ni `<html>`, ni `<body>`, ajoutés à la publication. Le choix du cadre pour le site définitif reste à faire.

Orbes de chargement : `thinking-orbs` 0.3.2 (licence MIT), moteur chargé depuis unpkg. La page reste complète si le chargement échoue.

## Comparaison au placement passif du 21 décembre 2026

Ouvrir [comparaison_passive.html](comparaison_passive.html) dans un navigateur. Les courbes, les dates de départ et les textes sont intégrés dans le fichier, utilisable hors ligne. Les groupes de 18 et 16 pays permettent d’isoler chaque pays et de changer la référence. Pour les 34 pays et le témoin américain, choisir un, cinq ou dix ans puis déplacer le curseur du mois de départ. Chaque point repart de 10 000 USD, frais compris. La perte depuis le sommet utilise les points visibles, mensuels ou annuels. Les rapports quotidiens peuvent mesurer des pertes plus profondes.

Depuis la racine, `venv/bin/python -I reports/build_passive_dashboard.py` vérifie les soldes publiés et replace les données dans la page. Aucun calcul de stratégie supplémentaire. Le gabarit et les interactions résident dans le fichier HTML. Le [rapport principal](../reports/lab_2026-11/COMPARAISON_PASSIVE.md) renvoie aux sources et aux restrictions de chaque étude.

Les comptes dérivés de [Global Factor Data de Jensen, Kelly et Pedersen](https://jkpfactors.com/data) sont destinés à la recherche non commerciale, licence [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/).
