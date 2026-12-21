# Revue indépendante avant lancement de H40 et H41

21 décembre 2026. **Aucun blocage résiduel pour le test historique prévu.** La revue porte sur le protocole, l’extraction, le moteur, le lanceur et les tests. Les vérifications locales de données se limitent aux schémas et aux intervalles d’appartenance. Aucune simulation sur les cours réels, aucune consultation de période réservée.

## Deux corrections vérifiées

Certains identifiants contiennent une date future de disparition. Le classement départage désormais les scores égaux par les variations historiques de la plus récente à la plus ancienne et écarte les doublons parfaits. Sur des trajectoires artificielles de score identique, la permutation des colonnes préserve le résultat, y compris avec deux trajectoires jumelles.

L’indicateur de robustesse impose désormais que H41 dépasse aussi H40 au centre. Le champ `economic` couvre les deux indices au centre. Pour conclure à un passage, vérifier ensemble `robust` et `holm2 < 0,05`. Le maximum des valeurs p inclut la comparaison H41 contre H40. La correction à deux vaut pour cette paire, la synthèse prévoit aussi une sensibilité à dix.

## Contrôles effectués

- Les 1 575 intervalles de 1 532 étiquettes ont une durée positive et ne se chevauchent pas pour une même étiquette. Le moteur inclut leur premier jour et exclut le dernier. Il écarte les lignes `carried-patch` et exige 252 observations éligibles jusqu’à la décision. Les cours du jour d’exécution rémunèrent les positions antérieures.
- Les 11 tests de `tests/test_historical_members.py` passent, dont une étude fictive de 540 décisions, 45 années et cinq comparaisons. Les comptes des sous-périodes repartent sans position. Les frais initiaux sont imputés à la première année. Le rééchantillonnage utilise les mêmes blocs circulaires de trois ans pour les cinq écarts.
- Sur 1 200 portefeuilles fictifs avec lignes bloquées et frais de 10, 50 ou 100 points de base, une résolution indépendante par dichotomie reproduit positions, frais et espèces avec un écart maximal inférieur à 10⁻¹³ du capital. Un cas combinant sortie sans cours, reprise après suspension et liquidation finale sans cours retrouve le solde attendu aux trois décotes.

## Limites d’interprétation

Le [descriptif de l’archive](https://github.com/Johnbrick123/sp500-data/blob/snapshot-2026-12/README.md) évoque 17 symboles réutilisés. Le [fichier de quarantaine publié](https://github.com/Johnbrick123/sp500-data/releases/download/snapshot-2026-12/recycled_tickers.csv) ne contient que son en-tête et la section 7 du [rapport de la version](https://github.com/Johnbrick123/sp500-data/releases/download/snapshot-2026-12/verification_report.txt) confirme ce constat. Les rattachements et les ajustements restent rétrospectifs.

Les sorties sans cotation sont réglées immédiatement à une valeur conventionnelle. Les trois décotes évaluent l’incertitude sur le montant, sans éprouver le délai de disponibilité des fonds. L’exécution à poids exacts au fixing, les fractions de titres et les frais historiques restent des hypothèses. Le témoin initial accumule du liquide lors des retraits. Les deux indices à rendement total restent les références principales.
