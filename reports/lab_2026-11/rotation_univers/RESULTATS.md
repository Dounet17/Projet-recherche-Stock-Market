# H46 · Que valent sept actions choisies avec les informations de 2017 ?

Sur la période de 2018 à 2024, 10 000 USD placés sur le **S&P 500 avec dividendes** atteignent **24 770 USD**. La rotation mensuelle de H03 termine à **30 974 USD en médiane** si ses sept actions sont tirées au hasard parmi les 50 sociétés les plus liquides admissibles fin 2017. Elle bat à la fois l’indice et ses sept titres conservés dans **11 517 tirages sur 20 000**. Quand le choix s’élargit à 500 titres, cette fréquence tombe à **4 155 sur 20 000**.

Le seuil descriptif annoncé pour le groupe des 50 est franchi. Le verdict du registre reste **non concluant**. Ces listes partagent des titres et la même histoire de marché. La période a déjà servi à choisir la stratégie. Le nombre de tirages renseigne sur la sensibilité de la règle à la liste de départ, sans créer de nouvelles années de validation.

[Comparateur hors ligne](../../../web/toutes_hypotheses.html#rotation) · [Protocole avant lancement](PROTOCOLE.md) · [Audit](AUDIT.md) · [Correction des unités de BeiGene](CORRECTION.md)

## D’où viennent les 711 559 USD de H03 ?

La variante exploratoire [megacap_top1_mom](../../../src/price_lab.py) est arrivée première parmi les [199 essais de prix](../ledger_claude.csv) et [45 essais complémentaires](../ledger_codex.csv). Elle diffère de la rotation sur **trois titres** retenue pour la [déclaration de validation](../preregistration_claude.json). Cette dernière atteint 196 415 USD en développement.

La liste de sept titres a été constituée après coup avec Tesla, Nvidia, Apple, Microsoft, Amazon, Alphabet et Meta. La règle prend le premier titre sur 126 séances s’il affiche une performance positive et cote au-dessus de sa moyenne sur 200 séances. Sinon elle garde ses liquidités. Une décision à la clôture de la première séance du mois prend effet à l’ouverture suivante. Au début du compte, l’ouverture du 2 janvier 2018 reprend la position calculée le 1er décembre 2017.

Le [calendrier vérifié](../price/megacap_top1_positions.csv) montre Nvidia en janvier et février 2018, Amazon de mars à octobre, Apple en novembre et Tesla en décembre. Les 84 choix mensuels donnent 26 mois à Tesla, 23 à Nvidia, 11 en liquidités, 8 à Amazon, 7 à Meta, 4 à Apple, 4 à Microsoft et 1 à Alphabet. La règle change 24 fois de position. En 2020, elle sélectionne Tesla douze fois de suite.

La reconstruction H46 sur la même liste donne 711 561 USD, soit environ deux dollars d’écart avec le journal H03. Elle utilise les données du grand univers et ses frais de liquidité. L’achat et la conservation des sept titres à parts égales donnent **101 788 USD** sur cette base. La liste de départ et le choix de la variante sont rétrospectifs. Le [CFA Institute](https://rpc.cfainstitute.org/-/media/documents/article/rf-brief/investment-model-validation.pdf#page=19) distingue la disparition des entreprises de l’échantillon et l’utilisation d’informations indisponibles à la date du choix.

## Tirages au 29 décembre 2017

Les sept lignes sont distinctes dans chaque tirage. Les 20 000 sélections de chaque univers sont indépendantes dans leur construction, avec une liste identique possible d’un tirage à l’autre. On ne remplace jamais une société qui disparaît. Sa position est réglée selon le scénario de sortie et repasse en espèces. Les deux témoins sont l’achat initial des mêmes sept titres à parts égales, sans rééquilibrage, et l’indice américain.

| Liste de départ | Disparitions dans l’univers | Médiane rotation | Médiane conservation | Devant la conservation | Devant le S&P | Devant les deux | Dépasse H03 |
|---|---:|---:|---:|---:|---:|---:|---:|
| 50 sociétés liquides H32 | 2 | 30 974 $ | 25 998 $ | 63,0 % | 61,1 % | 57,6 % | 220 |
| 168 sociétés avec comptes SEC H44 | 16 | 15 032 $ | 20 954 $ | 31,9 % | 25,2 % | 22,2 % | 16 |
| 500 titres liquides du grand univers | 59 | 14 253 $ | 18 586 $ | 34,3 % | 22,5 % | 20,8 % | 2 |

Dans le groupe de 50, les 10ᵉ et 90ᵉ centiles de la rotation sont 12 803 USD et 203 793 USD. Les grandes gagnantes tirent la moyenne à 81 583 USD. La médiane des écarts calculés tirage par tirage est de +6 279 USD face aux sept titres conservés. Les frais doublés réduisent la fréquence de double succès à 55,9 %, le scénario de sortie pessimiste à 56,8 % et une première séance en espèces à 56,9 %. SPY conservé d’ouverture à ouverture atteint 24 530 USD aux frais centraux de H03. Respectivement 12 306, 5 128 et 4 579 rotations sur 20 000 le dépassent dans les trois univers.

## Survie et sélection des grands gagnants

Sur les 20 000 tirages parmi les 50 sociétés, **5 140 contiennent au moins une société qui disparaît**. Si l’on conservait après coup uniquement les 14 860 listes de survivantes, la médiane de la rotation passerait de 30 974 à 31 873 USD. Dans le groupe des 500, elle passerait de 14 253 à 14 413 USD. Ce calcul supplémentaire illustre l’effet du filtre de survie dans ces données.

La présence des deux titres les plus souvent choisis dans H03 est beaucoup plus discriminante. Ce découpage rétrospectif sert à expliquer le résultat.

| Parmi les 50 sociétés | Listes | Rotation médiane | Devant les deux | Dépasse 711 559 $ |
|---|---:|---:|---:|---:|
| Ni Tesla ni Nvidia | 14 792 | 23 833 $ | 43,5 % | 0 |
| Tesla seulement | 2 409 | 171 412 $ | 99,6 % | 10 |
| Nvidia seulement | 2 444 | 153 686 $ | 95,2 % | 15 |
| Les deux | 355 | 753 508 $ | 100 % | 195 |

Dans les trois univers, toutes les listes dépassant H03 comportent au moins une de ces deux entreprises. Cela n’indique pas comment identifier à l’avance leurs équivalents futurs.

## Remplacer le hasard par une règle disponible à l’époque

Pour les deux premiers critères, la sélection part des 50 émetteurs de H32. Le troisième utilise les sociétés éligibles de H44, avec des capitalisations estimées d’après les rapports SEC connus à chaque date. Certaines entreprises, notamment à plusieurs classes d’actions, sont exclues par ces règles. Le groupe de décembre 2017 contient 168 sociétés. Il ne couvre pas l’ensemble de la cote américaine.

| Sélection des sept | Rotation sur liste fixe | Sept initiaux conservés | Rotation sur liste mensuelle | Sept révisés à parts égales |
|---|---:|---:|---:|---:|
| Plus liquides sur 20 séances | 66 438 $ | **73 004 $** | 68 964 $ | 62 120 $ |
| Meilleures hausses sur 126 séances | 8 598 $ | 16 836 $ | 37 711 $ | **58 018 $** |
| Capitalisations estimées | 24 805 $ | 34 557 $ | **81 251 $** | 46 080 $ |

Les sept hausses initiales sont BA, CAT, SQ, INTC, MU, TXN et PYPL. Les sept capitalisations initiales sont AAPL, MSFT, AMZN, HD, INTC, ORCL et CSCO. Les sept plus liquides sont AAPL, AMZN, FB, NVDA, BAC, MSFT et MU.

Pour la liste renouvelée par capitalisation, la rotation reste à 78 374 USD aux frais doubles. Elle atteint 16 371 USD fin 2022 contre 15 688 pour le S&P et 19 106 pour les sept rééquilibrées. La majeure partie de l’avance se forme en 2023 et 2024. Nvidia est sélectionnée 30 mois et Tesla 10. La chute maximale de fin de mois à fin de mois est de **53,0 %**, contre 38,6 % pour les sept rééquilibrées et 23,9 % pour l’indice. Un contrôle descriptif des soldes déjà calculés donne une avance sur ces deux témoins dans 42 des 73 intervalles glissants d’un an, 41 des 49 intervalles de trois ans et 21 des 25 intervalles de cinq ans. Ces intervalles se recouvrent et suivent le compte en cours sans simuler une nouvelle entrée.

La [rectification de BGNE](CORRECTION.md) change cinq listes et une seule action retenue, Apple remplaçant BeiGene en février 2021. Les soldes de 78 426 et 48 217 USD avant correction passent à 81 251 et 46 080 USD. Aucun tirage aléatoire n’a changé.

## Reproduction et limites

Le [protocole](PROTOCOLE.md) est au commit `eb63b45` et le calcul au commit `b42aa6f`. La comparaison quantitative de la survie seule et les intervalles glissants sont des diagnostics ajoutés après calcul. Les fréquences de victoire décrivent ces tirages sur une période déjà utilisée.

- Les [listes datées](results/orders.csv), [paniers tirés et soldes](results/draws.csv.gz), [statistiques](results/summary.csv), [conditionnements](results/conditional.csv), [contrôles individuels](results/checks.csv) et [empreintes](results/manifest.json) conservent le premier calcul.
- Les [listes corrigées](corrected/orders.csv), [comptes corrigés](corrected/accounts.csv) et [trajectoires corrigées](corrected/monthly.csv) remplacent les deux colonnes touchées dans le site. Les autres courbes viennent des [trajectoires originales](results/monthly.csv).
- Chaque moteur utilise des données de développement jusqu’en décembre 2024. Les 46 rapprochements initiaux avec le moteur quotidien concordent à moins de 0,000001 USD. Les sorties de cote et les blocages sont inclus. Les données de prix, de symboles et de distributions restent reconstituées. Le [nettoyage](../CADRE_EXPERIENCES.md) peut identifier une anomalie d’après la séance suivante. Les capitalisations peuvent dater du dernier rapport annuel disponible. Le test réduit la sélection rétrospective, sans établir l’absence de tout biais.
- Les rendements des comptes commencent et finissent à des ouvertures. Le S&P 500 Total Return utilise les clôtures de décembre 2017 et décembre 2024. Le témoin SPY d’ouverture à ouverture reste aux frais centraux y compris dans les scénarios de sensibilité. Les sept titres révisés sont rééquipondérés aux mêmes dates que les décisions, y compris les 2 et 3 janvier 2018.

Depuis la racine, ces commandes contrôlent les archives et reconstruisent le site sans rouvrir d’expérience.

```bash
venv/bin/python -I reports/run_rotation_control.py --verify
venv/bin/python -I reports/build_overview.py
venv/bin/python -I tests/test_overview.py
```
