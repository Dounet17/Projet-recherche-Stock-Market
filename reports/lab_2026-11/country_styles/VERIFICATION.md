# H42 · Vérification indépendante après le lancement

21 décembre 2026. **Le calcul est reproduit.** H42 dépasse les deux références prévues dans les 18 pays et satisfait les conditions du [protocole figé](PROTOCOLE.md) au commit `52e6b5b`. La conservation des trois mêmes poches sans rééquilibrage fait encore mieux dans 11 pays et sur le compte international. Cette dernière comparaison était un diagnostic.

## Comparaison des soldes

Les comptes partent chacun de 10 000 USD. Le capital international est réparti en parts égales entre pays au départ uniquement. Chaque sous-période repart du capital initial.

| Période et frais | H42 | Marchés locaux | Panier neutre | Trois poches conservées |
|---|---:|---:|---:|---:|
| 1991–2024, centraux | 321 702,61 | 147 864,15 | 177 756,67 | 334 159,23 |
| 1991–2024, sans frais | 418 743,81 | 148 160,17 | 232 945,14 | 444 470,19 |
| 1991–2024, doubles | 246 622,55 | 147 568,72 | 136 332,10 | 252 317,75 |
| 1991–2007, centraux | 139 375,82 | 81 642,29 | 87 009,07 | 138 913,20 |
| 2008–2024, centraux | 22 205,73 | 18 055,85 | 17 393,02 | 22 329,53 |
| 2017–2024, centraux | 18 151,22 | 17 190,01 | 15 737,27 | 18 109,97 |

Aux frais centraux, les trois poches conservées dépassent elles aussi les deux références dans les 18 pays. Leur avance internationale de **12 456,63 USD** sur H42 dépend fortement du Danemark. L’écart danois de 221 020,52 USD, divisé par 18, contribue à hauteur de 12 278,92 USD, soit 98,6 % de l’écart net. Dans le [calcul prévu sans le Danemark](results/leave_one_out.csv), la conservation atteint 297 074,91 USD et H42 296 886,74 USD. L’écart calculé avant arrondi tombe à 188,16 USD.

## Test statistique

Le test mesure la moyenne des écarts de croissance logarithmique entre les pays. La p corrigée concerne la comparaison de H42 avec les marchés et le panier neutre. Elle ne s’applique ni au solde international en dollars ni à l’écart avec les trois poches conservées.

| Référence | Écart logarithmique annuel moyen × 100 | Intervalle individuel à 95 %, blocs de 12 mois | p à 6 mois | p à 12 mois | p à 24 mois |
|---|---:|---:|---:|---:|---:|
| Marché | 2,1792 | 1,0306 à 3,4341 | 0,00006 | 0,00060 | 0,00420 |
| Panier neutre | 1,6920 | 1,1008 à 2,3259 | 0,00002 | 0,00004 | 0,00006 |

À douze mois, 29 et 1 tirages recentrés sur 49 999 atteignent ou dépassent les écarts observés. Après ajout d’une unité au numérateur et au dénominateur, le maximum vaut 30 / 50 000. La correction pour onze hypothèses donne **0,0066**. Les six probabilités concordent exactement avec les [résultats enregistrés](results/tests.csv).

## Périmètre et méthode de vérification

Le [programme indépendant](../../verify_country_styles.py) ne charge aucun module métier. Il lit les CSV bornés et contrôle les 13 empreintes du lancement. Les 92 698 observations correspondent aux effectifs annoncés par les 92 entrées du manifeste. Aucune clé pays–mois–série n’est dupliquée. Les 408 mois des dix séries sont complets pour les 18 pays et les États-Unis. Les suites auxiliaires complètes vont d’avril 1998 à décembre 2011 pour la Grèce, de septembre 1994 à octobre 2024 pour l’Irlande, de mai 1993 à décembre 2024 pour la Nouvelle-Zélande et de mai 1997 à décembre 2024 pour le Portugal.

Le vérificateur suit les encours en dollars avec 36 chiffres de précision décimale. Il détermine quelles poches sont vendeuses, résout directement le budget après frais et contrôle l’autofinancement chaque mois. L’écart absolu maximal sur les 9 399 lignes mensuelles, les 119 lignes de soldes et les 18 exclusions reste inférieur à 0,000000017 USD. Les tirages statistiques utilisent les indices de mois explicites, communs aux 18 pays, avec la graine 4242.

Le plus petit tercile supérieur contient cinq titres. Le tercile intermédiaire de rentabilité finlandais en octobre 1992 en contient quatre. Les parts conservées restent des portefeuilles que le fournisseur recompose. Les [limites de causalité de JKP](AUDIT.md) et l’approximation du taux sans risque demeurent. Cette vérification confirme la comptabilité des séries fournies sans établir leur disponibilité en temps réel.

```bash
venv/bin/python -I reports/verify_country_styles.py
```
