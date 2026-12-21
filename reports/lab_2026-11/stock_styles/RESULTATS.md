# H44 · Les trois styles perdent face à l’achat-conservation aux États-Unis

**Sur 10 000 USD engagés au début de 2018, H44 termine 2024 à 21 959 USD nets.** Conserver toutes les actions admissibles du départ donne 23 947 USD et conserver SPY donne 24 640 USD. H44 perd face aux deux témoins principaux, avec une baisse maximale plus sévère. Même sans aucun frais, le classement reste le même. Le [verdict prévu](results/verdict.csv) est **`echec`**.

Conserver les trois groupes choisis en décembre 2017 donne 26 714 USD, soit 4 755 USD de plus que refaire chaque mois les mêmes classements. Ce résultat dépend fortement des entreprises présentes au départ. En recommençant début 2023, le panier conservé perd face à H44 et aux deux témoins.

![Les trois styles terminent derrière SPY et le panier initial. Sans fractions, le capital final de H44 tombe à 13 133 USD.](capital_net.png)

## Ce que l’on a testé

[H42](../country_styles/RESULTATS.md) donnait un résultat favorable sur 18 pays avec des portefeuilles académiques. Leur composition peut dépendre de la disponibilité du rendement suivant. Avec H44, le programme choisit chaque action à la clôture de fin de mois **sans exiger aucun prix futur**. Il simule les ordres à l’ouverture suivante. La période, le pays, la population, les mesures comptables et les pondérations diffèrent aussi de H42. Ce test ne permet donc pas d’attribuer l’écart entre les études à un biais précis.

Chaque mois, les trois classements portent sur les mêmes entreprises. Chaque groupe retient son tiers supérieur, à parts égales. Les poids d’un titre retenu plusieurs fois s’additionnent.

- **50 %** vont aux gagnants des onze mois précédant le dernier mois, dividendes compris.
- **25 %** vont aux entreprises au résultat d’exploitation annuel le plus élevé par rapport aux capitaux propres.
- **25 %** vont aux actions dont les capitaux propres sont les plus élevés par rapport à la capitalisation estimée.

Les témoins passifs conservent leurs positions sans rééquilibrage. Le témoin mensuel répartit à nouveau le capital sur toutes les entreprises admissibles. Les comptes sans levier réinvestissent les distributions au détachement. Les transactions coûtent 5, 15, 40 ou 100 points de base par côté selon la liquidité, 5 pour les fonds indiciels. Les résultats incluent les frais d’entrée et de liquidation, hors fiscalité, change et rémunération des espèces.

## Résultats des comptes

Chaque compte part de 10 000 USD à l’ouverture du 2 janvier 2018 ou du 3 janvier 2023 et termine à l’ouverture du 31 décembre 2024. Les deux périodes se chevauchent. Seule la dernière colonne concerne le second départ. Le recul mesure la plus forte perte depuis un sommet du compte aux ouvertures observées.

| Portefeuille | Capital final en USD | Rendement annualisé | Recul maximal | Volatilité annualisée | Sharpe | Frais en USD | Départ 2023, fin en USD |
|---|---:|---:|---:|---:|---:|---:|---:|
| **H44 mensuel** | **21 958,66** | **11,90 %** | **−35,25 %** | **22,37 %** | **0,507** | **418,77** | **13 532,78** |
| Panier initial conservé | 23 946,98 | 13,30 % | −32,54 % | 20,44 % | 0,596 | 17,20 | 13 458,15 |
| SPY | 24 640,34 | 13,76 % | −32,12 % | 18,45 % | 0,661 | 17,32 | 15 762,56 |
| QQQ | 34 633,43 | 19,43 % | −36,71 % | 23,58 % | 0,770 | 22,32 | 19 464,36 |
| Trois groupes initiaux conservés | 26 713,62 | 15,08 % | −35,36 % | 23,10 % | 0,620 | 18,81 | 12 037,39 |
| Gagnants initiaux conservés | 31 799,08 | 17,98 % | −43,44 % | 27,70 % | 0,650 | 20,97 | 11 262,86 |
| Panier mensuel de tous les titres admissibles | 21 532,07 | 11,59 % | −35,34 % | 21,78 % | 0,502 | 305,05 | 13 592,94 |

H44 dépasse les deux passifs [deux années sur sept](results/annual.csv), en 2020 et en 2022. Son bêta face à SPY vaut 1,13 et son alpha annualisé vaut −2,38 %, avec un intervalle à 95 % de −8,02 à +3,26 % selon Newey-West à 21 retards. Au départ de 2023, il gagne 74,62 USD face au panier initial mais perd 2 229,78 USD face à SPY. Doubler les frais suffit à transformer les 74,62 USD d’avance en 19,94 USD de retard.

### Ce qu’apporte le choix des actions

Sur sept ans, la sélection gagne **427 USD** face au panier mensuel et perd **1 988 USD** face au panier de départ. Le premier écart compare deux gestions qui renouvellent leurs titres. Le second tient aussi compte du coût et des effets de ce renouvellement. Le montant des achats et ventes représente en moyenne 5,76 fois le capital par an pour H44, contre 3,71 fois pour le panier mensuel.

Le meilleur panier d’actions individuelles conservées contient les 56 gagnants de décembre 2017. Son avance de 7 159 USD sur SPY s’explique entièrement par **NVDA et TSLA**, qui apportent ensemble 7 837 USD d’excédent. Dans les trois groupes initiaux conservés, ces deux titres apportent 5 079 USD pour une avance totale de 2 073 USD. Dans H44, les trois meilleures contributions réunies, NVDA, SMCI et AMD, atteignent seulement 1 365 USD. Les [contributions](results/attribution.csv) reportent chaque différence de résultat au terme en appliquant les rendements suivants de SPY. Elles décomposent l’écart observé sans simuler d’exclusion de titre. Le nouveau groupe des gagnants choisi fin 2022 termine le dernier des sept comptes.

### Incertitude statistique

Sur 84 mois, les [écarts mensuels de croissance logarithmique](results/comparisons.csv) et leurs intervalles individuels à 95 % sont exprimés en points de base. Le rééchantillonnage apparié emploie 19 999 tirages par blocs circulaires de trois mois. Une petite valeur de p unilatérale favoriserait H44.

| Témoin | H44 moins témoin | Intervalle à 95 % | p |
|---|---:|---:|---:|
| Panier initial | −10,32 | −43,87 à +24,91 | 0,72185 |
| SPY | −13,72 | −59,47 à +33,75 | 0,71930 |
| Panier mensuel | +2,34 | −15,85 à +21,25 | 0,40120 |
| Trois groupes initiaux | −23,33 | −64,43 à +18,15 | 0,87065 |
| Gagnants initiaux | −44,08 | −112,47 à +25,45 | 0,89710 |
| QQQ | −54,24 | −125,99 à +18,09 | 0,93190 |

Le test commun garde la plus grande p des deux premières lignes, **0,72185**, soit **1** après Bonferroni pour H32 à H44. Avec des blocs de six puis douze mois, la p commune atteint 0,72935 puis 0,78130. L’avantage sur le panier mensuel reste incertain.

## Couverture et ancienneté des bilans

Les [effectifs mensuels](results/counts.csv) passent en moyenne de 1 007 émetteurs identifiés à 465 liquides, 191 avec rapport annuel utilisable et 188 satisfaisant tous les contrôles. Le minimum est de 143 admissibles et le maximum de 253. Le seuil de liquidité impose un cours brut d’au moins 5 USD et une médiane du montant échangé d’au moins 100 M USD sur les vingt dernières séances. Les deux départs comptent respectivement 168 puis 166 titres admissibles, 56 par groupe et 143 puis 124 positions après chevauchements. Sur toute la période, H44 cible en moyenne 150 titres et son poids maximal par titre est de 1,96 %.

Le programme exige deux attestations SEC datées du lien entre symbole et émetteur. Il prend uniquement le dernier 10-K original déposé **avant** la décision. Sur les 9 361 [dossiers annuels examinés](results/filings.csv.gz) pour 1 125 émetteurs, 4 526 passent les contrôles. Parmi les exclusions, 1 914 portent sur le nombre d’actions au bilan et 1 497 sur le résultat d’exploitation absent ou ambigu. Les 15 799 [observations classées](results/scores.csv.gz) reposent sur 2 151 rapports distincts pour 581 émetteurs.

La capitalisation utilise le prix brut et la quantité d’actions de la couverture du 10-K. Les fractionnements connus à la décision modifient 224 observations. Les rachats ou émissions plus récents peuvent manquer. À la décision, l’âge médian du bilan atteint 218 jours et celui du nombre d’actions publié atteint 189 jours. Deux exemples montrent pourquoi les classements peuvent tromper.

- Le 30 septembre 2022, Teladoc entre dans le tiers le moins cher. Le rapport annuel donne 16,05 milliards USD de capitaux propres pour une capitalisation estimée à 4,06 milliards. Les [résultats du deuxième trimestre publiés en juillet](https://ir.teladochealth.com/news-and-events/investor-news/press-release-details/2022/Teladoc-Health-Reports-Second-Quarter-2022-Results/) faisaient déjà état de 6,08 milliards de capitaux propres.
- Fin février 2022, Crocs figure parmi les plus rentables. Son [10-K de 2021](https://www.sec.gov/Archives/edgar/data/1334036/000133403622000011/crox-20211231.htm) donne 683,06 M USD de résultat d’exploitation pour seulement 14,08 M de capitaux propres. Ce dénominateur très faible porte le rapport à 48,5.

Les archives SEC reconstituées et les titres identifiables aux enchères ne couvrent pas toutes les entreprises de l’époque. Les classes d’actions non repérées et les changements d’émetteur restent des sources d’erreur. L’équipondération dans chaque groupe limite le rôle d’une capitalisation mal estimée au classement de valeur.

## Frais et possibilité d’exécution

| Hypothèse sur sept ans | H44 en USD | Panier initial en USD | SPY en USD |
|---|---:|---:|---:|
| Frais nuls | 22 570 | 23 971 | 24 665 |
| Frais doubles | 21 364 | 23 923 | 24 616 |
| Ouvertures des barres | 21 932 | 23 946 | 24 640 |
| Exclusion des cours suspects | 21 959 | 23 947 | 24 640 |
| Règlements optimistes | 21 959 | 23 947 | 24 640 |
| Règlements pessimistes | 21 001 | 23 741 | 24 640 |
| Règlements bloqués jusqu’au terme | 19 666 | 23 947 | 24 640 |
| Cibles en actions entières | 13 133 | 11 937 | 24 517 |

Le [journal des ordres](results/executions.csv.gz) compte 7 077 achats et 7 436 ventes pour H44 sur sept ans. Sur 615 533 USD échangés, six ordres totalisant 226 USD utilisent à défaut l’ouverture de la barre. L’enchère et la barre s’écartent de plus de 1 % sur 65 ordres, jusqu’à 4,46 %. Les ordres sur IDTI, LLL, PRAH, CHNG, DRE et SJI ne trouvent aucune ouverture. Ils restent sans exécution. Le moteur règle 43 disparitions et liquide toutes les positions restantes au terme.

**À 10 000 USD, la diversification dépend des fractions d’action.** En arrondissant chaque quantité cible à l’entier inférieur, 8 695 des 12 603 cibles positives donnent une position nulle, dont six sans prix. L’exposition moyenne chute de 99,7 % à 30,5 %. Le panier initial n’achète que 39 des 168 titres et reste investi à 22,8 % en moyenne. SPY conserve une exposition de 99,4 %. Les [résultats des comptes](results/accounts.csv) supposent de connaître le prix de l’enchère pour calculer les quantités. Même le scénario entier reste une approximation d’exécution.

## Deux opérations sur titres mal représentées

Les [quatre corrections prévues](results/corrections.csv) concernent SPY en 2018, United Technologies et Pfizer en 2020 et IBM en 2021. Elles expliquent notamment pourquoi le résultat de SPY diffère de celui de H32. Après le lancement, les [variations extrêmes](results/exceptions.csv) ont révélé deux autres anomalies. Nous conservons les résultats figés et chiffrons leur ordre de grandeur local.

- **Arconic, 1er avril 2020.** L’ancien ARNC devient HWM et distribue une action du nouvel ARNC pour quatre anciennes, selon le [prospectus d’Arconic](https://www.sec.gov/Archives/edgar/data/1790982/000110465920043327/tm2014164d1_s1.htm). Le suivi du symbole ne crédite que le quart d’action ARNC. À 15,40 USD pour HWM et 15 USD pour ARNC, les droits omis valent 69,18 USD pour H44, environ 0,72 % du compte à la veille de l’opération. Pendant le mois suivant, placer les mêmes 92,93 USD sur HWM aurait aussi rapporté 25,92 USD de plus avant frais. Les écarts correspondants pour le panier mensuel sont de 31,90 et 11,77 USD.
- **Whiting Petroleum, 2 septembre 2020.** La série WLL multiplie la position par 35,89. La [déclaration à la SEC](https://www.sec.gov/Archives/edgar/data/1255474/000156218020005814/xslF345X03/primarydocument.xml) et l’[avis de l’OCC](https://infomemo.theocc.com/infomemos?number=48157#page=1) documentent une conversion en 0,013355796 action nouvelle par ancienne, plus des bons. H44 était déjà sorti. Attribuer une valeur nulle à toute la ligne réduirait au plus de 151,88 USD le panier initial et de 113,91 USD les trois groupes conservés.

Ces montants n’expliquent pas les milliers de dollars de retard de H44. Ils ne constituent pas une borne sur les autres erreurs possibles. Le [contrôle des positions](ordres.csv) recense encore deux intervalles sur des prix signalés et trois sauts de facteur non résolus pour H44. L’absence de changement de symbole détecté à l’exécution ne protège pas contre sa réutilisation.

## Reproductibilité et portée

Le [protocole](PROTOCOLE.md) et la [relecture préalable](AUDIT.md) précèdent le lancement unique au commit `19270d5`. Le [manifeste](results/manifest.json) fixe les empreintes des données, du code et des sorties. La [vérification indépendante](VERIFICATION.md) retrouve les classements, les soldes et les tests à partir des archives, avec les limites des prix d’origine. Les commandes suivantes contrôlent les 142 443 intervalles de compte, récapitulent les ordres et tracent la figure sans relancer la simulation.

```bash
venv/bin/python -IB reports/run_stock_styles.py --verify
venv/bin/python -IB reports/check_stock_styles.py
venv/bin/python -IB reports/plot_stock_styles.py
```

Cette transposition sur l’historique de développement 2018–2024 échoue dès la comparaison économique principale. Aucun autre paramétrage n’a été essayé. La concentration des gains initiaux, le changement de classement au second départ et la dépendance aux fractions d’action empêchent aussi de retenir les paniers passifs les plus performants de 2018 comme solution validée.
