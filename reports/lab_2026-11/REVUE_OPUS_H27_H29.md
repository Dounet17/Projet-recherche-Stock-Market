# Revue indépendante de H27, H28 et H29

Relecteur : Claude Opus 5.5 (`claude-opus-5-5`), travaillant seul, sans sous-agent. Le brief demandait l'effort xhigh. Ce niveau ne s'affiche pas dans ma session et je ne peux donc pas le confirmer. Revue du 4 décembre 2026 portant sur le commit `48869c7` de la branche `etude-news`. Seules les données de développement jusqu'au 31/12/2024 ont été lues. Je n'ai ouvert aucune archive 2025-2026 ni dossier `*holdout_*`. Je n'ai lancé ni variante, ni ordre, ni calcul Modal, ni requête réseau. Aucun fichier du dépôt n'a été modifié en dehors de celui-ci. Les relances ont eu lieu dans des copies temporaires.

## Verdict

**Les chiffres publiés sont exacts, et les trois verdicts sont confirmés : H27 en échec, H28 non concluante, H29 en échec.** J'ai reconstruit les capitaux, les signaux et les tests avec un code écrit séparément, à partir des cours bruts et des dépôts SEC. Tout concorde à moins d'un millionième de dollar près. Le lanceur officiel, relancé depuis les entrées brutes au commit `aef5262`, régénère les dix sorties scellées à l'octet près. Aucun défaut trouvé ne modifie un verdict.

**Aucune des trois règles ne démontre de supériorité sur l'achat-conservation.** H27 et H29 sont indiscernables de SPY sur la fenêtre principale et restent derrière sur sept ans. L'avance de H28 sur 21 mois ne se distingue pas du hasard. Elle tient à trois titres et s'accompagne d'une forte exposition au marché, avec un ratio de Sharpe inférieur à celui de SPY. Sur sept ans, H28 termine derrière son propre panier conservé et derrière le témoin Sharpe.

Deux défauts sont établis, tous deux sans effet sur les verdicts. Le premier : l'univers rattache chaque titre à son **symbole final**, dont certains sont postérieurs à 2024 (Block, devenu XYZ en janvier 2025), ce qui exclut d'avance les sociétés qui changeront de symbole. Le second : l'écart à l'enchère publié pour IEF n'avait pas de source archivée au commit `48869c7`. L'archive ajoutée depuis le résout (section 10). S'y ajoutent plusieurs limites d'interprétation (section 6). La plus importante concerne H28 : la sélection réseau dépend autant de l'ordre alphabétique des identifiants que de la structure du réseau.

## 1. Contrôles effectués

| # | Contrôle | Méthode | Résultat |
|---|---|---|---|
| 1 | Empreintes | SHA-256 des 8 entrées et des 10 sorties face à `manifest.json` | Toutes identiques |
| 2 | Lanceur officiel `--verify` | `venv/bin/python reports/run_literature_portfolios.py --verify` | 131 940 marques et 8 comparaisons vérifiées. Ce mode relit seulement `daily.csv.gz` |
| 3 | Reproduction depuis les entrées brutes | `git archive aef5262` extrait dans une copie, données reliées par lien symbolique, lanceur sans option. Un remplaçant ne répond qu'à `git rev-parse HEAD` | Les 10 sorties scellées sont identiques octet pour octet, et le manifeste l'est hors empreintes de sortie |
| 4 | Recomposition depuis les variations quotidiennes | Produit et somme des logarithmes des `ret`, pour les 120 couples période × portefeuille × scénario | Écart maximal avec `accounts.csv` : 1,8e-10 USD sur le capital, 1,3e-15 sur la perte maximale, 4,5e-13 USD sur les frais |
| 5 | Moteur de compte indépendant | Parts en unités ajustées, frais résolus par dichotomie, radiation à la dernière clôture × (1 + décote centrale), liquidation à l'ouverture finale. Entrées : `prices_dev.parquet` et ordres archivés | 48 comptes (12 portefeuilles, 2 fenêtres, frais simples et doubles). Écart maximal sur une marque quotidienne : 6,1e-8 USD sur la fenêtre principale, 5,1e-7 USD sur sept ans, radiations et ordres bloqués compris |
| 6 | Signaux recalculés sans importer le code du dépôt | Preuves d'identité (préfixe XBRL et formulaires 3/4/5 dans les 550 jours stricts), filtres de prix et de liquidité, arbre couvrant par `networkx` (Prim), ordre périphérique recodé en boucle, sélection H29 refaite depuis `annual.parquet` | H27 : 129 ordres identiques, et 169 pour le calendrier seul. H28 : 85 paniers de 50, 85 sélections réseau et 85 sélections Sharpe identiques. H29 : 367 décisions identiques (dépôts récents, sélections et quatre compteurs de `coverage.csv`) |
| 7 | Bilans H29 en amont | 63 rapports sélectionnés sur la fenêtre principale, relus dans `companyfacts.zip` par accession | Les montants, les dates de bilan et la croissance concordent. Ce sont 63 originaux 10-K, dont la date XBRL égale la date FSDS et la disponibilité. La décision tombe 1 à 29 jours après le dépôt (médiane 4) |
| 8 | Test par blocs | Réimplémentation en boucle explicite avec la même graine, puis 20 autres graines, t de Student et t de Newey-West (2 retards) | Les 8 écarts, intervalles et p sont identiques. Holm : 0,9708 / 0,6075 / 0,9708 |
| 9 | Attribution, lots, baisses, régime | Recalcul depuis mes parts et les cours | Voir section 5 : tout concorde |
| 10 | Opérations sur titres | Arconic recalculé. 120 scissions d'Alpaca confrontées à la valeur distribuée | +1 812,27 USD contre 1 812,10 publiés. Expositions aux scissions mal ajustées : négligeables |
| 11 | Exécution à l'ouverture | `data/night/auction_prices.parquet` face aux barres quotidiennes | SPY 0,71 pb et QQQ 1,23 pb retrouvés. IEF absent du fichier, puis vérifié dans l'archive ajoutée (section 10). Glissement sur les ordres d'actions inférieur à 1 pb |
| 12 | Scripts complémentaires de l'équipe | `attribute_…`, `check_…_corporate_actions`, `check_…_lots` et `describe_…` relancés dans une copie isolée | Fichiers régénérés à l'octet près |
| 13 | Tests du projet | `python -m unittest discover -s tests` dans une copie isolée | 394 tests réussis (137 s) |
| 14 | Chronologie | `git log`, `git reflog`, horodatages des fichiers, champ `code` du manifeste | Ordre cohérent (section 6, L8) |

## 2. Capitaux nets recomposés

Fenêtre principale, de l'ouverture du 3 avril 2023 à celle du 31 décembre 2024, 439 intervalles et 21 mois de réalisation. Capitaux recomposés depuis les variations quotidiennes et retrouvés par mon moteur indépendant. Les dates de sommet et de creux sont des ouvertures.

| Portefeuille | Capital net | Frais doubles | Perte maximale | Sommet au creux | Frais payés |
|---|---:|---:|---:|---|---:|
| SPY | 14 764,30 | 14 749,54 | -9,59 % | 27/07/2023 au 30/10/2023 | 12,38 |
| QQQ | 16 382,50 | 16 366,12 | -15,58 % | 11/07/2024 au 05/08/2024 | 13,19 |
| H27 | 14 673,12 | 14 154,29 | -10,92 % | 16/06/2023 au 30/10/2023 | 434,05 |
| Calendrier seul | 13 739,84 | 13 174,71 | -12,23 % | 16/06/2023 au 26/10/2023 | 479,34 |
| H28 | **18 098,18** | 17 882,26 | -19,31 % | 20/06/2024 au 05/08/2024 | 168,29 |
| Dix meilleurs Sharpe | 16 633,56 | 16 454,12 | -19,43 % | 11/07/2024 au 05/08/2024 | 144,82 |
| 50 titres initiaux conservés | 16 019,95 | 16 003,94 | -14,33 % | 16/07/2024 au 05/08/2024 | 13,01 |
| 50 titres renouvelés | 15 478,94 | 15 407,68 | -15,69 % | 16/07/2024 au 05/08/2024 | 58,66 |
| H29 | 14 743,53 | 14 604,80 | -9,77 % | 16/07/2024 au 05/08/2024 | 123,36 |
| Dépôts récents | 14 049,92 | 13 911,40 | -10,11 % | 27/07/2023 au 30/10/2023 | 124,15 |
| 500 titres initiaux conservés | 13 266,63 | 13 252,38 | -13,64 % | 27/07/2023 au 30/10/2023 | 12,58 |
| 60/40 initial | 12 836,11 | 12 823,28 | -8,23 % | 27/07/2023 au 30/10/2023 | 11,42 |

Fenêtre longue, du 2 janvier 2018 au 31 décembre 2024 (1 760 intervalles), capitaux scellés : SPY 24 531,09 (-32,05 %), QQQ 34 703,57 (-36,58 %), H27 20 726,92 (-32,05 %), calendrier seul 19 647,74 (-29,09 %), H28 28 338,68 (-33,61 %, du 29/11/2021 au 13/10/2022), dix meilleurs Sharpe 44 290,75 (-34,66 %), 50 initiaux 31 934,81 (-33,34 %), H29 21 354,08 (-37,55 %), dépôts récents 21 037,64 (-38,13 %), 500 initiaux 20 169,36 (-34,77 %). La perte maximale scellée de H29 se termine le 02/04/2020, au milieu de l'anomalie Arconic. Le supplément publié la ramène à -35,50 % et porte le capital à 23 166,19.

## 3. Tests de supériorité

| Méthode | Témoin | Écart (pb/mois) | IC 95 % | p par blocs | p sur 20 autres graines | Mois positifs | p (t) | p (Newey-West) |
|---|---|---:|---|---:|---|---:|---:|---:|
| H27 | SPY | -2,9 | -66,3 à +52,1 | 0,5606 | 0,546 à 0,569 | 11/21 | 0,541 | 0,539 |
| H27 | Calendrier seul | +31,3 | +15,0 à +47,5 | 0,0001 | 0,0001 à 0,0003 | 15/21 | 0,013 | 0,001 |
| H28 | SPY | +97,0 | -82,6 à +256,0 | 0,1310 | 0,127 à 0,137 | 11/21 | 0,128 | 0,142 |
| H28 | 50 conservés | +58,1 | -76,8 à +188,2 | 0,2025 | 0,193 à 0,209 | 12/21 | 0,167 | 0,201 |
| H28 | Sharpe seul | +40,2 | -48,3 à +136,4 | 0,1963 | 0,191 à 0,206 | 13/21 | 0,253 | 0,202 |
| H29 | SPY | -0,7 | -65,7 à +71,5 | 0,4854 | 0,476 à 0,500 | 9/21 | 0,509 | 0,508 |
| H29 | 500 conservés | +50,3 | -47,7 à +145,2 | 0,1551 | 0,151 à 0,165 | 12/21 | 0,175 | 0,159 |
| H29 | Dépôts récents | +22,9 | -30,5 à +85,7 | 0,2210 | 0,210 à 0,227 | 9/21 | 0,171 | 0,227 |

Avec le t de Student, la p conjointe corrigée de H28 vaudrait 0,76, et 0,60 avec Newey-West. H27 et H29 restent à 1. Le test conjoint (maximum des p, puis Holm sur trois hypothèses) est correctement appliqué (`reports/run_literature_portfolios.py:231-264`). Son verdict ne dépend ni de la graine ni de la statistique choisie.

**Puissance.** D'après la largeur des intervalles, l'écart minimal détectable à 5 % unilatéral avec 80 % de puissance est d'environ 9 % par an pour H27 face à SPY, 29 % pour H28 face à SPY et 11 % pour H29 face à SPY. Vingt et un mois ne permettent de confirmer que des avantages considérables. « Non concluant » signifie ici « non démontré », et pas « absence d'effet ».

**Hors de la fenêtre principale** (2018-01 à 2023-03, 63 mois des comptes longs, à titre descriptif) : H27 face au calendrier seul fait -3,3 pb/mois (31 mois positifs sur 63), H28 face au Sharpe seul -84,4 pb/mois, H28 face aux 50 conservés -30,9 pb/mois, H29 face aux dépôts récents -5,1 pb/mois. Sur les 84 mois complets, l'avance de H27 sur le calendrier tombe à +6,4 pb/mois, avec un intervalle de -39,5 à +47,0 (p = 0,40). Les écarts favorables de la fenêtre principale ne se retrouvent pas avant elle.

## 4. Causalité, identités, univers, frais et exécution

**Causalité des signaux : conforme.** H27 compare des rapports de clôtures ajustées depuis la dernière clôture du mois précédent, et l'ordre s'exécute à l'ouverture suivante. Les ratios ajustés d'une fenêtre ne dépendent que des opérations dont la date ex est déjà passée. H28 lit 126 clôtures se terminant à la décision. Le contrôle de liquidité, médiane sur 20 séances toutes échangées, inclut la clôture de la décision, ce qui est légitime à la clôture. Les preuves d'identité et les bilans exigent un dépôt strictement antérieur à la date de décision (`src/literature_portfolios.py:131-141, 156-160`). Un rapport H29 devient utilisable à la séance qui suit sa date de dépôt. Le drapeau `suspect_print` n'est lu nulle part (`reports/literature_market.py:61-83`), et `traded` n'est qu'un volume positif le jour même. Le régime « SPY sous sa moyenne 200 » est décalé d'une séance (`src/falling_markets.py:32-35`). Mon recalcul trouve les mêmes 350 intervalles.

**Identités SEC : correctes au regard du protocole, avec un défaut d'anticipation (D1).** La double preuve (préfixe XBRL d'un 10-K ou d'un 10-Q, symbole explicite d'un formulaire 3, 4 ou 5, CIK uniques) est appliquée comme décrit, et mon recalcul retrouve chaque univers. Le symbole de référence d'un titre est cependant son symbole **canonique final** (`reports/literature_market.py:45-56`, colonne `symbol` de `securities_dev.parquet`, unique pour chaque titre sur toute la période). Ce fichier a été bâti après 2024 : Block y figure sous `XYZ#0`, symbole adopté en janvier 2025. Une société qui changera de symbole est donc exclue tant que ses dépôts portent l'ancien.
- META n'entre dans le panier mensuel des 50 que le 30/06/2022. Elle était absente des 54 paniers précédents alors qu'elle comptait parmi les actions les plus échangées.
- Au 31/03/2023, 221 titres n'ont, dans les 550 jours précédents, de 10-K ou de 10-Q dont le préfixe XBRL corresponde qu'à un ancien symbole, dont 65 au-dessus de 10 M USD par jour : XYZ (921 M USD), BNY, CPAY, RVTY, EG, FLG, EXE, GAP, etc. Une partie relève plutôt d'un préfixe XBRL hérité qui ne change jamais (LHX déposé sous « hrs », BALL sous « bll ») : c'est alors une perte de couverture, pas une anticipation.
- Block dépassait la liquidité du 50e titre retenu à 3 des 22 fins de mois de la fenêtre principale (31/03/2023, 28/04/2023, 30/11/2023). Il aurait donc pu entrer dans le panier initial des 50 et dans le réseau.

**Filtre d'univers : conforme.** Les filtres de prix brut (5 USD au moins) et de médiane de montant échangé (10 M USD au moins) et la règle d'une ligne par CIK sont appliqués comme prévu. Il n'y a ni filtre de survie ni composition d'indice. Les éligibles hebdomadaires de la fenêtre principale vont de 1 386 à 1 609. Le choix de la classe d'actions suit toutefois le préfixe XBRL avant la liquidité : seules BRK.A (préfixe « brka ») et GOOG (« goog ») peuvent entrer. BRK.B et GOOGL sont écartées quelle que soit leur liquidité. GOOGL dépasse pourtant GOOG chaque trimestre de 2023-2024, et BRK.B dépasse BRK.A au second semestre 2024. C'est sans effet sur les rendements en fractions, mais cela compte pour les lots entiers (section 5).

**Frais : conformes, et décisifs pour les étiquettes de H27 et H29.** La grille 5/15/40/100 pb sur la liquidité de la veille et les 5 pb des ETF sont appliqués aux deux jambes et aux extrémités, de façon identique pour les témoins. Mon moteur retrouve les frais au centime près. En retirant les frais archivés au premier ordre (les rotations sont lues dans `daily.csv.gz`, aucune règle n'est modifiée), on obtient les écarts suivants avec SPY sur la fenêtre principale :

| | sans frais | frais du protocole | frais doubles | multiplicateur d'équilibre |
|---|---:|---:|---:|---:|
| H27 | +432 USD | -91 USD | -596 USD | 0,82 (environ 4,1 pb par côté sur les ETF) |
| H29 | +105 USD | -21 USD | -145 USD | 0,83 |
| H28 | +3 537 USD | +3 334 USD | +3 133 USD | aucun entre 0 et 5 sur cette fenêtre, 4,5 sur sept ans |

Sur sept ans, H27 reste 998 USD sous SPY même sans frais. H29 reste aussi sous SPY sans frais, de quelques centaines de dollars après la correction Arconic (estimation, non recalculée exactement).

**Exécution à l'ouverture : réaliste au regard des frais choisis.** Pour les ordres d'actions de la fenêtre principale, l'écart signé entre prix d'enchère officiel et ouverture de la barre, pondéré par les montants, vaut -0,16 pb pour H28 (226 lignes), -0,74 pb pour le Sharpe seul, +0,74 pb pour H29 et +0,34 pb pour les dépôts récents. L'écart absolu médian est inférieur à 0,6 pb. C'est négligeable devant 5 à 15 pb de frais.

**Données de prix en amont.** Parmi les 120 scissions d'Alpaca entre 2018 et 2024, certaines ne sont pas ajustées (PFE et VTRS en 2020 : 5 % de valeur perdue pour le porteur) et d'autres sont surajustées (MMM et SOLV en 2024 : environ +5 %). Les comptes y sont peu exposés. L'effet est au plus de 16 USD sur un compte (50 conservés, fenêtre longue), de moins de 1 USD pour H28 sur la fenêtre principale (GE et GEV, bien ajustées), et nul pour H29 hors Arconic. Les variations ouverture à ouverture de plus de 25 % sous position pour H28 (AMD le 25/10/2018, MARA le 25/03/2021, SMCI le 20/02/2024, COIN le 05/08/2024) correspondent à des séances de marché agitées. Je ne les ai pas vérifiées une par une à la source.

## 5. Affirmations rapprochées

- **Attribution de H28.** Recalculée depuis mes parts : gain brut 8 266,47 USD, frais 168,29, gain net 8 098,18 et 56 titres détenus. PLTR, NVDA et LLY apportent 1 754,78, 998,54 et 814,99 USD, soit 43,17 % du gain brut. Face à SPY, l'avance active avant frais vaut 3 521,65 USD, dont 3 491,37 pour ces trois titres (99,1 %). 26 contributions sont positives et 30 négatives. Tout concorde avec `network_attribution.csv`.
- **Lots entiers.** Sur 210 lignes visées, 16 sont inabordables (BRK.A 10 fois, BKNG 6 fois) : concorde. Ma version simplifiée et indépendante (arrondi inférieur, solde en espèces, frais sur les montants échangés) donne 16 184 USD pour H28 (16 186 publiés), 14 677 pour SPY, 16 310 pour QQQ, 11 949 pour les 50 initiaux et 15 691 pour le Sharpe seul (15 688 publiés). **Réserve :** les dix lignes BRK.A viennent du choix de classe imposé par le préfixe (section 4). Un investisseur réel achèterait BRK.B. ~~Sur ces dix périodes, BRK.B aurait rapporté environ +217 USD, avant capitalisation et frais, au budget laissé en espèces. Cela suffit à remettre H28 devant QQQ en lots entiers. La phrase « QQQ passe devant H28 de 124 $ » n'est donc pas robuste.~~ **Corrigé dans la section 10 :** cette estimation approchée était trop forte. Le rejeu complet en actions entières donne +120,54 USD, et H28 finit à 16 306,69 USD contre 16 310,25 pour QQQ. Le classement ne s'inverse pas, mais l'écart passe de 124,10 à 3,57 USD, ce qui revient à une égalité. Ce contrôle est par ailleurs postérieur à la mesure.
- **Baisses demandées par Marc.** Les 36 rendements d'épisode de `declines.csv` sont retrouvés (écart 1e-15). Les bornes sont bien le sommet et le creux de SPY dans chaque segment. Les 350 intervalles « SPY sous sa moyenne 200 » et leurs moyennes concordent (H29 : 5,46 pb dans l'archive, 7,60 après la correction Arconic, ordre de grandeur cohérent, non recalculé exactement).
- **Arconic.** La série `ARNC#0` passe le 01/04/2020 de l'ancienne Arconic Inc. (CIK 4281, devenue Howmet) à la nouvelle Arconic Corp., et ne crédite que le quart d'action distribué. H29 détenait 58,30 anciennes actions. HWM a ouvert à 13,08 USD le 06/04/2020. La vente nette à 100 pb rapporte 754,94 USD, et le compte H29 croît ensuite d'un facteur 2,4006, soit +1 812,27 USD (1 812,10 publiés). Le calcul est fondé, car le compte est homogène de degré 1 en capital. L'ouverture brute à 15,00 USD de la nouvelle Arconic le 01/04/2020 paraît erronée (clôture à 6,92), mais elle ne touche qu'une marque transitoire.
- **Whiting.** Je n'ai pas refait le calcul des bons. Le script de l'équipe régénère `corporate_actions_whiting.csv` à l'identique. L'enjeu se limite à 0,58 USD de position initiale et environ 50 USD en fin de période sur le panier de 500.
- **Couverture et H29.** 92 décisions utilisables, dont 43 entièrement en SPY et 6 entièrement en actions ; 63 rapports de 62 émetteurs : concorde. La part cible moyenne en actions vaut 16,96 %. Le chiffre publié de 16,99 % « effectivement investi » est compatible avec la dérive des poids, mais je ne l'ai pas recalculé.
- **Enchères des ETF.** SPY (0,71 pb) et QQQ (1,23 pb) sont retrouvés exactement. IEF n'a aucune ligne dans `data/night/auction_prices.parquet`, et la valeur de 0,00 pb publiée pour IEF ne pouvait pas être reproduite depuis le dépôt au commit `48869c7` (D2). Elle est vérifiée dans l'archive ajoutée depuis (section 10).

## 6. Défauts établis, limites et effet sur les verdicts

| Code | Nature | Constat | Effet sur les verdicts |
|---|---|---|---|
| D1 | Défaut établi : anticipation | L'identité repose sur le symbole canonique final, en partie postérieur à 2024 (section 4) | Aucun. Stratégies et témoins partagent l'univers, et le panier initial des 50 changerait d'au plus un titre. H28 reste très loin du seuil. L'étiquette de H29 est déjà fragile pour d'autres raisons (L2) |
| D2 | Défaut mineur de traçabilité, établi sur `48869c7` | Écart à l'enchère d'IEF de 0,00 pb sans source archivée. Résolu par `ief_opening_auctions.csv` (section 10), à verser au dépôt | Aucun |
| L1 | Limite d'interprétation de H28 | Avec un arbre couvrant, 22 à 32 des 50 nœuds (27 en moyenne) ont un ratio d'entrée nul. Le glouton les choisit dans l'ordre des identifiants. Le top 10 est alors le meilleur Sharpe parmi cet ensemble. Sans calculer aucun rendement, inverser l'ordre des identifiants ne conserve en moyenne que 4,3 des 10 titres sur les 85 fins de mois (de 1 à 9), dont 4,14 sur les 21 sélections exécutées de la fenêtre principale. Un ordre aléatoire en conserve 5,7. H28 partage 5,4 titres en moyenne avec le témoin Sharpe | Aucun sur le verdict. On ne peut pas attribuer l'écart entre H28 et le Sharpe seul à la « périphérie » du réseau, car il dépend autant de l'ordre alphabétique |
| L2 | Étiquettes sensibles aux frais | H27 et H29 passent sous SPY à partir de 0,82 et 0,83 fois les frais du protocole. H29 est battue de 21 USD (0,14 %) | Les étiquettes « échec » sont correctes selon la règle figée, qui inclut l'égalité. Scientifiquement, H27 et H29 sont indiscernables de SPY sur 21 mois et inférieures sur sept ans |
| L3 | Puissance | Écart minimal détectable de 9 à 29 % par an selon la paire | Aucun. Justifie la prudence de « non concluant » |
| L4 | Résultat secondaire instable | H27 bat le calendrier seul en 2023-2024 (p = 0,0001 par blocs, 0,013 au t), mais pas de 2018 à mars 2023 (-3,3 pb/mois) | Aucun. La phrase « positif, même au bas de l'intervalle » est exacte sur la fenêtre principale mais doit être assortie de cette instabilité |
| L5 | Classe d'actions imposée par le préfixe | BRK.A et GOOG retenues plutôt que BRK.B et GOOGL | Aucun en fractions. En lots entiers, BRK.A coûte 120,54 USD à H28, sans changer son rang face à QQQ (section 10) |
| L6 | Données de sortie et de scission | APC (Anadarko) classée `merger_terms_unknown`, d'où -30 % dans le scénario pessimiste long de H28 (27 507 USD). Scissions imparfaitement ajustées | Négligeable ou limité au scénario long |
| L7 | Fidélité aux articles | Je n'ai lu ni les articles ni le code des auteurs. L'arbre couvrant remplace le graphe planaire de l'expérience principale d'Ansari et al., ce qui multiplie les ratios nuls. H29 garde les financières (5 des 63 rapports de la fenêtre principale, dont ICE et CME, dont l'actif suit les dépôts de marge) | À vérifier avant de présenter H28 et H29 comme des réplications fidèles |
| L8 | Chronologie | Protocole à 23 h 53, code à 0 h 04, sorties créées à 0 h 07 avec `code = aef5262` dans le manifeste, publication à 0 h 20. Le `reflog` ne montre ni réécriture ni réinitialisation | Compatible avec un lancement unique, que le lanceur protège en refusant un dossier existant. Rien n'exclut matériellement un essai antérieur non archivé : c'est une limite générale du registre, pas un indice |

## 7. Avis scientifique

**H27.** La mécanique de l'article apparaît dans le bon sens sur 2023-2024 : sortir en obligations seulement quand les actions ont pris du poids coûte moins cher que de sortir à chaque fin de mois. Mais ce résultat ne se retrouve pas de 2018 à mars 2023. Surtout, la règle long-only ne bat pas SPY : chaque rotation coûte environ 10 pb, et l'avantage brut de 432 USD sur 21 mois disparaît dès 4,1 pb par côté. Sur sept ans, H27 perd même sans frais. Je retiens un échec économique pour un investisseur sans levier, même si le phénomène de pression n'est pas réfuté.

**H28.** C'est le résultat le plus visible, et aussi le plus fragile. L'avance de 3 334 USD repose pour 99 % sur PLTR, NVDA et LLY, sur une période très favorable aux grandes valeurs de croissance. Le portefeuille a un bêta de 1,54 face à SPY et de 1,13 face à QQQ, une volatilité de 23,2 % contre 12,1 %, et un Sharpe au-delà du taux sans risque de 1,37 contre 1,49 pour SPY et 1,47 pour ses 50 titres conservés. Avec quatre facteurs (marché, taille, valeur, momentum), son alpha mensuel vaut +75 pb avec un t de 0,74 : rien de significatif. Sur sept ans, il est battu par son panier conservé (-3 596 USD) et par le Sharpe seul (-15 952 USD). Enfin, la contribution propre du réseau n'est pas identifiable (L1). Je lis H28 comme un portefeuille concentré de grandes valeurs choisi par Sharpe passé, qui a profité d'un marché porteur. Rien n'y indique une information exploitable sur la structure des corrélations.

**H29.** L'exposition moyenne aux actions sélectionnées n'est que de 17 %, et la règle est en SPY à 43 des 92 décisions. Elle ne peut donc pas s'écarter beaucoup de SPY, et son résultat (-21 USD) est une égalité. Sur sept ans, elle reste derrière SPY même après la correction Arconic (23 166 contre 24 531 USD). La comparaison avec les dépôts récents à même exposition (+694 USD, p = 0,22) est le bon test de l'anomalie. Il n'aboutit pas, et l'écart s'inverse avant 2023.

### Ce qu'on peut défendre devant Marc

1. Trois idées publiées en 2024-2026 ont été traduites en règles figées avant tout calcul, avec leurs témoins et un seul lancement. Les calculs ont été reproduits de façon indépendante, des cours bruts jusqu'aux verdicts.
2. Aucune ne bat l'achat-conservation selon le critère fixé à l'avance. Ce résultat reste vrai pour toute autre statistique de test raisonnable et pour toute graine.
3. H28 a gagné davantage sur 21 mois, mais avec un risque double et un Sharpe inférieur. Son gain est concentré sur trois titres et s'inverse sur sept ans. C'est un exemple concret du danger de conclure sur une période courte.
4. Les frais suffisent à départager des stratégies proches de l'indice. H27 et H29 sont à quelques points de base de SPY, et leur classement dépend des coûts supposés.
5. Ces résultats sont cohérents avec l'hypothèse de départ du projet (proche du hasard) et avec le registre : 29 hypothèses mesurées, dont 21 échecs et 4 non concluantes.

### Ce qu'il ne faut pas affirmer

- Que H28 « bat le marché » ou que la périphérie d'un réseau de corrélations apporte de l'information.
- Que le filtre conditionnel de H27 est établi : il ne l'est que sur 2023-2024 et ne se retrouve pas avant.
- Que H29 « perd » face à SPY : c'est une égalité à 0,14 % près.
- Que le témoin Sharpe seul (44 291 USD sur sept ans) est une piste validée. C'est un témoin observé, et l'équipe le signale déjà correctement.

### Supériorité au buy-and-hold

Ma réponse est **non**. Aucune des trois règles ne montre de supériorité nette de frais, statistiquement établie, sur SPY ni sur son propre panier conservé, que ce soit sur la fenêtre principale ou sur sept ans. Le seul cas où le capital final dépasse tous les témoins sur une fenêtre (H28 de 2023 à 2024) ne résiste ni au test conjoint (p corrigée 0,61), ni à l'ajustement pour le risque, ni au changement de période.

## 8. Ce qui reste à vérifier avec d'autres données

1. **Table d'identifiants datée** (historique des symboles par CIK, de type PERMNO, ou historique des tickers SEC) pour supprimer D1 et mesurer son effet exact. Il faudrait aussi autoriser les autres classes d'un même émetteur (BRK.B, GOOGL) par une preuve datée.
2. ~~**Prix d'enchère d'IEF** (`/v2/stocks/auctions`) pour documenter le chiffre de 0,00 pb, ou bien retirer ce chiffre.~~ Fait depuis la revue (section 10). Il reste à verser l'archive au dépôt.
3. **Lecture des trois articles et du code des auteurs** : définition exacte de la pression chez Harvey et al., graphe planaire et ratio chez Ansari et al., traitement des financières chez Bowles et al.
4. **Données postérieures au gel** pour toute confirmation. La période 2025-2026 reste fermée pour ces tests. Si l'équipe veut suivre H28 ou un témoin Sharpe, il faut une nouvelle hypothèse préenregistrée sur des données futures, sans réglage. Il faudrait au moins deux ou trois ans pour espérer détecter un écart réaliste (L3).
5. **Vérification source par source** des grands mouvements sous position et des sorties classées `merger_terms_unknown` (APC), si la fenêtre longue doit être présentée en détail.

## 9. Reproduction des contrôles

Les scripts de contrôle sont restés hors du dépôt, dans le répertoire temporaire de la session. Ce répertoire peut disparaître, d'où la description de chaque méthode.

- **Recomposition (A)** : grouper `daily.csv.gz` par période, portefeuille et scénario, vérifier l'enchaînement entrée-réalisation, puis `10000 × cumprod(1 + ret)` ; perte maximale sur la série précédée de 10 000.
- **Moteur indépendant (C)** : ouvertures ajustées `open × adj_close / close` sur les barres échangées, marques reportées en avant, frais par côté selon la médiane sur 20 séances du montant brut à la veille (5 pb pour les ETF), montant après frais résolu par dichotomie, titre sans ouverture conservé, radiation à la dernière clôture ajustée × (1 + `exit_return_base`), liquidation à l'ouverture du 31/12/2024.
- **Signaux (D)** : recodés sans importer `src/literature_*` ni `reports/literature_market.py`. Arbre couvrant maximal par `networkx`, ordre périphérique recodé, sélection H29 depuis `annual.parquet`. Comparaison exacte avec `decisions.csv.gz`, `filings.csv.gz` et `coverage.csv`.
- **Tests (B)** : blocs circulaires de 3 mois, 7 blocs par tirage, 9 999 tirages, p centrée `(1 + #{m* - m >= m}) / 10 000`, Holm sur le maximum des p par hypothèse.
- **Sensibilité aux frais (K)** : rendement avant frais pris égal à `ret + fees / capital avant`, puis frais multipliés par un facteur. Aucune règle n'est modifiée et aucun nouvel ordre n'est créé.
- **Diagnostic de l'ordre des identifiants (I)** : nouveau classement réseau avec un ordre inverse ou aléatoire des identifiants pour les égalités, comparaison des ensembles de dix titres, sans aucun calcul de rendement.
- **Reproduction officielle** : `git archive aef5262 | tar -x`, lien vers `data/`, `venv/bin/python reports/run_literature_portfolios.py`, puis comparaison des empreintes avec `literature_portfolios/manifest.json`.

## 10. Addendum du 4 décembre : vérifications ciblées après la revue

Après la revue, le coordinateur a fait vérifier deux points. Les pièces correspondantes sont dans le répertoire de travail mais ne sont pas encore versées au dépôt : `reports/lab_2026-11/literature_portfolios/whole_shares_berkshire.csv`, `ief_opening_auctions.csv` et l'option `--berkshire-b` de `reports/check_literature_lots.py`. La reproduction complète du premier tour reste valable et n'a pas été refaite.

**Berkshire en classe B, en actions entières.** Le constat du coordinateur est confirmé, et l'affirmation de la section 5 est corrigée.
- `check_literature_lots.py --berkshire-b`, relancé dans une copie isolée, régénère `whole_shares_berkshire.csv` à l'octet près. Le script vérifie d'abord que le rejeu sans substitution retrouve les capitaux publiés à 1e-7 USD près.
- Avec BRK.B, H28 passe de 16 186,148477 à 16 306,685198 USD (+120,536721). Les dix lignes BRK.A sont remplacées et toutes sont effectivement achetées. QQQ reste à 16 310,253502 USD. **QQQ devance donc encore H28, de 3,57 USD.** Le Sharpe seul gagne 34,14 USD, grâce à trois substitutions financées. Pour les 50 initiaux et les 50 renouvelés, la substitution n'est jamais financée : même BRK.B, à plus de 300 USD, dépasse une ligne de 200 USD. SPY et QQQ ne changent pas.
- Mon rejeu simplifié indépendant (méthode du contrôle F, BRK.A remplacée par BRK.B dans les cibles archivées) donne pour H28 16 305,84 USD (+122,00), pour QQQ 16 310,25 USD, soit un écart de -4,41 USD. Le Sharpe seul y gagne 22,77 USD. Sur H28, l'accord avec le rejeu de l'équipe est d'environ 1 USD.
- **Trace de l'erreur initiale.** L'estimation de +217 USD multipliait le budget de chaque ligne laissé en espèces par le rendement mensuel de BRK.B. Elle ignorait l'arrondi à trois actions par ligne (de 79 % à 98 % du budget réellement investi), les frais d'achat et de vente, et la redistribution entre les autres lignes. Elle surestimait le gain, et la conclusion « H28 repasse devant QQQ » était fausse.
- **Conclusion corrigée.** En actions entières, avec la classe que choisirait un investisseur, H28 et QQQ sont à égalité pratique : 3,57 USD d'écart, soit 0,02 %. La phrase publiée « QQQ passe devant H28 de 124 $ » est exacte pour le portefeuille tel qu'il est défini, mais cet écart tient presque entièrement au choix de BRK.A. Le rapport gagnerait à le préciser. Les verdicts ne changent pas.

**Ouvertures d'IEF.** Les valeurs annoncées sont confirmées.
- L'archive compte 440 lignes, une par ouverture de la fenêtre principale du 03/04/2023 au 31/12/2024. Les dates sont exactement celles du calendrier du projet, sans doublon.
- Pour les 440 séances, l'ouverture brute quotidienne de l'archive est identique à celle de `prices_dev.parquet`.
- Recalcul de l'écart absolu entre enchère et barre : médiane 0,00 pb, moyenne 0,44 pb, maximum 3,30 pb (13/11/2023 : 90,80 contre 90,83 USD), 284 prix exactement identiques. Je retrouve la colonne `abs_gap_bps` à 0,0011 pb près.
- Les enchères ont lieu de 0,003 à 2,1 secondes après 9 h 30 à New York, le jour même de la séance. Les tailles vont de 6 614 à 221 944 parts (médiane 27 429). Les codes de marché sont Q (422 séances) et T (18).
- Effet sur les 35 ordres de H27 de la fenêtre principale : sur la jambe IEF, l'écart signé moyen entre enchère et barre est de -0,13 pb, donc légèrement favorable, et l'écart absolu moyen de 0,46 pb. C'est négligeable devant les 5 pb de frais par côté.
- Limite : je n'ai pas retéléchargé ces prix chez Alpaca, puisque cette revue ne fait aucun appel réseau. La vérification porte sur la cohérence interne de l'archive et sur son accord avec les cours quotidiens du dépôt. D2 était fondé au commit `48869c7`. L'archive y répond, et le point sera clos quand elle sera versée au dépôt avec le rapport.

**D1 et sélection réseau : avis sur les constats du coordinateur.**
- Je compte moi aussi 54 paniers mensuels sans META, le premier panier qui la contient datant du 30/06/2022.
- Le chiffre de 4,14 titres communs sur dix, ordre des identifiants inversé, sur les 21 sélections exécutées de la fenêtre principale (du 31/03/2023 au 29/11/2024), concorde avec mon diagnostic : 87 titres sur 21 sélections. Le 4,3 de la section 6 est la moyenne sur les 85 fins de mois.
- Les trois statuts (échec, non concluant, échec) sont reproduits sur l'univers tel qu'il a été construit. En revanche, l'effet exact sur un univers reconstruit avec des identités entièrement datées n'a pas été mesuré. Les cas de Block (3 fins de mois sur 22) et de META ne donnent qu'un ordre de grandeur. D1 reste ouvert, avec un effet attendu faible sur les écarts entre chaque règle et ses témoins.

**Avis final après addendum.** Les chiffres publiés sont exacts, les trois verdicts sont confirmés, et aucune règle ne démontre de supériorité sur l'achat-conservation. Trois points changent par rapport à la revue initiale. En lots entiers avec BRK.B, H28 reste derrière QQQ, à égalité pratique (L5 corrigée). D2 est résolu par l'archive IEF, sous réserve de son versement au dépôt. D1 reste ouvert et non mesuré.

**Note de l’équipe après réception de l’addendum.** Les 440 observations d’IEF, le rejeu Berkshire des six comptes et son code sont archivés au commit `9c56cc5`. Le point de traçabilité D2 est clos. [Enchères IEF](literature_portfolios/ief_opening_auctions.csv) · [Comptes en actions entières](literature_portfolios/whole_shares_berkshire.csv) · [Rapport de l’étude](RESULTATS_METHODES_RECENTES.md)
