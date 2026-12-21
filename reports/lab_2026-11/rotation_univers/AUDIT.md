# H46 · Relecture indépendante avant lancement

21 décembre 2026. **Aucun blocage pour le diagnostic historique défini au [protocole](PROTOCOLE.md), commit `eb63b45`.** Lecture du registre, des moteurs H03 et H46, du chargeur, de la construction des listes et du lanceur. Aucun fichier de marché ouvert. Les calculs de contrôle emploient uniquement des données fictives.

## Chronologie et comparaisons

Le 29 décembre 2017, la liste initiale est connue et le classement réutilise le signal du 1ᵉʳ décembre. Le compte entre à l’ouverture du 2 janvier 2018. La décision du soir conserve la même liste et emploie la clôture du 2 pour l’ouverture du 3. Les listes renouvelées changent ensuite à partir des informations de la dernière clôture du mois précédent. Le témoin équipondéré renouvelé suit les mêmes exécutions, y compris les deux premières ouvertures.

La [sélection](../../../src/rotation_lists.py) reproduit les 126 intervalles de clôture et la moyenne sur 200 clôtures de [H03](../../../src/price_lab.py). En cas d’égalité, la première ligne l’emporte. Le filtre de tendance s’applique après le classement. Son échec conduit aux espèces. Le [moteur groupé](../../../src/rotation_control.py) reproduit les annulations d’ordres, le maintien des positions bloquées, les frais sur les variations des poids et le traitement des sorties de [lab.backtest](../../../src/lab.py).

Le [lanceur](../../run_rotation_control.py) compte une victoire si le capital dépasse strictement celui des sept titres initiaux conservés et celui du S&P 500 Total Return. Il en faut plus de 10 000 sur 20 000 dans le seul groupe H32 aux coûts centraux pour éviter l’échec descriptif. Le résultat favorable reste non concluant. L’indice est mesuré aux clôtures. Le fonds SPY à l’ouverture reste un repère externe à frais fixes, y compris dans le scénario de coûts doubles.

## Contrôles sur données fictives

- Les 9 [tests des listes](../../../tests/test_rotation_lists.py), 4 [tests du moteur](../../../tests/test_rotation_control.py) et 27 contrôles existants de comptabilité, de chronologie et de cycle de vie passent.
- Sur 530 titres, une reconstruction indépendante retrouve les 340 listes et décisions des quatre familles sur 85 dates. Modifier les prix, la liquidité et les classements après la 44ᵉ décision laisse tous les choix précédents inchangés. Aucun doublon à l’intérieur des 60 000 tirages.
- Sur 17 listes fixes avec retraits et blocages, les 84 soldes mensuels de 102 comptes concordent avec les ordres de H03 et le moteur quotidien. Écart relatif maximal inférieur à 6 × 10⁻¹⁵. Les trois scénarios vérifiés sont les frais centraux, les frais doubles et le premier jour en espèces.
- Les routines du lanceur retrouvent les fréquences conjointes des 15 combinaisons d’univers et de scénarios. Leurs rapprochements avec le moteur quotidien, y compris les 35 comptes nommés sur 595 lignes de décisions, donnent un écart maximal inférieur à 2 × 10⁻¹⁰ USD.

## Limites à conserver dans le rapport

L’invariance concerne les décisions à partir du panel fourni. Le [nettoyage](../../../src/universe_clean.py) détecte certains cours suspects avec la séance suivante. Le [chargeur](../../../src/universe_data.py) peut aussi invalider une ouverture par comparaison à la clôture du jour. Le rapprochement des identités, le type historique des titres, la date de règlement des disparitions et la liquidation à la dernière marque en l’absence d’ouverture reposent sur des conventions rétrospectives. Le contrôle ne permet pas de mesurer leur incidence réelle avant lancement.

Les listes partagent des titres et la même histoire de marché. Un quantile calculé séparément chaque mois peut changer de liste au fil du temps. Les fréquences décrivent la sensibilité de H03 au choix initial des sept titres, sans effacer la sélection antérieure du meilleur résultat parmi 244 essais.
