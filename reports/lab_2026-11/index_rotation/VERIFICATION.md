# Vérification indépendante des comptes H36 et H37

Le 21 décembre 2026, après l'exécution unique du [protocole](PROTOCOLE.md). Les deux résultats centraux sont reproductibles. **H36 a gagné davantage que QQQ sur l'ensemble des 25 ans grâce à l'avance acquise lors des trois premières années.** En 2000–2002, les deux placements perdaient de l'argent. H36 a mieux préservé le capital. Sa progression cumulée sur la suite du compte est inférieure à celle de QQQ.

## Décomposition du compte initial de 10 000 USD

| Règle ou placement | Solde fin 2002 | Facteur de croissance sur la suite du compte | Solde fin 2024 |
|---|---:|---:|---:|
| H36, filtre sectoriel | 6 265,76 | × 15,55 | 97 409,13 |
| QQQ conservé | 2 549,99 | × 24,79 | 63 209,79 |
| Tendance seule sur QQQ | 7 431,72 | × 12,05 | 89 556,41 |
| H37, rotation | 6 080,36 | × 7,69 | 46 771,58 |
| DIA conservé | 7 538,35 | × 8,40 | 63 345,55 |
| Moitié QQQ, moitié DIA à l'entrée | 5 044,17 | × 12,54 | 63 277,67 |

La colonne centrale divise le solde de la dernière ouverture de 2024 par celui de la dernière ouverture de 2002. Elle conserve les positions en cours sans simuler une nouvelle entrée. Ce découpage demandé après examen des résultats sert à expliquer l'origine de l'écart. Les résultats des [quatre fenêtres annoncées](results/metrics.csv) restent les seules comparaisons de période du protocole.

Fin 2002, H36 vaut 2,46 fois le compte QQQ. Ensuite, le rapport de leurs croissances est de 0,63. La combinaison donne un rapport final de 1,54. Pour retrouver l'écart cumulé de façon additive, les logarithmes des deux rapports donnent +0,8990 puis −0,4665. La protection de 2000–2002 est même plus nette pour la moyenne mobile seule que pour H36. La comparaison H36 contre cette règle simplifiée donne p = 0,4191 sur 25 ans, sans démonstration d'un apport propre des secteurs.

Sur [241 fenêtres glissantes de cinq ans](results/five_years.csv), H36 dépasse QQQ dans 55 cas (22,8 %). H37 dépasse ses trois passifs dans 15 cas (6,2 %). Deux départs consécutifs ont 59 mois en commun. Ces proportions ne mesurent pas une probabilité de réussite future.

## Méthode de contrôle

Depuis la racine, avec les fichiers locaux d'origine, lancer `venv/bin/python -I reports/verify_index_rotation.py`. Le [script de contrôle](../../verify_index_rotation.py) n'importe aucun code de stratégie du laboratoire et ne réécrit aucun fichier. Il vérifie d'abord les empreintes des archives.

- Les lots bruts Alpaca reproduisent à l'identique les 6 792 ouvertures utilisées pour les trois fonds entre 2016 et 2024. Les trois lignes du samedi 20 juillet 2024, hors calendrier de marché, ont bien été exclues.
- Les signaux se recalculent en quantités de parts avec dividendes réinvestis à la clôture. Les opérations du compte se font sur un livre de parts et d'espèces, avec distributions au porteur avant les achats et ventes d'ouverture. Les 44 et 87 lignes des journaux H36 et H37 concordent, y compris première entrée et liquidation. L'écart maximal sur les soldes quotidiens publiés, arrondis à huit décimales, est inférieur à 0,000000006 USD.
- Les 35 séries centrales sur les quatre fenêtres, les frais, le risque et les trajectoires mensuelles concordent, de même que les résultats annuels complets et les 241 départs glissants. Ce contrôle indépendant porte sur le scénario central. Les données Yahoo, les hypothèses de distribution et les conventions d'exécution restent communes avec l'étude.
- Les 21 tests par blocs obtenus en additionnant directement les blocs mensuels recoupent les [comparaisons publiées](results/paired.csv). Les p conjointes de H36 et H37 sont de 0,2802 et 0,7012, puis de 0,5604 et 0,7012 avec Holm sur ces deux hypothèses. Le seuil de 5 % échoue avant même la correction globale.
