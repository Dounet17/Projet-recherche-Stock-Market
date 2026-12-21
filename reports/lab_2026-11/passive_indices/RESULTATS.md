# Aurait-on gagné davantage en achetant un indice américain ?

**Le S&P 500 dividendes réinvestis finit devant les deux portefeuilles internationaux**, tant sur leurs périodes intégrales que sur les huit dernières années. Les portefeuilles internationaux battent leurs marchés locaux et l’indice de tous les pays développés sur les périodes intégrales. Le choix du placement passif change donc la réponse.

## 10 000 USD engagés au début de chaque période

| Placement | 1991–2024 | 2005–2024 | 2017–2024 |
|---|---:|---:|---:|
| [H42](../country_styles/RESULTATS.md), sélection dans 18 pays | **321 703** | — | **18 151** |
| Marchés locaux de H42 | 147 864 | — | 17 190 |
| Pays développés hors États-Unis de French | 73 020 | — | 16 879 |
| [H43](../market_transfer/RESULTATS.md), sélection dans 16 autres pays | — | **62 755** | **20 106** |
| Marchés locaux de H43 | — | 42 488 | 16 813 |
| Pays émergents de French | — | 40 780 | 16 248 |
| Tous les pays développés de French, États-Unis compris | 162 538 | 48 763 | 23 492 |
| S&P 500 avec dividendes | 351 218 | 71 750 | 30 177 |
| DIA, Dow Jones | — | 62 238 | 25 289 |
| QQQ, Nasdaq-100 | — | 149 302 | 45 717 |

Chaque case part de 10 000 USD. Les tirets signalent une fenêtre non publiée pour la stratégie ou une couverture insuffisante du fonds. H42 et H43 utilisent leurs positions et frais déjà publiés. Les indices externes et les fonds de comparaison ne paient aucun courtage. Les frais internes des ETF restent dans les cours. Les calculs de H36, qui commencent et se terminent aux ouvertures d’enchères, sont distincts.

Sur 1991–2024, H42 gagne 10,75 % par an contre 11,03 % pour le S&P 500 et 8,55 % pour le marché développé de French. Sur 2005–2024, H43 atteint 9,62 % par an contre 10,35 % pour le S&P 500, 9,57 % pour DIA et 14,47 % pour QQQ. Son avance de 517 USD sur DIA en vingt ans est petite au regard des hypothèses de coûts et de la composition des paniers.

## Ce qui vient du choix de la zone géographique

Les marchés de référence de H42 et H43 placent initialement le même montant dans chaque pays. Les agrégats de French laissent davantage de poids aux grandes places boursières. Le marché local de H42 atteint ainsi 147 864 USD alors que l’agrégat développé hors États-Unis n’atteint que 73 020 USD. Attribuer tout l’écart entre 321 703 et 73 020 USD aux trois styles surestimerait leur contribution. Il faut aussi tenir compte des pays absents, des devises, des dates et des traitements propres à chaque fournisseur.

Le [témoin américain de H42](../country_styles/results/capital.csv), descriptif et hors des 18 pays, a produit 548 591 USD entre 1991 et 2024, contre 346 785 pour le marché américain de JKP et 351 218 pour le S&P 500. Il ne fait pas partie du test statistique des 18 pays. L’avantage n’est pas constant dans le temps.

## Relier le résultat aux données du projet

Le [rapport entre les soldes de décembre 2024 et de décembre 2017](bridge.csv) mesure l’évolution des comptes déjà ouverts. Il inclut la liquidation finale. Les poids entre pays ont déjà dérivé avant décembre 2017 et aucun nouveau droit d’entrée n’est déduit.

| Compte existant | Règle | Marchés | Panier neutre | Trois groupes conservés |
|---|---:|---:|---:|---:|
| H42, 18 pays | ×1,424 | ×1,349 | ×1,355 | ×1,466 |
| H43, 16 autres pays | ×1,502 | ×1,283 | ×1,313 | ×1,515 |
| H42, États-Unis seuls | ×1,946 | ×2,315 | ×1,837 | ×1,947 |

Sur ces années, même les portefeuilles académiques américains restent derrière leur marché. Le retard observé sur [les titres du projet](../stock_styles/RESULTATS.md) et sur [les fonds cotés](../factor_etfs/RESULTS.md) peut donc tenir à la fois à la période, à la géographie et aux règles d’exécution. Ces comparaisons n’isolent pas la contribution causale de chaque différence.

## Sources et contrôle

Les données de [l’indice S&P 500 Total Return](https://finance.yahoo.com/quote/%5ESP500TR/history/) donnent 25,02 % en 2024, comme le [rapport officiel S&P Dow Jones Indices](https://www.spglobal.com/spdji/en/documents/performance-reports/dashboard-us-2024-12.pdf). Les clôtures et dividendes de DIA et QQQ reprennent la [photographie H36](../index_rotation/sources.json). Les marchés internationaux proviennent de la [bibliothèque de Kenneth French](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html). Les soldes H42 et H43 sont calculés d’après [Global Factor Data de Jensen, Kelly et Pedersen](https://jkpfactors.com/data), licence [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/).

Le [rapprochement annuel](REPERES_ARTICLE.md) avec deux tableaux officiels indépendants de la collecte confirme les 34 variations de 1991 à 2024 à l’arrondi publié. [Détail annuel](annual_check.csv) · [Calcul](../../verify_passive_indices.py)

Cette comparaison de contexte est postérieure aux tests. Aucun résultat statistique face aux marchés locaux ne lui est transféré. [Méthode](METHODE.md) · [Sources](sources.json) · [Tableau calculé](summary.csv) · [Courbes](monthly.csv) · [Programme](../../compare_passive_indices.py)
