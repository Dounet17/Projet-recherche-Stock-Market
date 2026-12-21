# H43 · La règle gagne dans 16 marchés supplémentaires

**Sur 2005–2024, la même règle dépasse le marché et le panier neutre dans les 16 pays étudiés.** Un compte de 10 000 USD partagé une fois à parts égales termine à **62 755 USD** après coûts. Conserver les marchés locaux donne 42 488 USD. Acheter les mêmes trois groupes de titres et laisser leurs poids dériver donne 62 813 USD, soit 58 USD de plus que la règle.

L’écart s’explique surtout par le choix des groupes. Ce test reproduit sur une autre géographie le résultat de [H42](../country_styles/RESULTATS.md). Il utilise le même fournisseur et les mêmes années calendaires pour partie. Les 16 pays sont distincts des 23 pays déjà traités directement par H42. Un agrégat de pays émergents avait été examiné dans [H34](../global_factors/RESULTS.md).

## Ce qui a été fait

Dans chaque pays, placer 50 % sur le tiers des actions avec les meilleures performances des onze mois précédant le dernier mois, 25 % sur le tiers le plus rentable par rapport aux capitaux propres et 25 % sur le tiers le moins cher par rapport aux capitaux propres. Revenir aux proportions de départ chaque mois dans chaque pays. Les poids entre pays évoluent librement.

Les [données de Jensen, Kelly et Pedersen](https://jkpfactors.com/data) forment ces groupes à partir de titres individuels. Le marché local pondère par capitalisation. Le panier neutre investit dans tous les tiers de chaque classement aux mêmes poids de départ entre critères. Les frais modélisés s’élèvent à 0,10 % par achat et par vente de parts et à 1 % ou 0,50 % de renouvellement interne par an selon la poche. Le marché local ne supporte pas cette dernière provision.

Les [définitions de H42](../country_styles/RESULTATS.md) précisent comment le fournisseur mesure la rentabilité et réintègre les microcapitalisations après fixation des seuils. Les groupes peuvent contenir des nombres différents de titres.

## Résultats

| Placement 2005–2024 | Capital final | Par an | Pire perte depuis le sommet | Volatilité annuelle |
|---|---:|---:|---:|---:|
| H43 | 62 755 | 9,62 % | −58,1 % | 18,6 % |
| Marchés locaux | 42 488 | 7,50 % | −58,9 % | 18,4 % |
| Panier neutre | 43 799 | 7,66 % | −59,1 % | 18,6 % |
| Trois poches conservées | 62 813 | 9,62 % | −58,3 % | 18,6 % |

La chute la plus profonde intervient en février 2009, sur les fins de mois. La règle ne protège guère mieux que le marché lors de ce choc. Elle finit devant les trois poches conservées dans 9 pays sur 16 et juste derrière sur le compte international.

| Nouveaux départs à 10 000 USD | H43 | Marchés | Panier neutre | Trois poches conservées | Pays où H43 bat les deux références |
|---|---:|---:|---:|---:|---:|
| 2005–2014 | 34 367 | 28 658 | 29 366 | 34 128 | 15/16 |
| 2015–2024 | 19 587 | 15 713 | 15 299 | 19 652 | 14/16 |
| 2017–2024 | 20 106 | 16 813 | 16 322 | 20 071 | 13/16 |

La marge est faible dans certains pays. À Taïwan, les 69 329 USD obtenus sur vingt ans dépassent de 1 323 USD le marché. Au Brésil, 65 866 USD dépassent de 34 130 USD le marché. Ces montants nationaux représentent chacun un compte de 10 000 USD. Dans le portefeuille d’ensemble, chaque pays ne reçoit que 625 USD au départ.

## Le choix des pays et les coûts changent-ils le verdict ?

**Frais doublés.** Sur vingt ans, H43 atteint 53 621 USD contre 42 404 et 37 599 USD. Si, en plus, on accorde la gratuité complète aux deux passifs, ils atteignent 42 573 et 51 087 USD. Douze pays sur seize restent devant les deux passifs dans cette comparaison sévère, examinée après calcul. [Coûts et autres vérifications](../style_checks/RESULTATS.md)

**Disponibilité des données.** Parmi les 44 marchés candidats avec les quatre familles de séries, 16 couvrent les 240 mois sans interruption. Le [tableau des couvertures](results/coverage.csv) montre les exclusions. À titre de contrôle décidé avant la simulation, retenir les pays couverts pendant les douze mois de 2004 donne 15 marchés, avec la Russie en plus, le Brésil et le Qatar en moins. Les 10 000 USD sont divisés en quinze parts dès le départ.

| Scénario de sortie du marché russe | H43 | Marchés | Panier neutre | Trois poches conservées |
|---|---:|---:|---:|---:|
| Perte totale à la lacune d’août 2022 | 58 721 | 40 736 | 41 715 | 58 772 |
| Dernière valeur de juillet 2022, puis espèces | 63 987 | 42 756 | 44 384 | 63 759 |

Les deux scénarios conservent le même classement face aux deux références principales. La possibilité de récupérer le dernier prix reste inconnue. [MSCI avait déjà annoncé la sortie du marché russe de ses indices émergents en mars 2022](https://ir.msci.com/node/18906). Les séries académiques ne garantissent pas la négociabilité, le rapatriement ou le coût d’accès aux marchés.

## Verdict et limites

L’écart moyen de croissance logarithmique annuelle entre pays vaut +1,94 point face au marché, intervalle individuel à 95 % de +1,12 à +2,71. Face au panier neutre, l’écart est de +1,79 point, intervalle de +0,99 à +2,43. Pour chacun des deux tests à blocs annuels, aucun des 49 999 tirages recentrés n’atteint l’écart observé. La p empirique est donc à son plancher de 0,00002. La p conjointe corrigée pour treize hypothèses est **0,00026**. Les mêmes planchers apparaissent avec des blocs de six et vingt-quatre mois. Il n’existe que vingt années complètes. Ces p portent sur le pays moyen et dépendent du modèle de rééchantillonnage.

**Tous les critères du transfert historique sont remplis.** Les [limites de construction de JKP](../country_styles/PROTOCOLE.md) demeurent. Le tri du fournisseur exige notamment un rendement du mois suivant renseigné et peut écrêter des extrêmes. On ne peut pas déduire de ces résultats la rentabilité d’ordres exécutés avec les seules informations disponibles sur le moment. Les essais sur titres et sur fonds sont distincts des séries utilisées ici.

[Vérification indépendante](VERIFICATION.md) · [Protocole](PROTOCOLE.md) et [audit préalable](AUDIT.md) au commit `87c97ec` · [Sources](sources.json) · [Soldes](results/capital.csv) · [Courbes](results/monthly.csv) · [Tests](results/tests.csv) · [Décision](results/decision.csv) · [Contrôles synthétiques](../../../tests/test_market_transfer.py) · [Lanceur](../../run_market_transfer.py)

Source des portefeuilles, *Global Factor Data* de Jensen, Kelly et Pedersen, sous [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). Calculs dérivés pour la recherche non commerciale.
