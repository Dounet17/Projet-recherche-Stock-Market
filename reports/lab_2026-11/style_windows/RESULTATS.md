# L’avantage dépend-il de la date d’entrée ?

**Sur cinq ans, les portefeuilles internationaux finissent devant leurs deux références locales dans 316 cas sur 349 et 181 sur 181. Face au S&P 500 américain dividendes réinvestis, ils ne gagnent que 124 fois sur 349 et 51 fois sur 181.** Ces résultats mesurent la sensibilité aux dates de départ. Deux périodes successives de cinq ans ont 59 mois en commun. Ces observations ne constituent donc pas plusieurs centaines de validations indépendantes.

[Explorer les départs mois par mois](../../../web/comparaison_passive.html) · [Méthode](METHODE.md) · [Résumés](summary.csv) · [29 727 lignes de soldes, CSV compressé](windows.csv.gz)

## Nombre de départs gagnants

Chaque ligne compte des placements de 10 000 USD de même durée, avec frais d’entrée et de liquidation. Le premier mois disponible est janvier 1991 pour les 18 pays de H42 et le témoin américain, janvier 2005 pour les 16 autres pays de H43. Tous les placements se terminent au plus tard en décembre 2024. Chaque départ partage à nouveau le capital de manière égale entre les pays du groupe.

| Échantillon | Durée | Départs | Devant le marché | Devant les deux références locales | Devant les trois groupes conservés | Devant le S&P 500 | Capital inférieur à 10 000 USD |
|---|---:|---:|---:|---:|---:|---:|---:|
| 18 pays | 1 an | 397 | 287 | 272 | 144 | 180 | 105 |
| | 5 ans | 349 | 316 | 316 | 174 | 124 | 13 |
| | 10 ans | 289 | 289 | 289 | 143 | 160 | 0 |
| 16 autres pays | 1 an | 229 | 203 | 202 | 70 | 92 | 62 |
| | 5 ans | 181 | 181 | 181 | 97 | 51 | 3 |
| | 10 ans | 121 | 121 | 121 | 52 | 26 | 0 |
| États-Unis seuls | 1 an | 397 | 203 | 174 | 233 | 203 | 87 |
| | 5 ans | 349 | 179 | 153 | 283 | 176 | 12 |
| | 10 ans | 289 | 177 | 177 | 267 | 177 | 0 |

Les deux références locales sont le marché pondéré par capitalisation et le panier neutre des trois classements. Les mêmes groupes conservés isolent l’effet du rééquilibrage. Leurs titres sous-jacents sont toujours renouvelés. Sur cinq ans, l’écart médian du rééquilibrage sur ces groupes est de **−0,009 %** pour H42 et **+0,026 %** pour H43 sur le capital final. Avec 10 000 USD de capital final témoin, cela correspond à −0,87 USD et +2,61 USD respectivement, à partir des médianes non arrondies. L’avantage de rétablir les proportions chaque mois est donc très faible sur une période typique.

## Gagner sur le marché sans gagner d’argent

- Dans les 18 pays, un placement de juin 2007 à mai 2012 se termine à **7 648 USD**, contre 7 327 pour les marchés locaux et 7 148 pour le panier neutre. Le S&P 500 atteint 9 548 USD.
- Dans les 16 autres pays, un placement d’avril 2015 à mars 2020 se termine à **8 871 USD**, contre 8 420 pour les marchés et 7 861 pour le panier neutre. Le S&P 500 atteint 13 847 USD.
- De mars 2008 à février 2009, les deux portefeuilles internationaux perdent respectivement **53,3 % et 55,5 %** de leur capital. Ils finissent chacun un peu devant leur marché local. Ces pertes sur douze mois diffèrent de la perte maximale depuis un sommet sur toute l’étude.

Dans les 18 pays, le pire écart relatif au marché sur cinq ans vaut −9,98 % pour un départ en mai 1995. Dans les 16 autres pays, le minimum est +4,66 % pour un départ en mai 2014. Les écarts médians sont +8,67 % et +10,20 %. Face au S&P 500, les médianes tombent à −13,54 % et −21,02 %. Tous ces écarts portent sur le capital final, sans annualisation.

## Début 2018 à fin 2024, les sept années du projet

| Compte en USD | Règle | Marchés | Panier neutre | Trois groupes conservés |
|---|---:|---:|---:|---:|
| 18 pays | 13 900 | 13 365 | 12 195 | 13 853 |
| 16 autres pays | 16 059 | 13 752 | 13 378 | 16 014 |
| France seule, incluse dans les 18 pays | 10 773 | 13 787 | 10 211 | 10 664 |
| États-Unis seuls, contrôle séparé | 19 440 | 23 123 | 17 345 | 19 314 |

Sur cette fenêtre de sept années civiles, 12 des 18 premiers pays et 14 des 16 autres devancent simultanément les deux références. Le S&P 500 dividendes inclus termine à 24 770 USD et le marché développé de French à 18 900 USD. Le compte américain théorique perd face à son marché, comme [les titres du projet](../stock_styles/RESULTATS.md). La fréquence et les cours d’exécution diffèrent entre études. Les comptes américains du projet se terminent à l’ouverture du 31 décembre 2024. Les séries académiques vont jusqu’à la fin du mois. [Détail des 37 soldes par méthode](project.csv)

## Contrôle numérique

Le [calcul indépendant](../../check_style_windows.py) additionne les capitaux issus des différents classements et ne réutilise aucun lanceur de stratégie. Il reproduit **580 soldes de référence** des comptes déjà publiés. Une seconde vérification en arithmétique décimale retrouve les 119 056 soldes JKP et une reconstitution des indices à partir des prix, des dividendes et des séries de French retrouve les 6 804 soldes externes. L’écart maximal est inférieur à 0,000001 USD. Les [tests](../../../tests/test_style_windows.py) contrôlent les frais par une comptabilité explicite, l’indépendance vis-à-vis des mois extérieurs à la fenêtre et la concordance des agrégats. Avec les données d’origine en local, exécuter `venv/bin/python -I reports/check_style_windows.py`.

Ces diagnostics ont été ajoutés après les résultats de [H42](../country_styles/RESULTATS.md) et [H43](../market_transfer/RESULTATS.md). Les limites de construction des [séries JKP](https://jkpfactors.com/data) demeurent. Calculs dérivés pour la recherche, [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). [Sources des indices externes](../passive_indices/RESULTATS.md).
