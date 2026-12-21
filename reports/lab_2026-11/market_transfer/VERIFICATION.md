# H43 · Vérification indépendante des résultats publiés

21 décembre 2026. **Les 16 victoires nationales et le verdict historique sont reproduits.** Entre janvier 2005 et décembre 2024, 10 000 USD répartis une seule fois entre pays donnent 62 754,70 USD avec H43, 42 488,41 avec les marchés locaux et 43 798,93 avec les paniers neutres. Les trois mêmes terciles hauts conservés sans arbitrage atteignent **62 812,54 USD**. Le résultat soutient la sélection des groupes d’actions. L’utilité du rééquilibrage mensuel reste incertaine.

## Périmètre du contrôle

Le [programme de vérification](../../verify_market_transfer.py) lit les deux jeux de données préparés et les sorties archivées après le gel `87c97ec`. Il contrôle les [14 empreintes](results/sha256.json). La comptabilité en dollars à 36 chiffres de précision provient du [vérificateur indépendant de H42](../../verify_country_styles.py). Elle identifie les ventes par ordre d’excès sur le poids cible et résout directement le budget après frais. Le programme n’importe ni le moteur de simulation ni le lanceur. Aucun nouveau choix de portefeuille ni nouveau test de stratégie.

| Fichier vérifié | Lignes | Résultat |
|---|---:|---|
| [Couverture](results/coverage.csv) | 44 | Effectifs et groupes identiques |
| [Soldes de fin de mois](results/monthly.csv) | 4 771 | Écart maximal de 1,98 × 10⁻⁹ USD |
| [Soldes finaux](results/capital.csv) | 105 | Écart maximal de 1,34 × 10⁻⁹ USD |
| [Retraits successifs d’un pays](results/leave_one_out.csv) | 16 | Écart maximal de 6,26 × 10⁻¹⁰ USD |
| [Tests statistiques](results/tests.csv) | 6 | Mêmes p, écarts et intervalles reproduits à 10⁻¹³ près |
| [Décision](results/decision.csv) | 1 | Toutes les conditions satisfaites |

Chaque ligne financière comprend quatre comptes. Les 75 814 observations correspondent aux effectifs annoncés pour les 176 séries du [manifeste](sources.json). Aucune clé en double. Les 16 pays continus fournissent 38 400 lignes, soit dix observations par pays et par mois sur vingt ans. Les rendements mensuels excédentaires de ce groupe vont de −43,68 % à +71,51 %. Les douze mois de 2004 servent uniquement à former le groupe initial.

## Contrôles économiques

Les nouveaux départs reproduisent les [conditions du protocole](PROTOCOLE.md). Les montants sont en USD après frais et liquidation. Chaque ligne part de 10 000 USD.

| Fenêtre ou scénario | H43 | Marchés | Paniers neutres | Terciles hauts conservés |
|---|---:|---:|---:|---:|
| 2005–2024, frais centraux | 62 754,70 | 42 488,41 | 43 798,93 | 62 812,54 |
| 2005–2024, sans frais | 73 352,45 | 42 573,48 | 51 087,07 | 73 770,34 |
| 2005–2024, frais doubles | 53 620,62 | 42 403,52 | 37 599,47 | 53 543,88 |
| 2005–2014 | 34 366,57 | 28 658,42 | 29 366,02 | 34 127,75 |
| 2015–2024 | 19 587,19 | 15 713,08 | 15 299,05 | 19 652,44 |
| 2017–2024, descriptif | 20 106,40 | 16 812,88 | 16 321,74 | 20 071,15 |
| Groupe initial, Russie perdue | 58 720,59 | 40 735,66 | 41 714,86 | 58 771,66 |
| Groupe initial, Russie vendue | 63 986,62 | 42 755,84 | 44 383,87 | 63 759,44 |

- À frais centraux, la plus petite avance nationale sur le meilleur des deux passifs vaut 1 323,36 USD, à Taïwan. Après retrait d’un pays à la fois, l’avance internationale reste d’au moins 17 264,47 USD.
- Les trois terciles hauts conservés dépassent eux aussi les deux passifs dans les 16 pays. Ils terminent devant H43 dans sept pays et de **57,84 USD** sur le compte international. Ce petit écart change de signe aux coûts doubles et selon le pays omis. Les titres composant chaque tercile restent renouvelés par le fournisseur.
- Le groupe initial contient 14 pays communs avec le groupe principal et la Russie. Le Brésil et le Qatar ne couvrent que six et deux mois de 2004. Les 211 mois russes sont complets jusqu’en juillet 2022. La perte intervient en août, sans frais de vente en juillet. L’autre convention fige la valeur après vente en espèces. Les 14 pays restants conservent chacun leur part initiale de 1/15. La [restriction d’accès signalée avant calcul](AUDIT.md) empêche d’assimiler cette seconde valeur à un prix de sortie réalisable.

## Pourquoi les six valeurs p sont identiques

Pour chaque pays, le contrôle calcule les variations du logarithme du rapport entre le solde de H43 et celui du témoin. Il vérifie que l’écart annualisé moyen ainsi obtenu correspond à celui déduit directement des rapports de soldes finaux. Les mois de chaque bloc sont ensuite tirés explicitement avec la graine 4343 et les mêmes dates pour tous les pays.

| Témoin | Écart logarithmique annuel moyen, en points | Intervalle individuel à 95 %, blocs de douze mois | Plus grand écart simulé après recentrage, en points |
|---|---:|---:|---:|
| Marchés locaux | +1,936 | +1,117 à +2,707 | +1,721 |
| Paniers neutres | +1,790 | +0,995 à +2,426 | +1,312 |

Pour chaque longueur de bloc de six, douze ou vingt-quatre mois, **aucun des 49 999 tirages recentrés** n’atteint l’écart observé, face à l’un ou l’autre témoin. Avec l’ajout prévu d’une unité au numérateur et au dénominateur, les six valeurs p atteignent la résolution minimale du calcul, **1/50 000 = 0,00002**. La plus grande des deux p à douze mois multipliée par treize vaut **0,00026**. Le calcul ne permet pas de mesurer plus finement ces probabilités.

Les tests concernent la moyenne des écarts logarithmiques entre les 16 pays. La valeur p ne s’applique ni au capital international en dollars ni à la comparaison avec les trois terciles hauts conservés. Les différentes longueurs de blocs utilisent les mêmes vingt ans. Les pays peuvent partager des chocs et les six valeurs p ne constituent pas six réplications indépendantes.

## Limites de construction

Chaque critère fournit 3 840 groupes supérieurs mensuels. Le nombre médian de titres est de 102 pour la performance passée, 74 pour la rentabilité et 196 pour la valeur. Les minima respectifs sont de 5, 4 et 7. Les huit cas de moins de cinq titres concernent tous la rentabilité au Qatar de mai à décembre 2005. La [documentation JKP, section 2](https://data.jkpfactors.com/documents/Documentation.pdf#page=8) réserve le minimum de cinq titres par côté aux facteurs acheteurs et vendeurs. H43 utilise les rendements des terciles individuels publiés. Cette concentration limite la diversification.

Les seuils sont déterminés hors microcapitalisations, puis ces titres sont réintégrés. Les terciles plafonnent les très grosses valeurs, tandis que le marché local conserve ses pondérations ordinaires. L’écart au marché peut ainsi refléter en partie la taille des titres. Les frais internes sont des hypothèses. Le taux américain à un mois de la bibliothèque de Kenneth French, employé pour reconstituer les rendements totaux, est une approximation du taux utilisé par JKP.

Le [code de construction de JKP](https://github.com/bkelly-lab/jkp-data/blob/5795c66cb9296da342b1910a8a972808375be196/src/jkp/data/aux_functions.py#L10777-L10837) exige un rendement du mois suivant renseigné et prévoit un écrêtage des rendements extrêmes de Compustat. Les 16 historiques continus sont identifiés rétrospectivement. Le contrôle des soldes reproduit fidèlement les séries livrées. Il ne valide pas leur disponibilité titre par titre à la date d’achat, leur négociabilité ni leur maintien à l’avenir.

Pour reproduire ce contrôle sans écrire de fichiers, exécuter `OPENBLAS_NUM_THREADS=1 venv/bin/python -IB reports/verify_market_transfer.py`.
