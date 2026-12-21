# H52 à H54 · Rapprochement indépendant après calcul

Le 21 décembre 2026. **H53 satisfait le critère historique du [protocole](PROTOCOLE.md).** Les comptes, références et tests publiés sont reproductibles. L'inférence reste sensible au choix de la longueur des blocs et au nombre d'hypothèses retenues. H52 échoue et H54 reste non concluante.

## Ce qui a été refait

Lancer `venv/bin/python -IB reports/reconcile_early.py` depuis la racine. Le [programme de contrôle](../../reconcile_early.py) lit les seules expériences enregistrées. Aucun import des moteurs de sélection, de comptabilité ou de statistique. Les empreintes des dix entrées, des six fichiers de méthode et des onze sorties correspondent au [manifeste](results/manifest.json).

1. Reconstituer les positions en unités à partir de chaque montant signé du [journal](results/trades.csv.gz) et des clôtures ajustées. Contrôler les poids après frais, les espèces, les cessions imposées, les pertes et les liquidations sur les huit fenêtres. Les 9 484 écritures, 56 886 valorisations quotidiennes et 249 observations de fin d'année, bases incluses, concordent. L'écart maximal sur les soldes quotidiens est inférieur à 0,00000005 USD.
2. Repartir des cibles archivées, y compris les scénarios dépourvus de journal. Revaloriser les montants par rapports de cours et trouver le budget compatible avec les frais par dichotomie. Les effectifs du témoin renouvelé H53 sont retrouvés par le filtre de 505 clôtures, de présence continue et de variations admissibles. Les 51 comptes et 10 851 lignes mensuelles sont conformes à moins de 0,000001 USD. Ce contrôle prend les choix publiés comme données d'entrée. Il ne valide pas à lui seul la qualité des raccordements des cours ou des classements historiques.
3. Recomposer le S&P 500 à partir des 25 pourcentages annuels de Damodaran et le marché américain de French par somme des logarithmes des facteurs de croissance quotidiens. Aucune valeur quotidienne du S&P dividendes inclus n'a été reconstituée avant 1997.

## Comptes centraux du 31 décembre 1971 au 31 décembre 1996

Chaque compte part de 10 000 USD. Les frais sont cumulés aux dates d'exécution. Ils incluent la liquidation.

| Compte | Solde final en USD | Croissance annuelle | Pire baisse quotidienne | Frais en USD | Années devant le S&P |
|---|---:|---:|---:|---:|---:|
| H52 | 21 318,05 | 3,07 % | −57,11 % | 13 961,60 | 7 |
| H53 | 589 080,89 | 17,71 % | −48,97 % | 62 799,48 | 17 |
| H54 | 305 199,47 | 14,65 % | −39,70 % | 38 380,54 | 14 |
| S&P 500 dividendes inclus | 189 257,29 | 12,48 % | Indisponible | 0 | — |
| Marché de French | 183 944,81 | 12,35 % | — | 0 | — |

La baisse maximale de H53 va du 3 janvier au 3 octobre 1974. Les deux redémarrages donnent 65 716,35 USD sur 1972–1983 et 89 644,86 USD sur 1984–1996, devant les deux références dans chaque cas. Quatre redémarrages de cinq ans sur cinq gagnent contre les deux références. Celui de 1987–1991 échoue. H53 termine à 374 145,69 USD aux frais doubles, 579 940,36 USD avec une séance de retard, 577 284,47 USD avec les achats séparés et 869 599,52 USD avec le signal fondé sur French. Le témoin équipondéré renouvelé finit à 253 150,64 USD.

Dans H54, les deux compartiments restent séparés. H52 ne représente plus que 3,49 % du compte à fin 1996. Sur le redémarrage de 1984–1996, H54 finit à 57 460,64 USD, derrière les deux références.

## H53 et les jours sans cotation

Le compte central compte 1 306 achats, 1 521 ventes ordinaires, 32 retraits de l'indice et 19 ventes finales, soit **2 878 opérations exécutées**. Quatre écritures supplémentaires sont des ordres bloqués à montant et frais nuls.

Les positions présentes en début de séance mettent en évidence **196 couples titre et séance sans cours utilisable**, sur 190 dates et 34 titres.

- Les 172 observations `carried-patch` concernent 30 titres encore dans l'indice, sur 168 dates. La dernière valeur observée est maintenue. Aucun ordre n'utilise le cours reconduit.
- Les 24 autres observations sont des **jours de retrait sans ligne de cours**. Chacune donne lieu à une cession à 90 % de la dernière marque. Le 4 mai 1978 et le 13 août 1981, un autre titre reste simultanément gelé. Ces deux dates expliquent le chevauchement.
- Les huit autres retraits disposent d'une cotation du jour, sans décote. Ils concernent CTN, EQT, PET, RVS, NES, RJR, MCK et LOR.

Les quatre blocages ont lieu avant les retraits. CYM le 2 octobre 1979, COE le 3 avril 1984 et RCC le 3 juillet 1984 devaient être entièrement cédés. CRF devait être allégé le 2 juillet 1981, son poids atteignant 5,16 % avant frais pour une cible de 5 %. Les quatre positions sont maintenues jusqu'à leur retrait.

Les dernières marques cumulées des retraits sans cours valent 162 215,90 USD aux dates concernées. Les décotes totalisent 16 221,59 USD et laissent 145 994,31 USD avant frais. Les montants reçus sont déjà réduits de la décote. La déduire une seconde fois sous-estimerait le compte.

| Titre | Dernier cours | Retrait | Séances écoulées | Décote en USD |
|---|---|---|---:|---:|
| BF | 1978-04-25 | 1978-05-04 | 7 | 90,48 |
| PPI | 1978-04-28 | 1978-05-11 | 9 | 98,41 |
| CYM | 1979-09-21 | 1979-10-11 | 14 | 132,99 |
| BEL | 1980-12-10 | 1980-12-18 | 6 | 232,49 |
| CRF | 1981-07-01 | 1981-08-13 | 30 | 204,70 |
| IBP | 1981-08-12 | 1981-09-10 | 20 | 198,04 |
| ID | 1982-08-17 | 1982-08-19 | 2 | 223,58 |
| SX | 1983-12-23 | 1983-12-29 | 3 | 346,95 |
| HYST | 1984-02-16 | 1984-03-01 | 9 | 341,84 |
| COE | 1984-03-27 | 1984-04-12 | 12 | 347,51 |
| RCC | 1984-06-29 | 1984-07-19 | 13 | 294,46 |
| MB | 1984-09-07 | 1984-09-13 | 4 | 265,76 |
| SRT | 1984-11-20 | 1984-11-23 | 2 | 332,12 |
| CMK | 1985-01-21 | 1985-01-31 | 8 | 329,51 |
| ANG | 1985-05-15 | 1985-05-23 | 6 | 365,15 |
| NB | 1985-09-09 | 1985-09-12 | 3 | 426,07 |
| OI | 1987-03-23 | 1987-03-26 | 3 | 750,07 |
| DM | 1987-08-12 | 1987-08-27 | 11 | 937,95 |
| BUR | 1987-09-03 | 1987-09-10 | 4 | 752,58 |
| NWA | 1989-07-26 | 1989-07-27 | 1 | 998,52 |
| HIA | 1990-02-07 | 1990-02-26 | 12 | 901,15 |
| SFX | 1995-09-21 | 1995-09-22 | 1 | 2 469,96 |
| FFB | 1995-12-29 | 1996-01-02 | 1 | 2 556,88 |
| BLY | 1996-12-18 | 1996-12-19 | 1 | 2 624,42 |

Avec une décote nulle, H53 atteint 664 511,24 USD. Avec une perte intégrale des lignes sans prix de sortie, il reste **190 414,03 USD**, soit seulement 1 156,74 USD ou 0,61 % devant le S&P. Les variations de solde final incluent le réinvestissement des sommes récupérées. Les montants réels de liquidation ne sont pas établis par les archives.

## Inférence et portée du seuil

Les [18 tests et contrôles](results/inference.csv) sont reconstitués à partir des 25 variations annuelles des soldes et des références. Le calcul utilise les sommes cumulées des écarts logarithmiques sur une série doublée, les 49 999 tirages PCG64 de graine 5254 et la troncature du dernier bloc à la longueur restante. Après recentrage, on compte les moyennes au moins égales à celle observée, puis on ajoute une unité au numérateur et au dénominateur. Les valeurs p brutes correspondent exactement. Les intervalles correspondent à moins de 10⁻¹⁰.

| Durée du bloc pour H53 | p face au S&P | p face à French | Maximum | Holm sur trois |
|---|---:|---:|---:|---:|
| 1 an | 0,01750 | 0,01926 | 0,01926 | 0,05778 |
| **3 ans, critère annoncé** | **0,00406** | **0,00698** | **0,00698** | **0,02094** |
| 5 ans | 0,00002 | 0,00018 | 0,00018 | 0,00054 |

Au centre, l'écart de croissance logarithmique annuel moyen atteint 4,54 points devant le S&P, avec un intervalle par centiles à 95 % de 1,27 à 7,87 points. Il atteint 4,66 points devant French, de 1,40 à 8,26 points. Les [verdicts](results/verdicts.csv) retiennent la plus grande des deux valeurs p de chaque règle, puis appliquent Holm à ces trois valeurs. H52 obtient 0,99874 et H54 0,21916.

**La valeur p corrigée de H53 reste inférieure à 5 % pour les blocs de trois ans et atteint 5,78 % pour ceux d'un an.** Les trois découpages reposent sur les mêmes 25 années. À titre indicatif, multiplier la valeur jointe 0,00698 par sept donne 0,04886 et par huit donne 0,05584. Une correction de Bonferroni sur les 52 inscriptions au moment de ce calcul donne 0,36296. Cette illustration ne reconstitue pas une procédure globale de Holm sur le projet. Les essais, les données consultées et leurs critères sont hétérogènes. Une réussite historique locale n'établit pas une probabilité de surperformance future.

## H54 après 1996

Les [33 comptes communs](results/post_accounts.csv), 6 837 lignes mensuelles et 19 382 lignes quotidiennes des cinq cas centraux concordent avec les demi-sommes des comptes archivés de H47 et H50. Les frais sont divisés par deux puis additionnés, les nombres d'ordres additionnés sans compensation. Les baisses sont calculées sur les courbes quotidiennes combinées. Aucun chiffre de baisse quotidienne n'est attribué aux cas dont seules les fins de mois sont disponibles.

| Départ indépendant | Solde H54 en USD | S&P dividendes inclus en USD | Baisse maximale H54 |
|---|---:|---:|---:|
| 1997–2017 | 57 268,75 | 53 524,59 | −59,34 % |
| 1997–2006 | 27 151,30 | 22 447,17 | −57,60 % |
| 2007–2017 | 23 356,31 | 23 844,69 | −49,89 % |
| 2018–2024 | 42 396,94 | 24 769,64 | −32,99 % |
| 1997–2024 | 200 237,07 | 132 578,50 | −59,34 % |

Sur le départ de 1997 jusqu'en 2024, la pire chute va du 27 mars 2000 au 3 mars 2009. Le compartiment H47 termine à 57,14 % du total. Les périodes ci-dessus ont inspiré le partage initial. Elles restent descriptives et sont séparées de la contre-épreuve de 1972–1996.
