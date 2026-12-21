# Attribution des écarts déjà constatés

Cette analyse comptable intervient après H42 et H43. Elle décompose les résultats de la répartition 50/25/25 en contributions sans modifier les poids, simuler une autre stratégie ou choisir un gagnant. On considère les deux périodes entières, le départ en 2017, les années 2018–2024 et le témoin américain. Aucun test de supériorité supplémentaire.

Dans un pays pour un mois donné, on note *m* le multiplicateur de richesse du marché local, *gᵢ* celui du groupe supérieur du classement *i*, *wᵢ* son poids de départ, *dᵢ* le facteur de conservation après provision pour renouvellement interne et *q* la part de la richesse qui reste investie après les frais de rééquilibrage. Le premier mois, *q* vaut un. Tous les rendements ont été remis en rendement total de la même façon que dans [H42](../country_styles/PROTOCOLE.md) et [H43](../market_transfer/PROTOCOLE.md). Le facteur *f* rassemble entrée et liquidation, communes aux deux placements.

Le multiplicateur de la règle est *a = f q Σᵢ wᵢ dᵢ gᵢ*. Celui du marché conservé est *b = f m*. La différence *a − b* est la somme de cinq termes.

- Pour chacun des trois critères, *f wᵢ (gᵢ − m)* exprime l’écart du groupe au marché avant ses frais propres.
- Le renouvellement interne contribue pour *f Σᵢ wᵢ gᵢ (dᵢ − 1)*.
- Les frais de rééquilibrage contribuent pour *f (q − 1) Σᵢ wᵢ dᵢ gᵢ*.

Les frais d’achat au lancement et de vente à la fin multiplient les deux côtés. Le deuxième coût ci-dessus ne mesure que les échanges entre groupes. Dans le tableau de détail, chaque terme de style est aussi partagé entre l’écart du groupe supérieur à la moyenne arithmétique des trois groupes du même classement et l’écart de cette moyenne au marché. Cela isole les différences de pondération, de couverture et de construction qui existent déjà avant de privilégier le groupe supérieur. Il s’agit d’un partage comptable mensuel. Cette moyenne n’est pas le compte neutre conservé dont les poids dérivent.

## Deux unités

Pour retrouver les écarts annuels logarithmiques des tests, multiplier chaque terme par *ln(a/b) ÷ (a − b)*, avec la limite *1/b* en cas d’égalité. La somme donne alors le logarithme du rapport des deux multiplicateurs. Additionner les mois, diviser par le nombre d’années puis faire la moyenne arithmétique des pays.

Pour expliquer le capital final en dollars, partir des deux comptes avant le mois, notés *A* et *B*. La différence après le mois vaut *b (A − B) + A (a − b)*. On fait donc progresser les contributions accumulées jusque-là comme le marché et on ajoute les contributions du mois multipliées par la richesse de la règle en début de mois. La somme finale retrouve la différence en dollars, y compris les intérêts composés. D’autres conventions de répartition des effets de composition sont possibles. La moyenne arithmétique des dollars par pays retrouve le compte international à poids nationaux initialement égaux.

Les trois groupes peuvent contenir les mêmes titres. Aucune contribution ne donne le rendement d’un placement autonome, l’apport causal d’une variable ou une prévision. Le coût interne reste une hypothèse. Les limites de la [source JKP](https://jkpfactors.com/data) et des historiques complets s’appliquent.

[Programme](../../attribute_passive_styles.py) · [Données de Jensen, Kelly et Pedersen sous licence CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/)
