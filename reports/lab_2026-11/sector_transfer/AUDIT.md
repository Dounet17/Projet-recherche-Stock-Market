# Revue indépendante de H39 avant lancement

Le 21 décembre 2026, lecture du [protocole](PROTOCOLE.md), du lanceur et du moteur de H36. Aucun rendement sectoriel historique consulté par l'auditeur.

**Avis favorable à la contre-épreuve descriptive.** Les deux tests de `venv/bin/python -I tests/test_sector_transfer.py` passent. Un second calcul indépendant sur des séries artificielles comportant des samedis jusqu'en 1952 a reproduit la valeur finale de H39 dans les quatre scénarios et les 852 variations logarithmiques mensuelles centrales.

- Les rôles de BusEq, NoDur, Utils et Hlth sont ceux annoncés. Les niveaux de fin de mois incluent les gains accumulés jusqu'à cette date. La décision repose sur le dernier mois terminé.
- La première clôture du mois suivant sert à l'opération. Son mouvement depuis la clôture précédente revient au portefeuille détenu avant l'ordre. L'acheteur commence à gagner ou perdre à la séance suivante. Le décalage évite de capter la réaction déjà incluse dans l'ordre.
- Le passif garde BusEq, avec coût initial et coût final. La fréquence d'annualisation des statistiques quotidiennes dépend du calendrier de la fenêtre. La comparaison appariée utilise les 852 mois de l'ensemble, les blocs circulaires de douze mois, 19 999 tirages et la graine 39. Le seuil de 0,025 et les conditions économiques du protocole doivent être appliqués à la lecture des résultats.
- Cette extension mesure le transfert d'un mécanisme à une autre époque et à un autre panier. Elle ne permet pas de confirmer une règle sur le Nasdaq-100. Les coûts internes et l'accès aux portefeuilles sectoriels historiques ne sont pas établis. La période et le secteur ont été choisis après examen de H36.
