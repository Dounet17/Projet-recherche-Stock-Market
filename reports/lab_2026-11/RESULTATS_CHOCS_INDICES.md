# Après un choc à la minute sur SPY, QQQ ou DIA

**La continuation n'a pas confirmé son gain et le rebond a échoué dès la conception.** En 2022–2024, acheter après une hausse brutale puis revendre quinze minutes plus tard a ramené 10 000 USD à **9 766 USD**. Il y a eu 37 opérations réparties sur 17 séances. Sur une opération, la perte moyenne après frais atteint 0,191 %. L'incertitude est importante avec si peu de séances actives.

Le protocole H15/H16 avait été figé le 08/11/2026. Conception et validation ont été exécutées le 02/12/2026. Les barres d'une minute sont brutes et limitées à la séance régulière. Un choc est un mouvement d'au moins 8 ou 12 fois l'amplitude habituelle, estimée sur les cinq séances précédentes. Si le choc occupe la barre de 10 h 00 à 10 h 01, la règle peut entrer à 10 h 02. Les ordres confirmatoires sont des achats. Le coût par achat ou vente vaut 1 point de base sur SPY et QQQ et 2 sur DIA. Un point de base (pb) vaut 0,01 %. [Protocole, empreintes et relecture](PROTOCOLE_CHOCS_INDICES.md)

## Choix sur 2018–2021

Les six variantes ont été calculées pour chaque hypothèse. La statistique t rapporte la moyenne des rendements **par séance active** à son erreur standard. Chaque séance active pèse autant, même si plusieurs ETF ont réagi à la même annonce. Le choix porte d'abord sur le plus grand t. La variante choisie doit ensuite avoir un gain moyen **par opération** positif.

| Hypothèse | Seuil | Tenue en min | Opérations | Séances actives | Moyenne nette par opération (pb) | t par séance |
|---|---:|---:|---:|---:|---:|---:|
| Continuation H15 | 8 | 5 | 536 | 159 | −2,25 | −1,91 |
| H15 | 8 | 15 | 463 | 152 | −3,02 | −1,34 |
| H15 | 8 | 30 | 407 | 149 | −1,62 | −0,32 |
| H15 | 12 | 5 | 80 | 35 | +0,56 | +0,05 |
| **H15 retenue** | **12** | **15** | **73** | **34** | **+2,57** | **+0,64** |
| H15 | 12 | 30 | 68 | 32 | +1,52 | +0,46 |
| Rebond H16 | 8 | 5 | 627 | 183 | −4,19 | −2,62 |
| H16 | 8 | 15 | 518 | 179 | −4,71 | −1,81 |
| H16 | 8 | 30 | 473 | 176 | −3,66 | −0,64 |
| **H16 au meilleur t** | **12** | **5** | **129** | **47** | **−0,72** | **+0,41** |
| H16 | 12 | 15 | 119 | 47 | −7,22 | −0,86 |
| H16 | 12 | 30 | 112 | 47 | −5,77 | −0,36 |

Pour le rebond H16, la variante au meilleur t gagne 1,25 pb lorsque chaque séance a le même poids et perd 0,72 pb lorsque chaque opération a le même poids. Le second chiffre ferme l'hypothèse dès la conception, conformément au protocole. Aucune variante H16 n'a été appliquée aux barres de validation. [Sélection figée](index_shocks/design/selection.json) · [Variantes, coûts et versions symétriques](index_shocks/design/variants.csv) · [Détail par ETF, année et heure](index_shocks/design/breakdowns.csv)

## Validation unique de la continuation sur 2022–2024

| Mesure | Résultat H15 |
|---|---:|
| Opérations / séances avec au moins une opération | 37 / 17 |
| Gain moyen net par opération | −19,14 pb |
| Moyenne des 17 moyennes de séance | −17,12 pb |
| Intervalle de confiance à 95 % de cette moyenne, test t à 16 degrés de liberté | −36,47 à +2,23 pb |
| t, p bilatérale, p après Holm | −1,876 / 0,079 / 0,079 |
| Gain moyen à 3 puis 5 pb de frais par côté | −22,43 puis −26,42 pb |
| Achat au plus haut et vente au plus bas des barres, frais ordinaires | −39,24 pb |

Le gain net observé est négatif sur les trois ETF. Le test bilatéral garde zéro dans son intervalle à 95 %. Le registre qualifie la validation de **nulle** et le résultat économique de perte. Holm porte sur la seule H15 qui a passé la règle de conception. Cette correction ne couvre pas toutes les expériences du projet. [Test principal](index_shocks/validation/primary.csv)

| 10 000 USD placés au début de la validation | Capital final | Rendement |
|---|---:|---:|
| Continuation H15, un tiers initial par ETF | 9 766 USD | −2,34 % |
| Liquidités à 0 % | 10 000 USD | 0,00 % |
| SPY conservé | 12 855 USD | +28,55 % |
| QQQ conservé | 13 093 USD | +30,93 % |

Chaque poche reste en liquidités entre ses opérations. Au total, la stratégie a été investie 555 minutes-ETF sur 877 770 minutes-ETF de séance possibles. La comparaison aux liquidités indique ce qu'a coûté le fait d'intervenir. Les indices conservés ont également profité de l'exposition continue et des dividendes. [Courbes de capital quotidiennes](index_shocks/validation/equity.csv)

**Minutes témoins.** Chacun des 1 000 tirages conserve le nombre d'opérations, l'ETF, l'année et la minute exacte de séance. Il remplace chaque signal par une minute sans choc. Le gain moyen net par opération du tirage médian vaut −2,84 pb. Les quantiles 2,5 % et 97,5 % vont de −8,88 à +3,98 pb. Les 1 000 tirages font mieux que les −19,14 pb observés. Cet appariement ne reproduit ni la volatilité d'une annonce ni la simultanéité des réactions des trois ETF. Le test principal reste celui sur les 17 séances. [Tirages placebo](index_shocks/validation/placebo.csv)

**Ventilations secondaires.** SPY a perdu 19,14 pb par opération (14 achats), QQQ 18,76 pb (10) et DIA 19,44 pb (13). Par année, la moyenne est de −9,82 pb en 2022 (20 achats), +3,74 pb en 2023 (6) et −48,56 pb en 2024 (11). Les chocs de 10 h 00 donnent −33,62 pb sur 6 achats, ceux de 14 h 00 −18,07 pb sur 9 achats. Il n'y a pas d'achat à 14 h 30. La version symétrique prenant aussi des positions courtes perd 5,49 pb par opération sur 57 opérations, dont 26 ventes à découvert. [Ventilations](index_shocks/validation/breakdowns.csv) · [Sensibilités](index_shocks/validation/variants.csv)

**Dépêches.** Les 81 chocs bruts au seuil 12, tous signes et ETF confondus, correspondent à 38 minutes distinctes. Les 38 sont à moins de cinq minutes d'au moins une dépêche du corpus Benzinga, quelle qu'en soit la société. La fréquence des publications et l'absence de rattachement thématique limitent cette mesure de proximité. Elle ne permet pas d'attribuer un choc à une nouvelle précise. [Comptages](index_shocks/validation/news.json)

## Contrôles et reproduction

Les empreintes des données et les 12 comptages de chocs du protocole ont été reproduits avant tout calcul de performance. Après le lancement, les 94 lignes de validation (versions acheteuse et symétrique) ont été rapprochées des barres sources par symbole et heure avec un compte en quantités achetées ou vendues. Ce calcul retrouve **9 765,65 USD** pour les trois poches acheteuses. Les huit tests synthétiques et la relecture préalable ont été réalisés par le même auteur. [Opérations de conception](index_shocks/design/trades.csv.gz) · [Opérations de validation](index_shocks/validation/trades.csv.gz)

Le lanceur historique est `reports/run_index_shocks.py`. Les phases `design` et `validation` vérifient le registre, les empreintes et la présence de résultats avant de calculer. Les CSV publiés permettent de vérifier les moyennes et le capital sans rouvrir ni rejouer la validation. Depuis la racine du dépôt, ces commandes testent la mécanique et recalculent les deux grandeurs à partir des 37 opérations acheteuses.

```bash
venv/bin/python tests/test_index_shocks.py
venv/bin/python - <<'PY'
import pandas as pd

trades = pd.read_csv("reports/lab_2026-11/index_shocks/validation/trades.csv.gz")
long = trades[trades.version == "long"]
print("Gain net moyen en pb", 10_000 * long.net.mean())
print("Capital final en USD", (10_000 / 3) * (1 + long.net).groupby(long.symbol).prod().sum())
PY
```
