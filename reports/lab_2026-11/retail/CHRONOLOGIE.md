# H51 · Les choix et les ordres étaient-ils déterminables à temps ?

**Le risque le plus visible concerne la sélection de la période.** Le [protocole de H51](PROTOCOLE.md) part d’une observation déjà faite sur H47. Sa règle de sélection avait devancé le S&P sur 2018–2024 et perdu sur 1997–2017. H51 reprend les sept années favorables avec une exécution plus précise. Les **84 cibles** coïncident avec celles de H47. Le contrôle ci-dessous établit qu’on pouvait les reconstruire sans les cours suivants. Il ne rend pas les sept années indépendantes du choix de la règle et ne teste pas sa rentabilité future.

Relecture du 21 décembre 2026 à partir des archives existantes, sans lancer les comptes ni recalculer leur performance. Le [vérificateur](../../verify_retail_prefix.py) se lance depuis la racine avec `venv/bin/python -IB reports/verify_retail_prefix.py`. Il contrôle aussi les empreintes des fichiers utilisés de H51 dans le [manifeste](results/manifest.json).

| Vérification | Concordance |
|---|---:|
| Décisions avec la seule fenêtre de 200 clôtures disponible | 84 sur 84 |
| Scores à dix décimales et filtres de tendance | 588 sur 588 |
| Lignes des 15 rapports N-30D, classées par valeur | 105 sur 105 |
| Rangs et identifiants dans 11 formulaires NPORT-P parallèles | 77 sur 77 |
| Instructions du compte central, y compris clôture finale | 54 sur 54 |
| Instructions du compte décalé d’une séance | 54 sur 54 |
| Prix et volumes d’enchère vérifiés après préparation | 108 sur 108 |

## Ce qui était déjà public

Le [lecteur indépendant des états](../../verify_published_picks.py) vérifie dans les originaux SEC archivés l’empreinte, le trust, l’identifiant du dépôt, sa date et son horodatage d’acceptation, la date de situation et le total des lignes. Le tri par valeur des positions conserve les sept premiers rangs sans égalité à la frontière. Les quantités, valeurs, noms et classes correspondent à l’[extrait](../dated_spy/holdings.csv). À chaque mois, le choix porte sur la dernière situation déposée **avant le premier jour civil**, dans les dix-huit mois précédents.

| Situation du fonds | Acceptation EDGAR, heure de New York | Premier signal utilisant cet état |
|---|---|---|
| 2017-09-30 | 2017-11-29 14:06:34 | 2018-01-02 |
| 2018-03-31 | 2018-05-29 14:10:58 | 2018-06-01 |
| 2018-09-30 | 2018-11-27 10:29:36 | 2018-12-03 |
| 2019-03-31 | 2019-05-24 10:03:07 | 2019-06-03 |
| 2019-09-30 | 2019-11-27 11:35:37 | 2019-12-02 |
| 2020-03-31 | 2020-06-01 11:22:40 | 2020-07-01 |
| 2020-09-30 | 2020-11-30 09:20:30 | 2020-12-01 |
| 2021-03-31 | 2021-05-28 09:49:45 | 2021-06-01 |
| 2021-09-30 | 2021-11-29 16:32:31 | 2021-12-01 |
| 2022-03-31 | 2022-05-27 10:48:01 | 2022-06-01 |
| 2022-09-30 | 2022-11-28 13:58:01 | 2022-12-01 |
| 2023-03-31 | 2023-05-30 16:52:00 | 2023-06-01 |
| 2023-09-30 | 2023-11-29 15:08:28 | 2023-12-01 |
| 2024-03-31 | 2024-05-30 13:11:58 | 2024-06-03 |
| 2024-09-30 | 2024-11-27 10:51:58 | 2024-12-02 |

Le délai minimal entre l’acceptation et la première décision à 16 h est de **30 h 39 min 30 s**, pour le [dépôt du 30 novembre 2020](https://www.sec.gov/Archives/edgar/data/884394/000119312520305082/d72640dn30d.htm). L’heure exacte de diffusion aux investisseurs reste inconnue. Le [rapport accepté le 1er juin 2020](https://www.sec.gov/Archives/edgar/data/884394/000119312520156851/d923513dn30d.htm) attend juillet. Le 1er juin, le choix repose encore sur le portefeuille du 30 septembre 2019. Sur l’ensemble des 84 mois, les dépôts datent de 1 à 187 jours et les compositions de 62 à 245 jours. La liste peut donc être très différente des plus fortes capitalisations du jour.

## Symboles et disponibilité des cours

Les rapports donnent les noms et classes. Les symboles ont été rapprochés manuellement et le contrôle repart des libellés bruts. **Douze titres représentent onze émetteurs.** Alphabet A (GOOGL) et C (GOOG) occupent ensemble deux rangs pendant 35 des 84 mois. Ces mois-là, sept lignes représentent donc six sociétés. BRK.B correspond à BRK-B dans l’archive des membres. Les enchères gardent FB jusqu’au [changement du 9 juin 2022](https://investor.atmeta.com/investor-news/press-release-details/2022/Meta-Platforms-Inc.-to-Change-Ticker-Symbol-to-META-on-June-9/default.aspx), puis META pour la même action.

Un contrôle séparé reclasse les [états NPORT-P](../dated_spy/nport_check.csv) de septembre 2019 à septembre 2024 à partir du XML original et compare leur ISIN au CUSIP documenté. Il confirme dix titres, dont les deux classes d’Alphabet. Les quatre premiers états et les lignes JNJ et XOM n’ont pas cette seconde preuve dans les sept premiers rangs. Les [écarts de quantités entre formulaires](../dated_spy/README.md) subsistent. Les formulaires NPORT-P ne déterminent aucune date ni aucun choix.

À chaque signal, le filtre Parquet limite la lecture à **200 séances se terminant ce jour et sept titres**. Aucun futur candidat ni cours d’ETF n’entre dans cette fenêtre. L’appartenance à l’indice est vérifiée à la date du choix. Seules les divisions déjà effectives et traitées sont appliquées, dans l’ordre chronologique. Les clôtures courtes sont identifiées avec les seuls sept titres de la fenêtre. Une barre quotidienne remplace l’enchère pour JNJ et JPM le 12 août 2019 et JNJ le 29 octobre 2019. Les [choix publiés](results/decisions.csv) sont lus après le calcul des 84 décisions. Il y a 77 mois avec une cible et sept en espèces.

## Préparation des ordres et contrôles ultérieurs

Les deux calendriers d’ordres sont déduits des choix et des seules positions du soir. Le compte central commence à la prochaine clôture, le compte retardé à la deuxième. Après une vente, deux séances entières précèdent la préparation de l’achat. Chaque instruction reçoit uniquement les espèces hors distributions et la quantité détenue dans le [journal quotidien](results/daily.csv.gz) du soir de préparation, ainsi que le cours brut de ce soir-là. La vente porte sur toutes les actions. Pour l’achat, une recherche entière vérifie que le budget couvre la quantité à la limite de 105 % arrondie au centime inférieur, frais inclus, et ne peut pas financer une action de plus.

Les **108 instructions** sont constituées avant d’ouvrir le [journal d’exécution](results/orders.csv). Chaque compte comporte 27 achats et 27 ventes. Dates, sens, symboles, espèces, derniers cours, quantités et limites coïncident. Les enchères sont ensuite relues séparément. Aucun ordre ne tombe le jour d’une division. Les volumes couvrent les quantités et chaque cours d’achat est strictement sous sa limite.

Le contrôle prend les espèces et positions déjà comptabilisées comme point de départ. La [relecture comptable](RELECTURE.md) traite leur origine. Des cours bruts historiques peuvent avoir été corrigés depuis leur première diffusion. Une enchère observée et son volume ne garantissent pas qu’un courtier particulier accepte l’ordre, ni son exécution intégrale. Aucune conclusion prospective ne découle de ce contrôle de chronologie.
