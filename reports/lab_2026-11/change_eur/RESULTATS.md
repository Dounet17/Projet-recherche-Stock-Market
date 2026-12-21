# Que deviennent 10 000 € entre début 2018 et fin 2024 ?

**Le dollar s’est apprécié de 16,13 % en euros sur ces sept ans.** Sans frais de change, chaque compte vaut donc 16,13 % de plus en euros que si le taux était resté fixe. Les classements sont inchangés. Dans l’étude sur les actions liquides, H32 termine à 44 794 € et le panier initial à 38 059 €. Dans celle sur les indices, H36 atteint 47 973 € contre 40 225 € pour QQQ.

## Deux conversions, sans couverture du risque de change

Le [2 janvier 2018](https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=oj%3AJOC_2018_001_R_0006), le taux de référence de la Banque centrale européenne vaut **1,2065 USD pour 1 EUR**. Le [31 décembre 2024](https://eur-lex.europa.eu/eli/C/2025/99/oj/eng), il vaut **1,0389 USD pour 1 EUR**. Ces [deux observations de la BCE](ecb.csv) sont reprises du Journal officiel de l’Union européenne. Les dates correspondent aux première et dernière séances américaines de la fenêtre commune. Pour les paniers mensuels de French, elles représentent par convention le début de janvier 2018 et la fin de décembre 2024.

Sans frais de conversion, les 10 000 € de départ procurent 12 065 USD. Le capital reste exposé au dollar jusqu’à la liquidation, y compris les espèces et distributions. Le résultat en euros se calcule en multipliant le solde publié pour 10 000 USD par **1,2065 ÷ 1,0389**. Le calcul conserve les coûts de placement de l’étude d’origine. Pour des frais de change proportionnels de taux *f* à chaque opération de change, le capital final est encore multiplié par **(1 − f)²**. Les frais illustratifs de 0,10 % puis de 0,50 % s’appliquent à l’entrée et à la sortie.

**Lecture des tableaux.** Toutes les colonnes sont en euros, arrondies séparément à l’euro le plus proche. À change constant, un solde publié de 20 000 USD pour 10 000 USD investis devient 20 000 € pour 10 000 € investis. L’effet du change indique l’écart entre cette référence et la valeur en euros aux taux observés, avant frais de conversion. Les deux dernières colonnes donnent les capitaux après frais de change.

## H32 et H33 · Actions liquides américaines

[Soldes des comptes](../liquid_fusion/results/accounts.csv) · Période principale, coûts centraux. T est le témoin actif fondé sur la tendance seule. Les 50 actions du départ, QQQ et SPY sont conservés.

| Compte | Change constant | Effet du change | Sans frais de change | Avec 0,10 % | Avec 0,50 % |
|---|---:|---:|---:|---:|---:|
| T seul | 47 663 | +7 689 | 55 352 | 55 242 | 54 800 |
| H32 | 38 572 | +6 223 | 44 794 | 44 705 | 44 347 |
| H33 | 36 577 | +5 901 | 42 478 | 42 393 | 42 054 |
| QQQ | 34 633 | +5 587 | 40 221 | 40 140 | 39 819 |
| 50 actions initiales | 32 772 | +5 287 | 38 059 | 37 983 | 37 679 |
| SPY | 24 531 | +3 957 | 28 488 | 28 431 | 28 204 |

## H34 et H35 · Portefeuilles théoriques américains

[Soldes de la fenêtre commençant en 2018](../global_factors/results/performance.csv) · Les trois régions de cette étude utilisent des paniers théoriques de French. Le marché local et le panier passif de toutes les catégories sont les deux témoins.

| Compte | Change constant | Effet du change | Sans frais de change | Avec 0,10 % | Avec 0,50 % |
|---|---:|---:|---:|---:|---:|
| Marché | 24 218 | +3 907 | 28 125 | 28 069 | 27 845 |
| H34 | 20 027 | +3 231 | 23 258 | 23 211 | 23 026 |
| Panier passif | 19 830 | +3 199 | 23 029 | 22 983 | 22 799 |
| H35 | 19 276 | +3 110 | 22 386 | 22 341 | 22 162 |

## H34 et H35 · Pays développés hors États-Unis

| Compte | Change constant | Effet du change | Sans frais de change | Avec 0,10 % | Avec 0,50 % |
|---|---:|---:|---:|---:|---:|
| Marché | 13 251 | +2 138 | 15 389 | 15 358 | 15 235 |
| H34 | 12 824 | +2 069 | 14 893 | 14 863 | 14 744 |
| H35 | 12 538 | +2 023 | 14 561 | 14 532 | 14 416 |
| Panier passif | 11 566 | +1 866 | 13 431 | 13 405 | 13 298 |

## H34 et H35 · Pays émergents, contrôle descriptif

| Compte | Change constant | Effet du change | Sans frais de change | Avec 0,10 % | Avec 0,50 % |
|---|---:|---:|---:|---:|---:|
| H34 | 13 948 | +2 250 | 16 198 | 16 165 | 16 036 |
| H35 | 13 182 | +2 127 | 15 309 | 15 278 | 15 156 |
| Marché | 11 953 | +1 928 | 13 882 | 13 854 | 13 743 |
| Panier passif | 11 550 | +1 863 | 13 413 | 13 386 | 13 279 |

## H36 et H37 · Indices américains

[Soldes de la période commune](../index_rotation/results/metrics.csv) · Le panier initial place la moitié du capital sur QQQ et la moitié sur DIA.

| Compte | Change constant | Effet du change | Sans frais de change | Avec 0,10 % | Avec 0,50 % |
|---|---:|---:|---:|---:|---:|
| H36 | 41 309 | +6 664 | 47 973 | 47 877 | 47 494 |
| QQQ | 34 637 | +5 588 | 40 225 | 40 145 | 39 824 |
| Panier initial | 27 174 | +4 384 | 31 558 | 31 495 | 31 243 |
| SPY | 24 641 | +3 975 | 28 616 | 28 559 | 28 331 |
| H37 | 20 642 | +3 330 | 23 973 | 23 925 | 23 733 |
| DIA | 19 710 | +3 180 | 22 890 | 22 844 | 22 662 |

## H38 · ETF américains

[Soldes des fonds cotés](../factor_etfs/results/performance.csv) · Dans chaque région, H38 rééquilibre ses trois fonds chaque mois. Le panier conservé achète les mêmes fonds aux mêmes poids de départ.

| Compte | Change constant | Effet du change | Sans frais de change | Avec 0,10 % | Avec 0,50 % |
|---|---:|---:|---:|---:|---:|
| SPY | 24 438 | +3 942 | 28 381 | 28 324 | 28 098 |
| ITOT | 23 529 | +3 796 | 27 325 | 27 270 | 27 052 |
| Panier conservé | 20 601 | +3 323 | 23 925 | 23 877 | 23 686 |
| H38 | 20 572 | +3 319 | 23 891 | 23 843 | 23 653 |

## H38 · ETF des pays développés hors États-Unis

| Compte | Change constant | Effet du change | Sans frais de change | Avec 0,10 % | Avec 0,50 % |
|---|---:|---:|---:|---:|---:|
| H38 | 14 358 | +2 316 | 16 674 | 16 641 | 16 508 |
| Panier conservé | 14 291 | +2 306 | 16 597 | 16 564 | 16 431 |
| IDEV | 13 485 | +2 175 | 15 660 | 15 629 | 15 504 |
| IEFA | 13 100 | +2 113 | 15 213 | 15 183 | 15 061 |

## H44 · Titres américains et comptes annuels

[Soldes des comptes](../stock_styles/results/accounts.csv) · Période principale, coûts centraux. Le passif de départ achète les 168 titres admissibles et le mélange initial conserve les actions sélectionnées lors de la première décision. Les cours et dividendes sont ceux de H44 avec les corrections annoncées dans son protocole.

| Compte | Change constant | Effet du change | Sans frais de change | Avec 0,10 % | Avec 0,50 % |
|---|---:|---:|---:|---:|---:|
| QQQ | 34 633 | +5 587 | 40 221 | 40 140 | 39 819 |
| Gagnants initiaux conservés | 31 799 | +5 130 | 36 929 | 36 855 | 36 561 |
| Sélection initiale de H44 | 26 714 | +4 310 | 31 023 | 30 961 | 30 714 |
| SPY | 24 640 | +3 975 | 28 615 | 28 558 | 28 330 |
| 168 titres initiaux | 23 947 | +3 863 | 27 810 | 27 755 | 27 533 |
| H44 | 21 959 | +3 542 | 25 501 | 25 450 | 25 247 |
| Tous les admissibles chaque mois | 21 532 | +3 474 | 25 006 | 24 956 | 24 756 |

## Vérifications et limites

Dans chacun des huit groupes, la conversion applique à tous les soldes le même multiplicateur strictement positif. Les 81 comparaisons deux à deux ont conservé leur sens avant arrondi à chacun des trois niveaux de frais. Les valeurs de SPY et QQQ diffèrent légèrement entre études en raison des méthodes de valorisation, des frais, des horaires ou du traitement des dividendes.

Les taux de référence quotidiens ne garantissent pas le prix de change à l’heure exacte des ordres. La conversion suppose que les comptes sont proportionnels au capital engagé. Elle ne modélise ni modification des quantités liée à la taille du compte, ni arrondi de parts, ni couverture, ni fiscalité personnelle. Les créances finales telles que le dernier dividende de SPY dans H38 sont valorisées au taux de fin 2024. Leur paiement peut intervenir plus tard.

Seuls les soldes finaux publiés sont traduits. Les risques en cours de période, les tests statistiques et les décisions du laboratoire restent ceux des études originales en dollars. Aucune stratégie n’a été rejouée.

[Soldes détaillés](capitaux.csv) · [Programme de conversion](../../translate_passive_eur.py) · [Tests](../../../tests/test_passive_eur.py)
