# H44 · Construire trois portefeuilles de styles avec les actions et les comptes annuels disponibles

Le 21 décembre 2026, H44 a été [inscrite avant calcul](../registre_hypotheses.csv) au commit `c11e316`. [H42](../country_styles/RESULTATS.md) suggère un intérêt pour les actions gagnantes, rentables et peu chères. Les paniers publiés de son fournisseur dépendent notamment de la disponibilité du rendement du mois suivant. Ici, nous formons les listes titre par titre avant l’ouverture à laquelle commence leur rendement. Nous testons une seule transposition, sans optimisation. **L’historique de 2018 à 2024 a déjà servi au développement. Seule une période future indépendante pourrait confirmer l’idée.**

## Émetteurs et observations admissibles

La chronologie et les données de marché reprennent [H32 et H33](../liquid_fusion/PROTOCOLE.md). Décisions à la dernière clôture de décembre 2017 à novembre 2024 inclus, exécution à l’ouverture suivante. Les années 2016 et 2017 amorcent les prix. Les dernières données de marché s’arrêtent le 31 décembre 2024. Les deux comptes sans levier de 10 000 USD débutent le 2 janvier 2018 et le 3 janvier 2023 et sont liquidés à l’ouverture du 31 décembre 2024. Les périodes se chevauchent.

- Prendre le symbole connu à l’enchère de clôture rattachée sans concurrence à la barre du jour. Exiger les deux attestations SEC de H32 publiées dans les 550 jours précédents, strictement avant la décision. Le préfixe du 10-K ou 10-Q et le symbole explicite d’une déclaration 3, 4 ou 5 doivent concorder sur le code émetteur CIK et passer les exclusions de H32. Si plusieurs symboles ainsi confirmés désignent le même émetteur à cette clôture, écarter cet émetteur pour éviter de valoriser ses actions à des prix de classes différentes.
- Exiger une clôture brute d’au moins 5 USD et une médiane du produit clôture brute × volume d’au moins 100 M USD sur les 20 dernières séances, toutes échangées. Garder **tous** les émetteurs admissibles sans limite de taille du panier. Exiger des clôtures ajustées quotidiennes positives de la dernière clôture du mois situé douze mois avant la décision jusqu’à celle-ci, avec tous les rapports quotidiens strictement compris entre 0,5 et 2.
- Aucune condition sur l’existence d’un cours à l’ouverture suivante, la durée de survie ou la publication d’un futur rapport. Les identifiants de série, les archives d’enchères, les corrections de prix et la couverture de l’archive SEC restent des reconstructions rétrospectives.

## Une seule pièce comptable par émetteur

L’[archive Company Facts d’EDGAR](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) déjà présente dans le projet est lue par CIK. Le décodeur écarte les faits hors de la plage de dépôts 2015–2024 et les autres formulaires avant tout regroupement ou utilisation des valeurs. Le nom actuel de l’entreprise et le calendrier des dépôts ultérieurs n’interviennent pas. Le préfiltre de mémoire réunit les émetteurs à documenter, puis le classement refait les contrôles à chaque date.

1. Prendre le **dernier dépôt original 10-K strictement antérieur** à la décision dans `dev_filings`. En cas de dépôt multiple à cette date, écarter le CIK. Si le nouveau rapport est incomplet, le précédent cesse d’être éligible. Exiger le même CIK, la même accession et la même date de dépôt dans le fichier des instances SEC et dans les faits XBRL. Aucune valeur issue d’un amendement ou d’une nouvelle présentation déposée plus tard.
2. Repérer un seul exercice par les capitaux propres `us-gaap:StockholdersEquity`, date de fin à 16 jours au plus de la période du fichier des instances comme pour H29. Sa fin doit remonter à 550 jours au plus lors de la décision. Retenir `us-gaap:OperatingIncomeLoss` sur un exercice de 350 à 380 jours, bornes incluses, terminé le même jour. Les deux champs sont en USD. Les capitaux propres doivent être strictement positifs. Les pertes d’exploitation restent admissibles.
3. Vérifier `us-gaap:CommonStockSharesOutstanding` à la fin de l’exercice et `dei:EntityCommonStockSharesOutstanding` à la date de la couverture, comprise entre cette fin et le dépôt, en actions. Exiger pour chaque champ une seule paire date-valeur compatible après élimination des doublons exacts. La SEC a signalé des [erreurs de facteur de conversion entre couverture et bilan](https://www.sec.gov/newsroom/whats-new/osd-announcement-110520-scaling-errors). Les deux quantités doivent être positives et leur rapport strictement compris entre 0,5 et 2. Une émission importante ou un fractionnement entre ces dates peut donc écarter une entreprise.
4. Estimer la capitalisation au mois du tri par la clôture **brute** du jour multipliée par la quantité de couverture. Appliquer à cette quantité les seuls fractionnements et regroupements du symbole dont la date de détachement est postérieure à la date de couverture et dont les dates de détachement et de traitement ne dépassent pas la décision. Un montant répété à l’identique compte une fois. Rejeter les contradictions. Pour chaque séance depuis la dernière clôture au plus tard à la date de couverture, vérifier le changement du rapport clôture ajustée sur clôture brute. Hors dividende confirmé isolé, son écart relatif au multiplicateur de quantité de cette séance doit rester dans ±2 %. Rejeter les historiques troués ou les changements inexpliqués. Seuls des rapports entre dates connues servent au contrôle. Les niveaux ajustés ne servent pas à valoriser les actions.

Les rachats, émissions et changements de classes depuis la couverture peuvent fausser les capitalisations. Seules les classes visibles à l’enchère et confirmées par les deux preuves simultanées sont détectées. Une classe invisible, un certificat représentatif d’actions étrangères ou un changement de code pendant la vie du bilan peuvent encore poser problème. Le calcul des fractionnements utilise le symbole de la décision. Les banques sans champ comparable, les déclarants étrangers et des sociétés à classes multiples peuvent manquer. La SEC a [retraité les fichiers d’instances en décembre 2024](https://www.sec.gov/data-research/sec-markets-data/financial-statement-data-sets) et reconstitue régulièrement son archive des faits. Les dates historiques des dépôts ne garantissent pas la disponibilité du même fichier structuré à l’époque.

Nous retenons donc des pondérations égales à l’intérieur des terciles. Cela transpose [l’idée de JKP](https://data.jkpfactors.com/documents/Documentation.pdf) avec des définitions et pondérations propres au projet.

## Classements et comparaisons

Soit M le mois de décision. Les trois tris portent sur la même population mensuelle de N émetteurs. Prendre les ⌈N/3⌉ premiers de chaque tri décroissant. Départager par liquidité décroissante puis symbole du jour et CIK croissants. Un même titre peut recevoir les trois allocations. Additionner les poids avant de négocier le solde de chaque position.

| Part | Mode de classement |
|---|---|
| 50 % | Performance dividendes inclus entre les clôtures finales de M−12 et M−1, arrondie à douze décimales. Le dernier mois est exclu comme dans [le signal de French](https://mba.tuck.dartmouth.edu/pages/faculty/Ken.French/Data_Library/det_mom_factor.html). |
| 25 % | Résultat d’exploitation annuel divisé par les capitaux propres en fin d’exercice |
| 25 % | Capitaux propres de cet exercice divisés par la capitalisation estimée à M |

Les deux témoins principaux sont **SPY acheté puis conservé** et **toutes les actions admissibles du premier mois achetées à parts égales puis conservées**. Dans chaque compte, la liste initiale est celle qui était disponible à son départ. Quatre diagnostics fixés à l’avance complètent la comparaison.

- `QQQ` conserve le fonds qui suit le Nasdaq-100.
- `winners_held` conserve les seuls gagnants du premier classement de performance, équipondérés au départ.
- `mix_held` conserve le panier H44 du départ, avec les poids d’origine des trois terciles.
- `monthly` répartit le capital à parts égales sur tous les émetteurs admissibles chaque mois.

## Comptabilité et distributions

Réutiliser le moteur de H32 sans le modifier. Il identifie l’enchère d’ouverture par le symbole non ambigu de la veille ou le symbole fixe d’un ETF. Faute d’enchère, recourir à l’ouverture de la barre brute. Sans ouverture, la ligne reste bloquée et les achats sont plafonnés au budget disponible. Les ventes et achats paient 5, 15, 40 ou 100 points de base par côté selon les paliers de liquidité de H32, 5 pour les ETF. Entrée et liquidation comprises. Fractions, exécution aux poids exacts à l’ouverture et réinvestissement des distributions dès le détachement sont des conventions. Aucun découvert, aucune rémunération des espèces, aucune fiscalité ni conversion de devise. Lors d’une disparition, conserver le règlement central du projet en espèces jusqu’au prochain arbitrage, ou jusqu’au terme pour les achats conservés.

Le [contrôle de H32](../liquid_fusion/RESULTATS.md) a déjà documenté quatre opérations manquantes ou erronées. Elles sont intégrées avant gel en remplaçant le saut de facteur du fournisseur par 1 + droit / ouverture du titre parent. La quantité distribuée est valorisée à l’ouverture de la barre du titre reçu ce même jour, sans frais de conversion. La même transformation s’applique aux seuls cours à partir de la date effective, sous les deux conventions d’ouverture du parent.

| Date | Droit sur une action détenue la veille |
|---|---|
| 15 juin 2018 | [SPY](https://www.sec.gov/Archives/edgar/data/831001/000095010318007938/dp92707_424b2-us1849753.htm) détache 1,24557 USD, payables le 31 juillet |
| 3 avril 2020 | [United Technologies devenu RTX](https://www.sec.gov/Archives/edgar/data/1790867/000152862120000742/v2032-497stkr.htm) attribue une action Carrier et une demi-action Otis |
| 17 novembre 2020 | [Pfizer](https://www.sec.gov/Archives/edgar/data/78003/000119312520298356/d72492d8k.htm) attribue 0,1240788849 action Viatris valorisée à la date du fichier d’opérations. Le [rapport définitif de l’OCC](https://infomemo.theocc.com/infomemos?number=47861#page=1) date du 19 novembre, avant la prochaine décision. |
| 4 novembre 2021 | [IBM](https://www.ibm.com/investor/services/faqs-about-the-kyndryl-holdings-inc-distribution) attribue un cinquième d’action Kyndryl |

La convention de détachement suppose un réinvestissement immédiat sans délai ni écart de cours. Pour les scissions, un changement de facteur supérieur à 2 % reste une cause d’exclusion au classement jusqu’à une nouvelle référence du nombre d’actions. Les positions antérieures reçoivent néanmoins le droit. Les autres ajustements de l’archive gardent leurs limites.

Les mêmes décisions sont évaluées aux frais doubles, aux frais nuls, avec décotes optimistes et pessimistes de disparition, en bloquant les règlements jusqu’au terme, en excluant les cours suspects et aux seules ouvertures des barres. Une dernière sensibilité arrondit les cibles au nombre entier inférieur au prix de l’ouverture, laisse le reste en espèces et permet de céder des fractions reçues. Le prix exact d’enchère serait inconnu lors de la transmission des ordres.

## Seuil de passage et traçabilité

Comme H32, comparer les croissances logarithmiques nettes par mois civil de réalisation sur 84 mois, avec 19 999 rééchantillonnages appariés par blocs circulaires de trois mois, graine 3233. Publier l’intervalle percentile individuel à 95 % et la p unilatérale centrée. Les blocs de six et douze mois sont descriptifs. La p commune est le maximum des p contre les deux passifs principaux. Appliquer Bonferroni sur les treize hypothèses H32 à H44, sans modifier les seuils précédents. Les autres témoins restent descriptifs.

Échec si H44 ne bat pas strictement chacun des deux passifs sur le compte principal central. Sinon, exiger aussi ce double avantage au départ de 2023 et sur sept ans aux frais doubles, aux règlements pessimistes puis bloqués et en retirant les cours suspects. Si un critère manque ou si la p corrigée atteint 0,05, verdict `nulle`. Si tous sont franchis, le statut reste `lancee` jusqu’à une validation prospective sur d’autres observations. Le risque, la rotation, les frais, le poids des titres et la dépendance aux ordres fractionnés seront publiés.

La relecture adverse précède le gel et le lancement. Le lanceur vérifie le [registre](../registre_hypotheses.csv) et refuse l’écrasement. Les archives conservent les observations retenues, les dates de dépôt, les cibles et les ordres. Après lancement, la commande `venv/bin/python -I reports/run_stock_styles.py --verify` vérifie les empreintes des sorties et recalcule les statistiques sans relancer les comptes.
