# Trois stratégies de la littérature récente face à l’achat-conservation

**La sélection par réseau de corrélations (H28) est la seule à battre SPY sur les deux fenêtres.** Du 3 avril 2023 au 31 décembre 2024, elle transforme 10 000 $ en **18 098 $** après frais, contre **14 764 $** pour SPY et **16 020 $** pour les 50 actions de départ conservées. Elle subit une baisse maximale de 19,3 %, contre 9,6 % pour SPY. Sur sept ans, conserver ses 50 titres de départ rapporte davantage que suivre le réseau. Aucune des trois méthodes ne franchit le seuil de supériorité fixé avant les calculs. [Comparaisons statistiques](literature_portfolios/comparisons.csv) · [Critères et sources](PROTOCOLE_METHODES_RECENTES.md)

**Revue indépendante du 4 décembre.** Orca a lancé Claude Opus 5.5 avec l’effort `xhigh`. Claude a reproduit les dix fichiers de résultats à l’octet près depuis les données d’entrée. Son propre moteur retrouve les 48 comptes contrôlés à moins d’un millionième de dollar près. Il confirme les trois verdicts sur l’univers publié. Certains anciens titres sont écartés à cause d’un changement de symbole ultérieur. L’effet exact de ce biais sur un univers reconstitué à chaque date reste à mesurer. [Avis de Claude et vérifications détaillées](REVUE_OPUS_H27_H29.md)

## Comparaison principale

Chaque compte part de 10 000 USD à l’ouverture du 3 avril 2023 et termine à l’ouverture du 31 décembre 2024. SPY réplique le S&P 500 et QQQ le Nasdaq-100. Les frais portent sur les achats et les ventes, de l’entrée à la liquidation. Les paniers de 50 et 500 titres sont achetés en proportions égales au départ puis conservés. Chaque règle a aussi un témoin appliqué aux mêmes dates de décision. Les écarts sont calculés avant arrondi.

| Méthode | Capital net | Écart avec SPY | Référence passive de la méthode | Témoin qui isole la règle | Verdict |
|---|---:|---:|---:|---:|---|
| H27 · Passer en obligations en fin de mois sous condition | 14 673 $ | −91 $ | SPY, 14 764 $ | Calendrier seul, 13 740 $ | Échec |
| H28 · Choisir les dix actions périphériques d’un réseau | **18 098 $** | **+3 334 $** | 50 titres, 16 020 $ | Dix meilleurs Sharpe passés, 16 634 $ | Non concluant |
| H29 · Acheter après un bilan à faible croissance des actifs | 14 744 $ | −21 $ | 500 titres, 13 267 $ | Dépôts récents à même exposition, 14 050 $ | Échec |

QQQ atteint 16 382 $ sur les mêmes dates. Deux références complémentaires éclairent les résultats. Le portefeuille constitué une seule fois de 60 % de SPY et 40 % d’obligations atteint 12 836 $. Les 50 actions équipondérées et renouvelées tous les mois atteignent 15 479 $. [Les 12 comptes et leurs frais](literature_portfolios/accounts.csv) · [Paniers achetés au départ](literature_portfolios/initial_baskets.csv.gz)

![Capital net des trois stratégies, de SPY et de leurs témoins aux mêmes ouvertures](literature_portfolios/capital_net.png)

### Ce qu’apporte chaque règle

**H27 – rééquilibrages de fin de mois.** Harvey, Mazzoleni et Melone étudient la pression de prix créée par les rééquilibrages des portefeuilles institutionnels. Notre adaptation passe de SPY à l’ETF obligataire IEF quand les actions ont pris du poids depuis la fin du mois précédent. Ce filtre rapporte **933 $ de plus** qu’un passage systématique en obligations sur le même calendrier. L’écart mensuel avec ce témoin est positif, même au bas de l’intervalle estimé à 95 %. Le compte passe 59 intervalles en IEF sur 439 et dépense 434 $ en frais. SPY seul coûte 12 $ et termine 91 $ devant le filtre. [Harvey, Mazzoleni et Melone, NBER, 2025, révisé en 2026](https://doi.org/10.3386/w33554) · [Trajectoires](literature_portfolios/daily.csv.gz)

**H28 – structure du réseau.** Ansari et ses coauteurs étudient les actions situées à la périphérie d’un réseau de corrélations. À chaque fin de mois, notre adaptation relie les 50 sociétés liquides admissibles à partir de leurs 125 rendements passés. Elle achète dix sociétés en privilégiant la périphérie. Pour départager les titres de score nul, elle utilise le rapport entre rendement passé moyen et volatilité, appelé ici Sharpe passé. Le portefeuille a détenu 56 titres distincts au fil de 21 sélections. Son avance sur le témoin qui utilise uniquement le Sharpe est de **1 465 $**. Aux frais doubles, H28 conserve **17 882 $**, contre 16 454 $ pour le Sharpe seul et 16 004 $ pour les 50 titres conservés. [Ansari et al., *Scientific Reports*, 2025](https://doi.org/10.1038/s41598-025-20777-1) · [Ordres archivés](literature_portfolios/decisions.csv.gz)

**H29 – date de publication du bilan.** Bowles et ses coauteurs mesurent la concentration de rendements d’anomalies comptables après la diffusion des nouvelles données. Notre règle retient uniquement les achats d’entreprises du décile de faible croissance des actifs après un rapport annuel original. Sur 92 décisions utilisables dans la période principale, 43 placent tout le capital dans SPY et six le placent entièrement dans les actions sélectionnées. La part moyenne effectivement investie dans ces actions est de **16,99 %**, contre 17,00 % pour le témoin qui achète tous les dépôts récents avec la même cible d’exposition. Les 63 rapports sélectionnés proviennent de 62 émetteurs. Le filtre ajoute 694 $ face aux dépôts récents et termine 21 $ derrière SPY. Les 21 mois comprennent une seule saison complète de dépôts de février–mars. Un communiqué peut rendre les chiffres publics avant le dépôt du rapport annuel. [Bowles et al., *Journal of Finance*, 2024](https://doi.org/10.1111/jofi.13372) · [Couverture par décision](literature_portfolios/coverage.csv) · [Rapports SEC et sélections](literature_portfolios/filings.csv.gz)

### D’où vient l’avance de H28 ?

Une reconstitution quotidienne en nombre de titres attribue le gain brut de 8 266 $ de H28 à ses 56 actions. Palantir apporte 1 755 $, Nvidia 999 $ et Eli Lilly 815 $. À eux trois, ils représentent **43,2 % du gain brut du compte**. Après les 168 $ de frais, le gain net est de 8 098 $. Le rapprochement retrouve chacune des 439 valeurs du portefeuille publié.

On peut aussi demander ce qu’a rapporté chaque position par rapport aux mêmes dollars placés dans SPY sur le même intervalle. En reportant ces écarts à la date finale au taux de SPY, Palantir, Nvidia et Eli Lilly expliquent **3 491 $ sur 3 522 $ d’avance avant l’effet des frais supplémentaires**, soit 99,1 %. Parmi les 56 titres, 26 ont une contribution positive face à SPY et 30 une contribution négative. Cette concentration rend le gain de la période sensible à quelques entreprises. [Attribution complète par titre](literature_portfolios/network_attribution.csv)

Sur ces 439 intervalles, la volatilité annualisée atteint **23,2 %** pour H28, contre **12,1 %** pour SPY. Son bêta de **1,54** mesure la sensibilité de ses rendements aux variations de SPY. Claude a également vérifié le rôle du départage alphabétique dans le réseau. À chaque sélection, plusieurs titres ont le même score nul. Sur les 21 sélections exécutées, garder le même arbre et inverser l’ordre des identifiants dans cette étape ne laisse en moyenne que **4,14 titres communs sur dix**. Ce contrôle porte sur les titres choisis et aide à interpréter la contribution propre du réseau. [Analyse indépendante](REVUE_OPUS_H27_H29.md)

**Un portefeuille de 10 000 $ peut-il acheter ces dix titres en actions entières ?** Sur 210 lignes mensuelles visées, seize dépassent le budget d’une ligne dès la première action. Il s’agit de Berkshire Hathaway classe A à dix reprises et de Booking Holdings à six reprises. Un contrôle secondaire reprend toutes les dates et cibles, arrondit les quantités à l’entier inférieur et laisse le solde en espèces non rémunérées. Le rendement total inclut les distributions entre deux ordres, et les fractions issues du réinvestissement sont converties en espèces avec frais au rééquilibrage. Le dimensionnement emploie le prix d’ouverture réalisé. [Détail par ordre](literature_portfolios/whole_shares_orders.csv)

| Portefeuille, avril 2023 à décembre 2024 | Fractions autorisées | Actions entières | Part moyenne en espèces, actions entières |
|---|---:|---:|---:|
| H28 | 18 098 $ | **16 186 $** | 18,8 % |
| SPY | 14 764 $ | 14 677 $ | 1,5 % |
| QQQ | 16 382 $ | **16 310 $** | 0,9 % |
| 50 titres de départ conservés | 16 020 $ | 11 949 $ | 44,6 % |
| Dix meilleurs Sharpe passés | 16 634 $ | 15 688 $ | 17,0 % |

L’arrondi réduit l’avance de H28 sur SPY de 3 334 $ à **1 509 $**. QQQ passe devant H28 de **124 $**. Un budget de départ de 200 $ par ligne empêche le panier passif de 50 titres de prendre 18 de ses positions, ce qui explique son fort solde en espèces. Ce contrôle de faisabilité a été ajouté après la mesure principale. [Comptes des six témoins et stratégies](literature_portfolios/whole_shares_accounts.csv)

Claude a proposé de vérifier l’effet de la seconde classe d’actions de Berkshire. En conservant les dates, les émetteurs et les poids cibles et en exécutant chaque ordre Berkshire en classe B, le portefeuille peut acheter au moins une action aux dix dates concernées. Après frais et arrondis à l’action entière, H28 atteint **16 306,69 $** et QQQ **16 310,25 $**. Leur écart tombe à **3,57 $** (calcul avant arrondi). La convention sur la classe de Berkshire explique donc presque tout l’écart initial de 124 $. Il s’agit d’un contrôle d’exécution ajouté après la revue. [Rejeu des six comptes](literature_portfolios/whole_shares_berkshire.csv)

## Le résultat résiste-t-il à un changement de période ?

Les comptes longs commencent le 2 janvier 2018 sur les titres admissibles à cette date. Chaque fenêtre se termine le 31 décembre 2024. Les deux expériences partagent leurs 21 derniers mois et leurs paniers de départ diffèrent. Les valeurs marquées d’un astérisque incluent les droits documentés lors de deux restructurations de sociétés.

| Achat ou règle | Avril 2023 à décembre 2024 | Janvier 2018 à décembre 2024 |
|---|---:|---:|
| SPY conservé | 14 764 $ | 24 531 $ |
| QQQ conservé | 16 382 $ | 34 704 $ |
| H27 | 14 673 $ | 20 727 $ |
| Calendrier seul | 13 740 $ | 19 648 $ |
| H28 | **18 098 $** | **28 339 $** |
| 50 titres initiaux conservés | 16 020 $ | **31 935 $** |
| Dix meilleurs Sharpe passés | 16 634 $ | **44 291 $** |
| H29 | 14 744 $ | 23 166 $* |
| 500 titres initiaux conservés | 13 267 $ | 20 202 à 20 203 $* |
| Tous les dépôts récents à même exposition | 14 050 $ | 21 087 $* |

\* Les calculs initialement archivés donnaient respectivement 21 354 $, 20 169 $ et 21 038 $. La comptabilisation documentée ci-dessous rétablit les droits des actionnaires. [Supplément sur les restructurations](literature_portfolios/corporate_actions_accounts.csv) · [Scénarios initiaux et capitaux non arrondis](literature_portfolios/accounts.csv)

Le Sharpe seul finit devant SPY et QQQ dans les deux fenêtres. Son résultat de 44 291 $ sur sept ans est celui d’un **témoin** dont la performance a été observée lors de cette comparaison. En faire une nouvelle hypothèse sur ces mêmes dates confondrait découverte et validation. Pour H28, les deux témoins les plus proches devancent le réseau sur la fenêtre longue, de 3 596 $ pour les 50 titres conservés et de 15 952 $ pour le Sharpe seul.

### Incertitude statistique

Les écarts ci-dessous expriment la différence de croissance logarithmique moyenne par mois sur les 21 mois de la fenêtre principale. Un point de base (pb) vaut 0,01 %. Un intervalle qui s’étend des deux côtés de zéro est compatible avec un avantage comme avec un désavantage. Les blocs de trois mois maintiennent une partie de la dépendance temporelle. Le seuil fixé exigeait de battre **tous** les témoins primaires, avec une p corrigée inférieure à 0,05, ainsi que de garder l’avance sur la fenêtre longue et aux scénarios de coûts et de radiations prévus.

| Méthode | Témoin | Écart mensuel en pb | Intervalle à 95 % en pb | p unilatérale |
|---|---|---:|---:|---:|
| H27 | SPY | −2,9 | [−66,3 à +52,1] | 0,5606 |
| H27 | Calendrier seul | +31,3 | [+15,0 à +47,5] | 0,0001 |
| H28 | SPY | +97,0 | [−82,6 à +256,0] | 0,1310 |
| H28 | 50 titres conservés | +58,1 | [−76,8 à +188,2] | 0,2025 |
| H28 | Sharpe seul | +40,2 | [−48,3 à +136,4] | 0,1963 |
| H29 | SPY | −0,7 | [−65,7 à +71,5] | 0,4854 |
| H29 | 500 titres conservés | +50,3 | [−47,7 à +145,2] | 0,1551 |
| H29 | Dépôts récents | +22,9 | [−30,5 à +85,7] | 0,2210 |

Le test conjoint utilise la plus grande p de chaque hypothèse puis la correction de Holm sur les trois hypothèses préenregistrées. Il donne **0,9708 pour H27, 0,6075 pour H28 et 0,9708 pour H29**. Les intervalles par paire sont individuels. Le projet avait déjà étudié cette période dans d’autres expériences. Les mois d’avril 2023 à décembre 2024 suivent la fin des données utilisées dans les trois publications, mais précèdent le choix de nos propres hypothèses. Les rendements de 2025–2026 n’ont servi ni à choisir les trois règles ni à les évaluer ici. Aucune n’atteint le seuil fixé pour engager un suivi prospectif. [Statistiques exactes](literature_portfolios/comparisons.csv) · [Verdicts](literature_portfolios/verdicts.csv)

## Pendant les baisses demandées par Marc

Rendements des comptes en fonctionnement continu, entre l’ouverture du sommet de SPY et celle de son creux. Les bornes de ces trois épisodes de baisse ont été publiées dans le projet le 2 décembre. Leur découpage est descriptif et utilise la connaissance ultérieure du creux.

| Baisse de SPY | SPY | H27 | H28 | H29 |
|---|---:|---:|---:|---:|
| 21 septembre au 26 décembre 2018 | −19,0 % | −21,1 % | −20,5 % | −20,8 % |
| 19 février au 23 mars 2020 | −32,0 % | −32,0 % | −31,2 % | −35,3 % |
| 4 janvier au 13 octobre 2022 | −26,3 % | −25,3 % | −27,2 % | −21,8 % |

Chacune des trois règles traverse au moins une baisse plus sévère que SPY. Le protocole examine aussi un signal observable à l’ouverture. Sur les **350 intervalles** où la veille SPY clôturait sous sa moyenne des 200 séances, le rendement quotidien net moyen est de +9,84 pb pour SPY, +8,77 pour H27, +7,75 pour H28 et **+7,60 pour H29** après rétablissement des droits Arconic (+5,46 dans l’archive initiale). Ces intervalles comprennent des rebonds. [Tous les témoins par épisode](literature_portfolios/declines.csv) · [Régime observable](literature_portfolios/market_regimes.csv) · [Correction Arconic](literature_portfolios/corporate_actions_arconic.csv) · [Étude des baisses](MARCHES_EN_BAISSE.md)

## Données, contrôles et reproduction

Les trois agents ont confronté les sources primaires, le calendrier d’exécution, l’identité et les bilans des entreprises, ainsi que le calcul du réseau. Les décisions utilisent les cours et dépôts déjà publics à leur clôture. Les achats s’effectuent au plus tôt à l’ouverture suivante. La double preuve du symbole par dépôts SEC couvre entre 1 386 et 1 609 sociétés liquides admissibles aux décisions hebdomadaires de la fenêtre principale. Le portefeuille peut inclure des sociétés ensuite radiées. La couverture est plus étroite pour les émetteurs sans preuve de symbole ou bilan comparable. Les prix de l’ouverture, frais proportionnels, fractions de titres et règlements de radiation modélisent l’exécution. Les résultats s’entendent avant fiscalité personnelle. [Relecture avant calcul](AUDIT_METHODES_RECENTES.md) · [Protocole exécutable](PROTOCOLE_METHODES_RECENTES.md)

**Biais de sélection lié aux symboles.** La table des cours rattache les anciennes cotations à un symbole final, alors que le filtre des dépôts recherche ce seul symbole aux dates passées. Facebook était négocié sous FB avant le 9 juin 2022. Meta est absente des 54 premières listes mensuelles de 50, puis apparaît le 30 juin 2022. Le 31 mars 2023, les deux preuves SEC rattachent SQ à Block. Sa série de prix est enregistrée sous XYZ, un nom adopté en janvier 2025, et le rapprochement l’écarte. Ni le partage de l’univers entre règles et témoins ni la reproduction à l’identique ne corrigent cette dépendance à une information future. L’exposition exacte des rendements H28 et H29 à ce biais nécessite un historique daté des identifiants et des classes pour chaque titre. [Déclaration de Meta](https://www.sec.gov/Archives/edgar/data/1326801/000132680122000070/may312022-exhibit991.htm) · [Rapport de Block avec le symbole SQ](https://investors.block.xyz/files/doc_downloads/2024/06/2024_Proxy_ARS.pdf) · [Revue des identités](REVUE_OPUS_H27_H29.md)

**Contrôle des prix et des calculs.** Les trois stratégies traversent toute la fenêtre principale sans blocage d’ordre ni sortie de cote. Le panier initial des 500 compte 13 radiations sur cette fenêtre. Une vérification indépendante des 440 ouvertures de chacun des trois ETF trouve des écarts absolus médians entre la barre quotidienne et le prix d’enchère de 0,71 pb pour SPY, 1,23 pb pour QQQ et 0,00 pb pour IEF. Ces observations proviennent du même flux consolidé. La simulation suppose l’accès au prix d’ouverture et à des frais forfaitaires de liquidité. Les relectures ont retrouvé les 85 paniers mensuels du réseau, les 439 valeurs quotidiennes des trois stratégies sur la fenêtre principale, les huit p par paire et leurs intervalles. Les 394 tests du projet passent. [Comptes et scénarios](literature_portfolios/accounts.csv) · [Calcul du réseau et des portefeuilles](../../src/literature_portfolios.py)

Le relevé IEF manquait dans les archives à la date de la revue. Les 440 enchères d’ouverture du 3 avril 2023 au 31 décembre 2024 ont depuis été archivées avec leur heure, leur place et leur volume. Elles proviennent du flux SIP d’Alpaca, chemin `/v2/stocks/auctions`, avec `asof="-"`. La fonction du projet retient la plus grande transaction marquée O de chaque séance. Dans 284 cas, ce prix égale exactement l’ouverture de la barre brute. L’écart absolu médian est **0,00 pb** et le maximum **3,30 pb**. [Relevé IEF vérifiable par séance](literature_portfolios/ief_opening_auctions.csv) · [Fonction d’extraction](../../src/auction.py)

**Deux ruptures de continuité comptable en 2020.** Le contrôle porte sur tous les sauts sous position d’un facteur supérieur à trois ou inférieur à un tiers. À la séparation d’Arconic le 1ᵉʳ avril 2020, l’action d’origine devient Howmet (HWM) et donne droit à un quart de la nouvelle action Arconic. La série de cours suit le quart de la nouvelle action et omet HWM. H29 détenait l’équivalent de 58,30 anciennes actions. Rétablir HWM jusqu’à la prochaine décision de vente ajoute **1 812 $** au capital de H29 à fin 2024, qui atteint **23 166 $**, encore derrière SPY à 24 531 $. Ce rapprochement conserve les ordres historiques. [Dépôt de Howmet](https://www.sec.gov/Archives/edgar/data/4281/000000428120000109/arnc-20200331.htm) · [Calcul du droit par portefeuille](literature_portfolios/corporate_actions_arconic.csv)

Dans le panier initial des 500, la série de Whiting raccordait les anciennes actions annulées à celles émises après faillite. Le calcul complémentaire suit la fraction d’action et les bons reçus, puis la fusion avec Chord. La valorisation des bons et l’arrondi par porteur situent le panier entre **20 201,62 et 20 203,09 $** après les deux corrections. Les deux autres grands mouvements observés, Clovis et AMC, sont conservés. Une anomalie plus petite que le seuil de contrôle peut subsister. Les deux restructurations précèdent l’ouverture des comptes principaux en avril 2023. [Dépôt de Whiting](https://www.sec.gov/Archives/edgar/data/1255474/000125547421000009/wll-20201231x10k.htm) · [Droits de l’ancienne action](https://infomemo.theocc.com/infomemos?number=47540) · [Rapprochement de tous les événements](literature_portfolios/corporate_actions_events.csv)

Le protocole initial correspond au commit `e1d8091`, le code revu avant mesure à `aef5262`, les trajectoires et le manifeste au commit `3e90e40`. Les commandes ci-dessous relisent les comptes archivés, reproduisent les 8 comparaisons et les trois verdicts, redessinent la figure et vérifient les calculs complémentaires. Une reproduction depuis les entrées brutes peut aussi se faire dans une copie au commit `aef5262` avec les données de mêmes empreintes et le lanceur sans option. Calculs sur CPU local, aucun crédit Modal consommé. [Préparation des bilans](../prepare_literature_assets.py) · [Préparation des identités](../prepare_literature_symbols.py) · [Empreintes des données et des sorties](literature_portfolios/manifest.json)

```bash
venv/bin/python reports/run_literature_portfolios.py --verify
venv/bin/python reports/describe_literature_portfolios.py
venv/bin/python reports/attribute_literature_network.py
venv/bin/python reports/check_literature_corporate_actions.py
venv/bin/python reports/check_literature_lots.py
venv/bin/python reports/check_literature_lots.py --berkshire-b
```
