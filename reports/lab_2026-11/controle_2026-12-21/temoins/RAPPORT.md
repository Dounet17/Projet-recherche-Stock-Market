# H51 face à l’achat puis à la conservation de SPY

**La variante décalée a plus que doublé le capital du compte SPY dans la simulation.** La comparaison au S&P 500 avec dividendes réinvestis donne un rapport de 1,87. Le capital placé derrière l’indice pendant 324 séances consécutives finit pourtant devant lui. Ces trois observations concernent les mêmes sept années, déjà connues à la conception de H51.

## Les deux placements passifs

À mise égale de 10 000 USD, du 29 décembre 2017 au 31 décembre 2024, le compte SPY achète 35 parts le 3 janvier 2018 puis les conserve jusqu’à la liquidation. Il garde 528,81 USD d’espèces et met les dividendes de côté. Le calendrier du premier achat de H51 décalée est différent, le 4 janvier. Les deux comptes achetables supportent les mêmes tarifs, la même marge pour préparer un achat et la même convention de revenus. Le coût total varie avec le nombre d’ordres.

| Placement | Capital final | Profit sur la mise | Croissance composée annuelle | Pire baisse depuis un sommet |
|---|---:|---:|---:|---:|
| H51 centrale | 41 172,18 $ | 31 172,18 $ | 22,41 % | −41,41 % |
| H51 décalée | 46 408,91 $ | 36 408,91 $ | 24,52 % | −41,73 % |
| S&P 500 avec dividendes | 24 769,64 $ | 14 769,64 $ | 13,83 % | −33,79 % |
| SPY, parts entières et revenus à part | 22 506,50 $ | 12 506,50 $ | 12,29 % | −31,30 % |

La référence principale reste l’indice. Les 2 263,14 USD qui séparent l’indice du compte SPY s’expliquent à 94 % par le délai initial, les liquidités et les revenus non réinvestis. En composant les [rendements publiés du fonds](../indice/RAPPORT.md), on obtient environ 24 563 USD avec réinvestissement. Une comparaison annoncée comme « deux fois le S&P 500 » serait donc inexacte. Voir la [décomposition de l’écart](../../retail/AVANCE.md), le [journal des comptes](../../retail/results/accounts.csv) et les [sommes à recevoir](../reglements/RAPPORT.md). Les montants comprennent les frais du modèle et ne déduisent pas la fiscalité du porteur.

## Pendant combien de temps aurait-on vu un retard ?

Les deux premières colonnes de décompte comparent les **rendements** sur chaque mois ou année civile. Les deux suivantes comparent la **valeur totale des comptes** à la fin de chaque séance. Ces deux lectures ne coïncident pas nécessairement. Une égalité coupe une suite de retard.

| Compte et témoin | Mois gagnés sur 84 | Années gagnées sur 7 | Séances derrière sur 1 761 | Plus longue suite | Dates de la suite |
|---|---:|---:|---:|---:|---|
| Centrale face à l’indice | 44 | 5 | 429 | 268 | 14/12/2018 – 08/01/2020 |
| Centrale face à SPY | 44 | 5 | 312 | 263 | 14/12/2018 – 31/12/2019 |
| Décalée face à l’indice | 45 | 4 | 504 | 324 | 21/11/2018 – 09/03/2020 |
| Décalée face à SPY | 44 | 5 | 404 | 270 | 14/12/2018 – 10/01/2020 |

En 2019, la variante décalée gagne 31,16 %, SPY 28,71 % et l’indice 31,49 %. Cette année change donc de colonne selon le témoin. En 2022, la baisse de 8,87 % de la variante représente une victoire relative face aux deux témoins. [Les quatre comparaisons année par année](annees.csv)

Le 11 septembre 2019, le compte décalé vaut 22,87 % de moins que l’indice. Son plus grand retard en dollars arrive le 23 février 2022, à 2 656,45 USD. Le sommet suivi d’une baisse de 41,73 % se rapporte au propre capital du compte, indépendamment de l’indice. Les [quatre bilans quotidiens](comptes.csv) distinguent ces notions. Des séances voisines ne constituent pas des répétitions indépendantes.

## Une conclusion qui tient au choix du témoin ?

Le tableau donne les bornes, arrondies vers l’extérieur, de la valeur p unilatérale individuelle sous la loi centrée des blocs de six mois. La colonne en points utilise le logarithme du rapport final divisé par sept. Elle diffère de la soustraction des deux taux composés.

| Comparaison | Avance à l’arrivée | Écart logarithmique annuel | Valeur p individuelle |
|---|---:|---:|---:|
| Centrale face à l’indice | +16 402,54 $ | +7,26 points | 0,24479 à 0,24486 |
| Centrale face à SPY | +18 665,68 $ | +8,63 points | 0,20848 à 0,20854 |
| Décalée face à l’indice | +21 639,27 $ | +8,97 points | 0,18498 à 0,18504 |
| Décalée face à SPY | +23 902,41 $ | +10,34 points | 0,15400 à 0,15405 |

Même la comparaison au SPY pénalisé par les espèces reste au-dessus de 0,05 avec les trois durées de blocs. Ce constat est descriptif. Le test suppose une stabilité temporelle incertaine et laisse la sélection antérieure des stratégies de côté. La valeur p ne dit ni la probabilité de perdre, ni celle de gagner à l’avenir. La [comparaison simultanée](../selection/RESULTATS.md) utilise le S&P 500 comme référence pour toutes les courbes et des tirages communs. Son estimation individuelle de 0,18672 pour la variante décalée fluctue légèrement autour de la valeur vérifiée sans tirages.

Le [vérificateur](../../../check_retail_references.py) relit les fichiers dont les empreintes figurent au [manifeste](../../retail/results/manifest.json), retrouve les 85 points des quatre séries, les décomptes et les [douze lois de blocs](blocs.csv). La récurrence en entiers encadre la probabilité. Un second calcul vérifie séparément les poids, moyenne, variance et queues sur la grille. Il forme la distribution d’une somme de bloc à partir des logarithmes des niveaux, élève sa transformée de Fourier à la puissance du nombre de blocs, puis l’inverse avec un remplissage par des zéros empêchant tout repliement. La transformée sert uniquement au contrôle numérique. Les bornes proviennent de la [méthode entière](../rotations/METHODE_BLOCS.md).

## Et si l’on tirait un nom au hasard dans la liste de l’époque ?

Les [témoins déjà tirés](aleatoires.csv) reproduisent le calendrier d’exécution du **compte central**. Pour le premier groupe, on tire un nom parmi les sept, puis on lui applique les deux filtres. Pour le second, on conserve les mois où H51 vise un titre et l’on tire parmi les titres admissibles ces mois-là.

| Groupe de 10 000 parcours | Capital médian | Devant l’indice | Devant H51 centrale | Ordres médians |
|---|---:|---:|---:|---:|
| Tirage avant les filtres | 17 197 $ | 2 016 | 250 | 100 |
| Tirage aux mêmes mois d’activité | 28 389 $ | 6 255 | 1 980 | 122 |

Avec les mêmes mois d’activité, environ un parcours sur cinq dépasse le compte central. Les tirages changent plus souvent de titre et paient davantage de passages d’ordres que la centrale, qui en compte 54. Cette comparaison mélange sélection, attentes et coûts. Elle ne permet pas de classer la variante décalée. Les quantiles et décomptes ont été rapprochés des 20 000 soldes sans refaire de tirage. La [reconstitution des transactions](../../retail/RELECTURE.md) examine séparément la génération des parcours.

Reproduction locale suivant la [méthode annoncée](METHODE.md) avec `venv/bin/python -IB reports/check_retail_references.py`. Aucun prix ultérieur à 2024 ni nouvelle décision de portefeuille.

## Pouvait-on refaire les ordres sans connaître les soldes de la veille ?

**Oui, sur les deux calendriers archivés.** Le premier [contrôle des instructions](../../retail/CHRONOLOGIE.md) reconstruit les ordres à partir des états du compte arrêtés chaque veille. Le [second contrôle](../../../check_retail_sequence.py) retire même cette information. La [note de méthode](SEQUENCE.md) date ce complément après lecture des résultats.

L’unique entrée de trésorerie est le dépôt initial de 10 000 USD par compte. À chaque première séance du mois, le programme reprend les pièces SEC, l’appartenance à l’indice, les 200 dernières séances et les seules divisions déjà effectives. Il compte les séances d’attente au fil du calendrier et fige l’instruction de la veille avant d’ouvrir l’enchère du lendemain. La vente du 31 décembre 2024 est programmée le 30. Les dividendes n’interviennent jamais dans la capacité d’achat. Les [droits séparés](../reglements/RAPPORT.md) sont donc vérifiés à part.

Le programme de reconstitution s’exécute dans un processus distinct. Les chemins des journaux, de la base et des pages lui sont interdits. Les lectures Arrow portent uniquement sur les fichiers autorisés, avec projection et filtrage des champs. Le programme contrôle les dates reçues. Le premier processus s’arrête avant que le lecteur ne confronte les enregistrements à H51. Il n’importe aucun moteur de négociation. Ces précautions permettent de repérer une dépendance accidentelle aux résultats. Ce dispositif n’est pas conçu pour isoler du code malveillant.

| Pièce vérifiée | Rapprochements exacts | Contrôles sur copies modifiées |
|---|---:|---:|
| Choix mensuel commun aux deux calendriers | 84 sur 84 | 168 sur 168 |
| Instructions et constats d’enchère | 108 sur 108 | 972 sur 972 |
| États aux dates d’apport, signal, préparation ou exécution | 358 sur 358 | 1 074 sur 1 074 |

Les 358 états couvrent 165 dates de la règle centrale et 193 de la variante décalée. Plusieurs étapes peuvent coïncider le même jour. Les 648 lectures Arrow comprennent le calendrier, les identifiants, les prix et les divisions. Les frais cumulés, les quantités et les espèces hors droits concordent dans les deux livres.

Les contrôles négatifs changent **une seule cellule** d’une copie du journal à chaque passage. Pour les choix, ils remplacent le jour de dépôt par le premier jour du mois ou le titre choisi par SPY. Pour les ordres, ils placent la préparation le jour de l’exécution ou ajoutent une unité à chacun de huit champs numériques, séparément. Pour les états, ils ajoutent une action ou un centime au solde ou aux frais. Les 2 214 incohérences ont été détectées. Ces essais vérifient la sensibilité du rapprochement à ces erreurs précises. Une erreur commune aux deux sources pourrait encore passer inaperçue.

Ce contrôle partage les fonctions de lecture de la première étude de chronologie. Il retire sa dépendance aux soldes et aux positions publiés. Il ne garantit ni la diffusion des données brutes sans correction ultérieure, ni l’accès aux [ordres chez un intermédiaire](../reglements/OFFRE.md), ni un rendement futur.

```bash
OPENBLAS_NUM_THREADS=1 venv/bin/python -IB reports/check_retail_sequence.py
venv/bin/python -IB tests/test_retail_sequence.py
```
