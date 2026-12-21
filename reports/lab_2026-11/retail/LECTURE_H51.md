# H51 a-t-elle battu le S&P 500 ?

**Sur 2018–2024, la règle principale de H51 termine avec 16 402,54 $ de plus que le S&P 500 dividendes réinvestis, soit 66,22 % de capital supplémentaire.** Nous avons pu reconstituer les décisions avec les informations disponibles à chaque date. La période avait déjà servi à choisir la méthode. La persistance de l’avantage reste donc à établir.

## Une règle applicable avec les informations du moment

Après la première clôture du mois, nous classons les sept plus grosses positions du fonds SPY, qui suit le S&P 500, selon leur variation de prix sur 126 séances. La liste provient du dernier état publié avant le début du mois. Nous retenons uniquement le premier titre si sa variation est positive et son cours supérieur à sa moyenne sur 200 séances. Sinon, nous visons les espèces. Hors liquidation finale, nous changeons de position uniquement si la cible change. Les ordres portent sur des actions entières.

Le 2 janvier 2018, nous utilisons les [positions de SPY au 30 septembre 2017](https://www.sec.gov/Archives/edgar/data/884394/000119312517355427/d418234dn30d.htm), publiées le 29 novembre. Microsoft arrive en tête avec une hausse de 26,08 %. Le soir même, nous préparons un ordre de 110 actions avec une limite de 90,24 $ par action. Le prix de 86,35 $ intervient seulement à la clôture du 3 janvier, lors de l’exécution simulée. Le [contrôle chronologique](../controle_2026-12-21/temoins/RAPPORT.md) retrouve les 84 choix mensuels et les 54 ordres du compte principal.

## Résultats pour 10 000 $ investis fin 2017

| Placement | Capital fin 2024 | Bénéfice | Rendement annuel composé | Baisse maximale |
|---|---:|---:|---:|---:|
| **H51 principale** | **41 172,18 $** | **31 172,18 $** | **22,41 %** | **−41,41 %** |
| S&P 500, dividendes réinvestis | 24 769,64 $ | 14 769,64 $ | 13,83 % | −33,79 % |
| H51, une séance de retard en plus | 46 408,91 $ | 36 408,91 $ | 24,52 % | −41,73 % |

Les [deux comptes H51](RESULTATS.md) conservent les dividendes en espèces et paient 0,05 % par ordre, sans emprunt et hors fiscalité. Après une vente, nous attendons deux séances avant de préparer l’achat suivant. La baisse maximale mesure la plus forte perte entre un sommet et un creux ultérieur, à partir des soldes quotidiens.

![H51 principale et S&P 500 dividendes réinvestis. Le compte principal termine devant l’indice cinq années sur sept en rendement annuel et le dépasse de 66,2 % en capital final.](FIGURE_H51.svg)

*H51 bat l’indice cinq années sur sept. En 2021, elle gagne 7,79 % et reste derrière les 28,71 % de l’indice. En 2022, elle perd 14,72 % et fait mieux que l’indice, en baisse de 18,11 %. L’étude compare les capitaux finaux.*

## Que vérifient les contrôles ?

**La liste initiale.** La variante H03 à 711 559 $ utilisait [sept sociétés choisies après coup](../rotation_univers/RESULTATS.md). H51 reconstruit sa liste à partir de publications datées. Nvidia en est absente début 2018. Elle y entre en juin 2022, en sort en décembre et [revient en juin 2023](../controle_2026-12-21/VALIDATION.md#le-premier-achat-de-nvidia), mois du premier achat. Cela écarte le recours à une liste fixe de gagnants connus fin 2024. Les archives de prix ont pu faire l’objet de corrections ultérieures.

**Les coûts et les titres dominants.** Avec des frais portés à 0,10 % plus 5 $ par ordre, la règle principale finit à 40 525,43 $. Dans un autre essai, exclure Tesla et Nvidia avant le classement la ramène à 31 016,47 $. Les deux [contrôles séparés](results/accounts.csv) restent devant l’indice. Ils utilisent les mêmes sept années. L’étude compare les capitaux finaux sans égaliser les risques.

**Le choix du titre.** Parmi 10 000 [parcours aléatoires](../controle_2026-12-21/temoins/aleatoires.csv) qui conservent les mois où H51 vise une action et tirent un titre parmi ceux qui passent les deux filtres, 6 255 dépassent l’indice et 1 980 dépassent H51 principale. Ces comptes passent plus d’ordres en médiane. La comparaison ne permet pas d’attribuer toute l’avance au choix du titre le mieux classé.

**Le jour d’exécution.** Le [protocole](PROTOCOLE.md) prévoyait de retarder d’une séance le premier ordre de chaque changement. Cette variante ajoute 5 236,73 $ à la valeur finale. [Trois épisodes de détention](DECALAGE.md) sur 27 en expliquent 5 155,15 $. Le choix de mettre en avant les 46 408,91 $ est postérieur au calcul. Cette variante reste un test de sensibilité. L’acceptation effective de tous les ordres chez [un même courtier](../controle_2026-12-21/reglements/OFFRE.md) aux tarifs simulés reste à documenter.

## Ce que sept années ne permettent pas de trancher

**Aurait-on su choisir cette règle fin 2017 ?** En concevant H51, nous connaissions déjà le succès de [H47](../rotation_publique/RESULTATS.md) sur 2018–2024. Les deux méthodes donnent les mêmes 84 décisions. Sur 1997–2017, H47 finit à 35 851 $ contre 53 525 $ pour l’indice. L’exécution de H47 diffère de celle de H51. Ce résultat invite à la prudence sans constituer un test direct de H51 sur ces années.

Dans un [diagnostic rétrospectif](../controle_2026-12-21/selection/RESULTATS.md), nous rééchantillonnons 49 999 fois les écarts mensuels de rendement logarithmique par blocs de six mois. Pour la règle principale, l’intervalle individuel à 95 % de l’écart moyen annualisé s’étend de −13,44 à +27,96 points logarithmiques. Cet intervalle inclut zéro. Les données restent donc compatibles avec une absence d’avantage moyen, même en examinant H51 seule.

Tester beaucoup de règles sur les mêmes données favorise les bons résultats dus au hasard ([White, 2000](https://onlinelibrary.wiley.com/doi/10.1111/1468-0262.00152)). Après correction des comparaisons multiples, aucun des [528 comptes examinés](../controle_2026-12-21/selection/RESULTATS.md#périmètre-exact) ne franchit le seuil de 5 %. Le constat tient sur les [271 comptes restants si on écarte H03 et H46](../controle_2026-12-21/selection/PLACE_H03_H46.md).

## Conclusion

Notre étude identifie une règle de rotation mensuelle qui, après frais simulés, a dépassé le S&P 500 dividendes réinvestis de 16 402,54 $ pour 10 000 $ investis sur 2018–2024. Les décisions sont reproductibles à partir des informations datées. La baisse maximale du portefeuille a dépassé celle de l’indice. Ces résultats établissent une surperformance historique. Sa persistance reste à vérifier sur une période indépendante, avec la règle et les conditions d’exécution fixées à l’avance.
