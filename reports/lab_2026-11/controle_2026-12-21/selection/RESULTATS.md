# Que reste-t-il de l’avance quand on a regardé beaucoup de courbes ?

**Du début de 2018 à la fin de 2024, 270 des 528 comptes examinés terminent devant le S&P 500 Total Return.** Avec des blocs de six mois, 44 présentent un écart positif au seuil unilatéral de 5 % lorsqu’on les examine séparément. Après prise en compte du meilleur score que l’on pouvait observer parmi les 528, aucun ne franchit ce seuil. Ce résultat indique que l’échantillon ne permet pas de départager de façon convaincante l’avantage persistant et la sélection d’un bon résultat passé.

La [méthode](../METHODE.md) a été écrite après consultation des capitaux et avant les calculs d’incertitude. C’est une analyse complémentaire sur données déjà vues. Elle ne modifie aucun verdict et **ne donne aucune probabilité de battre l’indice dans le futur**.

## H51 et son décalage d’une séance

Chaque compte part de 10 000 USD. Le S&P 500 Total Return finit à 24 769,64 USD. Une valeur p faible exprime à quel point un tel score positif serait rare dans les tirages centrés sur une absence d’écart. La dernière colonne prend le meilleur score de la famille dans chaque tirage. Plus on a regardé de courbes, plus il devient facile d’en trouver une avec un bon score.

| Comparaison | Solde étudié | Avance en USD | Écart log annuel | Intervalle individuel à 95 % | p seule | p après sélection |
|---|---:|---:|---:|---:|---:|---:|
| Centrale contre indice | 41 172,18 | +16 402,54 | +7,26 | [−13,44 à +27,96] | 0,24858 | 0,99998 |
| Décalée contre indice | 46 408,91 | +21 639,27 | +8,97 | [−10,72 à +28,76] | 0,18672 | 0,99984 |
| SPY en parts entières contre indice | 22 506,50 | −2 263,14 | −1,37 | [−2,24 à −0,43] | 0,99910 | 1,00000 |
| Décalée contre centrale | 46 408,91 | +5 236,73 | +1,71 | [−2,20 à +5,61] | 0,19582 | Hors famille |

L’écart s’exprime en points logarithmiques par an. Pour le décalé contre l’indice, on calcule `100 × ln(46 408,91 / 24 769,64) / 7`. Les taux de croissance composés des deux comptes, 24,52 % et 13,83 %, ont un écart de 10,69 points de pourcentage par an. Les deux mesures décrivent le même rapport final dans des unités différentes.

Même en examinant le compte décalé isolément, les observations restent compatibles avec un écart moyen nul. Le contraste entre les deux exécutions s’appuie sur les mêmes mois, ce qui évite de les traiter comme deux expériences indépendantes. [Trois épisodes expliquent 5 155,15 USD](../../retail/DECALAGE.md) des 5 236,73 USD qui les séparent. Le décalage avait été annoncé comme contrôle de sensibilité. Sa préférence vient après lecture des résultats. Aucune des deux exécutions n’a reçu de nouvelle période d’observation ici.

## Sensibilité à la durée des blocs

| Bloc | Courbes sous 5 % seules | Sous 5 % après sélection | Plus petite p après sélection | p seule du décalé contre indice | p seule du décalé contre central |
|---|---:|---:|---:|---:|---:|
| 3 mois | 46 | 0 | 0,08856 | 0,17408 | 0,21610 |
| **6 mois** | **44** | **0** | **0,18124** | **0,18672** | **0,19582** |
| 12 mois | 49 | 0 | 0,10238 | 0,16694 | 0,21552 |

Les 44 lignes sous 5 % avant correction avec six mois se répartissent entre H03 (37), H46 (3), H32 (2), H28 (1) et H36 (1). H03 comprend 244 essais dont certains reposent sur une liste choisie après coup. La correction statistique ne répare aucune sélection rétrospective des titres. Les lignes incluent des témoins, des paramètres voisins et des doublons. Ces 528 courbes correspondent à **33 études**. Elles ne représentent ni 528 expériences indépendantes ni l’intégralité des essais du projet.

## Périmètre exact

- Le [catalogue](../../../../web/catalogue.html) doit contenir le compte avec une origine archivée en janvier 2018, 10 000 USD juste avant le début et 84 observations mensuelles positives allant jusqu’en décembre 2024. Un solde isolé ou une courbe simplement tronquée dans l’interface ne suffit pas. Pour les 17 séries rééquilibrées de H34 et H35, le recalcul depuis les rendements des portefeuilles retrouve les 1 428 niveaux affichés aux quatre décimales de l’export.
- Les derniers cours de chaque mois ne correspondent pas tous à la même heure. Plusieurs études vont d’ouverture à ouverture. L’indice commun va de clôture à clôture et réinvestit ses dividendes. Les commissions, la fiscalité et les hypothèses d’exécution restent celles de chaque étude. La comparaison commune diffère parfois du test annoncé dans son propre protocole.
- Les trajectoires restent fixées. On rééchantillonne leurs écarts sur les mêmes mois par blocs circulaires, avec 49 999 tirages par longueur de bloc. L’estimation de la dispersion d’une moyenne est exacte sous cette loi de tirage. La loi de tirage elle-même n’est qu’une approximation de l’incertitude du marché. Les sept années, les changements de régime et le choix des méthodes après observation limitent cette approximation.
- Les 528 scores ont une dispersion positive dans chacun des trois calculs. Le contraste interne à H51 est tenu en dehors du maximum. Les intervalles sont individuels, les valeurs p de la dernière colonne du premier tableau sont corrigées en une seule étape pour l’ensemble défini. Aucune inférence sur toutes les hypothèses possibles ni sur les périodes historiques distinctes de H42, H43 et H53 n’en découle.

Les références sur les [essais multiples](https://doi.org/10.1111/1468-0262.00152), les [blocs circulaires](https://statistics.stanford.edu/technical-reports/circular-block-resampling-procedure-stationary-data) et la [comparaison simultanée](https://doi.org/10.1111/j.1468-0262.2005.00615.x) motivent le choix du diagnostic. La [méthode détaillée](../METHODE.md) définit précisément la statistique employée.

## Reproduire sans rejouer les stratégies

Les [1 587 lignes](blocs.csv) et le [récapitulatif des contrôles](controle.json) sont relus de deux façons. Le [premier programme](../../../audit_common_window.py) utilise la base SQLite et additionne les blocs. Le [second](../../../check_common_window.py) repart du graphique HTML, calcule le poids de chaque mois et emploie la covariance des nombres d’occurrences. Il retrouve tous les scores, intervalles et valeurs p aux huit décimales publiées. Les programmes partagent les mêmes données de portefeuille et les mêmes tirages. Leur accord vérifie la traduction mathématique du diagnostic.

```bash
OPENBLAS_NUM_THREADS=1 venv/bin/python -IB reports/audit_common_window.py
OPENBLAS_NUM_THREADS=1 venv/bin/python -IB reports/check_common_window.py
venv/bin/python -IB tests/test_common_window.py
```

## Précision sur le point de départ du 2 janvier 2018

Le critère de « vrai départ » du plan a été appliqué à l’origine du fichier exporté. Il existe une différence avec un redémarrage intégralement en espèces. Les huit [séries de nuit et de conservation de H21 à H23](../anciennes/RELECTURE.md) sont ramenées à 10 000 le 29 décembre 2017. Deux séries H22 sur les actualités commencent en espèces. Les trois comptes de conservation H21, H22 volatilité et H23 portent déjà des positions. Pour les trois séries de nuit correspondantes, les achats de fin décembre et leurs frais entrent dans la première nuit. **Six trajectoires sur 528** sont donc déjà exposées sur le passage à l’année 2018. Ce point limite la portée du rapprochement des montants initiaux.

On a conservé les chiffres publiés et les tirages communs. Le [contrôle de périmètre](PERIMETRE.md) vérifie séparément si ces séries ou une étude particulière suffiraient à expliquer le résultat. Ce tableau donne la **plus petite valeur p après correction** de l’ensemble restant, arrondie à cinq décimales.

| Périmètre des comptes | Nombre | Blocs de 6 mois | Blocs de 3 mois | Blocs de 12 mois |
|---|---:|---:|---:|---:|
| Ensemble d’origine | 528 | 0,18124 | 0,08856 | 0,10238 |
| Six positions du passage d’année omises | 522 | 0,17952 | 0,08668 | 0,10158 |
| H21, H22 et H23 omises | 520 | 0,17864 | 0,08588 | 0,10150 |
| H03 et ses 244 essais omis | 284 | 0,52380 | 0,48692 | 0,26022 |
| Minimum des 33 retraits d’une seule étude | Variable | 0,17330 | 0,08306 | 0,09752 |

Le [fichier des 108 vérifications](perimetre.csv) ne contient aucune comparaison simultanée sous 5 %. Les 108 lignes correspondent à 36 lectures des mêmes observations pour chacune des trois tailles de bloc. Leur accord décrit la stabilité du calcul. Les essais déjà tentés existent toujours. Le [programme](../../../check_common_scope.py) se relit avec `venv/bin/python -IB reports/check_common_scope.py`.
