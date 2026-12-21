# H55 · Une seule règle de 1972 à 2024

**Le compte gagne face à l’indice sur 53 ans et sur les 28 dernières années. Il perd sur les sept dernières.** L’avance est beaucoup plus marquée avant 1997. Sur 1997–2024, le panier trimestriel de toutes les actions admissibles fait même mieux que la sélection. [Le protocole](PROTOCOLE.md) prévoit un verdict non concluant quand le test principal dépasse le S&P, les périodes et une variante ayant été observées avant ce calcul.

[Comparer les 53 années](../../../web/toutes_hypotheses.html?vue=public&debut=1972&fin=2024) · [Fiche H55](../../../web/catalogue.html#H55) · [Détail des comptes](results/accounts.csv) · [Années civiles](results/annual.csv)

## Les informations utilisées

Au premier soir de chaque trimestre, on part des membres du S&P 500 ce jour-là. Il faut deux ans de prix et d’appartenance sans interruption. On estime d’abord la sensibilité de chaque action au marché sur 252 variations quotidiennes. Sur les 231 suivantes on classe la progression qui subsiste après avoir retiré l’effet du marché, en tenant compte de sa régularité. Le mois le plus récent est ignoré dans le classement. Les positions en place dans les 40 premiers restent prioritaires, puis les meilleurs titres complètent le portefeuille jusqu’à vingt. Le compte vise 5 % par titre à la clôture suivante. C’est la [règle de H53](../early_rotation/PROTOCOLE.md) sur toute la période.

Le [S&P 500 de prix](../dated_caps/INDICE_LONG.md) sert au classement pour les 212 trimestres. La comparaison de performance utilise les dividendes, à partir de la [série de Damodaran](https://pages.stern.nyu.edu/~adamodar/New_Home_Page/datafile/histretSP.html) jusqu’à décembre 1996 et du [S&P 500 Total Return](https://finance.yahoo.com/quote/%5ESP500TR/history/) depuis cette clôture. Les rendements annuels sont enchaînés sans inventer des niveaux quotidiens de l’indice avant 1997.

## Comptes indépendants au départ

Chaque ligne commence avec 10 000 USD en espèces. Les périodes se chevauchent. Le compte long garde ses positions et son historique des choix au passage de 1996 à 1997.

| Période | Capital net H55 | S&P 500 avec dividendes | H55 par an | S&P par an | Années gagnées | Perte maximale H55 |
|---|---:|---:|---:|---:|---:|---:|
| 1972–2024 | 8 699 084 $ | 2 509 145 $ | 13,62 % | 10,99 % | 30 sur 53 | −57,60 % |
| **1997–2024 · test principal** | **150 759 $** | **132 578 $** | **10,17 %** | **9,67 %** | **13 sur 28** | **−57,60 %** |
| 1997–2017 | 73 393 $ | 53 525 $ | 9,96 % | 8,32 % | 11 sur 21 | −57,60 % |
| 2018–2024 | 20 321 $ | 24 770 $ | 10,66 % | 13,83 % | 2 sur 7 | −34,39 % |

Les 44 [comptes de dix ans](results/ten_years.csv) démarrent en janvier de chaque année de 1972 à 2015. H55 gagne **31 fois sur 44**. Sur les **14 départs de 2002 à 2015, seul 2013 gagne**. Le recouvrement des fenêtres empêche de traiter leurs résultats comme des essais indépendants.

La [relecture](RELECTURE.md) retrouve une différence de cinq titres au premier trimestre de 2018. Ramener le capital hérité de 2017 à 10 000 USD donne 20 520,87 USD à fin 2024. Un départ en espèces en 2018 donne 20 320,77 USD. Le catalogue et le graphique utilisent ce dernier montant quand ce départ est sélectionné.

Le compte long connaît sa pire chute du 30 janvier 2006 au 9 mars 2009. Le coût inclut 6 230 achats, ventes et liquidations, 58 retraits de l’indice et quatre opérations bloquées. Parmi ces retraits, 46 sont sans cours de sortie et reçoivent une décote de 10 %. Les clôtures ajustées supposent des fractions et un réinvestissement des distributions. Les ventes financent les achats à la même clôture. Impôts, intérêts de caisse, rémunération des liquidités et change sont exclus. Les montants indiqués sont nominaux. Ce n’est pas une reconstitution des facilités de courtage disponibles en 1972.

## Ce qui peut renverser le résultat

| Cas | 1972–2024 | 1997–2024 | 2018–2024 |
|---|---:|---:|---:|
| Coûts centraux | 8 699 084 $ | 150 759 $ | 20 321 $ |
| Coûts divisés par deux | 12 129 078 $ | 167 862 $ | 20 624 $ |
| Coûts doubles | 4 471 716 $ | 121 594 $ | 19 728 $ |
| Une séance de retard | 9 477 914 $ | 167 756 $ | 20 614 $ |
| Vendre puis acheter sur deux séances | 8 553 722 $ | 151 013 $ | 19 973 $ |
| Aucune décote sur les retraits sans cours | 10 952 666 $ | 168 261 $ | 20 708 $ |
| Perte intégrale sur les retraits sans cours | 1 015 008 $ | 54 444 $ | 17 039 $ |
| Conserver les titres de départ jusqu’à leur sortie | 413 213 $ | 105 039 $ | 20 168 $ |
| Tous les titres admissibles chaque trimestre | 4 255 086 $ | 165 630 $ | 19 847 $ |

Le coût par achat ou vente est de 0,50 % jusqu’en 2000, de 0,20 % de 2001 à 2010 et de 0,10 % ensuite. Les [choix de H50 et H55](results/overlap_h50.csv) partagent en moyenne 19,29 titres sur vingt à chaque trimestre depuis 1997. Au tarif de H50, H55 atteint 167 862 $ contre 171 635 $ pour H50. Employer l’indice de prix pour le signal ne corrige donc pas le retard récent.

## Niveau de preuve

Les écarts logarithmiques annuels de 1997–2024 représentent en moyenne 0,46 point par an sur le S&P 500. L’intervalle à 95 % par blocs de trois ans va de −3,54 à +4,64 points, avec p unilatérale de 0,40804. Pour le marché de French, p vaut 0,43926. Sur 1972–2024, les valeurs descriptives sont 0,04804 et 0,05304. Les années anciennes avaient motivé la réplication. Aucune valeur ne reste sous 5 % après correction indicative pour les 53 hypothèses. [Douze calculs et sensibilités](results/inference.csv).

Les [contrôles du raccord](results/coverage.json) portent sur 1 103 intervalles d’appartenance communs et 4 310 071 prix ajustés observés dans les deux extraits. Les 100 classements et les soldes de H53 jusqu’à la veille de sa liquidation concordent. Les symboles de l’archive, parfois suffixés d’une année de radiation, servent de clés. Les alias vérifiés sont rétablis quand on les connaît. Toute la nomenclature historique ne peut être garantie. Les absences de données, les décotes et l’exécution des transactions restent les principales limites.

[Rapprochement indépendant des comptes](RELECTURE.md) · [Audit préalable](AUDIT.md) · [Décisions](results/decisions.csv.gz) · [Mouvements](results/trades.csv.gz) · [Soldes mensuels](results/monthly.csv.gz) · [Soldes quotidiens](results/daily.csv.gz) · [Empreintes et déclaration](results/manifest.json)

Le protocole a été inscrit dans la révision locale `991c71d`, le calcul figé dans `8aa9724`. H55 est la première hypothèse utilisant le [contrat commun](../../../src/hypotheses.py). La commande de contrôle lit les pièces archivées et recalcule les contrôles de cohérence sans relancer les choix ni la simulation.

```bash
venv/bin/python -I reports/run_long_rotation.py --verify
venv/bin/python -IB reports/reconcile_long.py
venv/bin/python -I tests/test_hypotheses.py
venv/bin/python -I -m unittest discover -s tests -p 'test_long*.py'
```
