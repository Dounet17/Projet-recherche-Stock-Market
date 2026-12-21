# Vérifier l’effet du nombre de tirages sur les résultats déjà publiés

Complément à la [méthode de contrôle](../METHODE.md) du 21 décembre 2026. Décision prise après lecture des valeurs p publiées et avant calcul des bornes numériques. L’objet est de distinguer l’erreur liée aux 49 999 tirages du choix des années et de la longueur des blocs. Les mêmes comptes, références, dates, blocs et critères sont conservés. Le résultat ne permet ni de retenir un autre critère de succès ni de changer un verdict.

## Périmètre

- H52, H53, H54 sur la contre-épreuve de 25 ans et H55 sur ses deux fenêtres de 28 et 53 ans, face aux deux références de chacun des [comptes anciens](../../early_rotation/results/inference.csv) et [comptes longs](../../long_rotation/results/inference.csv). Toutes les longueurs de bloc publiées de un, trois et cinq ans.
- Les quatre [comparaisons H51](../selection/RESULTATS.md) explicitées dans le contrôle de sélection, avec les mêmes blocs de trois, six et douze mois. Seulement la valeur unilatérale individuelle, sans tenter de séparer les 528 séries lors de la comparaison multiple. Le maximum commun a déjà été vérifié avec les tirages partagés.

## Procédé numérique

Pour une série de n écarts logarithmiques de somme S, chaque point de départ d’un bloc circulaire a le même poids. Tirer des blocs entiers indépendants et un dernier bloc coupé s’il reste des observations. La moyenne tirée recentrée est supérieure ou égale à la moyenne observée exactement lorsque la somme tirée atteint 2 S. On encadre la fraction de toutes les combinaisons satisfaisant ce critère sans générateur aléatoire.

Chaque bloc a une somme ramenée sur une grille par défaut. Retenir la borne inférieure sur cette grille. Pour k blocs tirés, l’écart cumulé est alors inférieur ou égal à k pas, hors marge numérique. La récurrence commence avec toute la masse en zéro. À chaque étape, décaler les masses du pas correspondant à chaque bloc possible et diviser par n. Conserver des entiers en arrondissant chaque masse vers le bas. La masse totale manquante est intégralement ajoutée à la borne supérieure de la probabilité recherchée.

Utiliser une grille de 0,00001 en unité logarithmique par somme de bloc. Pour une observation au bord d’une maille, élargir l’encadrement au lieu d’attribuer l’égalité à la mauvaise maille. Les comptes ont la précision des archives. Une petite erreur d’arrondi à la publication reste possible. Si un intervalle traverse le seuil concerné de 5 %, refaire uniquement le contrôle numérique concerné avec une grille plus fine et conserver les deux résultats.

Pour H52–H54, prendre le maximum sur les deux références puis appliquer la correction de Holm aux trois règles, sur les bornes inférieures puis supérieures. Pour H55, conserver les valeurs séparées. La convention qui ajoute une unité au numérateur et au dénominateur dans les tirages publiés est propre à l’estimation aléatoire. Le calcul de la loi par récurrence cible directement la masse conditionnelle.

Ce contrôle ne mesure pas l’erreur de choix d’un modèle statistique. Il garde les mêmes hypothèses de stabilité temporelle que le [diagnostic par blocs](../METHODE.md). Même une probabilité conditionnelle connue exactement ne rend pas les observations de marché plus nombreuses ou indépendantes.
