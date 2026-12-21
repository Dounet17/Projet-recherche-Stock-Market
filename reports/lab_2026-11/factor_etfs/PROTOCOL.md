# H38 · Peut-on transposer H34 à des fonds cotés ?

Protocole du 21 décembre 2026 avant le premier calcul de portefeuille H38. L’idée vient des [résultats déjà vus de H34](../global_factors/RESULTS.md). La règle de départ associait des gagnants récents à des sociétés rentables et peu chères. Elle avait dépassé ses deux témoins sur 1991–2024, puis pris du retard sur les deux marchés, américain et développé hors États-Unis, sur 2018–2024.

**Question de mise en œuvre.** Sur 2018–2024, remettre chaque mois un mélange de trois fonds proches de ces styles à ses poids initiaux produit-il plus d’argent que conserver ces mêmes fonds, et plus que conserver les grandes références régionales ? Une seule combinaison, sans réglage. Ce contrôle descriptif est distinct des [six hypothèses initiales](../PROTOCOLE_COMPARAISON_PASSIVE.md). Ses données ont déjà servi au laboratoire et il ne peut pas promouvoir H34.

## Six fonds de styles et quatre indices achetables

Un ETF est un fonds coté, achetable sous un symbole en Bourse. Les dates de lancement permettent de fixer la première année civile complète commune, 2018. Comptes en USD du 2 janvier 2018 au 31 décembre 2024, frais compris pour chaque achat et vente. Les références et les dates figurent sur les pages des émetteurs et dans la [liste iShares](https://www.ishares.com/us/literature/brochure/ishares-product-list-en-us.pdf).

| Fonction | États-Unis | Pays développés hors États-Unis |
|---|---|---|
| 50 % sur la hausse récente, ou momentum | [MTUM](https://www.ishares.com/us/products/251614/ishares-msci-usa-momentum-factor-etf), 16/04/2013 | [IMTM](https://www.ishares.com/us/products/271538/ishares-msci-intl-momentum-factor-etf), 13/01/2015 |
| 25 % sur la qualité | [QUAL](https://www.ishares.com/us/products/256101/ishares-msci-usa-quality-factor-etf), 16/07/2013 | [IQLT](https://www.ishares.com/us/products/271540/ishares-msci-intl-quality-factor-etf), 13/01/2015 |
| 25 % sur les prix bas par rapport aux comptes | [VLUE](https://www.ishares.com/us/products/251616/ishares-msci-usa-value-factor-etf), 16/04/2013 | [IVLU](https://www.ishares.com/us/products/275382/ishares-msci-intl-value-factor-etf), 16/06/2015 |
| Référence large | [ITOT](https://www.ishares.com/us/products/239724/), 20/01/2004, marché total américain | [IDEV](https://www.ishares.com/us/products/286762/fund), 21/03/2017, MSCI World ex USA IMI |
| Autre référence courante | [SPY](https://www.ssga.com/us/en/individual/etfs/state-street-spdr-sp-500-etf-trust-spy), 22/01/1993, S&P 500 | [IEFA](https://www.ishares.com/us/products/244049/ishares-core-msci-eafe-etf), 18/10/2012, MSCI EAFE IMI hors États-Unis et Canada |

Pour chaque région, **trois témoins**. Le premier achète exactement les trois mêmes fonds, aux mêmes poids de départ 50/25/25, puis garde leurs parts. Les deux autres achètent et gardent chacun un seul indice. IDEV est géographiquement plus proche des fonds de styles, IEFA exclut le Canada. Les trois fonds internationaux visent les marchés développés non américains. La comparaison en USD garde le risque de change de leurs actions étrangères.

**Écarts à H34.** Deux fonds séparés de qualité et de prix bas ne sélectionnent pas nécessairement les mêmes sociétés. La qualité inclut la stabilité des résultats et l’endettement. Le [fonds de valeur américain](https://www.ishares.com/us/literature/summary-prospectus/sp-ishares-edge-msci-usa-value-factor-etf-7-31.pdf) combine plusieurs multiples. Les indices momentum pondèrent aussi le risque et n’assurent pas le partage 50/50 entre petites et grandes valeurs de H34. [MTUM a changé d’indice le 23 novembre 2020](https://www.ishares.com/us/literature/product-brief/smart-beta-style-box-mtum-en-us.pdf). Le prix des fonds inclut leurs frais internes. Les produits encore disponibles aujourd’hui ont été choisis rétrospectivement.

## Contrôles de données et choix de l’horaire

Aucune performance n’a été consultée pour choisir les dates et les prix d’exécution. Le [manifeste](sources.json) détaille les comptages et les empreintes des fichiers préparés.

1. Le calendrier américain indépendant de French comporte 1 761 séances, 84 premiers jours mensuels et une liquidation distincte. Les dix ETF ont chacun 1 761 clôtures brutes en dollars dans le jeu nettoyé du projet. Aucune clôture suspecte ni opération de quantité sur la période. Les clôtures servent uniquement à la valorisation et au calcul des poids du lendemain.
2. Les premiers contrôles d’enchères Alpaca ont mis en évidence 47 ouvertures manquantes sur les 840 couples fonds–premier jour du mois, dont 19 sur IMTM. Un premier essai de couverture de 10 h à 10 h 30 a laissé 22 couples sans barre minute éligible sur les 850 fenêtres, liquidation comprise. Ce constat de volume conduit à élargir pour tous les fonds l’intervalle à **10 h–12 h 30 à New York**, borne de droite exclue. Les demi-séances sont compatibles avec cette plage.
3. Les 91 696 barres minute consolidées SIP brutes d’Alpaca couvrent les 850 fenêtres complètes. Pour permettre de financer les achats par les ventes effectuées plus tôt, le mois ordinaire sépare 10 h–11 h 15 pour les ventes et 11 h 15–12 h 30 pour les achats. Quatre premières et cinq secondes demi-fenêtres n’ont aucune barre minute éligible dans les données. Un ordre sans volume ne s’exécute pas. La première entrée et la liquidation utilisent chacune la fenêtre complète. Le prix simulé par fonds et par intervalle est la moyenne des prix moyens des minutes pondérée par leurs volumes (VWAP). Il représente une approximation d’exécution, sans garantie d’obtenir ce prix ni de pouvoir négocier toute la quantité.
4. Les distributions des neuf ETF iShares sont rapprochées par date des archives Alpaca. Deux composantes d’IMTM du 13 décembre 2021 sont additionnées. [MTUM](https://www.ishares.com/us/literature/tax-information/form-8937-ishares-msci-usa-momentum-factor-etf-11-4-2026.pdf) et [QUAL](https://www.ishares.com/us/literature/tax-information/form-8937-ishares-msci-usa-quality-factor-etf-11-4-2026.pdf) ont divisé la valeur unitaire par quatre en novembre 2026. Pour retrouver les unités historiques, les anciens montants publiés aujourd’hui par iShares doivent donc être multipliés par quatre. L’écart maximal avec Alpaca vaut alors 0,000002 USD par part. Retenir les montants bruts d’époque d’Alpaca et les dates de paiement d’iShares. Pour SPY, les [28 distributions de State Street](https://www.ssga.com/us/en/individual/resources/documents/etf-dividend-distributions) concordent avec les dates de Yahoo et les montants à moins de 0,005 USD par part. Les 28 montants officiels sont retenus. Aucune observation de marché après 2024 ne sert aux calculs.

## Exécutions et trésorerie

- Chaque compte commence avec 10 000 USD. Un ordre sur parts fractionnaires constitue l’hypothèse centrale. Les sommes non investies restent en espèces à 0 %. Aucun emprunt, aucune vente à découvert, aucun impôt ni change de l’investisseur.
- Le premier jour, un budget en espèces par fonds est fixé avant la fenêtre, coûts compris. Lors des arbitrages suivants de H38, estimer la valeur des positions à la clôture de la veille. Ajouter les espèces utilisables, puis calculer pour chaque titre l’écart en dollars à la cible. Vendre les quantités excédentaires, calculées en divisant l’excès estimé par la clôture connue de la veille, dans la limite des parts détenues. Après les ventes, répartir les espèces réellement disponibles en proportion des déficits positifs initialement calculés. Ce calcul ne cible pas exactement les poids si le marché bouge entre la veille et les ordres. Un achat exprime un budget frais compris. La vente précède la décision de financement des achats. Le réemploi intrajournalier des recettes de vente est supposé possible.
- Le jour du détachement, les parts détenues avant la séance créent une créance non disponible. L’argent devient utilisable à la première séance **strictement après** le paiement. Le panier conservé et les références réinvestissent chaque somme reçue dans le seul fonds qui l’a distribuée, au premier créneau mensuel d’achat suivant sa disponibilité. H38 réunit les espèces lors du prochain rééquilibrage. Aucun fonds ne peut avancer des montants à payer ultérieurement. Une créance non versée à la fin est comptée à sa valeur nominale et publiée séparément des espèces. C’est notamment le cas du dernier détachement de SPY.
- Les achats et les ventes supportent chacun 10 points de base du montant échangé, soit 0,10 %. À chaque créneau, l’achat ou la vente ne peut dépasser 10 % du volume de ce fonds dans cet intervalle. Si une vente ne passe pas, les parts demeurent en portefeuille. Si un achat ne passe pas, les espèces restent disponibles. Les cibles sont recalculées au prochain mois. L’ordre de liquidation est lui aussi plafonné. D’éventuelles quantités bloquées sont marquées au dernier cours avec décompte séparé et rendent impossible le verdict encourageant.
- Scénarios de sensibilité, distincts et sans recherche du meilleur résultat. Supprimer les coûts externes, doubler ces coûts à 20 points de base, ramener la participation à 1 % avec frais centraux, ou n’autoriser que des parts entières avec frais centraux. Dans ce dernier scénario on arrondit les quantités vers le bas et les reliquats sont gardés en espèces. Les coûts internes déjà reflétés par les prix des fonds restent inclus.

## Décision de transfert

Calculer le capital terminal, les créances, la valeur non liquidée, la perte maximale depuis un sommet de clôture, la croissance annualisée sur sept ans, le ratio de Sharpe sur rendements mensuels excédant le taux à un mois des États-Unis, les frais, le nombre d’ordres manqués ou limités et la plus forte participation. Diffuser les trajectoires, ordres centraux et rendements calendaires. Le dernier jour est valorisé après liquidation.

Le test compare les rendements logarithmiques mensuels nets du candidat à ceux de chaque témoin sur les 84 mêmes mois. Rééchantillonner les écarts par blocs circulaires de six mois, avec tirage commun des dates, 49 999 répétitions et graine 3839. Tests unilatéraux de supériorité recentrés sous moyenne nulle, avec correction d’une unité, intervalles à 95 % par percentiles et sensibilités à trois et douze mois. La p conjointe est la plus grande des six p individuelles à six mois.

- Classer H38 en **échec** si à frais centraux un des six témoins atteint ou dépasse son portefeuille régional actif.
- Un transfert serait **encourageant** si l’avance est maintenue sur les six témoins aux frais centraux et doubles avec liquidation intégrale de tous les titres dans les deux scénarios et si la p conjointe à frais centraux est inférieure à 0,025 (correction de Bonferroni pour H38 et H39).
- Dans les autres cas, classer le résultat **non concluant**. Même une issue encourageante ne valide pas H34. La période déjà étudiée et les sept années disponibles imposent de garder cette mesure descriptive. Un test prospectif resterait nécessaire.

## Exécution

La collecte utilise les seules requêtes historiques de données, sans ordre envoyé au courtier. Chaque fichier présent est réutilisé. La préparation vérifie les empreintes de la photographie au second passage. Les tests emploient exclusivement des données artificielles. Le lancement réel exige une revue adverse puis `registry.require("H38")` et un répertoire de résultats inédit.

```bash
venv/bin/python -I reports/download_factor_etfs.py
venv/bin/python -I reports/prepare_factor_etfs.py
venv/bin/python -I tests/test_factor_etfs.py
OPENBLAS_NUM_THREADS=1 venv/bin/python -I reports/run_factor_etfs.py
```
