# Résultats des huit hypothèses restantes

**2 décembre 2026.** Les huit hypothèses ont été calculées sur leurs données historiques exploitables. H18, H19 et H25 s’arrêtent au critère économique. H23 termine sa validation avec un capital supérieur à son témoin et un test statistique non concluant. H14, H17 et H20 ont des résultats récents dont la portée dépend des archives. H24 a franchi son critère de passage et dispose d’une première sélection prospective horodatée. [Registre](registre_hypotheses.csv) · [Protocole des huit études](PROTOCOLE_HYPOTHESES_RESTANTES.md)

Les portefeuilles sont exprimés en dollars américains, pour une base de 10 000 USD. Les deux règles de mauvaises nouvelles mesurent un avantage moyen par séance où un événement était négociable. Leurs pourcentages ne s’interprètent pas comme le rendement d’un capital investi en continu. Un point de base (pb) vaut 0,01 %. Les décisions ont été fixées dans le commit `c2cf23c` avant la lecture des résultats de ces variantes. L’équipe a demandé de mesurer H14 et H20 sur 2025–octobre 2026. Le mail de Marc approuve le plan qui lui avait été présenté et propose l’étude des marchés en baisse. La relecture indépendante prévue par la règle 4 du registre reste à documenter. [Étude des baisses](MARCHES_EN_BAISSE.md)

| Hypothèse | Échantillon de résultat | Résultat central après frais de négociation | Verdict du registre |
|---|---|---|---|
| H14 · Vendre une action après une mauvaise nouvelle et la racheter | 2025–oct. 2026, 5 annonces Tesla | +1,63 point en moyenne face à la détention continue | Ouverte, échantillon d’un seul émetteur |
| H17 · Classer 50 actions par prix, bénéfices et nouvelles | 2023–2024, puis 2025–oct. 2026 | 14 266 contre 13 017 USD en conception. Sur le rejeu récent, 12 012 contre 12 536 USD pour le panier initial | Ouverte, rejeu récent à couverture réduite |
| H18 · Transformeur de prix et de volumes | 2023–2024 | 11 942 contre 13 017 USD pour le panier initial | Échec |
| H19 · Réseau sur les 30 dernières minutes | 2022–2024 | 2 870 contre 10 000 USD en liquidités. −2,52 pb par achat | Échec |
| H20 · Vendre à découvert après une mauvaise nouvelle | 2025–oct. 2026, 5 annonces Tesla | +0,94 % en moyenne avant le coût du prêt | Ouverte, emprunt à l’ouverture non vérifié |
| H23 · Détenir la nuit les 10 titres aux meilleures nuits passées | 2025–oct. 2026 | 13 326 contre 9 537 USD pour les mêmes titres conservés. Test des quintiles p = 0,080 | Non concluante, clôturée |
| H24 · Classer chaque jour les nuits des actions liquides | 2022–2024 | 11 221 contre 9 661 USD pour H23 | Suivi prospectif lancé |
| H25 · Ajouter les nouvelles et les posts de Musk à H24 | 2022–2024 | 8 688 contre 11 221 USD pour H24 | Échec |

## Mauvaises nouvelles de résultats, H14 et H20

Le titre de la dépêche devait annoncer un bénéfice trimestriel inférieur à une estimation chiffrée, sur une base comptable identifiable. La simulation utilise l’heure à laquelle la version de la dépêche était disponible, un délai de cinq minutes, les prix à la minute et le filtre de liquidité de 100 M USD. H14 facture 15 pb sur la vente en heures potentiellement étendues et 5 pb au rachat. H20 facture 5 pb à la vente et 5 pb au rachat pendant la séance régulière. Un événement sans prix dans la tolérance fixée reste compté dans le dénominateur de couverture. Les événements d’une même séance sont moyennés avant le calcul des intervalles et des tests.

| Règle et période | Annonces avec prix / admissibles | Émetteurs / séances avec prix | Avantage moyen par séance | Intervalle à 95 % | p de Holm |
|---|---:|---:|---:|---|---:|
| H14, 2018–2024 | 445 / 686 | 244 / 310 | +0,73 point | +0,07 à +1,39 | 0,060 |
| H20, 2018–2024 | 685 / 686 | 346 / 399 | +0,11 % avant emprunt | −0,28 à +0,50 | 0,575 |
| H14, 2025–oct. 2026 | 5 / 5 | 1 / 5 | +1,63 point | −8,34 à +11,60 | 1,000 |
| H20, 2025–oct. 2026 | 5 / 5 | 1 / 5 | +0,94 % avant emprunt | −5,11 à +7,00 | 1,000 |

Sur les cinq annonces récentes, H14 a évité une perte à deux reprises et vendu avant un rebond à trois reprises. Les séances sont les 30 janvier, 23 avril, 24 juillet et 23 octobre 2025, puis le 23 juillet 2026. Une archive ciblée sur Tesla conserve 7 669 dépêches Benzinga et 2 461 titres associés à un seul symbole sur la période. Cinq satisfont tous les critères. Les premières pages de l’API examinées pour 22 mois et les 127 949 adresses des plans de site publics n’ont pas permis de reconstituer le flux multi-émetteurs initial. Alpaca a annoncé le remplacement de Benzinga par Fiscal AI en novembre 2026. Le taux de réussite et la moyenne sur cinq annonces Tesla donnent donc peu d’information sur les autres actions liquides. [Événements H14](remaining/H14/validation_events.csv.gz) · [Événements H20](remaining/H20/validation_events.csv.gz) · [Audit des sources](remaining/H14/source_coverage.json) · [Annonce d’Alpaca](https://forum.alpaca.markets/t/news-feed-changes/20059)

Pour H20, la marge moyenne avant frais d’emprunt est de **94,46 pb par aller-retour** sur ces cinq séances. C’est le coût moyen qui effacerait l’avantage observé. L’inventaire initial des données locales a lu les schémas de 12 462 fichiers Parquet et les en-têtes de 4 604 fichiers CSV ou TSV. Aucune offre n’y associait le titre, la quantité disponible, le taux et un horodatage valable à l’ouverture. Une source publique apporte un repère pour juillet 2026. L’archive du flux IBKR affiche environ 10 millions d’actions Tesla disponibles et un taux annualisé arrondi à 0,4 % aux clôtures des 22 et 23 juillet. En appliquant le taux de la veille sur une journée de 360 jours, l’avantage du 23 juillet serait de +6,354 % sur cette seule opération. La disponibilité à 9 h 30 et la facturation intrajournalière effective restent inconnues pour les cinq ventes. [Inventaire local](remaining/H20/loan_inventory.json) · [Observations de prêt](remaining/H20/daily_loan_context.csv) · [Archive de Tesla](https://curvedtrading.com/stocks/tsla/?src=article) · [Méthode de collecte](https://curvedtrading.com/methodology/borrow-fee/) · [Données de prêt IBKR](https://www.interactivebrokers.com/support/faq/content/determine-whether-there-cost-borrow-104941049)

## Classement mensuel des actions, H17 et H18

Les deux modèles ont appris sur **203 019 observations titre-mois** dont la cible se terminait avant 2022. Ils ont classé 70 193 observations sur les 24 décisions de 2023–2024. Chaque portefeuille achète 50 actions à l’ouverture suivant la décision mensuelle. La référence conserve les 2 959 titres admissibles lors de la première décision. Le moteur applique les frais selon la liquidité et traite les sorties de cote. Le panier initial termine à 13 017 USD, sa variante rééquilibrée tous les mois à 12 718 USD et SPY à 15 814 USD. [Entraînement H17](remaining/H17/training.json) · [Entraînement H18](remaining/H18/training.json)

H17 termine à **14 266 USD**, soit 1 250 USD devant le panier initial. Les variables de cette méthode viennent en partie de résultats déjà lus sur la période. L’écart quotidien avec le panier a une valeur p de 0,431. Le modèle a ensuite été appliqué sans nouvel apprentissage sur les 22 mois de janvier 2025 à octobre 2026. Avec les informations archivées, il termine à **12 012 USD**, contre **12 536** pour les 3 033 titres initiaux, 12 384 pour le panier mensuel et 13 201 pour SPY. L’écart quotidien a une valeur p de 0,755. Dans le scénario pessimiste des sorties de cote, les deux premiers montants sont de 11 869 et 12 499 USD. [Résultats de conception](remaining/H17/summary.json) · [Rejeu récent](remaining/H17/holdout_summary.json) · [Sélections récentes](remaining/H17/holdout_selections.csv)

La série récente de nouvelles couvre les dépêches associées à Tesla et leurs autres symboles nommés. La médiane mensuelle des titres admissibles avec un score de ton est de 6,5 %. Entre 27 et 445 symboles liquides par décision restent sans type établi avant le filtre des 60 séances. Ces deux limites affectent la comparaison avec l’univers de développement. Le premier calcul, avant ajout des pièces datées de fin 2024 et des sorties de cote documentées à proximité de la date finale, donnait 11 978 contre 12 536 USD. La correction porte le modèle à 12 012 et conserve le sens du résultat. [Couverture par décision](remaining/H17/holdout_coverage.csv) · [Sorties de cote](remaining/H17/holdout_exits.csv.gz)

H18 a appris de zéro un transformeur de six couches et **10 654 465 paramètres**, pendant deux époques. Il termine à **11 942 USD**, soit 1 075 USD sous le panier initial. Le critère de passage économique arrête la variante à ce stade. [Résultat H18](remaining/H18/summary.json) · [Portefeuille quotidien](remaining/H18/daily.csv)

## Motifs intrajournaliers, H19

Un réseau de 64 puis 32 neurones lit 30 minutes de prix et de volumes sur SPY, QQQ et DIA. Il a appris sur 66 710 fenêtres de 2018–2021. Sur les **50 308 fenêtres** de 2022–2024, il déclenche **15 013 achats** sur 753 séances. Le portefeuille tombe à **2 870 USD**. Chaque opération perd en moyenne 2,52 pb après frais. Mille tirages aléatoires de mêmes effectifs par ETF, année et minute donnent −2,40 pb en moyenne, avec un intervalle empirique de −2,65 à −2,17 pb. Le réseau est en dessous des deux références annoncées. [Résultat H19](remaining/H19/summary.json) · [Capital par séance](remaining/H19/equity.csv) · [Toutes les prédictions](remaining/H19/windows.csv.gz)

## Persistance des rendements de nuit, H23

Dans la validation du **2 janvier 2025 au 30 octobre 2026**, le portefeuille achète les dix titres choisis à l’enchère de clôture et les revend à l’ouverture suivante. Le témoin conserve les mêmes paniers entre les changements mensuels. Le test statistique compare, entre les 20 % de titres les mieux et les moins bien classés, la différence de rendement entre nuit et jour. Le protocole demande à la fois un avantage économique et un écart de groupes positif et significatif au seuil de 5 %. [Critères de novembre](PROTOCOLE_PORTAGE_NUIT.md) · [Résultat H23](remaining/H23/summary.json)

| Coût par côté pour le portefeuille de nuit | Capital final |
|---|---:|
| 1 pb | 13 326 USD |
| 2 pb | 12 166 USD |
| 5 pb | 9 260 USD |
| Panier conservé, 1 pb | 9 537 USD |

Le contraste des quintiles atteint **+11,85 pb par séance**, p = **0,0804** sur 459 séances. La mesure prudente donne +11,82 pb, p = 0,0812. La comparaison directe des rendements quotidiens du portefeuille et du panier donne p = 0,643. SPY, QQQ et DIA conservés valent respectivement 13 148, 13 620 et 12 481 USD sur l’horloge des enchères. Toutes ces trajectoires sont normalisées à la veille de la première séance. Pour les paniers conservés, le coût de constitution au fixing de la veille précède le premier rendement publié. H23 remplit la condition de capital et reçoit le verdict prévu **`nulle`**, travaux historiques clos. [Journal quotidien](remaining/H23/daily.csv) · [Indices sur les mêmes séances](remaining/H23/index_daily.csv)

La plus forte baisse entre un sommet et un creux de chaque trajectoire atteint 25,0 % pour H23, 39,8 % pour son panier et 18,8 % pour SPY.

![Capital des trois portefeuilles sur la validation de H23, avec la baisse du printemps 2025 en surbrillance.](falling_markets/h23_validation.png)

La collecte par symbole de séance a porté sur 5 442 codes candidats. Les manifestes comptent 2 425 816 barres brutes, autant de barres ajustées et 2 407 095 lignes d’enchères. Le fournisseur refuse quatre identifiants techniques commençant par un chiffre. Les titres sont suivis lors des changements de symbole. Les archives SEC, 45 pièces complémentaires et 21 dépôts ou avis datés établissent les types. Sur les 23 formations qui alimentent le calcul, de novembre 2024 à septembre 2026, chaque symbole liquide observé a un type connu. Le panier de novembre sert à l’achat du 31 décembre pour la première nuit de janvier. La population comprend de 698 à 996 actions ordinaires ou certificats de dépôt liquides par formation, avant le filtre d’historique des scores. Aucun signalement de conflit d’identité n’affecte un symbole sélectionné à compter de la date signalée. Les deux prix d’enchère sont présents pour 98,95 % des nuits-titres prévues. Le reste suit la règle de repli sur la barre. Reporter la correction d’un dividende jusqu’à la première preuve de son montant change zéro place dans les paniers. [Couverture](remaining/H23/coverage.csv) · [Paniers](remaining/H23/baskets.csv) · [Pièces SEC](remaining/H23/supplementary_filings.csv) · [Avis datés](remaining/H23/issuer_releases.csv) · [Dividendes](remaining/H23/dividend_timing.csv) · [Archives de la SEC](https://www.sec.gov/data-research/sec-markets-data/insider-transactions-data-sets)

Cinq titres sélectionnés ont été rachetés en numéraire. Les deux comptes débloquent chaque position à la date de paiement documentée, après le calcul du budget des ordres du soir. Dans le premier calcul, le capital de ces lots restait immobilisé jusqu’à fin octobre, donnant 12 654 USD contre 9 383. L’intégration des cinq paiements porte les chiffres à 13 326 et 9 537 USD. Les vérifications supplémentaires des identités de fin 2024 ont fait évoluer la valeur p des quintiles de 0,0806 à 0,0804. La règle de sélection et les coûts sont ceux du protocole initial. [Cinq opérations et identifiants de source](remaining/H23/settlements.csv) · [Journal des raccords de cotation](remaining/H23/rename_factors.csv)

## Classement quotidien des nuits, H24 et H25

Chaque modèle a appris sur 790 370 observations titre-séance, puis a prédit 469 666 observations en 2022–2024. La règle décide avant la clôture avec les données entièrement formées la veille. Le coût central est de 1 pb par côté. H24 termine à **11 221 USD**, contre **9 661** pour H23 repartie du même capital. Avec les coûts doublés, H24 termine à **9 652** contre **8 318**. Sur les 753 séances, la valeur p de la comparaison quotidienne est de 0,640. H24 passe le critère économique de développement. [Résultat H24](remaining/H24/summary.json) · [Sélections H24](remaining/H24/selections.csv.gz)

L’ajout du volume et du ton des dépêches et des publications de Musk fait descendre H25 à **8 688 USD**, contre **11 221** pour H24 sur les mêmes nuits. À 2 pb par côté, les montants sont de **7 474** et **9 652** USD. La valeur p de l’écart quotidien est de 0,177. La variante sociale s’arrête au critère annoncé. [Résultat H25](remaining/H25/summary.json) · [Sélections H25](remaining/H25/selections.csv.gz)

Le 2 décembre, H24 a choisi dix titres parmi 924 admissibles avec des données arrêtées au 1er décembre. Le panier a été enregistré à 15 h 39 min 50 s, heure de New York, avant l’échéance de 15 h 45. La référence mensuelle, calculée avec les prix du 30 novembre et la liste de titres disponible avant la décision du 2 décembre, a été enregistrée à 15 h 41 min 21 s. Les commits locaux `3198f3f` et `a885771` conservent les deux choix. L’observation utilise les enchères publiques et une simulation comptable en lecture seule. La première sortie se produit le 3 décembre. La dernière ouverture prévue est le **29 janvier 2027**. Une nuit sans sélection à temps est signalée comme manquante. [Sélection H24](remaining/H24/prospective/2026-12-02.json) · [Panier de référence](remaining/H24/prospective/reference-2026-12.json)

Les dix prix d’entrée de H24 du 2 décembre proviennent du fixing officiel. Pour le panier H23, huit prix proviennent du fixing et deux de la barre selon la règle de repli. Sur ce poste, la minuterie utilisateur `stock-market-h24-2027.timer` lance le collecteur à 10 h 30, 12 h 30, 14 h 30 et 16 h 30 de New York les jours ouvrés jusqu’au 29 janvier. Le calendrier de marché décide des séances réellement utilisables. Les sélections ultérieures sont également horodatées dans un dépôt Git local dédié, `data/remaining/prospective_commits`. Le service peut fonctionner lorsque la session graphique est fermée. Il dépend d’un poste en marche et de l’accès aux cotations. Les prix de sortie sont vérifiés après l’ouverture et le bilan signale les décisions ou prix manquants. [Prix d’entrée](remaining/H24/prospective/2026-12-02-entry.csv) · [Collecteur](../observe_remaining_night.py) · [Valorisation](../settle_remaining_night.py)

Au printemps 2025, la stratégie H23 perd 15,8 % pendant la chute de SPY, son panier conservé 25,2 %. Sur l’horloge des ouvertures, H17 perd 21,4 % contre 21,1 % pour son témoin. Aucune des cinq annonces Tesla ne tombe entièrement dans cet épisode. [Étude demandée par Marc](MARCHES_EN_BAISSE.md)

## Vérification et reproduction

Les fichiers de résultats contiennent les dates, les rendements ou les prix d’exécution, les sélections et les témoins. Les empreintes SHA-256 permettent d’identifier la révision des sources et les modèles utilisés. Les recettes d’origine des données SIP, des archives SEC et des opérations sur titres sont dans le cache local. [Empreintes et volumes](remaining/sources.json) · [Contrôles des horodatages et règlements](../../tests/test_remaining_studies.py)

Depuis la racine du dépôt, ces commandes relisent les données préparées et les modèles figés. H19 vérifie également chaque valeur de capital quotidien reproduite.

```bash
venv/bin/python src/registry.py
venv/bin/python reports/verify_remaining_results.py
venv/bin/python reports/run_remaining_bad_news.py
venv/bin/python reports/run_remaining_monthly.py H17 H18
venv/bin/python reports/run_remaining_h17_holdout.py
venv/bin/python reports/run_remaining_patterns.py --verify
venv/bin/python reports/run_remaining_h23.py calculate
venv/bin/python reports/run_falling_market_extensions.py --remaining
```

La préparation de 2025–2026 utilise successivement `prepare_remaining_data.py actions sec`, `prepare_remaining_quantities.py`, `prepare_remaining_universe.py`, `prepare_remaining_monthly_quotes.py` et `prepare_remaining_filings.py`. Le lanceur H23 reconstruit les prix et les enchères avec ses étapes `prepare` et `match`. Pour reproduire les apprentissages, `run_remaining_monthly.py prepare fit` forme H17 et prépare les entrées de H18. `fit_remaining_transformer.py` utilise l’environnement local PyTorch/ROCm. `run_remaining_night_models.py` reproduit H24 et H25. Une reproduction reprend les choix et les périodes enregistrés. Elle n’ajoute aucune preuve statistique au premier test.

## Suivi du 3 décembre 2026

**H24.** La première nuit prospective complète, du 2 au 3 décembre, donne −0,75 % pour H24 et +2,30 % pour H23 à un point de base par côté. Les capitaux simulés atteignent respectivement 9 925,28 et 10 229,98 USD. Les dix lignes de H24 ont une enchère observée aux deux extrémités. Pour le témoin H23, COHR et NET utilisent l'ouverture et la clôture quotidiennes de remplacement. Le panier suivant a été fixé le 3 décembre à 15 h 31 UTC à partir de données allant jusqu'au 2 décembre. Sur cette première nuit isolée, l'écart de capital est descriptif. [Journal prospectif](remaining/H24/prospective/daily.csv) · [Marques par titre](remaining/H24/prospective/2026-12-02-outcome.csv) · [Panier suivant](remaining/H24/prospective/2026-12-03.json)

**H20.** ChartExchange annonce des relevés intrajournaliers du stock empruntable et du taux indicatif chez Interactive Brokers depuis 2016. La présence d'un relevé à chaque ouverture Tesla reste à vérifier. Au 3 décembre, le service de couverture public d'IBorrowDesk date son premier relevé intrajournalier accessible du 17 juillet 2026. Seule l'annonce du 23 juillet 2026 entre dans cette fenêtre. Les séries quotidiennes de ce fournisseur remontent à 2015. L'accès programmable aux observations de ces deux archives nécessite un abonnement. Dans les données du projet, aucune des cinq séances ne dispose d'une quantité et d'un taux documentés à l'ouverture. [Couverture d’IBorrowDesk](https://www.iborrowdesk.com/api/v2/coverage) · [Conditions de son API](https://www.iborrowdesk.com/llms.txt) · [Archive ChartExchange](https://chartexchange.com/products/api/) · [Explication du courtier](https://www.interactivebrokers.com/support/faq/content/104941049)
