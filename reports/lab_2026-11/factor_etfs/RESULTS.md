# H38 · Rééquilibrer trois ETF change peu le résultat

**Échec sur 2018–2024.** Aux États-Unis, rééquilibrer les trois fonds chaque mois laisse 29 USD de moins que les conserver et 2 957 USD de moins que le marché total américain pour 10 000 USD engagés. Dans les autres pays développés, le rééquilibrage ajoute 67 USD. Sur les 874 USD d’avance face à l’indice large de cette région, **807 USD étaient déjà acquis en conservant simplement les trois fonds**.

L’expérience teste une mise en œuvre de [H34](../global_factors/RESULTS.md) au moyen de fonds cotés. Leurs cours sont historiques, les ordres sont simulés. Le test porte sur sept années déjà explorées. Il ne valide ni H34 ni une stratégie pour les années suivantes.

## Les placements comparés

Chaque compte part de 10 000 USD le 2 janvier 2018 et revend ses parts le 31 décembre 2024. Le [protocole](PROTOCOL.md) précise les fonds, leurs indices, les dates de lancement et les hypothèses d’exécution.

- **H38** place 50 % sur les actions en hausse récente, 25 % sur la qualité et 25 % sur les titres peu chers au regard des comptes. Les fonds sont MTUM, QUAL et VLUE aux États-Unis, IMTM, IQLT et IVLU ailleurs. Chaque premier jour de Bourse du mois, H38 regroupe les liquidités et tente de ramener chaque part à son poids initial.
- **Le panier conservé** achète exactement les mêmes ETF aux mêmes poids de départ. Il conserve les parts et réinvestit chaque distribution dans le fonds qui l’a versée. Les poids évoluent librement. L’écart à H38 mesure conjointement l’effet des arbitrages et de la mise en commun des revenus.
- **Les indices** sont achetés via des fonds. ITOT couvre le marché américain et SPY le S&P 500. IDEV vise les pays développés hors États-Unis. IEFA exclut aussi le Canada. Les revenus disponibles des quatre témoins indiciels sont réinvestis au premier créneau mensuel suivant.

## Capital net et risques

Le compte central autorise les fractions de parts et prélève 0,10 % du montant de chaque achat et vente. Les cours incorporent déjà les frais internes des fonds. La perte maximale est la chute depuis le plus haut capital atteint en fin de séance. La volatilité et le ratio de Sharpe sont annualisés à partir des 84 rendements mensuels. Le Sharpe mesure le rendement au-dessus du taux américain à un mois par unité de risque.

| Région | Compte | Capital net (USD) | Croissance annuelle | Perte maximale | Volatilité | Sharpe | Frais externes (USD) |
|---|---|---:|---:|---:|---:|---:|---:|
| États-Unis | H38 | 20 572,37 | 10,85 % | −35,3 % | 17,4 % | 0,55 | 46,85 |
| | Panier conservé | 20 601,32 | 10,88 % | −35,1 % | 17,4 % | 0,55 | 31,98 |
| | ITOT | 23 528,90 | 13,00 % | −35,0 % | 17,6 % | 0,66 | 35,03 |
| | SPY | 24 438,30 | 13,62 % | −33,8 % | 17,1 % | 0,70 | 35,96 |
| Développés hors États-Unis | H38 | 14 358,06 | 5,30 % | −31,6 % | 15,7 % | 0,26 | 33,77 |
| | Panier conservé | 14 291,37 | 5,23 % | −31,5 % | 15,7 % | 0,26 | 26,16 |
| | IDEV | 13 484,53 | 4,36 % | −34,8 % | 16,8 % | 0,20 | 25,39 |
| | IEFA | 13 099,83 | 3,93 % | −34,8 % | 16,8 % | 0,18 | 25,04 |

Toutes les positions sont liquidées. SPY laisse 24 356,81 USD en espèces et 81,49 USD de dividendes acquis, encore à recevoir. Tous les autres comptes centraux se terminent entièrement en espèces. Les espèces non investies rapportent 0 %. Les montants excluent la fiscalité et les frais de change personnels.

![Écart en dollars entre le compte H38 et ses témoins. Le retard américain atteint 3 866 USD face au S&P 500, contre 29 USD face aux mêmes fonds conservés.](performance.png)

Les [rendements calendaires](results/annual.csv) aident à lire les courbes. En 2023 aux États-Unis, H38 progresse de 15,65 % et le panier conservé de 15,86 %, loin des 26,10 % d’ITOT. En 2024 hors États-Unis, H38 gagne 8,32 % et le panier conservé 8,20 %, contre 4,67 % pour IDEV.

## Influence des coûts et des quantités

Chaque case donne le capital final de H38 **moins** celui du témoin en USD. Une valeur négative indique un retard. Chaque scénario modifie une seule hypothèse pour tous les comptes.

| Hypothèse | Panier USA | ITOT | SPY | Panier hors USA | IDEV | IEFA |
|---|---:|---:|---:|---:|---:|---:|
| Frais de 0,10 % | −28,95 | −2 956,54 | −3 865,93 | +66,70 | +873,54 | +1 258,23 |
| Frais externes nuls | −7,59 | −2 941,47 | −3 852,68 | +76,29 | +884,74 | +1 270,20 |
| Frais de 0,20 % | −50,16 | −2 971,47 | −3 879,04 | +57,17 | +862,39 | +1 246,34 |
| Plafond de 1 % du volume | −28,95 | −2 956,54 | −3 865,93 | +69,48 | +611,61 | +996,31 |
| Parts entières | +63,79 | −3 063,04 | −3 724,23 | +53,55 | +848,34 | +1 241,59 |

Même sans frais externes, H38 reste derrière ses trois témoins américains. En parts entières, le faible écart face au panier américain s’inverse. Les reliquats en espèces pèsent sur les petits comptes et les petits ordres de réinvestissement. Le sens de la comparaison aux quatre indices résiste aux cinq scénarios.

**Volume disponible.** Au plafond central de 10 %, H38 exécute 255 ordres aux États-Unis et 250 hors États-Unis, contre 88 et 47 pour les paniers conservés. Hors États-Unis, quatre achats et une vente de H38 restent sans exécution faute de barre minute éligible. Aucun ordre central n’atteint le plafond. La plus forte participation de H38 vaut 0,063 % du volume du créneau aux États-Unis et 2,685 % hors États-Unis, puis respectivement 0,038 % et 0,280 % à la liquidation. Le maximum à la liquidation parmi les huit comptes centraux est de 0,288 %. Le plafond plus strict de 1 % limite l’achat initial d’IMTM pour les deux paniers et réduit leur capital final d’environ 260 USD chacun.

Les prix simulés sont des moyennes pondérées par les volumes à la minute. Pour les arbitrages, les ventes interviennent entre 10 h et 11 h 15 à New York et les achats entre 11 h 15 et 12 h 30. L’obtention de ces prix et le réemploi immédiat des ventes restent des hypothèses. [Alpaca](https://docs.alpaca.markets/us/docs/market-data-faq) explique pourquoi le volume d’une barre peut différer de celui qui entre dans son prix moyen. Les montants simulés ne permettent pas de conclure à la faisabilité pour de plus gros comptes.

## Incertitude et décision

Les [tests](results/tests.csv) rééchantillonnent les écarts de croissance logarithmique par blocs de six mois, avec 49 999 tirages. Le tableau donne l’écart annualisé en points, son intervalle à 95 % et la probabilité unilatérale associée au test de supériorité. L’écart logarithmique diffère de la soustraction des taux composés du premier tableau.

| H38 face au témoin | Écart annuel | Intervalle à 95 % | p |
|---|---:|---:|---:|
| Panier USA | −0,02 | −0,45 à +0,45 | 0,52036 |
| ITOT | −1,92 | −4,55 à +0,52 | 0,92914 |
| SPY | −2,46 | −5,56 à +0,41 | 0,94224 |
| Panier hors USA | +0,07 | −0,23 à +0,35 | 0,32308 |
| IDEV | +0,90 | −0,94 à +2,95 | 0,17988 |
| IEFA | +1,31 | −0,56 à +3,31 | 0,09366 |

La [règle de décision](results/results.csv) exigeait une avance sur les six témoins aux frais centraux et doubles avec liquidation intégrale. Le retard américain suffit à classer H38 en échec. La plus grande des six valeurs p vaut **0,94224**, au-dessus du seuil fixé à 0,025 pour les deux contre-épreuves H38 et H39. La p corrigée par Bonferroni vaut 1. Les blocs de trois et douze mois donnent 0,93806 et 0,97740 avant correction.

**Portée du résultat.** H34 privilégiait des entreprises à la fois rentables et peu chères et réservait autant de poids aux petites qu’aux grandes valeurs. Les ETF séparent qualité et valeur, leurs titres peuvent différer et leurs pondérations ne reproduisent pas cette répartition par taille. [MTUM a changé d’indice en 2020](https://www.ishares.com/us/literature/product-brief/smart-beta-style-box-mtum-en-us.pdf). Le choix rétrospectif de fonds encore disponibles et les sept années communes limitent toute généralisation. La mise en œuvre testée ne fournit aucune raison solide de multiplier les arbitrages mensuels.

## Traçabilité

Le [protocole](PROTOCOL.md) et le code ont été gelés au commit `5d0f9a9`. La [revue indépendante](AUDIT.md) et les 16 tests synthétiques précèdent le [lancement unique](results/launch.json) du 21 décembre 2026. Aucune séance postérieure à 2024 n’entre dans les simulations. Aucun ordre réel n’a été envoyé.

Après calcul, les huit trajectoires centrales ont été reconstituées à partir des ordres archivés, des clôtures et des distributions acquises. L’écart maximal aux capitaux mensuels publiés est inférieur à 0,000001 USD. Les contrôles confirment les soldes, les créances, la liquidation, les rendements annuels et les mesures de risque.

- [Sources et empreintes des données](sources.json), [ordres centraux](results/orders.csv), [capitaux mensuels](results/monthly.csv), [40 comptes et scénarios](results/performance.csv).
- [Simulation](../../../src/factor_etfs.py), [lanceur](../../run_factor_etfs.py), [tests synthétiques](../../../tests/test_factor_etfs.py).
- Pour retrouver la figure depuis les résultats enregistrés, exécuter `venv/bin/python -I reports/plot_factor_etfs.py`.
