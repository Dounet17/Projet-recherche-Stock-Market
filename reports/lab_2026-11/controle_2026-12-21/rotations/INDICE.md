# Le choix de l’historique du S&P 500 change-t-il les conclusions ?

**La réponse dépend du résultat examiné.** Pour H53, le compte principal de 1972 à 1996 garde son avantage avec toutes les séries documentées. Le résultat extrême qui suppose la perte intégrale de 24 sorties sans cours dépend de l’indice retenu. Pour H55, la valeur p de l’ensemble de la période face au seul S&P peut passer de part et d’autre de 5 %. Le test principal de 1997 à 2024 reste loin de ce seuil.

[Contrôle indépendant des références et sources](../indice/RAPPORT.md) · [Méthode définie avant le calcul des bornes](METHODE_INDICE.md) · [99 résultats](sensibilite_indice.csv) · [Programme](../../../check_index_probabilities.py)

## H53, une forte avance historique et un scénario extrême fragile

Le compte principal de 10 000 $ atteint **589 080,89 $**. Sa référence d’origine atteint 189 257,29 $. Les huit autres lectures des taux imprimés vont de 187 298,24 $ à 192 145,29 $. Le nombre d’années gagnées passe de 17 sur 25 à 15 ou 16. Cette variation ne remet pas en cause l’avance totale.

Avec une décote portée à 100 % sur les **24 sorties sans cours**, le scénario déjà publié finit à **190 414,03 $**. Face aux valeurs imprimées, l’écart de +1 156,74 $ sur la référence d’origine devient −1 378 $ avec First Trust mensuel ou −1 731 $ avec Wiley. Il reste positif avec First Trust semestriel. Plusieurs autres écarts sont assez proches pour que la précision des chiffres publiés ne suffise pas à déterminer leur signe. Voir les [rapprochements de capitaux](../indice/comparaisons.csv) et les [pièces sur les fusions et retraits](../sorties/RAPPORT.md). Rien ne dit que les montants réellement reçus auraient été nuls ou auraient correspondu à la décote centrale de 10 %.

Les [trois contrôles cumulés de Nareit qui concordent avec les niveaux de 1996 et des années suivantes](../indice/RAPPORT.md) placent aussi l’indice au-dessus de la perte intégrale. Leurs bornes inférieures vont de 191 505 à 192 142 $. Ces contrôles cumulés ne fournissent pas la suite de taux annuels nécessaire au calcul par blocs.

Pour la règle principale, les valeurs p corrigées de la famille H52–H54 dépendent surtout de l’autre référence, celle de Kenneth French. Le tableau encadre les valeurs pour les huit sources, arrondis inclus. Les bornes sont arrondies vers l’extérieur.

| Étude historique | Blocs de 3 ans prévus | Blocs de 1 an | Blocs de 5 ans |
|---|---:|---:|---:|
| H52 | 0,99834 à 0,99873 | 0,99546 à 0,99640 | 0,99796 à 0,99835 |
| H53 | **0,02122 à 0,02124** | **0,05992 à 0,06158** | 0,00044 à 0,00045 |
| H54 | 0,22184 à 0,22193 | 0,25782 à 0,29501 | 0,12038 à 0,12043 |

Avec des blocs de trois ans, le [calcul exact sur la référence secondaire](BLOCS.md) donne 0,0212305 après correction pour les trois études. La plus haute borne du test brut contre les huit versions de l’indice reste sous 0,00516. La seconde référence, plus exigeante, continue de fixer le résultat. Des blocs d’un an font toujours perdre le franchissement du seuil de 5 %. Ni la taille de cette famille, ni les 25 ans d’observations ne résolvent le problème de sélection dans l’ensemble de la recherche.

## H55, une valeur proche du seuil sur les 53 ans

Les taux ci-dessous portent sur la seule comparaison de 1972 à 2024 face au S&P 500, par blocs de trois ans, avant correction. Les niveaux de 1996 à 2024 sont identiques dans les huit calculs. Seule la partie ancienne change. Les trois premières décimales ne permettent pas toujours de lire le franchissement du seuil.

| Historique avant 1997 | Borne sur les taux imprimés | Avec leur arrondi |
|---|---:|---:|
| Archive d’origine, décompte sur ses valeurs enregistrées | 0,048697 à 0,048722 | Non traité |
| Berkshire | 0,049139 à 0,049167 | 0,044890 à 0,053727 |
| First Trust mensuel | 0,050492 à 0,050520 | 0,050003 à 0,051013 |
| First Trust semestriel | 0,047550 à 0,047577 | 0,047082 à 0,048049 |
| Wiley | 0,050958 à 0,050987 | 0,050466 à 0,051482 |
| S&P DJI, quatre compléments pour 1972 réunis | 0,049775 à 0,049866 | 0,049132 à 0,050463 |

Une référence de réinvestissement et une autre peuvent donc faire basculer une lecture isolée. Avec les valeurs archivées de Kenneth French, la [seconde comparaison](bornes.csv) reste au-dessus de 0,05379. Surtout, pour la période principale **1997–2024**, les niveaux externes encadrent la valeur p contre l’indice entre **0,40807 et 0,40855**, précision des publications incluse. H55 reste non concluante.

## Lecture du fichier

Les huit histoires longues réutilisent les mêmes années. Elles servent à évaluer une convention de mesure. Elles ne constituent pas huit essais indépendants. Les [références originales](../indice/sources.csv) donnent les intitulés, documents et pages. Les huit versions des 25 premières années, trois comptes anciens et un compte long, à trois tailles de blocs, donnent 96 lignes. Trois autres comparaisons portent sur le départ de 1997 commun à toutes les versions.

Les colonnes `p_imprime_*` intègrent l’erreur numérique de discrétisation pour les valeurs lues. Les colonnes `p_arrondi_*` ajoutent l’incertitude sur le dernier chiffre publié. La paire `holm3_*` reprend le maximum avec la seconde référence puis le même ajustement que l’étude ancienne. Les bornes n’englobent aucune erreur de collecte en amont. Pour contrôler le fichier, exécuter `venv/bin/python -IB reports/check_index_probabilities.py`. Les [tests sur des exemples énumérables](../../../../tests/test_check_index_probabilities.py) comparent les bornes avec chaque tirage et chaque combinaison des arrondis extrêmes.
