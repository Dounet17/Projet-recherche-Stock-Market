# H56 · Apprendre quand changer d’action améliore-t-il H51 ?

**H56 ne fait pas mieux que H51 centrale.** La régression Ridge finit derrière H51 de 10 774,73 USD en 2018–2024 et de 2 063,69 USD de janvier 2025 à novembre 2026. Elle bat le S&P 500 sur la première période, puis perd 9,45 % pendant que l’indice gagne 27,79 %. **Le critère fixé avant mesure échoue.**

[Synthèse graphique en une page](H56.pdf) · [Comparaison interactive](../../../web/index.html#H56) · [Protocole](PROTOCOLE.md) · [Soldes](results/accounts.csv) · [Décisions](results/decisions.csv) · [Contrôles](RELECTURE.md)

## 10 000 USD au départ de chaque période

Montants finaux en dollars, capital de départ inclus. Chaque colonne recommence avec 10 000 USD. Les deux colonnes n’ont pas la même durée et ne se cumulent pas.

| Placement | 2018–2024 · 84 mois | Janv. 2025 – nov. 2026 · 23 mois |
|---|---:|---:|
| **H56 · choix appris** | **30 397,45** | **9 055,14** |
| H51 centrale | 41 172,18 | 11 118,83 |
| Conserver le titre encore admissible | 47 023,73 | 9 055,14 |
| S&P 500 Total Return | 24 769,64 | 12 779,40 |
| SPY acheté et conservé en parts entières | 22 506,50 | 12 450,84 |

Les gains nets de H56 sont de **20 397,45 USD**, puis une **perte de 944,86 USD**. Face au S&P 500, ses écarts finaux sont de **+5 627,81 USD**, puis **−3 724,26 USD**. L’indice réinvestit ses dividendes. Les quatre portefeuilles simulés paient 0,05 % par côté, détiennent des actions entières, attendent après une vente et conservent les distributions hors du budget d’achat. Les montants excluent la fiscalité et le change. La référence H51 est le compte central.

**Et la version à 46 408,91 USD ?** La [variante de H51 décalée d’une séance](../retail/DECALAGE.md) atteint ce capital en 2018–2024. Après déduction des 10 000 USD de départ, son bénéfice est de 36 408,91 USD. H56 finit 16 011,46 USD derrière cette variante. Sur les [23 mois suivants](../retail/extension_2026-12-21/decalage/RESULTATS.md), elle termine 46,15 USD devant la variante décalée, à 9 055,14 USD contre 9 008,99 USD. Les deux perdent de l’argent. Cette comparaison complémentaire issue des archives ne change pas le critère annoncé.

| Perte maximale depuis un sommet | 2018–2024 | Janv. 2025 – nov. 2026 |
|---|---:|---:|
| H56 | −38,93 % | −32,44 % |
| H51 | −41,41 % | −24,21 % |
| Conservation systématique | −29,84 % | −32,44 % |
| S&P 500 Total Return | −33,79 % | −18,75 % |
| SPY | −31,30 % | −17,77 % |

## Qu’a réellement appris le modèle ?

Chaque mois, H51 repère la meilleure progression sur six mois parmi les sept principales lignes du dernier portefeuille public de SPY. Pour investir, il faut que ce titre soit en hausse sur six mois et que son cours dépasse sa moyenne sur 200 séances. Sinon, les deux stratégies reviennent en espèces. Quand H51 veut changer d’action et que l’action détenue figure toujours parmi les sept et passe ces deux filtres, H56 estime le gain relatif du changement après frais et attente avant rachat. Si le gain prévu est négatif, elle garde son action. Dans les autres cas, elle suit H51. Le modèle reçoit les écarts de rang de progression sur 126 et 21 séances et de volatilité sur 63 séances. Aucun nom d’entreprise n’entre dans les variables.

Les [quatre coefficients](results/models.json) sont estimés sur 1997–2017, avec 719 comparaisons réparties sur **204 mois**. Chaque mois a le même poids, quel que soit le nombre d’actions comparées. Le dernier rendement utilisé pour apprendre se termine le 4 décembre 2017. Les coefficients restent fixes de 2018 à novembre 2026. La plus forte pondération en valeur absolue porte sur le rang à 21 séances, avec un signe négatif. À autres rangs égaux, une forte hausse récente du nouveau premier décourage le changement.

**En 2018–2024**, le portefeuille H56 rencontre 42 choix entre deux actions. Il garde sa position 32 fois et suit le nouveau premier 10 fois. Il passe 38 ordres contre 54 chez H51. Ses commissions, de 245,89 USD contre 529,78 USD, diminuent de 283,89 USD. Ces économies ne compensent pas les positions moins favorables. Deux exemples illustrent le résultat.

- **Juin 2023.** H51 achète Nvidia le 7 juin à 374,75 USD. H56 conserve Microsoft et attend le 6 octobre pour acheter Nvidia à 457,62 USD, en cours de l’époque. Sur sept ans, les périodes investies sur Nvidia contribuent à hauteur de 7 420,75 USD à l'avance de H56 face à l'indice, contre 12 283,71 USD pour H51. La différence de 4 862,96 USD englobe toutes les positions Nvidia et leurs tailles respectives.
- **Fin 2023**, H56 vaut encore 15 157,29 USD contre 19 812,60 USD pour l’indice. En 2024, H56 gagne 100,55 % et l’indice 25,02 %. Ce retournement suffit à faire passer H56 devant l'indice à la fin de la fenêtre. Il ne suffit pas à rattraper H51. [Détail annuel](analysis/annual.csv)

**En 2025–2026**, le modèle choisit de conserver le titre **neuf fois sur neuf** quand il peut arbitrer. Ses dix ordres et tous ses soldes sont identiques à ceux de la règle de conservation sans apprentissage. Les changements restants sont imposés par les conditions d’éligibilité.

Le 1er avril 2025, les deux comptes détiennent Meta. Le modèle estime défavorable son remplacement par Berkshire Hathaway B. H51 vend le 2 avril et rachète le 7. H56 conserve Meta jusqu’en mai. Partant tous deux de 9 579,29 USD fin mars, H51 termine avril à 10 455,70 USD et H56 à 9 168,89 USD. **L’écart atteint 1 286,81 USD en un mois.** Le calendrier de vente expose aussi les comptes à des phases de marché différentes pendant le règlement. L’[attribution par titre et poste](analysis/contributions.csv) décompose les écarts observés à l’échéance. Elle ne permet pas de prédire l’effet d’une modification isolée.

## Hausse et baisse avec les mêmes coefficients

Rendement moyen d’un mois en pourcentage, classé après coup selon le signe de l’indice. Ce classement sert à décrire le comportement et n’intervient jamais dans le choix d’un titre.

| Période et sens du marché | Mois | H56 | H51 | S&P 500 TR |
|---|---:|---:|---:|---:|
| 2018–2024 en hausse | 56 | +5,02 | +5,37 | +4,06 |
| 2018–2024 en baisse | 28 | −5,03 | −4,57 | −4,50 |
| Janv. 2025 – nov. 2026 en hausse | 13 | +2,48 | +4,16 | +3,44 |
| Janv. 2025 – nov. 2026 en baisse | 10 | −3,57 | −3,42 | −1,86 |

Sur les deux fenêtres, H56 capte moins de hausse que H51 et perd davantage pendant les mois de baisse en moyenne. La perte maximale quotidienne, elle, est moins élevée que celle de H51 dans la première fenêtre. Ces deux mesures décrivent des risques différents. [Tous les témoins](analysis/regimes.csv)

## Contrôle historique 2007–2017

Un premier modèle de développement estimé sur 1997–2006 produit 310 comparaisons sur 94 mois. Il suit H51 à chacune des **46** décisions où il pourrait conserver son action. Les deux comptes terminent à **15 082,34 USD**, contre **23 844,69 USD** pour l’indice, **20 804,81 USD** pour SPY et **28 067,06 USD** pour la conservation systématique.

Ce contrôle remplace les enchères manquantes par des clôtures nominales et suppose une quantité disponible suffisante. En 2014, la distribution de dix actions Google de classe C est valorisée à 5 697,40 USD et laissée de côté. Cette convention affecte sensiblement le capital disponible pour la suite. Cette période a également servi à estimer le modèle final. Elle n’est donc pas un troisième test de ce dernier.

## Ce que l’on peut écrire dans le papier

> Sur les deux périodes d’évaluation, la régression qui décide de conserver ou de remplacer la position réduit le nombre d’ordres sans améliorer le capital final de la règle initiale. La surperformance face au S&P 500 observée en 2018–2024 disparaît sur la période suivante. L’expérience ne permet pas de conclure à un avantage durable de l’apprentissage sur cette décision.

Les [intervalles par blocs de six mois](analysis/gaps.csv) portent sur douze fois la moyenne de l’écart mensuel de croissance logarithmique, exprimée en points de pourcentage. Face à H51, les estimations sont de −4,33 points en 2018–2024 avec intervalle descriptif à 95 % de −20,17 à +13,73, puis −10,71 points avec intervalle de −27,46 à +2,55. Face au S&P 500, les deux intervalles contiennent également zéro. Les 23 derniers mois donnent très peu de blocs distincts. Ces résultats ne prouvent ni une infériorité générale de la méthode ni sa capacité à battre l’indice à l’avenir.

La chronologie de l’apprentissage est respectée. Les périodes récentes étaient toutefois déjà connues du projet et H51 a été conçue après examen de 2018–2024. La conservation systématique est un témoin prévu avant le test. La retenir après avoir vu ses 47 023,73 USD et ignorer la perte suivante introduirait un nouveau biais de sélection.
