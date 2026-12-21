# H32 à H45 · Contrôle des placements déjà étudiés

Relecture du 21 décembre 2026. **Les 14 verdicts du registre sont reproduits, avec deux réussites historiques, sept résultats non concluants et cinq échecs.** H42 et H43 franchissent leurs seuils historiques face aux deux témoins locaux choisis. Sur la même période, les comptes internationaux terminent sous le S&P 500 et sous la conservation des mêmes trois groupes. La composition des portefeuilles JKP présente en outre un risque de sélection sur données futures. La [note dédiée](JKP.md) donne les références du code, les limites des extraits et les contrôles de fin de période.

La vérification ne propose aucune nouvelle règle. Elle reprend les comptes, choix de dates, témoins, hypothèses de frais et épreuves déjà archivés. Les observations sont limitées à la période de chaque étude et, au plus tard, au 31 décembre 2024. Aucun compte de validation réservé n’a été consulté.

## Ce qui a été refait

Le [vérificateur](../../../audit_passive_studies.py) travaille en lecture seule. Il ne charge aucun moteur du projet et n’accepte aucun argument. Il contrôle les empreintes disponibles, recompose les comptes depuis les observations, compare les résultats intermédiaires aux journaux et vérifie séparément le [site](../../../../web/toutes_hypotheses.html), la [base SQLite](../../../../web/hypotheses.sqlite) et le [registre](../../registre_hypotheses.csv). Les identités de comptes utilisent l’étude, le libellé et le mois de départ. Le numéro interne sert uniquement aux jointures dans une même version de la base.

Le niveau `journal` des [14 fiches](fiches.csv) indique une recomposition à partir des opérations ou des observations économiques. La granularité varie. Les prix de titres sont accessibles pour H32, H33, H36 à H38, H40, H41 et H44. H34, H35, H39, H42, H43 et H45 repartent des **rendements de groupes déjà constitués**. Pour ces six études, refaire la comptabilité et les tests laisse ouverte la question de la disponibilité des titres et de leurs caractéristiques à chaque date.

| Étude | Comptes et départs du site | Soldes avec les mises | Lignes annuelles | p conjointe brute | p du protocole | Verdict retrouvé |
|---|---:|---:|---:|---:|---:|---|
| H32 | 56 | 3 080 | 252 | 0,31730 | 1,00000 | Non concluante |
| H33 | 12 | 660 | 54 | 0,37350 | 1,00000 | Non concluante |
| H34 | 51 | 11 871 | 985 | 0,08972 | 0,53832 | Non concluante |
| H35 | 12 | 2 976 | 247 | 0,35878 | 1,00000 | Non concluante |
| H36 | 18 | 2 754 | 228 | 0,28020 | 1,00000 | Non concluante |
| H37 | 9 | 1 485 | 123 | 0,70120 | 1,00000 | Échec |
| H38 | 8 | 680 | 56 | 0,94224 | 1,00000 | Échec |
| H39 | 5 | 4 265 | 355 | 0,79850 | 1,00000 | Échec |
| H40 | 4 | 2 164 | 180 | 0,96712 | 0,96712 | Échec |
| H41 | 1 | 541 | 45 | 0,42738 | 0,85476 | Non concluante |
| H42 | 770 | 158 312 | 13 134 | 0,00060 | 0,00660 | Réussite historique |
| H43 | 378 | 46 116 | 3 816 | 0,00002 | 0,00026 | Réussite historique |
| H44 | 90 | 4 950 | 405 | 0,72185 | 1,00000 | Échec |
| H45 | 4 | 1 924 | 160 | 0,00936 | 0,13104 | Non concluante |
| **Total** | **1 418** | **241 778** | **20 040** | | | |

Une même série peut avoir plusieurs dates de départ. Les témoins partagés apparaissent souvent sous le premier numéro d’une paire d’études. Le nombre de lignes du site ne mesure donc ni le nombre de règles originales ni celui des paris indépendants. Les [résultats détaillés](controles.json) sont ventilés par étude.

### Tests et correction des comparaisons

Les écarts logarithmiques sont recomposés avant rééchantillonnage selon les blocs, les graines et les nombres de tirages fixés à l’origine. Pour exiger de battre plusieurs témoins, le test conjoint retient la plus grande des valeurs p de ses comparaisons principales. La [campagne initiale H32 à H37](../../comparaison_passive.csv) applique Holm aux six règles. H38 et H39 appliquent un facteur deux, H40 et H41 utilisent Holm sur la paire. H42, H43, H44 et H45 utilisent respectivement les facteurs 11, 13, 13 et 14. Le résultat économique central, les conditions complémentaires et le test statistique sont contrôlés séparément. La mention « échec » correspond à une condition économique centrale manquée. Une avance qui ne satisfait pas tous les autres critères donne un résultat non concluant.

Les [corrections de sensibilité](../../sensibilite_quatorze.csv) sur 10, 13 puis 14 hypothèses sont aussi retrouvées, ainsi que les corrections sur [52 comparaisons centrales et 144 comparaisons toutes tailles de bloc confondues](../../sensibilite_comparaisons_quatorze.csv). Par exemple, Holm sur 14 règles donne 0,00780 et 0,00028 pour H42 et H43. Ces sensibilités ne changent aucune décision du protocole. Elles ne couvrent pas les idées envisagées hors du registre ou les dépendances entre essais successifs.

### Site et arrondis

- **Présentation.** Quatre séries initialement présentées comme principales sont désormais auxiliaires. Il s’agit du témoin de tendance seule de H32, des contrôles émergents de H34 et H35 et du contrôle américain de H42. La vérification retrouve exactement 17 séries principales, dont deux par étude pour H34, H35 et H38. Les deux seules séries associées à un succès historique sont les groupes de 18 et 16 pays. Le test couvre leur période d’origine. Un autre départ n’hérite pas du niveau de preuve.
- **Trajectoires.** Les 50 376 valeurs comparables aux trajectoires publiées, après passage éventuel des variations aux niveaux ou reprise d’un départ documenté, concordent toutes à quatre décimales. Les 189 984 autres valeurs concernent les départs supplémentaires des groupes JKP, recomposés depuis leurs observations. S’ajoutent 1 418 mises de 10 000 USD. Les lignes correspondantes de SQLite et du site coïncident.
- **Précision.** L’écart absolu maximal entre recomposition et site est inférieur à 0,000055 USD. Sur 240 360 valeurs après la mise, 15 se trouvent de l’autre côté d’un seuil d’arrondi à quatre décimales, dont trois pour H34, huit pour H40, deux pour H41 et deux pour H42. Les comptes reconstruits suivent d’autres chemins de calcul numérique. Les quinze cas sont listés dans `site.detail_des_arrondis`. Quatre soldes finaux auxiliaires peuvent par ailleurs gagner 0,01 USD si on les arrondit d’abord à quatre décimales, puis au centime. Ce sont l’Allemagne au départ de 1998 et 2021, les trois groupes américains conservés au départ de 2022 et le Mexique au départ de 2021. Voir `site.double_arrondi_final`.
- **Départs de 2018.** Les 154 comptes qui démarrent en janvier 2018 concordent sur leurs 84 mois, soit 12 936 valeurs identiques à quatre décimales. Une courbe tronquée visuellement en cours de détention n’équivaut pas nécessairement à un compte rouvert à cette date. Une sortie avant l’échéance n’incorpore pas automatiquement les frais de liquidation.
- **Indice.** L’indice de contexte est vérifié depuis les [sources de comparaison](../../passive_indices/METHODE.md) et les séries annuelles archivées. Les périodes débutant avant 1991 utilisent les niveaux annuels, sans fabriquer de cours mensuels. Le compte SPY aux enchères peut s’écarter du S&P avec dividendes. Les prix d’entrée, frais, distributions et fenêtres changent d’une étude à l’autre.

## H32, H33 et H44 · Actions américaines et dépôts SEC

Les contrôles repartent des [sources H32 et H33](../../liquid_fusion/results/manifest.json) et des [sources H44](../../stock_styles/results/manifest.json), dont 190 lots d’enchères. La lecture de H44 s’arrête à son [extrait de déclarations annuelles](../../stock_styles/results/filings.csv.gz). L’archive globale Company Facts n’est pas ouverte. Le contrôle reproduit les choix fondés sur cet extrait. Il ne vérifie pas l’exhaustivité des faits extraits auprès de la SEC.

Aux 84 clôtures de décision, du 29 décembre 2017 au 29 novembre 2024, le rapprochement exige un code de société unique et compatible dans les deux preuves disponibles au cours des 550 jours précédents, jour de décision exclu. L’admissibilité repose sur les prix et les volumes connus à la clôture. Les opérations sont simulées à l’ouverture suivante. Les deux dates d’entrée sont le 2 janvier 2018 et le 3 janvier 2023, avec liquidation à l’ouverture du 31 décembre 2024. Les ETF supportent 5 points de base par côté. Pour les actions, le barème est de 5, 15, 40 ou 100 points selon la liquidité de la veille. Le symbole destiné à l’enchère provient exclusivement de la veille, sauf pour les deux fonds fixes. Les doublons sont filtrés avant de restreindre les titres chargés. L’association entre symboles et émetteurs repose néanmoins sur des fichiers historiques reconstruits après coup.

### H32 et H33

Parmi les actions à 5 USD ou plus et au volume médian quotidien en dollars d’au moins 100 millions sur 20 séances, les 50 émetteurs les plus liquides sont retenus après contrôle de 252 clôtures consécutives exploitables. Les [4 200 observations](../../liquid_fusion/results/scores.csv.gz) couvrent 165 titres. La tendance rapporte la moyenne des 125 derniers rendements logarithmiques à leur dispersion. Dix titres sont sélectionnés à poids égaux.

- **H32** combine deux parts de rang de tendance, une de régularité des variations et une de proximité du sommet. Sur 840 places mensuelles, 671 sont communes à la tendance seule.
- **H33** donne le même poids au rang de tendance et à celui des réactions aux dépôts 8-K liés aux résultats. Le contrôle réunit les séances de la veille, du dépôt et du lendemain, sans doublons ni fenêtre incomplète. Les écarts à SPY donnent 4 188 réactions exploitables, avec rang neutre à défaut. La date de dépôt peut différer de l’annonce réelle. La tendance seule partage 546 places avec H33.

| 10 000 USD à l’origine | 2018–2024 | 2023–2024 | Frais cumulés sur sept ans |
|---|---:|---:|---:|
| H32 | 38 571,60 | 15 291,03 | 796,26 |
| H33 | 36 576,84 | 18 174,32 | 763,20 |
| 50 titres de départ conservés | 32 771,79 | 17 006,21 | 21,17 |
| SPY | 24 530,61 | 15 762,56 | 17,27 |
| QQQ | 34 633,43 | 19 464,36 | 22,32 |
| Tendance seule, témoin actif | 47 663,21 | 17 572,20 | 897,30 |

Le [journal](../../liquid_fusion/results/executions.csv.gz) central de H32 comprend 1 201 lignes et celui de H33 en compte 1 198. Toutes leurs exécutions utilisent les enchères. Les comptes reposent sur des fractions d’action. Les cibles en actions entières déjà publiées aboutissent à 31 018,37 et 30 983,15 USD. Respectivement 44 et 29 cibles positives tombent à zéro et l’exposition moyenne baisse à 89,13 % et 90,68 %.

Les [contributions](../../liquid_fusion/results/attribution.csv) sont exprimées en dollars de fin de période relativement à SPY, avec réemploi au taux de SPY jusqu’au terme et réconciliation des frais et du solde liquide. NVDA, ZM et PLUG expliquent 95,06 % de l’avance nette de H32. TSLA, NVDA et PLTR totalisent 118,11 % pour H33, les autres effets étant globalement négatifs. Pour la tendance seule, NVDA, TSLA et ZM représentent 65,90 % de l’avance. Les [tirages aléatoires](../../liquid_fusion/results/random.csv) ne disposent que de résultats finaux. Le vérificateur contrôle leur décompte et leurs quantiles sans régénérer les sélections.

Le [rapport de H32 et H33](../../liquid_fusion/RESULTATS.md) documente le dividende SPY de juin 2018 absent et les droits de Carrier et Otis liés au passage de UTX à RTX. Le mouvement extrême de RTX ne touche que le témoin renouvelé chaque mois. La surestimation ou la sous-estimation de certains règlements de fusion reste possible. La reconstitution garde ces conventions et ces lacunes.

### H44

Sur 9 361 rapports annuels, 4 526 satisfont les contrôles de disponibilité et de cohérence comptable de l’extrait. Le dernier dépôt retenu doit précéder la décision. Une version récente incomplète ne peut pas être remplacée par une ancienne plus favorable. Les [15 799 observations](../../stock_styles/results/scores.csv.gz) utilisent 2 151 déclarations distinctes, déposées de 1 à 491 jours auparavant. Elles portent sur 578 titres, de 143 à 253 par mois. La capitalisation emploie la clôture brute et les actions publiées corrigées des divisions connues. Une classe invisible, un changement de code ou un droit de distribution manquant peuvent encore altérer ce calcul.

La moitié du capital va au tiers supérieur de tendance sur les onze mois précédant le dernier mois. Les deux autres quarts vont aux tiers supérieurs de rentabilité d’exploitation rapportée aux capitaux propres et de capitaux propres rapportés à la valeur de marché. Les classements donnent 12 603 cibles de poids positif après addition des groupes.

Sur les 14 519 lignes du [journal central de H44](../../stock_styles/results/executions.csv.gz), six ordres restent sans exécution et six utilisent l’ouverture de la barre pour un total de 225,63 USD. Les comptes quotidiens confirment 43 disparitions et 418,77 USD de frais. H44 finit à **21 958,66 USD**, contre 23 946,98 pour les admissibles de départ, 24 640,34 pour SPY, 26 713,62 pour les trois groupes conservés et 31 799,08 pour les gagnants initiaux. Le diagnostic en actions entières laisse 8 689 cibles exécutables à zéro et une exposition moyenne de 30,52 %, pour un solde de 13 133,21 USD.

Les corrections de SPY, RTX, PFE et IBM figurent dans les [hypothèses de H44](../../stock_styles/PROTOCOLE.md). L’écart de SPY avec H32 et H33 provient notamment du dividende de juin 2018. Les [exceptions reproduites](../../stock_styles/results/exceptions.csv) incluent des droits HWM ignorés lors de la scission d’ARNC et une multiplication par 35,89 sur WLL dans deux témoins. Le [rapport initial](../../stock_styles/RESULTATS.md) évalue les droits HWM omis à 69,18 USD pour H44 au jour de l’opération. Aucune correction rétrospective n’a été injectée.

### Contrôle transversal des dates comptables

Le fichier `data/universe_clean/fundamentals_quarterly_dev.parquet` n’entre pas dans la sélection de ces études. La lecture de ses seules colonnes de société et de dates retrouve 34 lignes où la date de dépôt précède la fin de période, pour 22 sociétés sur 254 472 lignes. Les 18 anomalies depuis 2016 portent sur 11 sociétés. Aucune de ces 11 sociétés ne figure dans les scores de H32, H33 ou H44 ni dans les 9 361 rapports de H44. Le seul identifiant historique commun aux 34 anomalies et aux scores est celui de LGND pour une période finissant en décembre 2014. Les deux décisions H44 sur ce titre utilisent des rapports annuels déposés en mars 2018 et février 2021.

Dans `data/sec/dev_instances.parquet`, qui sert à l’identification des émetteurs, cinq périodes inversées concernent exclusivement des 10-Q, dont celui de Power REIT. Aucun des préfixes correspondants n’apparaît parmi les symboles aux enchères admissibles aux 84 dates de décision. Aucun des cinq identifiants n’apparaît dans les scores. Aucune fin de période, fin d’exercice ou date de décompte d’actions renseignée dans les 9 361 déclarations de H44 ne dépasse sa date de dépôt.

**Étendue du rapprochement.** H32 et H33 partagent 112 comptes et H44 en possède 126. Au total, le contrôle retrouve 269 059 intervalles quotidiens avec un écart inférieur à 0,000001 USD, 104 800 lignes d’ordres des comptes centraux et à cibles entières, 126 lignes annuelles et 3 454 contributions de titres, de frais ou d’espèces.

## H34 et H35 · Groupes de French et départs de 2018

Le contrôle repart des [neuf extraits mensuels de French](../../global_factors/sources.json), avec données américaines pour l’apprentissage à partir de juillet 1963. Les séries développées hors États-Unis commencent en décembre 1990 pour les variables utiles et les marchés émergents en juillet 1991. Les résultats principaux couvrent janvier 1991 à décembre 2024 aux États-Unis et dans les pays développés hors États-Unis. Les émergents, à partir de janvier 1992, ont une construction distincte et un rôle auxiliaire.

- **H34** attribue 50 % aux deux groupes de gagnants de petite et grande taille et 50 % aux huit groupes cumulant rentabilité et valeur élevées. Pour les émergents, une seule intersection remplace les huit groupes. Les paniers contiennent des titres remaniés par le fournisseur.
- **H35** déplace le poids des gagnants entre 25 % et 75 %. Les 34 [régressions annuelles](../../global_factors/results/coefficients.csv) sont réestimées sur les États-Unis par moindres carrés avec une pénalité de 120, jusqu’au mois d’octobre de l’année précédente. Les cinq variables sont décalées de trois mois et bornées à trois écarts-types après normalisation dans l’échantillon d’apprentissage. Les 170 coefficients et 1 212 [prévisions ou amorces](../../global_factors/results/forecasts.csv) concordent, dont 25 mois sans historique suffisant hors États-Unis et 20 pour les émergents.

Les [348 comptes](../../global_factors/results/performance.csv), les contrôles de risque et les 1 035 fenêtres glissantes de cinq ans concordent. Les [séries de French et leur construction](../../global_factors/PROTOCOL.md) sont révisables. Le protocole signale aussi un dépassement de la date limite lors de l’inspection initiale des en-têtes internationaux, avant le gel. Les neuf extraits de cette relecture s’arrêtent bien en décembre 2024. La reprise des calculs ne garantit ni la composition disponible au moment de la décision ni le prix de transaction de chaque titre.

| Solde en USD | États-Unis 1991–2024 | Hors États-Unis 1991–2024 | États-Unis 2017–2024 | Hors États-Unis 2017–2024 |
|---|---:|---:|---:|---:|
| H34 | 768 842,22 | 215 548,37 | 22 940,23 | 16 820,35 |
| H35 | 803 675,48 | 233 917,31 | 22 458,03 | 16 451,67 |
| Panier neutre conservé | 437 493,48 | 112 346,55 | 23 739,98 | 14 859,15 |
| Marché régional | 375 037,66 | 72 874,51 | 29 623,45 | 16 844,89 |

L’avantage cumulé sur les deux marchés disparaît au départ de 2017. H35 doit aussi battre H34. Sur l’historique américain, les frais d’entrée, de sortie et d’arbitrage totalisent 2 794,62 USD pour H34 et 9 829,30 pour H35. Les provisions pour les mouvements internes aux groupes représentent respectivement 54 123,00 et 55 526,98 USD selon les hypothèses du protocole.

### Les 17 départs de janvier 2018 sont-ils exacts ?

**Oui, les 1 428 soldes mensuels concordent à quatre décimales**, y compris les premières et dernières observations. Le vérificateur reprend en janvier la mise de 10 000 USD, sans s’appuyer sur le capital de fin de fenêtre. Il investit 10 000 / 1,001 après frais, applique les poids du mois et la provision interne, finance les arbitrages suivants par les seules sommes disponibles, puis multiplie la valeur avant vente par 0,999 en décembre 2024 uniquement. Les 17 soldes au terme sont aussi comparés aux soldes de la fenêtre `project` de l’archive.

| Solde au 31 janvier 2018 en USD | États-Unis | Hors États-Unis | Émergents |
|---|---:|---:|---:|
| Mélange fixe | 10 425,6591 | 10 537,8281 | 10 878,3203 |
| Allocation adaptative | 10 471,1127 | 10 564,9262 | 10 839,1661 |
| Gagnants seuls | 10 606,4977 | 10 592,0243 | 10 710,3068 |
| Rentabilité et prix | 10 244,8206 | 10 483,6319 | 11 046,3339 |
| Grandes entreprises | 10 551,4109 | 10 576,8999 | — |
| Panier neutre rééquilibré | 10 400,4736 | 10 495,1062 | 10 744,3930 |

Pour les 14 départs de H34 et les trois de H35, les poids cibles de chaque mois sont fixés indépendamment de la taille du compte. Les poids redémarrent donc à la même composition en janvier 2018. Les frais sont proportionnels et la date de liquidation est commune. Le rapport entre les soldes de cette fenêtre et ceux de la [trajectoire longue](../../global_factors/results/monthly.csv) reste constant de janvier 2018 au terme. La mise à l’échelle employée par [la construction du site](../../../build_overview.py) est justifiée ici. Avec des poids laissés en dérive, les titres détenus au départ changeraient et cette justification disparaîtrait.

## H36 et H37 · Arbitrages entre fonds indiciels

Les [prix et distributions archivés](../../index_rotation/sources.json) couvrent les fonds utilisés par chaque compte. Pour QQQ, DIA et SPY, les 6 792 enchères de 2016 à 2024 concordent par symbole, identifiant, date locale et volume positif. Les périodes plus anciennes de QQQ et DIA reposent sur les ouvertures quotidiennes de Yahoo. Le contrôle utilise les symboles fixes des fonds et vérifie l’enchère sans exiger d’accord avec la clôture du jour. Il retrouve ainsi les deux ouvertures de DIA et SPY en mars 2020 signalées dans le [protocole](../../index_rotation/PROTOCOLE.md). Les distributions sont réinvesties au détachement. Les coûts centraux sont de 5 points de base par côté. Les dates de début, de décalage d’une séance et de vente finale sont vérifiées avant calcul.

Pour H36, le dernier cours mensuel de QQQ est comparé à sa moyenne sur dix fins de mois. Le passage en espèces exige aussi qu’au moins deux des trois secteurs défensifs aient mieux fait sur six mois. H37 détient le meilleur des deux fonds QQQ et DIA sur six mois, avec priorité à DIA en cas d’égalité et sortie si les deux sont sous leur moyenne. Les décisions utilisent la dernière clôture du mois précédent. Un changement exécuté à la première ouverture du mois ne reçoit pas le rendement se terminant à cette même ouverture.

Le rapprochement couvre [210 comptes](../../index_rotation/results/metrics.csv), 6 289 séances du compte complet et les [journaux H36](../../index_rotation/results/H36_orders.csv) et [H37](../../index_rotation/results/H37_orders.csv).

- **H36** termine 2000–2024 à 97 409,13 USD contre 63 209,79 pour QQQ. Les 44 opérations, entrée et liquidation comprises, coûtent 329,63 USD. Fin 2002, les deux comptes valent déjà 6 265,76 et 2 549,99 USD. L’essentiel de l’avantage relatif est acquis pendant cette première baisse. Sur les [241 départs de cinq ans](../../index_rotation/results/five_years.csv), 55 battent QQQ.
- **H37** finit à 46 771,58 USD, sous QQQ, DIA à 63 345,55 et leur conservation à parts égales au départ à 63 277,67. Les 87 opérations coûtent 905,65 USD. Seuls 15 départs sur cinq ans devancent simultanément les trois témoins. Changer de fonds le même matin suppose le réemploi immédiat de la vente.

Les fenêtres de cinq ans se recouvrent. Les fractions, prix d’ouverture historiques et distributions au détachement limitent la portée des rendements calculés. Le [contrôle d’origine](../../index_rotation/VERIFICATION.md) documente aussi la dépendance de H36 à l’éclatement de la bulle technologique.

## H38 · Arbitrage mensuel entre trois ETF

Le contrôle regroupe les [91 696 barres minute](../../factor_etfs/sources.json) en heure de New York. Il retrouve les moyennes pondérées par volume de 850 plages complètes et de leurs deux moitiés, soit 2 550 créneaux. L’entrée et la liquidation utilisent la plage de 10 h à 12 h 30. Les arbitrages ordinaires estiment les poids à la clôture de la veille, vendent avant 11 h 15 et utilisent les liquidités ensuite. Neuf demi-plages sont sans cours. Cinq [ordres centraux](../../factor_etfs/results/orders.csv) y restent sans exécution, tous sur le compte hors États-Unis.

Les 1 761 séances, 40 comptes, 736 lignes d’ordres centraux et 216 distributions concordent. Les créances sont reconnues au détachement, les espèces utilisables la première séance suivant le paiement. Le témoin SPY inclut au terme 81,49 USD de créance, sans encaissement simulé au-delà du 31 décembre 2024.

| De 2018 à 2024 | H38 | Trois ETF conservés | Premier indice en ETF | Second indice en ETF | Frais de H38 |
|---|---:|---:|---:|---:|---:|
| États-Unis | 20 572,37 | 20 601,32 | ITOT 23 528,90 | SPY 24 438,30 | 46,85 |
| Hors États-Unis | 14 358,06 | 14 291,37 | IDEV 13 484,53 | IEFA 13 099,83 | 33,77 |

Le [test](../../factor_etfs/results/tests.csv) exige de dépasser toutes les références dans les deux régions. Le faible gain hors États-Unis ne suffit donc pas. Les ETF disponibles sur toute la période sont connus rétrospectivement. Obtenir exactement la moyenne des transactions avec un budget fixe et réutiliser les ventes avant règlement restent des hypothèses.

## H39 · Transfert au secteur des équipements d’entreprise

Le [protocole](../../sector_transfer/PROTOCOLE.md) reprend le filtre de H36 sur les séries sectorielles de French, avec amorce de juillet 1926 à décembre 1927 puis évaluation sur 1928–1998. On utilise les clôtures, dont certains samedis. La première clôture du mois suivant le signal engage le compte. L’exposition ne rapporte qu’à compter de la séance suivante. Le contrôle retrouve 18 909 séances et [60 comptes](../../sector_transfer/results/metrics.csv).

Le filtre termine à 5 422 909,10 USD après 47 045,66 de frais. La conservation du secteur donne 20 111 491,14 USD. Les hypothèses de coûts rendent l’échec économique observable sur ces séries. Les équipements d’entreprise restent une approximation sectorielle du Nasdaq. Les frais internes de renouvellement de l’indice et les prix individuels d’exécution à l’époque ne sont pas établis.

## H40 et H41 · Membres historiques du S&P

Les [fichiers d’entrée](../../historical_members/results/inputs.json) couvrent 1 532 étiquettes, 1 575 intervalles d’appartenance et 11 607 séances de 1970 à 2015. Les cours reportés ne peuvent justifier un nouveau classement ni une transaction. Une marque passée reste utilisable pour la valorisation pendant une suspension. La disponibilité des cours sur 252 séances consécutives écarte certaines introductions et suspensions. Aucun cours futur n’est requis pour entrer dans le classement.

Le score rapporte la moyenne des 125 dernières variations logarithmiques à leur dispersion. Il est arrêté la veille de la dernière clôture mensuelle. H40 prend le cinquième supérieur. H41 conserve en priorité les titres déjà sélectionnés qui restent dans les deux premiers cinquièmes et complète selon le rang. Les [540 calendriers, effectifs et recouvrements](../../historical_members/results/counts.csv) concordent. L’archive ne contient pas les rangs de chaque titre à chaque date. La cohérence du choix individuel se vérifie indirectement par les soldes et les sorties.

Le 30 décembre 1970, 465 titres sont admissibles et 93 sont retenus. La première opération du 31 décembre donne une mise nette de 9 950,25 USD avec 0,50 % de frais. Le site affiche la mise brute de 10 000 USD puis la première observation de fin janvier 1971. Les frais passent à 0,10 % en 2001. Le contrôle reprend les [66 comptes](../../historical_members/results/metrics.csv), les 541 niveaux des cinq trajectoires mensuelles, les années et les [1 922 retraits](../../historical_members/results/exits.csv) des quatre comptes de titres.

| Sur 1971–2015 | H40 | H41 | Univers renouvelé chaque mois | Titres de départ conservés |
|---|---:|---:|---:|---:|
| Capital final en USD | 304 216,72 | 958 439,09 | 1 708 634,25 | 447 227,63 |
| Frais cumulés en USD | 71 679,62 | 94 176,90 | 28 192,96 | 705,59 |
| Sorties forcées ou sans prix frais | 309 | 297 | 916 | 400 |
| Dont sans cours frais | 202 | 203 | 428 | 200 |

Le S&P avec dividendes de la série annuelle de Damodaran termine à 838 048,37 USD et le marché américain de French à 878 444,75. H41 devance les deux, mais finit derrière le panier mensuel et tombe à 464 942,22 USD aux frais doubles. Le panier mensuel se renouvelle et constitue un témoin actif. Le témoin de départ garde en espèces le produit des sorties, qui pèse en moyenne 25,3 % de son capital.

Les deux règles visent chacune 51 236 positions cumulées. Aux arbitrages, neuf titres déjà sortis de l’indice manquent dans chaque règle. Il manque aussi un prix frais pour 14 cibles H40 et 11 cibles H41. Aux arbitrages réguliers, 43 883 opérations de H40 et 37 842 de H41 ont un volume absent ou nul. Le règlement sans prix retient 90 % de la dernière marque au centre. Les dates historiques d’appartenance ne certifient pas la date exacte d’annonce des changements. La [vérification antérieure](../../historical_members/VERIFICATION.md) relève aussi des droits manquants sur Alberto-Culver en 2006 et plusieurs distributions du panier mensuel. Les soldes reproduisent ces lacunes.

## H42, H43 et H45 · Trois critères internationaux et américains

La [note sur la construction JKP](JKP.md) détaille les lignes de code examinées, les retraits, les frais terminaux, les effectifs et les références. La version publique étudiée conditionne l’éligibilité à la **présence du rendement futur**. Une société dont le rendement de juillet sera manquant peut être écartée du classement de juin à l’insu d’un investisseur de juin. L’archive ne garantit pas la version effectivement appliquée ni l’ampleur de cet effet. Les listes de pays de H42 et H43 posent en outre leur propre problème de sélection sur couverture complète.

La vérification repart de 92 698, 75 814 et 4 800 observations de groupes pour H42, H43 et H45. Les comptes reproduisent leurs poids, les frais internes conventionnels, les arbitrages, le règlement russe selon deux conventions et la liquidation des groupes. Ils concordent sur 916 soldes finaux et 58 600 valeurs mensuelles publiées, en comptant contrôles et groupes auxiliaires. Les 33 552 écarts vérifiables entre groupes extrêmes, 29 764 fenêtres de H42 et H43 et 222 décompositions d’écart sont aussi rapprochés.

- **H42** totalise 321 702,61 USD de 1991 à 2024. Les 18 pays devancent chacun leur marché et leur panier neutre, mais seulement sept devancent les trois mêmes groupes conservés. Le compte ouvert en janvier 2018 aboutit à 13 899,77 USD.
- **H43** totalise 62 754,70 USD de 2005 à 2024. Les 16 pays devancent les deux références locales, neuf devancent la conservation des mêmes groupes. Le départ de 2018 donne 16 058,91 USD. Le S&P sur les deux fenêtres de 2018 atteint 24 769,64 USD. Dans le contrôle fondé sur la couverture de 2004, les deux conventions pour la Russie diffèrent de 5 266,02 USD au terme.
- **H45** totalise 2 674 223,17 USD sur 1951–1990. Le S&P entre ici dans les trois témoins du test, contrairement à H42 et H43 où il sert de référence de contexte. Les trois groupes conservés atteignent 2 795 712,40 USD. La p corrigée de 0,13104 reste au-dessus du seuil. Les groupes historiques d’origine sont parfois très étroits et l’indice antérieur à 1957 est reconstitué.

La transposition H44 aux actions individuelles change de population, de calendrier, de source comptable et de pondération. Son échec ne permet pas de mesurer isolément l’effet du filtre JKP. La réussite statistique des deux tests locaux ne démontre ni l’accès aux mêmes actions en temps réel ni un avantage général du rééquilibrage sur la conservation.

## Reproduire le contrôle

Depuis la racine du dépôt, avec les archives locales, la base de la revue du 21 décembre et les dépendances du projet.

```bash
venv/bin/python -IB tests/test_audit_passive_studies.py
venv/bin/python -IB reports/audit_passive_studies.py
```

Les [19 tests artificiels](../../../../tests/test_audit_passive_studies.py) couvrent notamment les dates, les créneaux sans exécution, les valeurs manquantes, les distributions, les frais d’entrée et de liquidation, les poids en dérive, les blocs statistiques et les corrections multiples. La deuxième commande émet le [JSON de contrôle](controles.json) sur la sortie standard et s’arrête en cas d’écart aux tolérances. Deux exécutions locales ont donné la même sortie, à l’octet près, en 41 à 43 secondes avec environ 2 Go de mémoire. Les téléchargements initiaux, les pratiques internes des fournisseurs et l’exécution réelle des ordres n’ont pas été reproduits.
