# H44 · Revue indépendante avant lancement

21 décembre 2026. **Aucun blocage identifié pour l’étude exploratoire décrite dans le [protocole](PROTOCOLE.md).** Relecture des modules H44, des composants hérités de H32 et de la constitution des preuves SEC. Vérifications sur séries et dépôts fictifs, avec consultation des seuls schémas locaux et des documents publics. Aucun rendement réel ouvert ni simulé.

## Disponibilité des informations

- Les deux preuves d’identité et le 10-K sont strictement antérieurs à la décision. Le dernier dépôt original d’un émetteur invalide son prédécesseur, même s’il est incomplet. Les valeurs d’un même exercice sont rapprochées par émetteur, numéro de dépôt et date, sans correction ultérieure issue d’un autre document. Le préfiltre de mémoire réunit des identifiants sur toute la période. Les conditions de classement sont réappliquées à chaque décision.
- Les données restent rétrospectives. La SEC [reconstitue l’archive des faits chaque nuit](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) et a [retraité les fichiers d’états financiers en décembre 2024](https://www.sec.gov/data-research/sec-markets-data/financial-statement-data-sets). Un symbole réutilisé, un changement de code pendant la vie du bilan, une classe sans double preuve ou un certificat représentant plusieurs actions peuvent encore fausser l’identité ou la capitalisation.
- Le contrôle du nombre d’actions s’arrête à la décision. Une scission qui modifie le facteur de plus de 2 % peut suspendre l’admissibilité malgré la correction du droit dans le compte des détenteurs. Cette distinction est désormais explicite. Pour Pfizer, le [rapport exact de distribution confirmé par l’OCC](https://infomemo.theocc.com/infomemos?number=47861#page=1) sert à une valorisation rétrospective, avant la prochaine décision. Le [dividende de SPY de juin 2018](https://www.sec.gov/Archives/edgar/data/831001/000095010318007938/dp92707_424b2-us1849753.htm) était payable en juillet. Le réinvestissement au détachement anticipe donc l’encaissement.

## Exécution et contrôles

- Les 19 tests de H44 et les 18 tests du moteur H32–H33 passent. L’essai d’intégration de H44 reconstitue 126 comptes et vérifie l’archivage, les frais et les contributions sur 13 482 intervalles artificiels.
- Sur 79 titres fictifs avec fractionnements et regroupements, un calcul séparé des trois classements retrouve les mêmes 27 titres par tercile et les mêmes poids cumulés. Altérer les prix futurs, ajouter des opérations traitées après la décision et placer de nouveaux dépôts le jour même laisse les scores inchangés.
- Les ordres passent à la prochaine ouverture, avec les frais de la tranche de liquidité de la veille. Sur 500 portefeuilles fictifs avec suspensions et frais différents, une résolution indépendante du financement par dichotomie donne un écart maximal inférieur à 10⁻⁸ USD. Les enchères reposent sur le symbole non ambigu de la veille ou le symbole fixe du fonds. La présence d’une barre quotidienne reste nécessaire. La disponibilité des fractions, les poids exacts à l’ouverture, l’absence de plafond de volume et les règlements de disparition sont des hypothèses.

## Verdict

Un recalcul direct sur 84 mois artificiels retrouve les probabilités unilatérales et les intervalles des 19 999 tirages pour chaque taille de bloc. Le verdict principal utilise trois mois, la plus grande des deux probabilités face à SPY et au panier initial, puis le facteur 13. Il exige aussi les avances économiques du départ récent et des quatre scénarios défavorables. Même en cas de passage, le statut `lancee` signale l’attente d’observations futures. Les comparaisons aux gagnants ou au mélange initial conservés restent descriptives.
