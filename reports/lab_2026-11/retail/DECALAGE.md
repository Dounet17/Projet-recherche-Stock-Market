# H51 · D’où viennent les 5 236,73 USD d’avance du compte décalé ?

Sur 10 000 USD au départ, le [compte décalé d’une séance](results/accounts.csv) termine 2018–2024 à **46 408,91 USD** et le compte central à **41 172,18 USD**. Le décalé termine donc 12,72 % au-dessus du central. Son recul maximal est légèrement plus prononcé, −41,73 % contre −41,41 %. Les deux suivent exactement les mêmes 84 décisions mensuelles.

L’avantage en dollars se concentre sur trois épisodes. **Les deux plus favorables au décalage sont des pertes dans les deux comptes.** Les écarts documentent ce qui s’est produit sur cette période. Ils ne suffisent pas à établir qu’attendre une séance améliore les résultats futurs.

L’indice commun des [résultats mensuels](results/monthly.csv) termine à 24 769,64 USD. L’avance sur cet indice atteint donc 21 639,27 USD pour le décalé, dont 16 402,54 USD déjà présents dans le central. Toute l’attribution ci-dessous porte sur la différence entre les deux comptes H51, en USD, frais et distributions compris. Un signe positif favorise le décalé.

## Trois épisodes et un contre-exemple

| Épisode | Résultat central | Résultat décalé | Écart |
|---|---:|---:|---:|
| Tesla, novembre 2021 à mai 2022 | −5 336,40 | −3 170,68 | **+2 165,72** |
| Nvidia, novembre à décembre 2024 | −2 646,91 | −827,83 | **+1 819,08** |
| Meta, mars à avril 2024 | −1 149,37 | +20,98 | **+1 170,35** |
| Meta, décembre 2023 à février 2024 | +10 063,94 | +8 712,21 | **−1 351,73** |

- **Tesla.** Le central achète 17 actions à 1 222,09 USD le 5 novembre 2021. Le décalé en achète 15 à 1 162,94 USD le 8. La baisse entre ces achats coûte 1 005,55 USD au central seul. Les deux actions supplémentaires lui coûtent encore 507,38 USD sur l’intervalle commun. La hausse de 909,25 à 952,62 USD entre les ventes bénéficie aux 15 actions du décalé, soit 650,55 USD. Avec 2,24 USD d’économie de frais, l’avance cumulée passe de −2 128,75 à +36,97 USD.
- **Nvidia.** Le 3 décembre 2024, le central vend à 140,26 USD. Le décalé conserve 314 actions jusqu’au 4 et les vend à 145,14 USD. La différence de 4,88 USD par action apporte 1 532,32 USD bruts. Une fois les 22,79 USD de frais de cette vente déduits, **l’écart augmente de 1 509,53 USD le 4 décembre**, sa plus forte variation quotidienne favorable. Les frais du central ont déjà été pris le 3.
- **Meta.** Le décalage des achats et ventes de mars et avril 2024 apporte respectivement 468,00 et 693,38 USD bruts. L’épisode précédent sur le même titre illustre le risque inverse. Du 2 au 5 février, le cours de vente passe de 474,99 à 459,41 USD. Les 69 actions encore détenues par le décalé perdent 1 075,02 USD. Les deux comptes bénéficient pourtant d’une forte hausse sur la totalité de cet épisode.

## Concentration

Quinze épisodes creusent l’écart en faveur du décalé pour **+9 826,93 USD**. Douze le réduisent pour **−4 590,20 USD**. Les trois premiers apportent 5 155,15 USD, soit **52,46 % des contributions positives et 98,44 % du solde net**. Le second pourcentage est élevé parce que les autres contributions se compensent presque. Les 24 autres épisodes totalisent +81,58 USD. Ce calcul additionne les écarts observés, sans retirer la moindre opération des comptes.

Les quatre épisodes Nvidia apportent ensemble +3 510,81 USD, soit 67,04 % du solde net. En ajoutant l’unique épisode Tesla, la contribution atteint +5 676,53 USD. Le reste des titres représente collectivement −439,80 USD.

Un montant en dollars dépend du capital de départ de chaque épisode. Pour vérifier ce point, on peut comparer les variations du rapport des deux comptes, mesurées entre deux dates successives où les positions sont soldées. La somme des variations de `100 × ln(décalé / central)` atteint 11,97. Les mêmes trois épisodes apportent 17,32 sur 34,09 de contributions positives, soit **50,81 %**. Cet indicateur relatif retrouve donc la concentration observée en dollars. Ces unités logarithmiques ne s’interprètent pas directement comme un pourcentage de gain.

## À quel moment l’écart se forme-t-il ?

Sur 1 761 séances à partir de janvier 2018, le décalé est derrière 1 101 fois, devant 659 fois et à égalité une fois. Le 1er septembre 2021, il accuse jusqu’à 2 848,11 USD de retard. Il reste derrière pour la dernière fois le 4 mars 2024. L’écart culmine à +5 471,55 USD le 11 décembre 2024.

| Année | Central | Décalé | Écart fin | Variation de l’écart |
|---|---:|---:|---:|---:|
| 2018 | 9 163,57 | 8 804,11 | −359,46 | −359,46 |
| 2019 | 12 131,26 | 11 547,31 | −583,95 | −224,49 |
| 2020 | 18 242,63 | 16 308,11 | −1 934,52 | −1 350,57 |
| 2021 | 19 663,55 | 18 754,33 | −909,22 | 1 025,30 |
| 2022 | 16 769,99 | 17 091,69 | 321,70 | 1 230,92 |
| 2023 | 24 804,05 | 25 617,40 | 813,35 | 491,65 |
| 2024 | 41 172,18 | 46 408,91 | 5 236,73 | 4 423,38 |

La progression de l’écart en 2024 atteint **4 423,38 USD**, soit 84,47 % du solde final. Décembre 2024 représente à lui seul +2 107,97 USD, contre −1 204,11 USD en septembre 2020, le mois le plus défavorable au décalé. Les variations annuelles comprennent les positions en cours au changement d’année. Elles mesurent le même écart selon un découpage différent de celui des épisodes.

## Rapprochement des montants

Les [ordres archivés](results/orders.csv) montrent 27 achats et 27 ventes exécutés pour chaque compte. Pour une entrée depuis les espèces, le central achète à la séance suivant le signal et le décalé à la deuxième séance. Pour un changement de titre, l’ancien est vendu aux séances 1 et 2, le suivant acheté aux séances 4 et 5. La liquidation finale de Meta intervient pour les deux comptes le 31 décembre 2024. Ainsi, 53 des 54 ordres de chaque journal sont décalés d’une séance entre les deux comptes.

| Composante de l’écart | USD | Convention de calcul |
|---|---:|---|
| Entrée | +2 452,04 | Opposé du gain de cours des actions du central entre les deux achats |
| Détention commune | +267,82 | Différence de quantités multipliée par la variation du titre pendant la détention commune |
| Sortie | +2 551,88 | Gain de cours des actions du décalé entre les deux ventes |
| Distributions | −37,87 | 195,87 pour le décalé contre 233,74 pour le central |
| Frais | +2,86 | 529,78 pour le central contre 526,92 pour le décalé |
| **Écart final** | **+5 236,73** | **46 408,91 moins 41 172,18** |

Les 27 intervalles d’entrée et les 26 intervalles de sortie pendant lesquels un seul compte est investi représentent au total +5 003,92 USD bruts. Les quantités à l’achat diffèrent 23 fois sur 27. Sur la partie commune, les comptes possèdent le même titre et la valorisation unitaire concorde. Pour Nvidia, la division par dix du cours unitaire du 10 juin 2024 porte les positions de 42 et 43 titres à 420 et 430 titres. Les distributions sont affectées à l’épisode qui ouvre les droits, y compris si elles figurent le jour de la vente.

Les quantités entières dépendent des soldes hérités des épisodes précédents et des conditions de préparation de chaque ordre. Ces éléments interviennent également dans les montants d’entrée et de sortie. Les 267,82 USD de détention commune ne mesurent donc pas à eux seuls l’effet des arrondis en actions entières.

## Détail des 27 épisodes

La première date ou quantité concerne le central, la seconde le décalé. Le cumul est observé après les deux ventes. La colonne « Commun » mesure l’écart de gains de cours pendant l’intervalle de détention partagé.

| Titre | Achat central / décalé | Vente centrale / décalée | Titres achetés | Entrée | Commun | Sortie | Div. | Frais | Écart | Cumul |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| MSFT | 2018-01-03 / 2018-01-04 | 2018-02-02 / 2018-02-05 | 110 / 110 | −83,60 | 0,00 | −415,80 | 0,00 | 0,16 | −499,24 | −499,24 |
| AMZN | 2018-02-07 / 2018-02-08 | 2018-11-02 / 2018-11-05 | 6 / 6 | 397,68 | 0,00 | −226,38 | 0,00 | 0,31 | 171,61 | −327,63 |
| AAPL | 2018-11-07 / 2018-11-08 | 2018-12-04 / 2018-12-06 | 56 / 53 | 81,76 | 95,40 | −104,41 | −40,88 | 0,66 | 32,53 | −295,10 |
| JNJ | 2018-12-10 / 2018-12-11 | 2019-01-03 / 2019-01-04 | 66 / 65 | −81,84 | 20,78 | 137,15 | 0,00 | 0,02 | 76,11 | −218,99 |
| BRK.B | 2019-01-08 / 2019-01-09 | 2019-03-04 / 2019-03-05 | 43 / 42 | −2,58 | −5,44 | −14,28 | 0,00 | 0,20 | −22,10 | −241,09 |
| JNJ | 2019-03-07 / 2019-03-08 | 2019-04-02 / 2019-04-03 | 62 / 61 | 11,16 | 0,35 | −32,94 | 0,00 | 0,15 | −21,28 | −262,37 |
| MSFT | 2019-04-05 / 2019-04-08 | 2019-05-02 / 2019-05-03 | 72 / 70 | −2,88 | −12,56 | 188,30 | 0,00 | 0,15 | 173,01 | −89,36 |
| FB | 2019-05-07 / 2019-05-08 | 2019-08-02 / 2019-08-05 | 46 / 47 | 10,58 | −0,52 | −342,63 | 0,00 | −0,02 | −332,59 | −421,95 |
| MSFT | 2019-08-07 / 2019-08-08 | 2019-10-02 / 2019-10-03 | 67 / 64 | −241,87 | 12,72 | 104,32 | −1,38 | 0,24 | −125,97 | −547,92 |
| AAPL | 2019-10-07 / 2019-10-08 | 2020-04-02 / 2020-04-03 | 39 / 37 | 103,74 | −41,06 | −130,24 | −3,08 | 0,58 | −70,06 | −617,98 |
| MSFT | 2020-04-07 / 2020-04-08 | 2020-05-04 / 2020-05-05 | 58 / 55 | −95,12 | −41,13 | 105,60 | 0,00 | 0,41 | −30,24 | −648,22 |
| AMZN | 2020-05-07 / 2020-05-08 | 2020-09-02 / 2020-09-03 | 4 / 4 | −48,00 | 0,00 | −653,80 | 0,00 | 0,31 | −701,49 | −1 349,71 |
| AAPL | 2020-09-08 / 2020-09-09 | 2021-02-02 / 2021-02-03 | 123 / 121 | −553,50 | −35,34 | −127,05 | −0,41 | 0,04 | −716,26 | −2 065,97 |
| GOOG | 2021-02-05 / 2021-02-08 | 2021-09-02 / 2021-09-03 | 8 / 7 | 40,72 | −791,47 | 77,84 | 0,00 | 2,47 | −670,44 | −2 736,41 |
| FB | 2021-09-08 / 2021-09-09 | 2021-10-04 / 2021-10-05 | 61 / 55 | −26,23 | 310,62 | 370,15 | 0,00 | 1,92 | 656,46 | −2 079,95 |
| GOOGL | 2021-10-07 / 2021-10-08 | 2021-11-02 / 2021-11-03 | 7 / 6 | −78,47 | −112,94 | 139,86 | 0,00 | 2,75 | −48,80 | −2 128,75 |
| TSLA | 2021-11-05 / 2021-11-08 | 2022-05-03 / 2022-05-04 | 17 / 15 | 1 005,55 | 507,38 | 650,55 | 0,00 | 2,24 | 2 165,72 | 36,97 |
| BRK.B | 2022-12-02 / 2022-12-05 | 2023-04-04 / 2023-04-05 | 51 / 51 | 284,58 | 0,00 | 67,32 | 0,00 | 0,12 | 352,02 | 388,99 |
| MSFT | 2023-04-10 / 2023-04-11 | 2023-06-02 / 2023-06-05 | 54 / 56 | 354,24 | 105,14 | 30,24 | 1,36 | −0,45 | 490,53 | 879,52 |
| NVDA | 2023-06-07 / 2023-06-08 | 2023-12-04 / 2023-12-05 | 46 / 50 | −476,10 | 280,00 | 528,00 | 2,16 | −2,19 | 331,87 | 1 211,39 |
| META | 2023-12-07 / 2023-12-08 | 2024-02-02 / 2024-02-05 | 68 / 69 | −418,88 | 142,24 | −1 075,02 | 0,00 | −0,07 | −1 351,73 | −140,34 |
| NVDA | 2024-02-07 / 2024-02-08 | 2024-03-04 / 2024-03-05 | 45 / 44 | 206,10 | −155,96 | 319,88 | 1,76 | 0,71 | 372,49 | 232,15 |
| META | 2024-03-07 / 2024-03-08 | 2024-04-02 / 2024-04-03 | 75 / 74 | 468,00 | 8,58 | 693,38 | 0,00 | 0,39 | 1 170,35 | 1 402,50 |
| NVDA | 2024-04-05 / 2024-04-08 | 2024-09-04 / 2024-09-05 | 42 / 43 | 367,50 | 190,77 | 430,00 | 0,10 | −1,00 | 987,37 | 2 389,87 |
| AAPL | 2024-09-09 / 2024-09-10 | 2024-11-04 / 2024-11-05 | 198 / 208 | 158,40 | 19,00 | 299,52 | 0,00 | −2,28 | 474,64 | 2 864,51 |
| NVDA | 2024-11-07 / 2024-11-08 | 2024-12-03 / 2024-12-04 | 302 / 314 | 377,50 | −88,44 | 1 532,32 | 0,00 | −2,30 | 1 819,08 | 4 683,59 |
| META | 2024-12-06 / 2024-12-09 | 2024-12-31 / 2024-12-31 | 68 / 73 | 693,60 | −140,30 | 0,00 | 2,50 | −2,66 | 553,14 | 5 236,73 |

## Reproduction et limites

Depuis la racine du dépôt, exécuter `venv/bin/python -IB reports/inspect_retail_delay.py`. Le [script de contrôle](../../inspect_retail_delay.py) vérifie les empreintes SHA-256 du [manifeste](results/manifest.json) pour les cinq sorties utilisées. Il s’appuie exclusivement sur [les décisions](results/decisions.csv), [les ordres](results/orders.csv), [les comptes quotidiens](results/daily.csv.gz), [les soldes mensuels](results/monthly.csv) et [le bilan](results/accounts.csv). Il ne lit aucun cours externe et ne lance aucune simulation.

Deux calculs concordent au centime. Le premier additionne les flux d’achat, de vente et les distributions de chaque épisode. Le second utilise les variations des soldes quotidiens, isole les frais et les distributions, puis classe les variations de cours selon les positions de la veille. Le contrôle rapproche les cinq composantes par épisode, les 1 762 soldes de chaque compte départ compris, les 85 soldes mensuels et la liquidation finale.

Ce rapprochement vérifie la cohérence interne des archives. Il ne valide pas indépendamment les prix d’exécution. Le décalage est une sensibilité déjà calculée. Les principaux contributeurs ont été identifiés après observation des résultats. Les 27 épisodes se suivent avec des capitaux interdépendants, et ne constituent pas 27 essais indépendants de l’efficacité du retard.
