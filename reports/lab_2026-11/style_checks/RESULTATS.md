# Contrôles supplémentaires des deux échantillons internationaux

Ces diagnostics ont été ajoutés après les résultats de [H42](../country_styles/RESULTATS.md) et [H43](../market_transfer/RESULTATS.md). Ils lisent les trajectoires et les scénarios déjà publiés. Ils ne modifient aucune position, aucun verdict ni aucune date de calcul.

![Écarts au marché par pays sur la durée totale et sur 2017–2024](pays.png)

## Cohérence de la source

Pour chaque mois, chaque pays et chacun des trois critères, on soustrait au rendement du tercile haut celui du tercile bas. Les différences doivent reproduire la série du facteur correspondante publiée séparément par [Jensen, Kelly et Pedersen](https://jkpfactors.com/data). Aucun portefeuille du test ne vend à découvert. La soustraction ne sert qu’au contrôle des données.

Les **33 552 rapprochements** concordent exactement, dont 22 032 pour H42 et 11 520 pour H43. Ce contrôle confirme le sens des tris, la date de rapprochement et l’affectation aux pays. Les séries viennent du même producteur. Ce contrôle ne garantit pas la qualité des données sous-jacentes, la disponibilité des titres lors de la sélection, la justesse du taux sans risque ou les prix d’exécution. [Détails](matched.csv) · [Données de contrôle et empreintes](sources.json).

## Si les références ne paient rien

Le cas central modélise les frais d’entrée, de sortie, d’arbitrage et de renouvellement des titres. Les frais gratuits ou doubles figuraient déjà dans les simulations. Le rapprochement ci-dessous rend l’hypothèse asymétrique en faveur du placement passif.

| Pays et dates | Coûts de la règle | Coûts des passifs | Règle | Marchés | Panier neutre | Pays gagnants face aux deux |
|---|---|---|---:|---:|---:|---:|
| 18, 1991–2024 | Centraux | Centraux | 321 703 | 147 864 | 177 757 | 18 |
| | Centraux | Nuls | 321 703 | 148 160 | 232 945 | 18 |
| | Doubles | Nuls | 246 623 | 148 160 | 232 945 | 11 |
| 16, 2005–2024 | Centraux | Centraux | 62 755 | 42 488 | 43 799 | 16 |
| | Centraux | Nuls | 62 755 | 42 573 | 51 087 | 15 |
| | Doubles | Nuls | 53 621 | 42 573 | 51 087 | 12 |

En dollars par compte initial de 10 000 USD. Au scénario le plus exigeant, chaque portefeuille international conserve son avance, mais **23 pays sur 34** la conservent individuellement. En partant du scénario central des deux côtés, une ponction supplémentaire constante de 1,73 % par an sur H42 ou de 1,78 % sur H43 suffit à effacer le gain sur le panier neutre. Ce seuil est calculé par capitalisation du rapport des soldes. Il ne chiffre pas le coût réel de la stratégie. [Scénarios](costs.csv) · [Risques et seuils](risk.csv).

## Vérification par une autre méthode statistique

Le calcul principal tire avec remise des blocs de mois. Ici on reprend les écarts logarithmiques mensuels moyens entre pays. On les additionne en blocs disjoints d’une ou deux années et on énumère toutes les inversions possibles du signe des blocs. Sous une hypothèse de symétrie des sommes autour de zéro et d’indépendance entre blocs, la proportion qui atteint au moins l’écart observé fournit une p unilatérale. Ces hypothèses peuvent échouer en présence de régimes boursiers persistants ou de rendements asymétriques.

| Échantillon et référence | Années positives | Blocs de deux ans positifs | p annuelle ajustée | p sur deux ans ajustée |
|---|---:|---:|---:|---:|
| H42, marché | 25/34 | 13/17 | 0,00247 | 0,00961 |
| H42, panier neutre | 30/34 | 16/17 | 0,000018 | 0,00018 |
| H42, mêmes poches conservées | 11/34 | 7/17 | 1 | 1 |
| H43, marché | 17/20 | 10/10 | 0,00032 | 0,01172 |
| H43, panier neutre | 19/20 | 9/10 | 0,00093 | 0,02344 |
| H43, mêmes poches conservées | 10/20 | 5/10 | 1 | 1 |

La correction de Bonferroni de ce diagnostic porte sur les douze comparaisons du tableau. Les deux approches statistiques vont dans le même sens face aux marchés locaux et au panier neutre. L’avantage du rééquilibrage sur les trois groupes conservés n’est pas établi. Le diagnostic reste rétrospectif et porte sur la moyenne des écarts entre pays. [Écarts et valeurs p](signs.csv) · [Résultats nationaux avec fenêtres récentes](country.csv).

## Reproduire les contrôles

Depuis la racine, `venv/bin/python -I reports/check_style_evidence.py` vérifie les empreintes des fichiers locaux et reconstitue les tableaux. Pour une première collecte des trois fichiers de contrôle, le même script avec `--download` télécharge les séries publiques. Un remplacement des observations historiques par la source est signalé si l’empreinte des données filtrées change. Aucun lancement de stratégie n’est nécessaire.

Source des portefeuilles, *Global Factor Data* de Jensen, Kelly et Pedersen, sous [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). Calculs dérivés pour la recherche non commerciale. [Programme](../../check_style_evidence.py).
