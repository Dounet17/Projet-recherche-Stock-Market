# Contrôle des logiciels et des sorties publiées

Versions employées pour cette relecture du 21 décembre 2026. Le Python du projet est en version 3.12.3, avec NumPy 2.5.4, pandas 3.0.6, PyArrow 26.0.0 et SQLite 3.45.1. Les parcours utilisent le Python disposant de Playwright 1.60.0. Les résultats des essais logiciels portent sur cet environnement.

## Lecture des archives

Depuis la racine du dépôt, ces commandes produisent leur bilan CSV sur la sortie standard. Ajouter `--details` pour voir également les sorties des programmes vérifiés. Les sources de marché locales non distribuées sont nécessaires à plusieurs programmes. Ne pas lancer un calcul de stratégie pour les remplacer.

```bash
venv/bin/python -IB reports/control_lab.py rotations
venv/bin/python -IB reports/control_lab.py autres
venv/bin/python -IB reports/control_lab.py tests
python3 tests/browser_matrix.py
```

| Groupe | Portée | Résultat et relevé |
|---|---|---|
| Rotations | Empreintes, décisions, comptes, témoins, diagnostics numériques | [22 commandes sur 22](../rotations/controles.csv) |
| Autres | Analyses antérieures, chronologie, droits, prix, financements, contributions et relecture séquentielle de H51 | [15 commandes sur 15](autres.csv) |
| Tests Python | 78 fichiers de tests, y compris les exemples fictifs et les contrôles du catalogue | [859 tests, aucune erreur, aucun échec ni test ignoré](tests.csv) |
| Site | 22 parcours par moteur dans Chromium 148.0.7778.96, Firefox 156.0 et WebKit 26.4 | [66 exécutions réussies](navigateurs.csv) |

Les mêmes parcours sont répétés sur trois moteurs. Ils ne représentent donc pas 66 comportements distincts. Les 2 118 comptes ont été ouverts dans le comparateur sur les 52 couples de dates du catalogue. On vérifie montant, référence, source, note et absence de remise artificielle à 10 000 USD. Le test du journal de H51 parcourt les deux calendriers jusqu’au dernier ordre. Les tests de navigation bloquent HTTP et HTTPS. Avec WebKit, l’option « hors connexion » propre au moteur bloque aussi les URL locales, d’où le filtrage des requêtes réseau. Les exécutables de Firefox et de WebKit ont été indiqués explicitement dans cet environnement. Voir le [guide du catalogue](../../../../web/README.md).

Le [lanceur](../../../control_lab.py) appelle les cinq anciens programmes de calcul uniquement avec `--verify`. Il bloque des accès accidentels via les événements Python d’ouverture de fichier et de connexion, sans prétendre isoler les bibliothèques natives. Les tests logiciels utilisent notamment des exemples artificiels, des contrôles de documents et des vérifications sur les archives historiques. Ils ne correspondent pas à 859 hypothèses ni à des tests sur 859 périodes indépendantes.

## Limites d’accès

Le contrôle a utilisé les résultats et cours de marché allant au plus tard au 31 décembre 2024. Les documents actuels de provenance peuvent porter une date plus récente. Des annonces anciennes précisent des échéances de paiement en 2025, sans observation d’un rendement ultérieur. Les champs du registre décrivent aussi des périodes réservées.

Lors de la première exploration des tests, trois suites utilisaient le lecteur historique de `lab.load_panel`. Celui-ci pouvait charger en mémoire un fichier Parquet mêlant les périodes, puis écartait les dates postérieures à 2024 avant de retourner les valeurs aux tests. Aucun rendement de ces dates n’a servi au travail. La relecture complète a été répétée avec le filtre appliqué dans la requête Parquet et un contrôle des dates reçues. Le fichier du moteur historique n’a pas été modifié. Les trois suites concernées sont `test_experiment.py`, `test_price_audit.py` et `test_universe_data.py`.

Une autre suite importait un module qui cherchait un calendrier dans le répertoire réservé. Le contrôle a refusé cette ouverture. Le [test](../../../../tests/test_remaining_studies.py) emploie désormais un calendrier artificiel à l’import. Aucun nouveau contrôle de performance n’a été fait sur la réserve dédiée, le suivi de H24, un compte de courtage ou une année après 2024. Les [tests du lanceur](../../../../tests/test_control_lab.py) vérifient aussi les protections contre ces accès.

## Reconstruire sans les bases de marché

La commande suivante a été testée dans une extraction de la révision `f4cf481` qui ne contenait ni `data/`, ni base SQLite, ni catalogue HTML à l’entrée. La page du comparateur conserve les trajectoires. Les trois CSV du registre, des mesures et des distributions de SPY, le dossier de vérification, les gabarits et le code de lecture complètent les entrées. Le résultat reconstitué est identique octet pour octet au catalogue et à la base publiés, avec les versions logicielles indiquées.

```bash
venv/bin/python -IB reports/build_catalogue.py --depuis-export
```

Pour refaire ce contrôle sans remplacer les fichiers du projet, extraire uniquement ces entrées dans un dossier temporaire. Cette commande demande une version enregistrée dans Git. Les éventuels fichiers de travail locaux restent en place.

```bash
set -eu
racine=$(pwd)
copie=$(mktemp -d)
lab=reports/lab_2026-11
git archive --format=tar HEAD -- \
  src/catalogue.py src/registry.py reports/build_catalogue.py reports/catalogue.sql \
  reports/catalogue_checks.py reports/catalogue_verdicts.py reports/catalogue_template.html \
  reports/catalogue_verifications.js web/toutes_hypotheses.html \
  "$lab/registre_hypotheses.csv" "$lab/mesures_sans_portefeuille.csv" \
  "$lab/retail/spy_distributions.csv" "$lab/controle_2026-12-21" | tar -xf - -C "$copie"
(
  cd "$copie"
  "$racine/venv/bin/python" -IB reports/build_catalogue.py --depuis-export
  cmp "$racine/web/catalogue.html" web/catalogue.html
  cmp "$racine/web/hypotheses.sqlite" web/hypotheses.sqlite
)
```

Le [bilan imprimable](../BILAN.pdf) est construit par `python3 -B reports/build_audit_brief.py` avec Chromium et les polices Noto Sans et Noto Serif. Il lit la base ouverte en lecture seule. La date de génération du PDF peut différer à la reconstruction. Les [empreintes de la publication](affichages.sha256) concernent les fichiers originaux de cette revue, avant toute nouvelle génération.

```bash
sha256sum --check reports/lab_2026-11/controle_2026-12-21/execution/affichages.sha256
```

Le détail du protocole d’évaluation se trouve dans la [méthode de contrôle](../METHODE.md). Le [bilan de recherche](../RESULTATS.md) distingue les comptes reproduits des conclusions réellement étayées.
