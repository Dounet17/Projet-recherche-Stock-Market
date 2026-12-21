# H34 et H35 · Des gains sur 34 ans, un retard sur la période récente

**Les deux méthodes dépassent leurs deux placements passifs entre 1991 et 2024, aux États-Unis et dans les autres pays développés. Elles finissent toutes deux derrière leur marché local sur 2017–2024.** Les tests prévus ne permettent pas de conclure à une supériorité régulière. Les deux hypothèses sont classées `nulle` (non concluantes).

La piste retenue associe **deux groupes d’actions complémentaires**. La [transposition sur des fonds cotés](../factor_etfs/RESULTS.md) a ensuite montré un faible effet du rééquilibrage et un retard sur les indices américains en 2018–2024. L’apport du modèle qui ajuste leurs poids est incertain. L’étude porte ici sur des paniers théoriques de la [bibliothèque de Kenneth French](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html). Les capitaux simulés reposent sur des hypothèses de frais. Leur obtention en passant des ordres réels reste à démontrer.

## La règle en pratique

- **H34** consacre la moitié du compte aux gagnants des onze mois passés, en laissant de côté le mois le plus récent. L’autre moitié privilégie les sociétés qui combinent une rentabilité d’exploitation élevée et un prix bas par rapport à leurs capitaux propres. Les petites et grandes valeurs reçoivent le même poids au sein de chaque groupe. On revient à ces poids au début de chaque mois.
- **H35** laisse un modèle statistique faire varier la part des gagnants entre 25 % et 75 %. Chaque janvier, la régression apprend sur les seules données américaines disponibles jusqu’en octobre de l’année précédente. Elle exploite mensuellement les tendances et les fluctuations locales connues avec trois mois de décalage. Le même modèle sert dans chaque région.
- **Le marché** représente les actions de la région pondérées par leur valeur boursière, dividendes réinvestis. L’indice américain de French couvre un univers plus vaste que le S&P 500. **Le panier passif** achète toutes les cases disponibles de chaque famille, moitié par famille, puis laisse leurs poids évoluer librement. French recompose les titres à l’intérieur des cases. Le portefeuille passif conserve donc des parts de paniers évolutifs.

## Que deviennent 10 000 USD ?

Chaque compte est liquidé fin décembre 2024. Les deux régions principales commencent en janvier 1991. La croissance annuelle est le taux constant qui aurait produit le même capital final. La perte maximale mesure la chute depuis le plus haut capital atteint en fin de mois. Le ratio de Sharpe rapporte le rendement au-delà du taux sans risque à ses fluctuations. Un chiffre plus élevé récompense davantage de rendement par unité de risque.

| Région | Règle | Capital net (USD) | Croissance annuelle | Perte maximale | Volatilité annuelle | Sharpe |
|---|---|---:|---:|---:|---:|---:|
| États-Unis | H34 fixe | 768 842 | 13,62 % | −51,4 % | 17,9 % | 0,67 |
| | H35 adaptative | 803 675 | 13,77 % | −51,5 % | 18,5 % | 0,66 |
| | Panier passif | 437 493 | 11,75 % | −54,1 % | 17,6 % | 0,58 |
| | Marché | 375 038 | 11,25 % | −50,3 % | 15,2 % | 0,62 |
| Développés hors États-Unis | H34 fixe | 215 548 | 9,45 % | −55,9 % | 15,8 % | 0,50 |
| | H35 adaptative | 233 917 | 9,72 % | −55,3 % | 15,7 % | 0,51 |
| | Panier passif | 112 347 | 7,37 % | −56,7 % | 15,8 % | 0,37 |
| | Marché | 72 875 | 6,02 % | −55,9 % | 16,0 % | 0,29 |

Aux États-Unis, H34 double approximativement le capital final du marché. Cette avance provient d’un écart annuel composé de 2,37 points répété pendant 34 ans. Le compte a néanmoins perdu plus de la moitié de sa valeur depuis un sommet. La fréquence mensuelle peut masquer des creux plus importants en cours de mois.

![Capital relatif au marché et fenêtres de cinq ans sur les deux régions](performance.png)

Les comptes repartant chaque mois avec une durée de cinq ans révèlent une dépendance à la date d’entrée. H34 dépasse le marché américain dans 210 cas sur 349 et les deux passifs à la fois dans 196 cas sur 349. Le pire écart relatif au marché est de −35,5 % sur les cinq ans finissant en mars 2020. Hors États-Unis, H34 bat le panier passif sur 349 fenêtres et le marché sur 316. H35 dépasse les deux passifs sur 201 fenêtres aux États-Unis et 315 hors États-Unis. Ces fenêtres se chevauchent fortement. [Comptes glissants](results/rolling_5y.csv)

## L’avance historique résiste-t-elle après publication ?

Les mécanismes financiers utilisés étaient publiés fin 2016. Repartir de 10 000 USD en 2017 ou 2018 donne une image plus prudente que le cumul intégral. Chaque compte paie de nouveau l’achat et la liquidation. Les lignes commençant en 2018 sont incluses dans les périodes commençant en 2017.

| Région | Période | H34 | H35 | Panier passif | Marché |
|---|---|---:|---:|---:|---:|
| États-Unis | 1991–2016 | 334 485 | 357 351 | 199 442 | 126 349 |
| | 2017–2024 | 22 940 | 22 458 | 23 740 | 29 623 |
| | 2018–2024 | 20 027 | 19 276 | 19 830 | 24 218 |
| Développés hors États-Unis | 1991–2016 | 127 892 | 141 907 | 67 513 | 43 176 |
| | 2017–2024 | 16 820 | 16 452 | 14 859 | 16 845 |
| | 2018–2024 | 12 824 | 12 538 | 11 566 | 13 251 |

Sur 2017–2024, H34 manque le marché américain de 6 683 USD et celui des autres pays développés de 25 USD. H35 fait un peu moins bien que H34 dans les deux régions. Ces années étaient déjà connues du projet et les choix de combinaison datent de 2026.

## D’où vient le résultat ?

1. **Les titres sélectionnés comptent.** Revenir mensuellement aux poids neutres de toutes les cases donne 382 996 USD aux États-Unis et 61 383 USD hors États-Unis. Conserver dès le départ les seules cases choisies par H34, en laissant leurs poids varier, donne respectivement 726 385 et 252 511 USD. Cette dernière approche dépasse même les deux méthodes hors États-Unis. La sélection des cases ressort davantage que leur rééquilibrage.
2. **La petite taille compte aussi.** Sur les grandes valeurs seules, la même sélection H34 termine à 454 142 USD aux États-Unis et 111 379 USD hors États-Unis, bien en dessous des 768 842 et 215 548 USD de la version complète. Les petites valeurs sont aussi les plus délicates à acheter à bas coût.
3. **La complémentarité dépend de la région.** Aux États-Unis, les gagnants seuls terminent à 722 340 et la poche comptable seule à 720 894 USD. Hors États-Unis, ils terminent à 199 676 et 221 250 USD. Cette dernière poche dépasse H34. Ces contrôles explorent le mécanisme et ne sont pas de nouveaux candidats.
4. **L’adaptation change surtout le volume d’ordres.** H35 met en moyenne 47,9 % sur les gagnants aux États-Unis et 55,1 % hors États-Unis. Les achats et ventes entre cases, hors premier achat et liquidation, représentent 111 % et 118 % du capital par an, contre 27 % et 17 % pour H34. Un surcoût annuel de 0,13 % aux États-Unis ou 0,24 % hors États-Unis sur H35 suffirait à annuler son avantage sur H34.
5. **Les styles connus expliquent l’essentiel.** Après prise en compte du marché, de la taille, de la valeur, de la rentabilité, de l’investissement et du momentum, la part moyenne de rendement mensuel de H34 restant inexpliquée vaut −0,054 % aux États-Unis et +0,004 % hors États-Unis. Pour H35, −0,051 % et +0,014 %. Les quatre valeurs sont proches de zéro au regard de leurs incertitudes. Cette analyse descriptive ne prouve aucune causalité. [Attribution et erreurs types](results/risk.csv)

## Les frais peuvent-ils absorber l’écart ?

Le scénario central prélève 0,10 % sur chaque achat et vente de parts. Le renouvellement des titres à l’intérieur des paniers coûte par hypothèse 1 % par an sur les cases momentum et 0,50 % sur les cases comptables. Le marché ne paie que l’entrée et la sortie. Doubler toutes ces hypothèses conserve l’avance sur 34 ans.

| Région | Frais | H34 | H35 | Panier passif | Marché |
|---|---|---:|---:|---:|---:|
| États-Unis | Aucun | 1 004 284 | 1 076 405 | 563 814 | 375 788 |
| | Doubles | 587 336 | 598 799 | 341 289 | 374 288 |
| Développés hors États-Unis | Aucun | 280 596 | 317 961 | 146 111 | 73 020 |
| | Doubles | 165 225 | 171 695 | 86 840 | 72 729 |

À frais centraux, H34 devance même le panier passif rendu entièrement gratuit de 205 028 USD aux États-Unis et de 69 438 USD hors États-Unis. Il faudrait une érosion annuelle supplémentaire constante de 1,64 % et 1,90 % sur H34 pour rejoindre le panier passif aux frais centraux. L’écart paraît substantiel, mais la disponibilité de paniers fidèles, les prix d’exécution et la fiscalité demeurent inconnus. [Frais et scénarios](results/performance.csv) · [Seuils d’équilibre](results/comparisons.csv) · [Témoins gratuits](results/free_benchmarks.csv)

## Que disent les tests ?

Les tests comparent les écarts de croissance logarithmique par mois, par rééchantillonnage de blocs de douze mois pour préserver une partie de la dépendance temporelle. Une petite valeur p indique que l’écart observé serait peu courant sous l’hypothèse d’absence d’avantage. Le tableau donne des **p unilatérales individuelles**, avant correction, et des intervalles à 95 % sur les écarts de croissance logarithmique annualisés, en points. Ces écarts diffèrent légèrement d’une soustraction des taux composés du premier tableau.

| Candidat face au témoin | États-Unis, écart [intervalle] | p | Hors USA, écart [intervalle] | p |
|---|---:|---:|---:|---:|
| H34 face au panier | +1,66 [0,59 à 2,77] | 0,00192 | +1,92 [1,03 à 2,85] | 0,00006 |
| H34 face au marché | +2,11 [−0,87 à 5,23] | **0,08972** | +3,19 [1,58 à 4,94] | 0,00038 |
| H35 face au panier | +1,79 [0,38 à 3,21] | 0,00706 | +2,16 [1,20 à 3,20] | 0,00010 |
| H35 face au marché | +2,24 [−1,14 à 5,73] | 0,10254 | +3,43 [1,80 à 5,24] | 0,00028 |
| H35 face à H34 | +0,13 [−0,60 à 0,89] | **0,35878** | +0,24 [−0,13 à 0,65] | 0,11636 |

Les [règles fixées avant calcul](PROTOCOL.md) imposaient de franchir **toutes** les comparaisons des deux zones. La plus grande p est 0,08972 pour H34 et 0,35878 pour H35. Après correction de Holm des deux hypothèses, elles valent 0,17944 et 0,35878. La [correction commune des six hypothèses](../PROTOCOLE_COMPARAISON_PASSIVE.md) porte ces valeurs à [0,53832 pour H34 et 1 pour H35](../comparaison_passive.csv). Aucune ne franchit le seuil de 5 %. Les blocs de six et vingt-quatre mois donnent également une p conjointe supérieure à 5 %. Les résultats par région restent utiles pour concevoir une expérience indépendante. [Tests détaillés](results/tests.csv) · [Décision locale](results/results.csv)

## Vérification complémentaire dans les pays émergents

Sur 1992–2024, H34 termine à **379 115 USD** et H35 à **359 963 USD**, contre 191 794 pour le panier et 102 092 pour le marché. Sur 2017–2024, H34 atteint 19 556 et H35 18 642, contre 15 553 et 16 216 USD. H34 bat simultanément les deux passifs dans 329 fenêtres de cinq ans sur 337. Pourtant les seules cases sélectionnées conservées atteignent 418 670 USD sur la période longue et les gagnants seuls 496 112 USD. L’apprentissage et la fusion n’améliorent donc pas systématiquement le résultat.

Les seuils sont calculés par pays et la poche comptable [ne distingue pas la taille des actions](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/Data_Library/four_portfolios_btm_prof_emerging.html). Ce contrôle descriptif sur un univers différent n’intervient pas dans la décision principale.

## Traçabilité

Le protocole et le code ont été gelés au commit `278df76` après [audit](AUDIT.md) et 20 tests synthétiques. Le [journal du lancement unique](results/launch.json) date du 21 décembre 2026. Le protocole décrit l’incident d’inspection initiale des en-têtes internationaux, le décalage des signaux et les limites des archives révisées. Aucune observation postérieure à 2024 n’entre dans les simulations. Les [empreintes des neuf fichiers](sources.json) identifient la photographie exacte. Les anciennes archives réservées du projet n’ont pas été utilisées.

- [Capitaux mensuels](results/monthly.csv), [poids et prévisions par mois](results/forecasts.csv), [coefficients appris chaque année](results/coefficients.csv).
- [Simulation](../../../src/global_factors.py), [inférence](../../../src/global_factors_inference.py), [lanceur](../../run_global_factors.py), [tests](../../../tests/test_global_factors.py).
- Pour recréer la figure sans relancer les simulations, exécuter `venv/bin/python -I reports/plot_global_factors.py`.
