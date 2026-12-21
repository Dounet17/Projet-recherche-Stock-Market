# Contrôle des études existantes du 21 décembre 2026

**Périmètre.** Les 53 études inscrites de H01 à H55, H30 et H31 restant réservées. Les résultats des stratégies comme les périodes ont déjà été vus. La vérification est rétrospective. On ne choisit aucune nouvelle stratégie, aucune nouvelle combinaison et aucun nouveau paramètre de négociation. Cette revue laisse les archives et les verdicts d’origine en place. Les données boursières de 2025 et des années suivantes restent fermées.

## Quatre questions différentes

1. **Le calcul est-il reproductible ?** Vérifier les dates, les unités, les dividendes, les frais, le dernier solde et le rapprochement avec l’article ou le rapport. Une égalité entre deux résumés donne moins d’information qu’une reconstitution des mouvements.
2. **La décision pouvait-elle être prise à temps ?** Examiner les publications déjà accessibles, les sociétés disparues, les dates de cotation, les cours nécessaires, les quantités finançables, le délai de règlement et les prix d’exécution. La disponibilité d’une donnée dans une base actuelle ne prouve pas sa disponibilité à la date du choix.
3. **La comparaison répond-elle à la bonne question ?** Pour le placement, comparer les capitaux finaux à mise égale aux mêmes dates, en nommant l’indice ou le fonds, le traitement des dividendes et la devise. Le nombre d’années gagnées mesure la régularité. Une étude de réaction aux annonces ou de précision des prévisions garde sa propre unité. Une courbe tronquée n’est pas un nouveau départ en espèces.
4. **L’avantage est-il confirmé ?** Distinguer une période de conception, une contre-épreuve historique et un test indépendant réussi après fixation de la règle et du critère. Un second logiciel qui reproduit les choix ne fournit aucune nouvelle période de marché.

## Vérification de H51

La règle centrale et la variante décalée d’une séance étaient toutes deux décrites dans le [protocole de H51](../retail/PROTOCOLE.md). Le second compte était un contrôle de sensibilité. La préférence pour ce compte est postérieure à la comparaison des soldes. Les deux scénarios doivent rester distincts. Aucune mesure de confiance ne permettra ici de promouvoir la variante.

- Repartir des pièces de SPY accessibles avant le mois, isoler les sept lignes et les 200 dernières séances de chaque décision. Refaire le classement et la préparation des ordres en masquant le futur.
- Revoir le rapprochement des enchères, distributions et ordres. Comparer les classements et les montants de transaction à une deuxième archive de clôtures pour les actions disponibles. Rendre compte d’éventuels écarts même sans effet sur la décision.
- Rapprocher les 27 épisodes de détention et les différences quotidiennes entre les deux comptes. Distinguer le supplément que produit le retard de l’écart de chacun des comptes à l’indice. Isoler les gains, pertes et contributions en tenant compte des montants investis.
- Garder le S&P 500 Total Return comme référence principale. SPY acheté en parts entières avec dividendes mis à part offre une comparaison de mise en œuvre. Ces deux références n’ont pas la même convention.

## Incertitude après comparaison de nombreux comptes

Ce volet est défini après consultation des capitaux et avant calcul de ses intervalles. Il s’agit d’un diagnostic complémentaire sur données archivées. Il ne fait partie d’aucun critère d’admission et ne remplace pas les tests publiés.

**Ensemble de comparaison fixé.** Lire dans le catalogue tous les comptes qui publient un vrai départ en janvier 2018, un solde d’entrée de 10 000 USD en décembre 2017, 84 fins de mois strictement positives et une dernière observation en décembre 2024. Cela représente au départ 528 courbes de 33 études. Aucune courbe ramenée à cette base après coup, aucun solde seul. Les variantes, témoins et doublons restent à l’intérieur. Le groupe est un échantillon de ce qu’on pouvait parcourir dans l’interface. Il ne comprend ni toutes les recherches possibles, ni tous les essais du laboratoire. Le nombre de courbes diffère du nombre d’expériences indépendantes.

**Grandeur et contrôles.** Pour chaque compte, travailler sur le logarithme du rapport mensuel de croissance du compte à celle du S&P 500 Total Return. Vérifier que la somme retrouve le logarithme du rapport des capitaux finaux. Le total divisé par sept est un écart logarithmique annuel. Il est distinct de la différence de deux taux de croissance composés. Le compte central, le décalé, le témoin SPY et le rapport décalé sur central seront explicités, quelle que soit la direction de l’écart.

**Tirages communs.** Prendre 49 999 échantillons de 84 mois avec remise en blocs circulaires de 6 mois. Répéter avec des blocs de 3 ou 12 mois. Un générateur NumPy PCG64 de graine 20261221 augmentée de la longueur du bloc tire les débuts de bloc. Tous les comptes sont confrontés aux mêmes mois dans chaque tirage pour conserver leurs dépendances. Les comptes restent figés, seules leurs observations sont rééchantillonnées. Les intervalles bilatéraux à 95 % sont les quantiles 2,5 % et 97,5 % des moyennes rééchantillonnées.

**Sensibilité à la sélection.** Centrer les écarts de chaque compte sur leur moyenne observée. Le score de chaque compte est la moyenne, divisée par l’écart-type théorique des moyennes rééchantillonnées sous cette loi de blocs. L’échelle reste fixe par compte pour chaque longueur. Écarter du calcul du maximum les échelles numériquement nulles, les recenser et expliquer le traitement. Rapporter la part unilatérale des tirages centrés dont le score atteint le score observé pour le même compte, puis celle dont le maximum sur la famille l’atteint. Dans les deux cas, ajouter une unité au numérateur et au dénominateur. Pour le contraste direct entre les deux variantes H51, présenter seulement le diagnostic apparié. On ne rajoute pas de nouvelle stratégie à l’ensemble. Le calcul du maximum est une correction en une étape. Il n’implémente pas une procédure séquentielle.

Les [travaux de White sur la sélection après essais multiples](https://doi.org/10.1111/1468-0262.00152), les [blocs circulaires de Politis et Romano](https://statistics.stanford.edu/technical-reports/circular-block-resampling-procedure-stationary-data) et la [comparaison simultanée de Romano et Wolf](https://doi.org/10.1111/j.1468-0262.2005.00615.x) motivent ce diagnostic. Les observations sont courtes, les marchés changent, l’échantillon a été parcouru et le choix des stratégies dépend en partie des résultats. L’approximation par blocs suppose une stabilité qui n’est pas acquise. Aucun pourcentage ne représente une probabilité de battre l’indice à l’avenir. Les tirages ne génèrent ni nouvelles sociétés, ni nouvelles crises, ni nouvelles observations indépendantes.

## Autres contrôles

- Vérifier les calculs historiques H46 à H55 déjà lancés, les fenêtres, les frais et les retraits sans cours. Rapprocher les titres retirés des pièces documentaires retrouvées, sans modifier le règlement simulé.
- Pour chaque étude ancienne, indiquer le niveau atteint par la relecture, son constat, une réserve spécifique et la pièce qui le justifie.
- Contrôler les filtres de validation, les sources et les liens entre les fiches et le graphe. Le verdict doit rester attaché au test d’origine, y compris si la date ou le témoin affiché change.
- Exécuter les tests du dépôt dans des processus séparés, sans appel de marché, et les parcours du site local dans les moteurs de navigateur disponibles. Distinguer les tests logiciels, les rapprochements comptables et l’évidence statistique.
