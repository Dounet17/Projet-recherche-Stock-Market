# H47 à H50 · Revue indépendante avant lancement

Le 21 décembre 2026. **Aucun blocage restant** au regard du [protocole](PROTOCOLE.md) précisé avant calcul. Relecture du code des collectes, des entrées, des sélections, de la comptabilité, de l'inférence et du lanceur. Tous les contrôles ci-dessous emploient des observations fictives. Aucun fichier de marché, de résultat ou réservé n'a été ouvert pour cette revue. Elle ne certifie donc ni les observations historiques ni une surperformance.

## Contrôles reproductibles

Les dix tests [indépendants](../../../tests/test_public_independent.py) et les huit tests [du moteur](../../../tests/test_public_rotation.py) réussissent. Les deux fichiers sont exécutables séparément avec `venv/bin/python -IB`.

- **H47 et H48.** Limite stricte au premier jour civil, borne de 18 mois incluse et retard d'un mois vérifiés. À situation identique, la première publication prime. Les sept ou dix rangs sont arrêtés avant tout retrait de candidat. L'historique de 200 clôtures et l'appartenance actuelle précèdent le classement à 126 intervalles. Une place refusée par le filtre reste en espèces. Les témoins conservent leurs dénominateurs.
- **H49.** Les 253 clôtures, le départage alphabétique et le refus d'une place sans tendance annuelle positive ont été testés. Un essai complémentaire en mémoire vérifie le détachement d'un dividende, sans réappliquer une division déjà contenue dans les cours, et le chemin alternatif ajusté.
- **H50.** Bêta recalculé par régression sur les 252 premières variations, puis 231 résidus avec écart type d'échantillon. Les 21 dernières variations ne modifient que l'admissibilité. Tests aux deux bornes exclues, en cas d'interruption d'appartenance, de dispersion nulle et d'égalité parfaite ou partielle. Permuter les colonnes ne décide pas d'un ex æquo. La priorité s'arrête au rang 40. Seuls les classements sont mis en cache entre redémarrages.
- **Chronologie et caisse.** Modifier les prix, l'indice, les appartenances et les publications futurs laisse les décisions et soldes antérieurs inchangés sur le panel testé. Une dichotomie indépendante retrouve les positions sur 100 budgets avec titres bloqués. Tests des frais aux quatre millésimes 2000, 2001, 2010 et 2011, du retard, de la vente avant achat avec budget en dollars figé, des cours absents, d'une sortie suivie de réadmission, de la décote finale et d'une perte intégrale sans réinvestissement.

## Contrôle complémentaire du lanceur

Essai ponctuel en mémoire, avec chargeurs et écritures remplacés, sur 72 séries artificielles de 1992 à 2024, dont neuf servant aux secteurs. Le calendrier fictif comporte les jours de semaine et un dépôt annuel est omis. Les quatre règles produisent **141 comptes, 28 545 observations mensuelles avec bases, 2 972 décisions et 93 fenêtres de cinq ans**. Pour chacun des 20 comptes centraux, les mouvements signés du journal et les frais reconstituent toutes les caisses quotidiennes à 0,000001 USD près. Les fins de mois concordent.

Sur les écarts logarithmiques mensuels fictifs avant 2018, les douze combinaisons de règle et de taille de bloc ont été recalculées par sommes cumulées circulaires. Avec PCG64 de graine 4750 et 49 999 tirages, les valeurs p concordent exactement, les bornes annualisées à 10⁻¹² près. La contre-épreuve comprend 252 mois pour les actions, 216 pour les secteurs. Le dernier bloc de 24 mois est tronqué à 12 mois pour les actions. Holm porte sur les quatre règles par longueur de bloc. Seuls les blocs de douze mois déterminent le verdict. Les 27 combinaisons de seuils et d'égalités testées confirment les huit exigences de surperformance stricte et le rejet d'une valeur p corrigée égale à 0,05.

## Corrections avant lancement et limites

La revue a conduit à sécuriser les dates antérieures au calendrier, l'ordre original des dépôts, la pondération à 5 % du témoin initial H50 incomplet, l'annulation d'un achat après retrait temporaire et le solde nul, y compris les résidus d'arrondi après perte totale. Le lanceur accepte un mois sans publication et sans cible, traite une ruine comme un échec avec p égale à 1 et publie le nombre de séances investies.

Les identifiants rétrospectifs servent au raccordement. Les archives peuvent conserver des erreurs d'identité, de sortie, de prix ou d'ajustement des distributions. Les contrôles de couverture inscrits dans le code ne constituent pas une certification indépendante de ces données. La disponibilité d'un prix de retrait, les décotes, les frais, les fractions et la possibilité de réemployer les ventes au même fixing restent des hypothèses économiques. La comparaison aux deux témoins est nécessaire pour attribuer un avantage à la rotation.

La période antérieure a déjà servi à d'autres recherches. Les fenêtres se recouvrent, les blocs supposent des dépendances suffisamment courtes et Holm ne couvre ici que quatre hypothèses. Même une réussite historique demanderait une confirmation prospective. L'étape suivante est la vérification indépendante des journaux archivés après l'unique lancement.
