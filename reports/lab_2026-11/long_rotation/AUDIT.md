# H55 · Relecture avant calcul

21 décembre 2026. **Aucun blocage identifié pour le test exploratoire décrit au [protocole](PROTOCOLE.md).** Cette revue porte sur le [raccord](../../../src/long_rotation.py), les choix et les comptes de H50, le rééchantillonnage de H53 et le [lanceur](../../run_long_rotation.py). Aucun cours réel, résultat de marché ou fichier réservé n’a été ouvert pour ces contre-épreuves. Les constats ci-dessous concernent des données entièrement fictives.

Les [neuf tests](../../../tests/test_long_independent.py) passent avec la commande suivante.

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 venv/bin/python -IB tests/test_long_independent.py -v
```

## Raccord et calendrier

- L’appartenance commence à la date d’entrée et s’arrête avant la date de sortie. Deux entreprises portant un symbole réutilisé restent distinctes quand l’archive fournit deux clés. Une divergence d’appartenance, un intervalle superposé ou un changement d’unité sur des prix communs provoque un refus. Le prix marqué `carried-patch` reste absent.
- Les données anciennes couvrent le compte jusqu’en décembre 1996. Les suivantes prennent le relais en janvier 1997. Sur 53 années fictives et 47 titres, le compte continu compte 212 décisions. Les 100 premières retrouvent les décisions de la version arrêtée fin 1996 malgré une colonne supplémentaire. Les soldes concordent jusqu’à la veille de la liquidation. Au dernier jour de 1996, l’écart correspond exactement aux frais de liquidation évités dans cet exemple. La priorité des cibles précédentes se prolonge au trimestre suivant.
- Le compte recommencé en 1997 prend les vingt premiers sans priorité héritée. Il produit 112 décisions. Le rapprochement avec H50 compte les titres communs à date identique. Un changement volontaire d’une ancienne sélection de H53 provoque un refus.
- Le témoin S&P enchaîne 25 variations annuelles et 28 rapports de clôtures de décembre. Décembre 1996 sert une seule fois de point de raccord. Les prix de l’indice servant au bêta sont séparés de la référence dividendes compris. Le témoin French et le S&P repartent de 10 000 USD à la fin de l’année précédente pour chaque période.

## Décisions et comptes

Un calcul scalaire indépendant reproduit les rangs et scores. Les 505 cours doivent être observés pendant l’appartenance. Un rapport égal à 0,5 ou 2 est éliminatoire. Les 252 premières variations déterminent le bêta et les 231 suivantes le score résiduel. Les 21 dernières ne modifient que l’admissibilité. Les égalités indiscernables sont écartées. Permuter les colonnes, renommer les titres ou multiplier leurs historiques par des constantes positives ne change pas les choix dans les essais. Remplacer tous les cours et appartenances après une décision ne change ni les choix antérieurs ni les soldes et espèces à cette date.

Une seconde comptabilité en décimales, avec résolution du budget par dichotomie, retrouve les soldes journaliers, espèces, frais et décotes à 0,00000001 USD près dans sept scénarios. Le journal réconcilie le dépôt et la liquidation. Les exemples couvrent les changements de barème de 2001 et 2011, les achats bloqués, la détention suspendue, la sortie avec ou sans prix, les achats retardés et la liquidation sans cotation. Les frais centraux par sens sont de 0,50 %, 0,20 % puis 0,10 %. La décote réduit le produit de cession avant frais.

Le calcul sur 49 titres fictifs produit 36 comptes pour quatre périodes, 436 lignes de décisions, 113 soldes annuels avec points de départ et 44 décennies glissantes. Chaque décennie refait son premier choix sans positions. Le témoin initial conserve les premières cibles sous réserve des sorties et le témoin renouvelé répartit le capital sur les titres admissibles au classement.

## Portée et limites

- Un tirage direct reproduit les probabilités unilatérales et les quantiles sur 28 écarts logarithmiques annuels, pour 49 999 tirages circulaires de blocs de 1, 3 et 5 ans avec la graine 5254. Les douze diagnostics distinguent les deux périodes et les deux témoins. Le facteur 53 correspond au nombre d’inscriptions au moment de la revue. Les décennies se chevauchent et les périodes étaient connues. Une égalité ou une perte face au S&P en 1997–2024 entraîne un échec. Une avance reste non concluante. La continuité exige aussi de devancer le S&P dans chacune des deux sous-périodes.
- Le rapprochement des 1 103 intervalles, l’identité des sociétés réelles, les cours communs et la reproduction effective de H53 restent à contrôler sur les archives lors du calcul autorisé. Une source commune peut répliquer la même erreur. Les alias connus complètent les identifiants rétrospectifs sans constituer un historique exhaustif des symboles. Présenter les noms anciens comme tels uniquement si une pièce datée les confirme.
- La clôture suivante sert à la fois à valoriser les lignes et à calculer les quantités fractionnaires. Ce modèle suppose l’exécution exacte au cours de clôture et la disponibilité immédiate du produit des ventes. La sortie le premier jour d’absence et la décote faute de cours restent des conventions. Le prix ajusté est une unité de calcul. Ces hypothèses limitent la transposition à un compte individuel.
- La [classe Hypothese](../../../src/hypotheses.py) vérifie la déclaration avant la résolution, réserve le dossier et protège l’archive publiée. La vérification lit les pièces archivées sans relancer la sélection. Documenter toute interruption avant publication pour préserver la traçabilité du lancement unique.
