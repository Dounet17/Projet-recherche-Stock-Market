# Les 49 999 tirages suffisent-ils à reproduire le diagnostic ?

**Les différences importantes proviennent de la durée des blocs et des années examinées.** Pour H53, le critère annoncé sur 1972–1996 reste satisfait quand on remplace le tirage aléatoire de blocs de trois ans par le décompte exact de leurs combinaisons. Avec des blocs d’un an, la valeur p corrigée reste supérieure à 5 %. Les résultats de H51 et du test principal de H55 restent très au-dessus de ce seuil même avant correction.

Il s’agit d’un contrôle des calculs sur les observations déjà publiées. Un décompte exhaustif du rééchantillonnage ne rend pas le marché futur prévisible. La [méthode de contrôle](METHODE_BLOCS.md) a été écrite après lecture des résultats d’origine. Les hypothèses de stabilité de la loi par blocs demeurent les mêmes que dans le [diagnostic de sélection](../METHODE.md).

## H53, vingt actions, 1972–1996

Le critère retient la moins favorable des deux comparaisons, contre le S&P 500 et le marché américain de Kenneth French. On applique ensuite la correction de Holm aux trois études H52, H53 et H54. Les intervalles ci-dessous encadrent une probabilité de tirage conditionnelle aux observations. Ils ne mesurent pas la confiance dans la performance de l’investissement.

| Durée du bloc | Valeur p corrigée publiée | Valeur p corrigée par décompte ou encadrement |
|---|---:|---:|
| Un an | 0,05778 | Entre 0,05992 et 0,05999 |
| **Trois ans, critère annoncé** | **0,02094** | **0,02123050** |
| Cinq ans | 0,00054 | 0,00044882 |

Pour les 25 années, le calcul central tire huit blocs de trois ans et une année du neuvième bloc. Chaque début a 25 possibilités, y compris les raccords circulaires. Il y a donc **3 814 697 265 625** séquences de départs équiprobables. Le [compteur exact](../../../count_early_blocks.py) travaille avec les rapports de capitaux écrits dans le fichier annuel, sous forme de fractions. Il regroupe les permutations qui donnent le même produit et conserve leur multiplicité.

- Face au S&P 500, 15 610 470 426 séquences atteignent le seuil du test centré, soit 0,00409219.
- Face au marché américain de French, 26 995 976 138 séquences l’atteignent, soit 0,00707683.
- Pour cette durée, H53 a la plus petite valeur des trois tests conjoints. La correction multiplie donc la seconde probabilité par trois. La valeur de H52 atteint 0,99863 après correction et celle de H54 atteint 0,22188.
- La sensibilité indicative à l’ensemble des 52 inscriptions au moment du test donne environ 0,3680 pour H53 en multipliant le résultat conjoint par 52. La famille de trois études annoncée et l’ensemble des recherches parcourues répondent à deux questions différentes.

Cette vérification explique pourquoi H53 peut être une réussite historique sous son protocole tout en restant incertaine. Elle conserve les [conventions de règlement des titres disparus](../sorties/) et ne résout pas la [faiblesse de la prolongation H55](../../long_rotation/RESULTATS.md).

## H51 et H55

| Comparaison | Période | Durée du bloc | Valeur p individuelle publiée | Encadrement sans aléa de simulation |
|---|---|---|---:|---:|
| H51 centrale contre indice | 2018–2024 | 6 mois | 0,24858 | 0,24479 à 0,24486 |
| H51 décalée contre indice | 2018–2024 | 6 mois | 0,18672 | 0,18498 à 0,18504 |
| H51 décalée contre centrale | 2018–2024 | 6 mois | 0,19582 | 0,19600 à 0,19628 |
| SPY en parts entières contre indice | 2018–2024 | 6 mois | 0,99910 | 0,99923 à 0,99926 |
| **H55 contre indice, période principale** | **1997–2024** | **3 ans** | **0,40804** | **0,40827 à 0,40834** |
| H55 contre marché de French | 1997–2024 | 3 ans | 0,43926 | 0,43874 à 0,43882 |
| H55 contre indice, historique complet | 1972–2024 | 3 ans | 0,04804 | 0,04869 à 0,04873 |
| H55 contre marché de French, historique complet | 1972–2024 | 3 ans | 0,05304 | 0,05379 à 0,05382 |

La valeur proche du seuil pour H55 sur 53 ans inclut les 25 années de réussite historique de H53. Sur les seules années suivantes, la valeur reste proche de 0,41. Sur 53 ans, les blocs d’un an et de cinq ans donnent tous deux une valeur supérieure à 0,05 contre l’indice. Pour H51 la probabilité individuelle est déjà élevée, sans la [correction sur les 528 comptes](../selection/RESULTATS.md).

## Pourquoi le chiffre publié peut-il sortir de l’encadrement ?

L’estimation publiée repose sur 49 999 répétitions et ajoute une unité au numérateur et au dénominateur. Elle varie avec la suite de nombres aléatoires. Le nouvel encadrement porte sur la masse de toutes les possibilités avant tirage. Sa largeur provient de la discrétisation numérique. La probabilité estimée sur un échantillon de tirages peut donc se trouver en dehors de cet intervalle étroit, sans aucune erreur dans le programme d’origine.

Le [calcul de la distribution](../../../check_block_probabilities.py) traite les 42 comparaisons individuelles prévues par la note de méthode, y compris les sensibilités. Les bornes sont arrondies vers l’extérieur dans les tableaux. Le [fichier complet](bornes.csv) donne les valeurs avant cet arrondi. La masse totale perdue par troncature des entiers est inférieure à 0,000000002 pour chaque ligne et ajoutée à la borne supérieure. Aucun encadrement ne traverse 0,05. Le second programme retrouve un nombre exact de séquences dans les bornes pour les douze comparaisons de H52 à H54 en blocs de trois et cinq ans. Il ne fait intervenir ni grille ni approximation des logarithmes.

```bash
venv/bin/python -IB reports/check_block_probabilities.py
venv/bin/python -IB reports/count_early_blocks.py
venv/bin/python -IB tests/test_block_probabilities.py
```
