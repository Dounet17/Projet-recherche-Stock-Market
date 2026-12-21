# H52 à H54 · Relecture indépendante avant lancement

Le 21 décembre 2026. **Avis favorable au gel après correction du contrôle des scénarios communs.** Les [17 tests indépendants](../../../tests/test_early_independent.py) passent. La relecture a porté sur le [protocole](PROTOCOLE.md), le [module H52–H54](../../../src/early_rotation.py), le [lanceur](../../run_early_rotation.py) et les modules communs de [sélection](../../../src/public_rules.py), de [comptabilité](../../../src/public_account.py) et d’[inférence](../../../src/public_statistics.py).

Les calendriers, prix, membres, listes, quantités, indices et comptes utilisés ici sont fictifs. Les appels de lecture du lanceur sont remplacés en mémoire par des tables de test. Aucune lecture des observations financières ou des résultats archivés et aucun lancement sur les données du projet pendant cette relecture.

## Anomalie corrigée

Le contrôle du lanceur attendait 29 lignes communes après 1996. Le [lanceur H47–H50](../../run_public_rotation.py) publie aussi les témoins `initial` et `renewed` pour chacune des deux sous-périodes. Trois périodes fournissent neuf cas communs chacune et les deux autres en fournissent trois chacune, soit **33 lignes**. Cette erreur aurait interrompu le contrôle après calcul. La version relue attend 33 lignes. Une archive fictive confirme le décompte et vérifie que le cas propre à H47 est écarté de la combinaison.

## Ce que les tests vérifient

| Point exposé à une erreur | Contrôle indépendant |
|---|---|
| Arrêtés de H52 | Les premiers choix de janvier et de juillet 1972 utilisent juin et décembre 1971. Avec douze mois complets de délai, les arrêtés deviennent décembre 1970 et juin 1971. Les fins de semaine, l’ordre inversé des entrées, un arrêté absent ou futur et une nouvelle liste encore inutilisable sont couverts. |
| Sept premières lignes | La valeur absolue du prix sert au classement par capitalisation. Les valeurs nulles et manquantes sont écartées. À égalité aux rangs 7 et 8, inverser l’ordre des PERMNO change le dernier élu. Les doublons et les listes incompatibles avec les membres provoquent un refus. Une sortie ultérieure n’introduit jamais la huitième ligne. |
| Décision mensuelle | Le test distingue le premier des 200 cours requis du cours précédent. Les 126 intervalles et les deux seuils arrondis à dix décimales sont contrôlés, avec égalité de score et refus du premier sans repêchage. Le témoin renouvelé réserve un septième à chaque ligne présente. |
| H53 | Un calcul scalaire indépendant utilise covariance, variance et écart type d’échantillon. Les 505 clôtures, la continuité d’appartenance, les bornes journalières et la séparation des 252, 231 et 21 variations sont contrôlées. Modifier les 21 dernières variations sans franchir les bornes laisse le classement intact. Changer les données futures laisse les décisions passées intactes. |
| Redémarrages et références | Une cible antérieure classée 40e garde la priorité, une 41e la perd. Le redémarrage oublie cette priorité même avec les classements en mémoire. La lecture artificielle contrôle le dernier jour d’appartenance, le rejet des valeurs reportées, l’indice de prix, la composition de Mkt-RF et RF et la conversion des pourcentages annuels. Le lanceur sépare les classements sur indice de prix et sur marché de French. |
| Ordres et frais | Les premières transactions se font à la clôture suivante. La variation de la séance d’exécution revient à la position sortante. Sont vérifiés les coûts de 0, 0,50 et 1 % par côté, les frais de liquidation, les décotes de 0, 10 et 100 % et une sortie suivie d’une réintégration entre choix et achat. |
| H54 | Pour les sept scénarios d’exécution, la demi-somme des comptes normalisés reproduit deux comptes indépendants dotés chacun de 5 000 USD. Le test vérifie les soldes et liquidités quotidiens, frais, pertes, blocages, ordres et sorties. Quatre ordres opposés au même fixing restent distincts. La chute maximale est calculée sur la somme quotidienne. |
| Inférence | Pour chacun des blocs de 1, 3 et 5 années, une seconde construction remplit 49 999 échantillons de 25 observations, avec retour en début de série et troncature finale. Les probabilités, moyennes et centiles sont en accord, en unités annuelles. Des valeurs imposées vérifient le maximum des deux probabilités, Holm sur trois hypothèses, le seuil strict de 5 %, chaque condition économique et le cas de ruine. |

## Limites à conserver dans le rapport

- Le décalage d’un semestre ne démontre ni la disponibilité historique exacte de SHROUT ni la continuité économique de chaque raccord de séries. Le test sur douze mois quantifie une sensibilité. Les correspondances PERMNO et les cours ajustés demandent une vérification sur pièces distincte.
- Le S&P 500 dividendes inclus est annuel sur 1972–1996. Aucune chute maximale quotidienne de cet indice ne peut être déduite des seules clôtures annuelles. La statistique porte sur 25 observations annuelles et les redémarrages partagent ces années.
- Pour H54, les deux journaux de transactions restent séparés. Les montants des comptes normalisés se divisent par deux et les nombres d’ordres s’ajoutent. Le champ `turnover` combiné reste vide. La rotation annuelle des deux composantes ne peut pas être simplement moyennée quand leurs poids évoluent.
- Après 1996, seuls les cas centraux disposent de comptes quotidiens dans le schéma commun. Leurs chutes sont mesurables. Les autres cas laissent cette statistique vide. Cette période descriptive reste distincte de la contre-épreuve.

## Reproduction

```bash
venv/bin/python -IB tests/test_early_independent.py
ruff check --no-cache tests/test_early_independent.py
```
