# Les stratégies protègent-elles le capital pendant une baisse du marché américain ?

Étude descriptive demandée par Marc Spaniol. Définition des fenêtres et choix des comparaisons posés le 02/12/2026 avant le découpage des rendements. Les simulations d'origine et les grandes crises de cette période étaient déjà connues.

**Les trois règles techniques ont amorti chacune des trois baisses de 2018–2024.** Lors de la chute de février–mars 2020, par exemple, les 2 908 actions du panier ont perdu 35,3 % de leur valeur. La moyenne mobile a perdu 11,6 %, Bollinger 28,9 % et le RSI court 4,2 %. L'avantage porte sur la préservation du capital pendant la chute. Sur les sept années complètes, ces mêmes règles ont ramené 10 000 USD à 12 487, 9 660 et 9 685 USD respectivement, contre 16 490 USD pour les mêmes actions conservées.

## Les trois épisodes de 2018–2024

Rendement net de l'ouverture du sommet de SPY à l'ouverture du creux. Les indices et les stratégies utilisent les mêmes intervalles, même si leurs propres sommets et creux tombent à d'autres dates.

| Sommet → creux | Intervalles | SPY | QQQ | Mêmes actions conservées | Moyenne mobile 200 | Bollinger | RSI 2 |
|---|---:|---:|---:|---:|---:|---:|---:|
| 21/09 → 26/12/2018 | 65 | −19,0 % | −21,3 % | −22,2 % | −9,6 % | −10,5 % | −2,6 % |
| 19/02 → 23/03/2020 | 23 | −32,0 % | −27,4 % | −35,3 % | −11,6 % | −28,9 % | −4,2 % |
| 04/01 → 13/10/2022 | 195 | −26,3 % | −36,1 % | −22,7 % | −10,7 % | −3,6 % | −2,8 % |

![Rendements de SPY, du panier conservé et de la moyenne mobile sur chaque baisse](falling_markets/declines.png)

**Le temps passé en liquidités compte.** Sur l'ensemble de 2018–2024, la moyenne mobile a investi en moyenne 51 % du capital, Bollinger 20 % et le RSI 9 %. Sur les 1 477 intervalles hors de ces trois descentes, le panier conservé a gagné 323,5 %, la moyenne mobile 75,1 %, Bollinger 57,3 % et le RSI 6,7 %. Ces comparaisons mesurent la protection effectivement obtenue, avec le coût des rebonds manqués. Elles ne permettent pas d'attribuer l'écart à la capacité de prévoir un retournement. [Journal des expositions](ledger_universe.csv)

## Les autres portefeuilles sur les mêmes baisses

Rendements composés sur les **283 intervalles** des trois descentes. Une personne qui disposait de 10 000 USD au premier sommet et à qui l'on attribuait uniquement les variations de ces intervalles aurait gardé 7 131 USD avec la moyenne mobile et 3 893 USD avec sa référence. Ces montants servent à lire le cumul. Il faudrait connaître les trois frontières à l'avance pour en faire un placement. La dernière colonne compte les épisodes où la stratégie a fini devant sa référence.

| Stratégie | Témoin utilisé | Rendement | Rendement du témoin | Écart en points | Épisodes devant |
|---|---|---:|---:|---:|---:|
| Moyenne mobile 200 séances | Cohorte conservée | −28,7 % | −61,1 % | +32,4 | 3/3 |
| Bandes de Bollinger | Cohorte conservée | −38,6 % | −61,1 % | +22,5 | 3/3 |
| RSI sur 2 séances | Cohorte conservée | −9,3 % | −61,1 % | +51,8 | 3/3 |
| Momentum sur 12 mois | 500 titres liquides | −63,5 % | −63,8 % | +0,3 | 1/3 |
| Faible P/E | 500 titres liquides | −73,6 % | −63,8 % | −9,8 | 1/3 |
| Croissance du bénéfice par action | Univers admissible E1 | −65,6 % | −64,0 % | −1,6 | 1/3 |
| Croissance et P/E sectoriel | Univers admissible E2 | −67,4 % | −64,0 % | −3,4 | 0/3 |
| Classement par apprentissage | 500 titres liquides | −69,2 % | −63,8 % | −5,4 | 0/3 |
| Achat après relèvement d'analyste | SPY | −65,8 % | −59,4 % | −6,4 | 1/3 |
| Rotation des trois grandes valeurs | Panier des sept | −65,3 % | −71,1 % | +5,8 | 1/3 |
| Filtre QQQ sur Tesla | Tesla | −47,7 % | −75,1 % | +27,5 | 3/3 |
| Ciblage de volatilité sur Tesla | Tesla | −42,9 % | −75,1 % | +32,2 | 2/3 |
| Sortie sur nouvelle négative | Tesla | −60,8 % | −75,1 % | +14,3 | 3/3 |

Sur ces intervalles, SPY a perdu 59,4 % et QQQ 63,5 %. Le momentum illustre l'importance de regarder chaque épisode. Il a perdu 36,0 % fin 2018, 37,7 % en 2020 et 8,5 % en 2022. Son quasi-alignement sur le témoin de liquidité au cumul masque ces écarts.

## Les quatre règles déjà évaluées en 2025–octobre 2026

Un épisode franchit le seuil dans cet échantillon, **du 20 février au 7 avril 2025**, soit 32 intervalles. SPY y a perdu 19,8 % et QQQ 24,0 %. Le découpage reprend les rendements de la validation de H03 déjà publiée. Il ne modifie aucun paramètre et n'ajoute pas une deuxième validation.

| Stratégie | Référence | Rendement | Référence sur les mêmes dates | Perte évitée en points |
|---|---|---:|---:|---:|
| Rotation des trois grandes valeurs | Panier des sept | −25,1 % | −28,7 % | 3,6 |
| Filtre QQQ sur Tesla | Tesla | −31,0 % | −38,1 % | 7,1 |
| Ciblage de volatilité sur Tesla | Tesla | −21,3 % | −38,1 % | 16,8 |
| Sortie sur nouvelle négative | Tesla | −36,1 % | −38,1 % | 2,0 |

Avec 10 000 USD au sommet de février, la position Tesla dimensionnée selon la volatilité aurait gardé environ 7 866 USD au creux, contre 6 190 USD pour Tesla conservée. Sur les 426 autres intervalles, elle a gagné 29,4 % contre 62,7 % pour Tesla. Sur la période entière, le capital final est de 10 178 USD contre 10 070 USD. [Validation quotidienne d'origine](RAPPORT_VALIDATION.md)

## Ce que l'on pouvait constater la veille

Entre 2018 et 2024, **350 intervalles** commencent après une clôture de SPY sous sa moyenne des 200 séances. Ils comprennent la poursuite de certaines baisses et les premières séances du redressement. Sur ces intervalles, SPY a gagné 33,1 % au cumul et le panier des 2 908 actions 26,6 %. La moyenne mobile sur chaque action a gagné 1,8 %, Bollinger a perdu 1,6 % et le RSI 0,4 %. La protection mesurée entre sommets et creux ne se traduit donc pas par un avantage sur ce régime observable.

En 2025–octobre 2026, sur les **54 intervalles** correspondant à la même condition, le ciblage de volatilité a gagné 10,3 % contre 36,0 % pour Tesla. Ces chiffres expliquent pourquoi la définition de « période de baisse » change la réponse à donner au professeur.

## Méthode

- **Mesure principale.** Dans chaque période étudiée, suivre les ouvertures ajustées de SPY, le fonds qui réplique le S&P 500. Depuis chaque nouveau sommet, retenir la descente jusqu'à l'ouverture la plus basse avant le retour au sommet, si elle atteint au moins 10 %. Une baisse en cours en fin de période est mesurée jusqu'au plus bas observé. Les fenêtres sont disjointes. Elles incluent les rebonds intermédiaires. Le sommet initial et le dernier creux dépendent des bornes de l'échantillon.
- **Horloge.** La ligne datée du jour t dans le moteur quotidien rémunère l'intervalle de l'ouverture de t à l'ouverture suivante. Une baisse du sommet P au creux T comprend les lignes P inclus à T exclu. Les frais, liquidités, positions et sorties de cote du portefeuille d'origine sont conservés.
- **Lecture possible à l'époque.** En parallèle, marquer chaque intervalle dont la clôture SPY de la veille est sous sa moyenne des 200 dernières clôtures, veille comprise. Le préchauffage précède la période. Ce régime peut inclure des rebonds. Le calcul principal utilise les sommets et les creux déterminés après coup.
- **Comparaisons.** Reprendre les trois règles techniques sur la cohorte de janvier 2018, le momentum, le P/E, les deux sélections de bénéfices, le classement ML et le portefeuille d'analystes du laboratoire. Pour les quatre règles quotidiennes de H03, distinguer la conception 2018–2024 et les rendements déjà publiés de 2025–octobre 2026. Comparer aux indices et, selon l'expérience, au panier de titres correspondant ou au témoin de liquidité. Le seuil des épisodes et la moyenne mobile sont communs à toutes les règles.
- **Mesures.** Composer les rendements nets du portefeuille et du témoin sur chaque fenêtre, mesurer l'écart en points de pourcentage et la pire perte depuis un sommet interne, capital initial inclus. Pour l'ensemble des baisses, présenter le produit des facteurs des seules fenêtres et le nombre d'épisodes où chaque stratégie devance son témoin. Ce produit décrit des observations disjointes. Les portefeuilles ont tourné en continu, sans remise à zéro, vente ou nouvel achat aux frontières. La même décomposition sur le complément et sur toute la période permet de chiffrer le coût de la protection. Les résultats restent descriptifs, sans choix de variante ni nouveau test de validation.

## Portée et reproduction

Trois corrections historiques en développement et une dans la période récente donnent peu d'épisodes indépendants. Les stratégies d'une même ligne traversent les mêmes chocs de marché. Les choix historiques du projet demeurent, notamment les titres disparus et les frais modélisés, les cours suspects parfois neutralisés rétrospectivement, la composition des grandes valeurs et l'usage de bénéfices partiellement non causaux dans l'ancien test P/E. Les frais réels, la fiscalité et l'inflation peuvent modifier les montants. Le témoin des 500 titres liquides est rééquilibré et son univers diffère de celui du momentum et du P/E. Chaque sélection de bénéfices a en revanche son propre témoin admissible. L'étude porte sur les portefeuilles quotidiens identifiés dans la méthode. Les comptes d'enchères de nuit et les études d'événements suivent d'autres horloges. [Nettoyage](NETTOYAGE_DONNEES.md) · [Étude des bénéfices](RESULTATS_PE_EPS.md)

Les ouvertures ajustées de SPY du laboratoire délimitent les fenêtres. La performance de SPY et de QQQ sur 2018–2024 provient des séries du grand univers, qui reproduisent les références de 24 531 et 34 704 USD à l'arrondi du projet. Les cotations ajustées des deux sources diffèrent légèrement par arrondi. Les témoins manquants dans le journal quotidien, dont le panier conservé et les deux univers bénéficiaires, sont reconstruits avec le moteur historique et rapprochés des capitaux publiés. Le jeu récent reprend le CSV de validation existant. Les conditions de marché relisent uniquement les cotations de SPY pour cette période.

Le tableau détaillé contient les 13 stratégies de développement et les 4 réévaluées sur la période récente. Chaque ligne donne le nombre d'intervalles, les rendements décimaux de la stratégie, du témoin et des indices, ainsi que l'écart en points. La pire chute est calculée sur les fenêtres continues. Les fichiers quotidiens indiquent le début et la fin de chaque intervalle. [Résultats détaillés](falling_markets/results.csv) · [Séries 2018–2024](falling_markets/daily_2018_2024.csv.gz) · [Séries 2025–2026](falling_markets/daily_2025_2026.csv.gz)

Depuis la racine du dépôt, ces commandes reproduisent le tableau et la figure depuis les deux séries jointes, puis vérifient les bornes sur des données inventées. L'option `--extract` du lanceur reconstruit aussi les séries jointes lorsque les caches locaux d'origine sont présents.

```bash
venv/bin/python reports/run_falling_markets.py
venv/bin/python tests/test_falling_markets.py
```

## Extension aux méthodes du projet hors du tableau quotidien

Décision du 02/12/2026, après l'analyse quotidienne et avant le calcul des sous-groupes suivants. Pour rattacher le travail en cours sur le portage de nuit à la question de Marc, appliquer le même seuil de 10 % aux **clôtures ajustées de SPY**, à l'horloge du compte d'enchères, sur la conception 2018–2024. Comparer les versions centrales de H21, H22a, H22b et H23 à leurs propres paniers conservés entre ces clôtures. Pour les deux règles à la minute, décrire les journaux d'opérations déjà produits sur les baisses d'ouverture à ouverture, uniquement dans les périodes admises par leur protocole. Ces découpages secondaires ne participent à aucun choix de règle.

**Portage de nuit.** Une quatrième baisse apparaît lorsque l'on observe les clôtures. Du 26 janvier au 8 février 2018, SPY franchit de justesse le seuil (−10,05 %). Pour H23, la stratégie achète à la clôture les dix titres du panier et revend à l'ouverture suivante. Son témoin conserve le même panier entre les rééquilibrages. Les deux utilisent les enchères et les dividendes documentés de la version de référence du 13 novembre.

| Du sommet au creux en clôture | SPY ajusté | H23, nuit seule | Même panier conservé | Écart en points |
|---|---:|---:|---:|---:|
| 26/01 → 08/02/2018 | −10,0 % | −6,0 % | −9,6 % | +3,6 |
| 20/09 → 24/12/2018 | −19,3 % | −1,9 % | −32,5 % | +30,7 |
| 19/02 → 23/03/2020 | −33,8 % | −27,4 % | −23,7 % | −3,8 |
| 03/01 → 12/10/2022 | −24,5 % | −31,0 % | −39,8 % | +8,8 |

H23 conserve davantage de capital dans trois épisodes sur quatre et perd davantage pendant le choc de 2020. H21 (Tesla) et les deux paniers H22 (attention et volatilité) devancent chacun leur propre témoin dans les quatre épisodes, malgré l'échec de ces règles sur leurs critères d'origine en conception. Les écarts, calculés avant arrondi, décrivent uniquement 2018–2024. [Les quatre méthodes par épisode](falling_markets/night_episodes.csv) · [Trajectoires des comptes](falling_markets/daily_night_2018_2024.csv.gz) · [Étude de nuit d'origine](RESULTATS_PORTAGE_NUIT.md)

**Chocs à la minute.** La continuation H15 a gagné 0,22 % pendant la baisse de fin 2018 (2 opérations sur une séance) et perdu 1,01 % pendant celle de 2020 (3 opérations sur une séance), en conception. Pendant la baisse de 2022 en validation, elle a perdu **0,43 % sur le compte** avec 8 achats répartis sur 3 séances, contre −26,3 % pour SPY détenu en continu et 0 % pour les liquidités. Le compte est resté en liquidités presque tout le temps. Pour H16, les baisses de 2018 et 2020 contiennent respectivement 5 et 4 opérations de conception. H16 s'est arrêtée à cette étape. [Détail des deux règles](falling_markets/shock_episodes.csv) · [Résultats du protocole à la minute](RESULTATS_CHOCS_INDICES.md)

Le nombre d'épisodes est sensible au choix de l'ouverture ou de la clôture et au seuil de 10 %. Pour les comptes de nuit, la ligne du jour t contient le rendement acquis entre la clôture précédente et le relevé du jour t, après les ventes du jour et avant les achats du soir. Les calculs vont du sommet exclu au creux inclus sur ces lignes. Pour les chocs à la minute, on retient les opérations de la séance du sommet d'ouverture incluse à la séance du creux exclue, en conservant les poids des trois poches du compte. Les deux compléments se reproduisent depuis les résultats publiés avec la commande suivante.

```bash
venv/bin/python reports/run_falling_market_extensions.py
```

## Les huit hypothèses calculées le 2 décembre

Les fenêtres de baisse déjà publiées ont aussi été appliquées aux nouveaux portefeuilles, après fixation des règles et des comparaisons principales. Pour la baisse du **printemps 2025**, H23 perd **15,8 %**, contre **25,2 %** pour les mêmes dix titres conservés entre rééquilibrages. H23 préserve ainsi 9,4 points de capital sur cet épisode. Le modèle mensuel H17 perd **21,4 %**, contre **21,1 %** pour son panier de référence dans le rejeu à couverture documentaire partielle.

| Portefeuille | Épisode et horloge de SPY | Stratégie | Témoin de la stratégie |
|---|---|---:|---:|
| H19, motifs à la minute | 4 janvier au 13 octobre 2022, ouvertures | −37,2 % | 0 % en liquidités |
| H24, classement quotidien des nuits | 3 janvier au 12 octobre 2022, clôtures | −36,8 % | −31,0 % pour H23 |
| H25, ajout des informations sociales | Mêmes clôtures de 2022 | −32,8 % | −36,8 % pour H24 |
| H17, modèle mensuel hybride | 20 février au 7 avril 2025, ouvertures | −21,4 % | −21,1 % pour le panier initial |
| H23, persistance des nuits | 19 février au 8 avril 2025, clôtures | −15,8 % | −25,2 % pour le panier des mêmes titres |

H18 et la conception de H17 couvrent 2023–2024. Aucun des épisodes définis sur l’historique complet de SPY n’est entièrement compris dans ces deux années. Pour H19, les transactions se déroulent entre l’ouverture et la clôture d’une même séance. Pour H24 et H25, la ligne du creux clôture l’intervalle de mesure. Chaque rendement reprend le portefeuille et les frais utilisés dans son étude. [Portefeuilles par épisode](falling_markets/remaining_portfolios.csv)

Pour H14 et H20, seules les opérations dont la vente et le rachat se trouvent tous deux entre l’ouverture du sommet et celle du creux sont retenues. Sur la chute de **2022**, H14 évite en moyenne **1,51 point** de perte par séance active (43 annonces, 36 séances). H20 gagne **0,56 %** avant emprunt (64 annonces, 46 séances). Pendant la chute de 2020, cinq annonces H20 sur quatre séances donnent au contraire **−2,78 %** avant emprunt. Aucune des cinq annonces Tesla de l’archive récente ne tombe entièrement dans la baisse de 2025. Les valeurs d’événement et les rendements de portefeuille répondent à deux questions différentes. [Événements par épisode](falling_markets/remaining_events.csv) · [Détail des huit hypothèses](RESULTATS_HYPOTHESES_RESTANTES.md)

```bash
venv/bin/python reports/run_falling_market_extensions.py --remaining
```

## Communiqués de résultats sur cinq séances, ajout du 3 décembre

Sur les 4 765 annonces de 2023–2024 après lesquelles SPY a effectivement reculé sur cinq séances, l'action a baissé dans **61,24 %** des cas. Le modèle lisant le communiqué prévoyait **46,71 %** en moyenne. Sur les 8 539 autres annonces il prévoyait 46,91 %, avec 42,22 % de baisses observées. Les 495 annonces dont l'entrée s'est faite lorsque SPY était sous sa moyenne des 200 clôtures se concentrent sur 16 dates. Le marché a ensuite rebondi de 3,70 % en moyenne sur ces fenêtres et 27,47 % des actions ont baissé. Ces moyennes donnent un poids égal à chaque annonce. [Résultats H26 et méthode](RESULTATS_IA_COMMUNIQUES.md) · [Métriques par régime](earnings_documents/metrics.csv)

## Trois stratégies de publications récentes, ajout du 4 décembre

Sur la baisse de 2022, la sélection après un bilan à faible croissance des actifs (H29) perd **21,8 %**, contre **26,3 %** pour SPY. Au printemps 2020, elle avait perdu 35,3 %, contre 32,0 % pour SPY. La sélection des dix actions périphériques d’un réseau (H28) est la plus rentable des trois sur la fenêtre principale d’avril 2023 à décembre 2024. Durant les baisses de 2018, 2020 et 2022, elle perd respectivement 20,5 %, 31,2 % et 27,2 %. Elle amortit seulement la deuxième des trois chutes de SPY. Le passage conditionnel en obligations (H27) perd 21,1 %, 32,0 % et 25,3 % sur ces mêmes épisodes. [Comptes et témoins par épisode](literature_portfolios/declines.csv)

Sur les 350 intervalles de 2018–2024 où SPY était déjà sous sa moyenne des 200 clôtures à l’ouverture, SPY gagne en moyenne 9,84 points de base par séance, H27 8,77, H28 7,75 et H29 **7,60** après comptabilisation des actions Howmet distribuées en 2020 (5,46 dans le relevé initial). Chaque méthode reste derrière l’indice en moyenne selon cette définition disponible en temps réel. [Résultats par régime](literature_portfolios/market_regimes.csv) · [Droits de l’actionnaire et rendement corrigé](literature_portfolios/corporate_actions_arconic.csv) · [Rapport des trois expériences](RESULTATS_METHODES_RECENTES.md)
