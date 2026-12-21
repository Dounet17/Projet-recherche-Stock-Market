# H42 · Les trois critères devancent les marchés dans 18 pays

**Les 18 marchés développés étudiés affichent tous un gain face à deux références passives sur 1991–2024.** Un compte de 10 000 USD partagé entre ces pays arrive à 321 703 USD, contre 147 864 USD en conservant les marchés locaux et 177 757 USD pour le panier neutre. La règle passe les critères historiques fixés avant le calcul. Son capital baisse toutefois de **60,8 %** lors de la crise financière.

Le choix des titres semble plus important que les arbitrages entre les trois groupes. Conserver les trois groupes sélectionnés au départ, en laissant les poids dériver, donne 334 159 USD. Les titres à l’intérieur de chaque groupe continuent à changer. Il s’agit de portefeuilles académiques dont on ne peut pas acheter les parts directement.

## La règle

1. Dans chaque pays, classer les sociétés séparément sur trois critères et garder le tiers supérieur de chaque classement. La [méthode de JKP](https://data.jkpfactors.com/documents/Documentation.pdf#page=8) fixe les seuils hors microcapitalisations puis réintègre ces petites valeurs. Le groupe retenu peut ainsi différer du tiers exact de l’effectif. Une entreprise peut figurer dans plusieurs groupes.
2. Consacrer **50 %** aux actions ayant le plus progressé sur les onze mois précédant le dernier mois, **25 %** à celles qui ont la rentabilité d’exploitation la plus élevée par rapport à leurs capitaux propres et **25 %** aux titres dont les capitaux propres sont les plus élevés par rapport à leur capitalisation boursière.
3. Ramener mensuellement les trois groupes à leurs poids cibles dans chaque pays. La répartition entre pays est égale au départ puis laissée libre. Dans les groupes, le fournisseur pondère les titres par capitalisation en plafonnant les plus grosses.
4. Comparer à l’achat de chaque marché local pondéré par capitalisation et au **panier neutre**, qui achète une fois les trois tiers de chaque classement à parts égales, avec les mêmes poids initiaux entre critères.

Pour la rentabilité, JKP prend le résultat avant intérêts, impôts et amortissements, retire les charges d’intérêts et divise par les capitaux propres ajustés. Voir le [calcul des montants](https://github.com/bkelly-lab/jkp-data/blob/5795c66cb9296da342b1910a8a972808375be196/src/jkp/data/aux_functions.py#L4781-L4801) et la [définition du ratio](https://github.com/bkelly-lab/jkp-data/blob/5795c66cb9296da342b1910a8a972808375be196/src/jkp/data/aux_functions.py#L6172).

La règle reprend les trois poches de [H38](../factor_etfs/RESULTS.md). Elle examine pays par pays le résultat régional de [H34](../global_factors/RESULTS.md). H34 exigeait que les mêmes entreprises combinent prix bas et bonne rentabilité. H42 sépare ces critères. Cette démarche explique pourquoi les deux soldes internationaux ne mesurent pas exactement le même investissement.

## Capital et risque

Les comptes réinvestissent les revenus et paient 0,10 % du montant à chaque achat ou vente de parts. Une provision annuelle de 1 % sur le groupe de performance et de 0,50 % sur les groupes comptables représente le coût de renouvellement des titres. Les marchés ne supportent aucune provision interne. Tout est exprimé en USD, hors fiscalité et conversion personnelle.

| Placement 1991–2024 | Capital final | Par an | Pire perte depuis le sommet | Volatilité annuelle |
|---|---:|---:|---:|---:|
| H42 | 321 703 | 10,75 % | −60,8 % | 17,3 % |
| Marchés locaux | 147 864 | 8,24 % | −60,9 % | 17,4 % |
| Panier neutre | 177 757 | 8,83 % | −61,3 % | 17,3 % |
| Trois poches conservées | 334 159 | 10,87 % | −60,4 % | 17,2 % |

Les quatre creux surviennent en février 2009, sur la base des fins de mois. La croissance annuelle composée de H42 dépasse celle des marchés locaux de 2,50 points. Ce résultat n’est pas une estimation d’alpha après correction des risques de style.

| Nouveaux départs à 10 000 USD | H42 | Marchés | Panier neutre | Trois poches conservées | Pays où H42 dépasse les deux références |
|---|---:|---:|---:|---:|---:|
| 1991–2007 | 139 376 | 81 642 | 87 009 | 138 913 | 18/18 |
| 2008–2024 | 22 206 | 18 056 | 17 393 | 22 330 | 17/18 |
| 2017–2024 | 18 151 | 17 190 | 15 737 | 18 110 | 12/18 |

Sur les huit dernières années, le gain tombe à 961 USD sur les marchés et 41 USD sur les trois groupes conservés. En France, H42 atteint 233 825 USD contre 125 702 sur toute la période, mais 15 034 contre 18 539 sur 2017–2024. Aux États-Unis, hors du test, le même calcul sur 1991–2024 produit 548 591 USD contre 346 785 pour le marché.

## Contrôles et décision

- **Frais.** Doubler tous les coûts laisse 246 623 USD contre 147 569 et 136 332 USD sur la période longue. Les simulations n’observent pas le coût réel de renouvellement des portefeuilles à l’intérieur des terciles.
- **Concentration.** En retirant successivement chaque pays, H42 termine encore avec 2,10 à 2,23 fois le capital des marchés. La comparaison entre gestion mensuelle et simple conservation des trois poches est plus fragile. La conservation gagne dans 11 pays sur 18. Le Danemark explique 98,6 % de son avance internationale de 12 457 USD, qui tombe à 188 USD sans lui.
- **Statistique.** Le test porte sur la moyenne des écarts de croissance logarithmique des pays. Les blocs de douze mois sont tirés simultanément pour tous les pays. Face au marché, l’écart moyen annualisé vaut +2,18 points, intervalle individuel à 95 % de +1,03 à +3,43. Face au panier neutre, il vaut +1,69 point, intervalle de +1,10 à +2,33. La plus grande des deux p vaut 0,0006. Multipliée par les onze hypothèses inscrites à ce stade, elle vaut **0,0066**. Avec des blocs de 24 mois, la même correction donne 0,0462. Ce test ne porte ni sur l’écart de capital en dollars, ni sur l’intérêt de rééquilibrer les trois mêmes poches.
- **Vérification.** La [reconstitution indépendante](VERIFICATION.md) retrouve les 119 soldes et les six valeurs p. Le [protocole](PROTOCOLE.md), le code et l’[audit](AUDIT.md) ont été figés au commit `52e6b5b`. [Trajectoires](results/monthly.csv) · [Soldes](results/capital.csv) · [Exclusions](results/leave_one_out.csv) · [Tests](results/tests.csv) · [Décision](results/decision.csv).

[Comparaison des 34 marchés](../style_checks/RESULTATS.md) · [Autres pays de H43](../market_transfer/RESULTATS.md)

## Ce que le résultat permet d’affirmer

**H42 est une réussite de transfert historique entre séries publiées.** La question a été posée après avoir vu H34 et H38. Les mêmes années et de nombreuses sociétés se retrouvent dans les deux sources. Le choix de 18 historiques continus parmi 22 marchés écarte quatre séries incomplètes, dont les plus longues portions disponibles sont publiées séparément.

Surtout, le [code fournisseur](https://github.com/bkelly-lab/jkp-data/blob/5795c66cb9296da342b1910a8a972808375be196/src/jkp/data/aux_functions.py#L10777-L10837) exige un rendement du mois suivant renseigné et prévoit un écrêtage de valeurs extrêmes sur données contemporaines. La composition des portefeuilles peut donc dépendre de la disponibilité future des prix. La vérification établit la performance des séries fournies. Elle laisse ouverte la possibilité d’obtenir ce rendement avec des ordres en temps réel.

Données [Global Factor Data de Jensen, Kelly et Pedersen](https://jkpfactors.com/data) sous [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/), calculs dérivés pour la recherche. Voir les [92 sources](sources.json), le [moteur](../../../src/country_styles.py), le [lanceur](../../run_country_styles.py) et les [tests](../../../tests/test_country_styles.py).
