# Le choix était connu la veille. Et le montant des ordres ?

**Pour H53 et H55, on peut retrouver les vingt noms la veille. Les montants exacts utilisent encore les valeurs du lendemain.** Le compte simule des fractions d’action et réemploie le produit des ventes au même fixing. H51 est le cas où l’on a pu préparer à l’avance la quantité entière et la limite dans les deux calendriers principaux.

Le 3 avril 2018 donne un exemple concret. H55 redémarrée en janvier dispose de **0 $ en espèces la veille**. Elle effectue 18 ventes ou réductions et 13 achats ou compléments. Après frais de vente, il lui revient 5 533,58 $. Les achats, frais compris, absorbent les mêmes 5 533,58 $. Sur une nouvelle ligne Amazon, le modèle affecte 497,33 $ hors frais. L’enchère nominale de 1 392,05 $ correspond à **0,357263 action**. La [division par vingt d’Amazon en 2022](https://www.sec.gov/Archives/edgar/data/1018724/000101872422000019/amzn-20220630.htm) explique pourquoi un cours de 2018 réexprimé en actions actuelles prêterait à confusion.

[Plan du décompte](METHODE.md) · [40 journaux](comptes.csv) · [Premières séances contrôlées](exemples.csv) · [Quantités](quantites.csv) · [Douze entrées en fractions](entrees_sous_une_action.csv)

## Retrouver les flux de chaque séance

Le [programme de contrôle](../../../check_execution_budgets.py) retrouve les espèces au centime chaque jour. Il examine 4 608 décisions et 38 293 écritures de 40 journaux centraux, dont 16 blocages. Il ne faut pas additionner ces trajectoires comme des expériences distinctes. Les redémarrages et les comptes continus partagent beaucoup de dates et de titres. H54 reprend deux comptes à demi-échelle, dont le contrôle se trouve dans [la relecture des comptes anciens](../../early_rotation/RELECTURE.md).

| Compte et dates | Jours avec achat | Besoin des ventes du jour | Part des dépenses financée ce jour | Renforts et réductions de positions gardées |
|---|---:|---:|---:|---:|
| H47 · 2018–2024 | 27 | 25 | 95,41 % | 0 |
| H50 · 1997–2024 | 112 | 111 | 97,82 % | 1 135 |
| H52 · 1972–1996 | 130 | 121 | 93,60 % | 0 |
| H53 · 1972–1996 | 100 | **99** | **96,68 %** | **1 120** |
| H55 · 1972–2024 | 212 | 211 | 98,19 % | 2 248 |
| H55 · 1997–2024 | 112 | 111 | 97,91 % | 1 121 |
| H55 · 2018–2024 | 28 | **27** | **93,63 %** | **270** |

Pour chaque séance, soustraire des achats frais inclus les espèces de la veille. Retenir la différence positive si elle dépasse un centime. La part indiquée divise la somme de ces différences par le montant cumulé des achats. Les espèces de la veille incluent même les ventes antérieures inscrites par le modèle, quelle que soit leur véritable date de règlement.

Le [moteur des comptes](../../../../src/public_account.py) valorise les positions au cours d’exécution, déduit le coût des changements et ajuste les montants à la valeur nette du compte. Dans H53, **836 des 879 entrées** valent à un centime près un vingtième de cette valeur de clôture. Les blocages peuvent faire varier la répartition disponible. Pour une ligne conservée, le sens et l’ampleur d’un ajustement dépendent de la différence entre le poids atteint au prochain fixing et la cible. Un investisseur connaît la règle de calcul la veille. Il lui manque encore une valeur pour envoyer le nombre exact d’actions.

Le réemploi des fonds n’implique pas à lui seul un emprunt. La [SEC décrit des exemples d’achats financés par une vente dans un compte au comptant](https://www.investor.gov/introduction-investing/general-resources/news-alerts/alerts-bulletins/investor-bulletins/updated-9). La disponibilité effective des fonds et la gestion d’ordres simultanés dépendent du courtier. Ces dispositions contemporaines ne prouvent pas ce qu’un particulier pouvait obtenir à une date ancienne.

## Chaque achat tenait-il dans des actions entières ?

Le calcul confronte les montants aux [cotations nominales trouvées séparément](../cotations/RAPPORT.md). Il écarte les retraits d’indice et les blocages. Un prix ajusté pour les dividendes, divisions ou scissions ne détermine pas les dollars nécessaires à l’achat d’une action à l’époque.

Pour H55 redémarrée en 2018, les 850 écritures comprennent quatre sorties exceptionnelles étudiées [à part](../sorties/RAPPORT.md). Parmi les 846 autres, 841 disposent d’une enchère et cinq uniquement d’une barre quotidienne. **Aucune des 846 valeurs d’ordre ne coïncide à un centime près avec un nombre entier positif d’actions à ces prix.** Les prix du fournisseur du modèle peuvent légèrement différer. Le point le plus parlant est donc la taille des petites opérations.

| Type en 2018–2024 | Total | Moins d’une action | Moins d’une demi-action |
|---|---:|---:|---:|
| Entrée sur une nouvelle ligne | 290 | **12** | 5 |
| Renfort | 101 | 89 | 72 |
| Réduction | 169 | 146 | 115 |
| Cession de la ligne | 266 | 10 | 5 |
| Vente finale | 20 | 1 | 0 |
| **Ensemble** | **846** | **258** | **197** |

Les 258 observations sous une action disposent toutes d’une enchère. Pour les 12 entrées, la liste donne le symbole d’époque, la date et la quantité implicite. La majorité des autres petites opérations servent à rééquilibrer des lignes déjà détenues. Le compte continu, beaucoup plus capitalisé, ne comporte que cinq ordres sous une action parmi les 1 094 contrôlables depuis 2016. Les archives nominales mobilisées ici ne permettent pas cette vérification en 1972.

[FINRA explique](https://syndication.finra.org/content/investing-fractional-shares) que les fractions peuvent être exécutées en temps réel ou regroupées. Le prix d’un achat fractionnaire à l’enchère reste hypothétique. Ni le sens ni l’ampleur du changement de rendement en actions entières ne se déduisent de ces comptes.

## Ce que cela change dans la lecture de H51

La [règle de H51](../../retail/PROTOCOLE.md) attend avant de racheter et limite la quantité avec les prix déjà connus. Sur les **108 ordres centraux et décalés**, la [relecture à information tronquée](../../retail/CHRONOLOGIE.md) et le [rapprochement des règlements](../reglements/RAPPORT.md) retrouvent le budget et la quantité de chaque ordre avant l’enchère. La vente du dernier jour est une créance. L’absence de preuve indépendante sur des années inédites demeure.

Depuis la racine, `venv/bin/python -IB reports/check_execution_budgets.py` relit les journaux et les prix de développement, vérifie les empreintes des archives et compare les quatre tables sans écriture. Les [tests isolés](../../../../tests/test_check_execution_budgets.py) exercent les frais, achats simultanés, cessions, directions et rapprochements de petits ordres.
