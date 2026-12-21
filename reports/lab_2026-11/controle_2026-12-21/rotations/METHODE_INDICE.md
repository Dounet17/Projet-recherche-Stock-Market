# Vérifier l’influence de la série de référence sur les valeurs p

Ce contrôle de sensibilité est décidé après consultation du rapport d’origine et des écarts de capitaux signalés dans la [relecture de l’indice](../indice/). Les calculs de probabilité correspondants restent à faire. Il ne modifie aucun portefeuille, aucune règle de décision ou fenêtre de test. L’étude publiée garde sa référence d’origine. Ce complément vise à localiser les conclusions qui changeraient avec les conventions documentées du S&P 500 ou la précision de leurs chiffres.

## Séries et périodes

Prendre les années des [publications historiques](../indice/publications.csv) telles que retranscrites. Pour 1972–1996, examiner séparément les quatre colonnes continues de Berkshire, First Trust avec réinvestissement mensuel ou semestriel, et Wiley. Examiner aussi la colonne S&P DJI pour 1973–1996 avec chacune des quatre valeurs de 1972. La première année incomplète du tableau S&P DJI n’est jamais traitée comme une année civile. Garder les huit résultats, sans choisir le plus favorable.

Pour 1997–2024 conserver, dans toutes les comparaisons, le rapport des [niveaux externes de fin d’année](../indice/niveaux.csv) en commençant par celui du 31 décembre 1996. Prendre comme demi-largeur d’arrondi une demi-unité du dernier chiffre publié, soit 0,005 point d’indice pour un niveau ou 0,005 point de pourcentage pour un taux. Berkshire publie au dixième de point de pourcentage, donc utiliser 0,05 point.

Relire les séries annuelles centrales de H52, H53, H54 sur la fenêtre historique de 25 ans et de H55 sur ses deux fenêtres de 53 ans et 28 ans. Conserver les blocs de 3, 1 et 5 ans tels que publiés. Pour la famille de trois, combiner chaque résultat avec la seconde référence issue des données de Kenneth French, inchangée, puis appliquer le même ajustement de Holm. Le scénario de perte intégrale reste un calcul de capital, sans test de probabilité supplémentaire.

## Calcul

Réutiliser le [décompte par blocs](METHODE_BLOCS.md) avec un pas de 0,00001. Pour chaque tirage, soustraire de chaque bloc de longueur b une fraction 2b/n de la somme des n écarts observés. La somme de ces contributions atteint zéro exactement quand la somme tirée atteint le double de la somme observée. Le coefficient de l’année i dans la contribution du bloc vaut 1 − 2b/n à l’intérieur du bloc, et −2b/n à l’extérieur.

Pour chaque référence et chaque ligne, donner les bornes calculées sur les valeurs imprimées, puis des bornes prudentes tenant compte de leurs arrondis. Selon le signe du coefficient de chaque année, employer le plus faible ou le plus fort écart plausible pour encadrer la contribution de chaque bloc. Propager par récurrence les minima et les maxima. Les extrêmes de plusieurs blocs ou de deux variations voisines d’indice ne sont pas forcément réalisables en même temps. Une enveloppe qui contient 5 % signifie seulement qu’elle ne permet pas de trancher. Les incertitudes sur les données des sociétés, les méthodes de réinvestissement et la sélection des règles sont hors de ce calcul.

Publier les sources et toutes les lignes. Ne changer aucun verdict du registre. Vérifier la récurrence sur de petits cas par énumération, y compris les égalités, le dernier bloc partiel et les extrêmes d’arrondi.
