# Interface web

## Toutes les hypothèses

Ouvrir [toutes_hypotheses.html](toutes_hypotheses.html) dans un navigateur. Ce fichier fonctionne seul, hors ligne. Il superpose les comptes disponibles sur une même période, y compris les variantes et les témoins. Un point en fin de période marque un compte pour lequel on ne connaît que le solde. Les hypothèses sans portefeuille restent dans le registre.

- **Validation** filtre le graphique, le classement, le registre et l’export CSV. Les effectifs du menu portent sur les 44 hypothèses, toutes dates confondues. Le verdict d’origine reste le même si l’on change les dates. Il provient du [registre](../reports/lab_2026-11/registre_hypotheses.csv).
- [Réussites historiques](toutes_hypotheses.html?validation=historique) garde les deux portefeuilles internationaux de H42 et H43. Ils ont dépassé leurs références locales. La variante américaine, les pays isolés et les témoins restent dans la vue complète. [Validées indépendamment](toutes_hypotheses.html?validation=confirmee) demande une confirmation sur des données inédites. Aucune hypothèse ne remplit ce critère. Aucun filtre ne garantit l’absence de biais.
- [Listes datées uniquement](toutes_hypotheses.html?vue=rotation&datees=1) écarte du graphe les deux comptes qui utilisent les sept noms choisis après coup. Les douze autres comptes de H46 permettent de comparer rotation et détention sur des listes fixes ou renouvelées. Le panneau de diagnostic en dessous conserve la comparaison avec H03.
- **H03 et H46 · Sept actions** isole la rotation historique et le contrôle sur des listes datées. La [section consacrée aux six sélections et aux 60 000 tirages](toutes_hypotheses.html#rotation) affiche les médianes de fin de mois séparément des comptes. Son calendrier s’exporte en CSV. Voir [le rapport H46](../reports/lab_2026-11/rotation_univers/RESULTATS.md) et [la rectification BGNE](../reports/lab_2026-11/rotation_univers/CORRECTION.md).
- **H42 · USA et 18 pays** compare les deux applications de la même règle à l’indice. [Départ en janvier 1991](toutes_hypotheses.html?debut=1991&fin=2024&vue=usa).
- Le graphe principal affiche les soldes mensuels à partir de 1991 et annuels pour les départs antérieurs. On peut isoler une ligne en cliquant sur son nom, cocher une sélection ou utiliser la recherche par numéro. L’écart vaut le rapport des deux capitaux moins un, exprimé en pourcentage.

La référence mensuelle est le [S&P 500 Total Return](../reports/lab_2026-11/passive_indices/METHODE.md). Le complément annuel de 1928 à 1950 provient de la colonne avec dividendes de [Damodaran, NYU](https://pages.stern.nyu.edu/~adamodar/New_Home_Page/datafile/histretSP.html). Les archives H45 et H40 fournissent les années suivantes jusqu’à 2015. Les périodes chevauchant 2016 sont prolongées avec les rendements de décembre à décembre de la série mensuelle.

Pour reconstruire depuis les données locales du projet, le gabarit se trouve dans `reports/overview_template.html`. Les fichiers Parquet du premier laboratoire servent aux trajectoires quotidiennes. Si ces fichiers locaux sont absents, le générateur reprend les soldes des journaux CSV. Les contrôles H42 et H43 requièrent les données locales de styles.

```bash
venv/bin/python -I reports/run_rotation_control.py --verify
venv/bin/python -I reports/build_overview.py
venv/bin/python -I tests/test_overview.py
python3 tests/test_overview_browser.py  # facultatif, avec Playwright et Chromium
```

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
