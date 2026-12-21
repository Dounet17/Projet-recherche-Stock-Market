# Dix actions très liquides face à l’achat-conservation

**H32 et H33 terminent devant les deux portefeuilles passifs sur sept ans. Aucune des deux méthodes ne franchit le seuil de validation.** Pour 10 000 USD placés début 2018, H32 termine à 38 572 USD et H33 à 36 577 USD. Conserver les 50 actions du départ donne 32 772 USD et conserver SPY donne 24 531 USD. Le témoin fondé sur la tendance seule atteint **47 663 USD**. L’ajout de la régularité des hausses ou des réactions aux annonces coûte donc respectivement 9 092 et 11 086 USD sur cette période.

Avec un nouveau départ en 2023, seule H33 devance encore les deux passifs principaux. Sa pire chute atteint 25,3 %, contre 13,8 % pour les 50 actions et 9,6 % pour SPY. QQQ finit devant elle. L’avantage observé dépend de quelques titres et reste compatible avec le hasard.

![Capital net et pertes depuis le sommet des comptes de 2018 à 2024](capital_net.png)

## Ce que l’on a acheté

Le [protocole](PROTOCOLE.md) a été [relu](AUDIT.md) et figé au commit `d9f6104` avant un lancement unique. Les deux idées viennent de travaux académiques et d’un signal favorable déjà observé dans [H28](../RESULTATS_METHODES_RECENTES.md). Les années 2016 et 2017 amorcent les calculs. Toute la période mesurée appartient au développement connu. Aucun historique de validation réservé n’a été ouvert.

À chaque dernière clôture du mois, on retient les 50 émetteurs admissibles les plus liquides sur le marché américain. On achète les dix premiers du classement à parts égales à l’ouverture suivante. Sans emprunt ni vente à découvert, chacun des comptes finance ses propres frais. Les montants sont en dollars américains, dividendes réinvestis selon les données disponibles, hors impôts et conversion de devises.

| Règle | Classement des 50 émetteurs |
|---|---|
| T, témoin actif | Moyenne des 125 dernières variations logarithmiques quotidiennes divisée par leur écart-type |
| H32 | 50 % du rang de T, 25 % de la régularité des hausses et 25 % de la proximité du plus haut sur 252 clôtures |
| H33 | 50 % du rang de T et 50 % du rang de réaction relative à SPY autour des dépôts de résultats 8-K, rubrique 2.02 |

Pour H33, chaque fenêtre de trois séances doit être entièrement passée. Elle mesure aussi d’autres nouvelles et le dépôt peut suivre l’annonce. Sur les [4 200 observations mensuelles](results/scores.csv.gz), 4 188 ont une fenêtre complète. Les 84 listes rassemblent 165 titres distincts. Pour 131 observations, le symbole de l’époque diffère du nom actuel du fichier, par exemple FB ou SQ. Sur 840 places à pourvoir, H32 en partage 671 avec T et H33 en partage 546. Le choix rétrospectif des titres pour lesquels les enchères ont été archivées et le nettoyage des historiques limitent la reconstitution de l’univers.

## Ce que le capital et les risques montrent

Le [compte principal](results/accounts.csv) va du 2 janvier 2018 au 31 décembre 2024, d’ouverture en ouverture, soit 1 760 intervalles. Les 50 titres initiaux sont achetés une fois, à parts égales, et conservés sans rééquilibrage. SPY et QQQ sont également conservés. Les pertes maximales sont mesurées depuis un sommet aux ouvertures observées.

| Placement | Capital final | Croissance annuelle | Pire chute | Volatilité annuelle | Sharpe | Bêta face à SPY | Frais cumulés |
|---|---:|---:|---:|---:|---:|---:|---:|
| H32 | 38 572 | 21,29 % | −35,50 % | 25,28 % | 0,796 | 1,01 | 796 |
| H33 | 36 577 | 20,37 % | −37,37 % | 28,55 % | 0,709 | 1,17 | 763 |
| 50 initiaux | 32 772 | 18,49 % | −35,62 % | 22,66 % | 0,757 | 1,16 | 21 |
| SPY | 24 531 | 13,69 % | −32,12 % | 18,45 % | 0,658 | 1,00 | 17 |
| QQQ | 34 633 | 19,43 % | −36,71 % | 23,58 % | 0,770 | 1,18 | 22 |
| T seul | 47 663 | 25,01 % | −36,27 % | 28,00 % | 0,853 | 1,09 | 897 |
| 50 renouvelés chaque mois¹ | 26 338 | 14,85 % | −35,17 % | 21,96 % | 0,631 | 1,13 | 253 |

¹ Le témoin mensuel souffre d’une erreur de valorisation sur une scission décrite plus bas. Les deux passifs principaux ne détenaient pas le titre concerné.

L’alpha annualisé face à SPY vaut 7,89 % pour H32, 6,03 % pour H33 et 10,70 % pour T. Les intervalles à 95 % avec correction de Newey-West à 21 retards englobent tous zéro, de −3,30 à +19,09 %, de −6,66 à +18,72 % et de −1,97 à +23,37 % respectivement. Ce modèle à un facteur ne mesure pas tout le risque sectoriel ni le risque propre à dix actions.

### Nouveau compte de 10 000 USD ouvert le 3 janvier 2023

Ce compte de 501 intervalles redémarre avec une nouvelle liste de 50 titres. Les deux dernières années se retrouvent aussi dans le compte principal. Le nouveau départ teste la sensibilité à la date d’entrée et ne fournit aucune réplication indépendante.

| Placement | Capital fin 2024 | Pire chute | Sharpe | Bêta face à SPY |
|---|---:|---:|---:|---:|
| H32 | 15 291 | −15,67 % | 0,908 | 1,21 |
| H33 | 18 174 | −25,28 % | 1,056 | 1,59 |
| 50 initiaux | 17 006 | −13,75 % | 1,482 | 1,13 |
| SPY | 15 763 | −9,57 % | 1,439 | 1,00 |
| QQQ | 19 464 | −15,71 % | 1,664 | 1,29 |
| T seul | 17 572 | −19,53 % | 1,094 | 1,40 |

H33 termine 602 USD devant T mais perd davantage depuis son sommet. Son alpha annuel vaut −1,09 % avec un intervalle de −25,22 à +23,04 %. Sa plus forte exposition au marché suffit à rendre le résultat récent difficile à interpréter.

## Un avantage incertain et concentré

Les [tests prévus](results/comparisons.csv) portent sur la différence moyenne de croissance logarithmique par mois, en points de base, entre chaque règle et son témoin. Les intervalles individuels et les tests unilatéraux reposent sur 19 999 rééchantillonnages des 84 mois par blocs circulaires de trois mois. Un point de base vaut 0,01 %.

| Règle | Témoin | Écart mensuel | Intervalle à 95 % | p unilatérale |
|---|---|---:|---:|---:|
| H32 | SPY | +53,88 | −28,28 à +140,61 | 0,11265 |
| H32 | 50 initiaux | +19,40 | −61,85 à +105,70 | 0,31730 |
| H33 | SPY | +47,56 | −49,19 à +146,04 | 0,17030 |
| H33 | 50 initiaux | +13,08 | −65,25 à +89,27 | 0,37350 |
| H32 | T seul | −25,20 | −76,58 à +23,74 | 0,83960 |
| H33 | T seul | −31,52 | −88,49 à +25,60 | 0,86320 |

Le maximum des deux p face aux passifs donne la p conjointe. Avec des blocs de six puis douze mois, elle reste au moins égale à 0,2920 pour H32 et à 0,3238 pour H33. Le [verdict local](results/verdicts.csv) est inchangé après correction de Holm sur les six hypothèses H32 à H37 de la campagne.

| Règle | Critère économique | p conjointe | Holm sur deux | Holm sur six | Statut |
|---|---|---:|---:|---:|---|
| H32 | Échec au départ de 2023 | 0,3173 | 0,6346 | 1,0000 | `nulle` |
| H33 | Franchi | 0,3735 | 0,6346 | 1,0000 | `nulle` |

Les deux règles battent simultanément les deux passifs trois années sur sept. [En 2020](results/annual.csv), H32 gagne 66,4 % et H33 81,8 %, contre 45,7 % pour les 50 initiaux et 18,2 % pour SPY. En 2022, H32 gagne 2,7 % et H33 perd 27,7 %.

La [décomposition par titre](checks/concentration.csv) reporte chaque différence quotidienne au terme en suivant ensuite SPY. Pour les 50 initiaux, on soustrait les contributions de ce panier calculées de la même façon. Les frais, le solde de trésorerie et les pertes des autres titres expliquent pourquoi trois titres peuvent représenter plus de 100 % du gain net. Ces chiffres ne prédisent pas ce qui se serait passé en retirant ces titres du classement.

| Règle | Avance sur SPY | Trois contributions principales en USD | Part de l’avance |
|---|---:|---|---:|
| H32 | 14 041 | NVDA 6 310, ZM 3 778, PLUG 3 259 | 95,1 % |
| H33 | 12 046 | TSLA 6 111, NVDA 4 764, PLTR 3 352 | 118,1 % |
| T seul | 23 133 | NVDA 6 894, TSLA 4 454, ZM 3 897 | 65,9 % |

Face aux 50 initiaux, les trois plus grands contributeurs représentent 159,5 % de l’avance de H32 et 215,8 % de celle de H33. Pour T, ZM, PLTR et AMD apportent 11 142 USD sur 14 891, soit 74,8 %. Sur le compte ouvert en 2023, PLTR seul contribue plus que l’avance totale de H33 ou de T face au panier de départ.

## Faisabilité et sensibilités

Dans le [journal des ordres](results/executions.csv.gz), les 1 201 opérations de H32, les 1 198 de H33 et les 1 196 de T sur le compte long ont toutes un prix d’enchère. Le rapprochement utilise le symbole non ambigu de la veille. [Aucune divergence d’identité détectée](checks/execution_summary.csv), aucun ordre bloqué ni cours marqué suspect parmi les positions. Sur H32, trois écarts absolus entre enchère et barre dépassent 100 points de base, chez BRK.A, UBER et WFC. H33 en a un, chez UBER. Le maximum atteint 133,55 points de base le 1er août 2023. Cette vérification rétrospective ne garantit ni la qualité de chaque prix ni la possibilité de placer l’ordre exact avant l’enchère.

| Compte 2018–2024 en USD | H32 | H33 | 50 initiaux | SPY | QQQ | T seul |
|---|---:|---:|---:|---:|---:|---:|
| Central | 38 572 | 36 577 | 32 772 | 24 531 | 34 633 | 47 663 |
| Frais doublés | 37 180 | 35 255 | 32 739 | 24 506 | 34 599 | 45 957 |
| Sorties pessimistes | 38 572 | 35 527 | 32 639 | 24 531 | 34 633 | 47 663 |
| Règlements bloqués jusqu’au terme | 36 123 | 34 261 | 32 772 | 24 531 | 34 633 | 47 663 |
| Ouvertures des barres | 38 393 | 36 462 | 32 776 | 24 530 | 34 642 | 47 428 |
| Cibles en actions entières | 31 018 | 30 983 | 25 125 | 24 408 | 34 309 | 42 172 |

Le scénario optimiste et l’exclusion des cours suspects reproduisent les niveaux centraux. Les deux règles gardent leur avance sur les deux passifs dans les scénarios longs exigés. Leurs achats et ventes cumulés représentent environ 10,5 fois le capital par an, frais de 5 points de base par côté sur les ordres observés.

**Les fractions changent sensiblement la comparaison.** Arrondir à l’action inférieure ramène l’exposition moyenne à 89,1 % pour H32, 90,7 % pour H33 et 90,8 % pour T. Respectivement 44, 29 et 34 des 840 cibles deviennent nulles, notamment AMZN, GOOG, BKNG ou BRK.A. Les 50 initiaux ne peuvent financer 7 achats sur 50, dont TSLA, et n’investissent en moyenne que 77,4 % de leur capital. Les deux règles finissent alors derrière QQQ. Ce calcul garde la possibilité de vendre les fractions issues du réinvestissement et suppose de connaître le prix exact de l’enchère pour dimensionner l’ordre.

Les [100 sélections aléatoires de dix titres par mois](results/random.csv) donnent une médiane de 23 113 USD et des quantiles de 5 % et 95 % de 15 707 et 38 062 USD. Leur rotation diffère de celle des règles. Certains tirages peuvent aussi subir l’erreur UTX. Ces quantiles restent descriptifs.

## Contrôles supplémentaires après le lancement

Les contrôles suivants sont séparés des résultats gelés. Ils ne changent aucune sélection, ne remplacent aucun compte et ne couvrent pas toutes les opérations sur titres.

- **Dividendes des ETF.** La série utilisée pour SPY omet le dividende de [1,24557 USD déclaré en juin 2018](https://www.sec.gov/Archives/edgar/data/831001/000095010318007938/dp92707_424b2-us1849753.htm). Le détachement du 15 juin entre dans les fenêtres de H33 pour ADBE sur six décisions. Le [contrôle de la marge au seuil](checks/spy_window.csv) montre que le corriger seul ne changerait aucun des dix élus. Pour QQQ, deux lignes du cache pour le 19 septembre 2022 ont bien été ramenées à un seul [versement de 0,51856 USD](https://www.sec.gov/Archives/edgar/data/831001/000095010322018043/dp182689_424b2-us2207102.htm). Aux mêmes enchères et frais, les [dividendes de l’étude H36](checks/etfs.csv) donneraient 24 641 USD pour SPY et 34 637 pour QQQ sur sept ans, puis 15 763 et 19 464 sur deux ans.
- **Scissions.** On valorise les titres distribués aux ouvertures des barres et on suppose leur conversion immédiate en actions de la société mère. Le [contrôle des positions existantes](checks/distributions.csv) mesure séparément l’écart estimé au prochain ordre, avant frais. Pour les 50 initiaux, les facteurs du fournisseur semblent négliger [Viatris distribué par Pfizer](https://www.sec.gov/Archives/edgar/data/78003/000119312520298356/d72492d8k.htm) et [Kyndryl distribué par IBM](https://www.ibm.com/investor/services/faqs-about-the-kyndryl-holdings-inc-distribution), soit environ +10 et +18 USD à la liquidation si on les intègre. Les vérifications de [Wabtec](https://www.ge.com/investor-relations/shareholder-services), [GE HealthCare](https://investor.gehealthcare.com/news-releases/news-release-details/ge-board-directors-approves-separation-ge-healthcare), [GE Vernova](https://www.geaerospace.com/sites/default/files/ge_8k_04112024.pdf#page=2) et [Warner Bros. Discovery](https://investors.att.com/stockholder-services/cost-basis-guide/worksheet/atandt-inc-wbd) donnent chacune moins de 7 USD d’écart absolu sur les 50 initiaux. Pour GE Vernova, seule opération de cette liste détenue par H32 et H33 au détachement, l’écart serait inférieur à 1 USD pour chacune.
- **UTX devenu RTX.** Le [seul mouvement extrême signalé](results/exceptions.csv) affecte le panier mensuel diagnostique. Le 3 avril 2020, l’actionnaire conserve une action de l’entreprise renommée et reçoit [une action Carrier et une demi-action Otis](https://www.sec.gov/Archives/edgar/data/1790867/000152862120000742/v2032-497stkr.htm). Le fournisseur applique un multiplicateur voisin de 0,5. La conversion décrite ci-dessus donnerait 1,696 au lieu de 0,5 et ajouterait environ 186 USD à la ligne avant l’ordre du 1er mai. Les deux règles, T et le panier initial ne détenaient pas UTX à l’opération. Les anomalies de prix ajustés peuvent néanmoins influencer les classements des mois suivants.
- **Fusions.** Le règlement central repose sur la dernière clôture avec une correction connue pour AGN chez H32. Il suppose zéro décote pour APC chez H33, AET et CELG dans les 50 initiaux. En valorisant l’offre au dernier cours du repreneur le même jour, les [écarts indicatifs](checks/exchanges.csv) sont de +0,08 % pour [APC](https://www.sec.gov/Archives/edgar/data/797468/000079746819000016/oxyform10q93019.htm), −0,21 % pour [AET](https://investors.cvshealth.com/resource/investor-faqs/default.aspx) et −1,69 % pour [CELG hors droit conditionnel](https://news.bms.com/news/corporate-financial/2019/Bristol-Myers-Squibb-Completes-Acquisition-of-Celgene-Creating-a-Leading-Biopharma-Company/default.aspx). Les dates réelles de disponibilité des fonds restent incertaines.

## Conclusion et vérification

L’ajout de signaux à la tendance diminue le capital final sur sept ans. T reste un témoin déjà connu, très exposé à quelques gagnants. Les données utilisées ne permettent de valider ni T ni les deux combinaisons. La règle de passage prévue écarte les deux combinaisons d’une validation prospective.

Le [manifeste](results/manifest.json) conserve les empreintes des entrées, du code et des sorties. Les contrôles ont vérifié les 126 616 intervalles publiés, les frais, les attributions et les tests. Les commandes suivantes vérifient les résultats archivés, reproduisent la figure puis les contrôles complémentaires. La dernière suppose la présence des données locales de développement et des séries de H36.

```bash
venv/bin/python -I reports/run_liquid_fusion.py --verify
venv/bin/python -I reports/plot_liquid_fusion.py
venv/bin/python -I reports/check_liquid_fusion.py
```
