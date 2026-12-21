# Une fiche par hypothèse, un moteur par type de test

**Oui pour un cycle commun. Les mesures dépendent de la question posée.** H51 négocie une action à la fois, H53 rééquilibre vingt lignes chaque trimestre. H09 mesure la réaction à une annonce et H26 évalue des probabilités. Leur imposer à toutes une courbe annuelle reviendrait à inventer des opérations pour les deux dernières.

La fiche doit répondre à cinq questions. Quelle était l’idée ? Sur quelles données a-t-elle été conçue ? Quelle comparaison avait été prévue ? Quel résultat a été mesuré, dans quelle unité ? Où retrouver le protocole et les observations ?

## Les outils déjà présents

- [Le registre](registre_hypotheses.csv) garde l’identité, la question, l’origine, le nombre maximal de variantes, le protocole et le verdict. [La fonction de contrôle](../../src/registry.py) indique quelle étude est ouverte à un nouveau calcul.
- [Le moteur d’expériences](../../src/experiment.py) reçoit des poids par date et par titre. Il s’appuie sur [le laboratoire](../../src/lab.py) pour traiter la négociabilité, les frais, le futur dissimulé et des témoins. D’autres travaux emploient des fixings, des ordres en titres entiers ou des fenêtres d’annonces.
- [Le générateur du comparateur](../build_overview.py) dispose déjà de lecteurs des anciens résultats. C’est le bon endroit pour faire converger les formats en lecture. Les anciens journaux restent les pièces de référence.

## Trois interfaces possibles

### 1. Une classe autonome

```python
h = Hypothese("H51")
fiche = h.visualiser()
# Pour une étude nouvelle uniquement
resultat = nouvelle_hypothese.tester(donnees)
```

La classe retrouve les données, produit les choix, calcule le résultat et l’affiche. L’entrée est courte. En contrepartie, la méthode de lecture et les opérations coûteuses vivent dans le même objet. Les cas sans portefeuille et les calculs qui traitent plusieurs hypothèses ensemble demandent vite des exceptions.

### 2. Un moteur paramétré par le type de résultat

```python
choix = moteur.resoudre()
statut = moteur.tester(choix, dossier)
controle = moteur.verifier(dossier)
```

Pour un portefeuille, le premier résultat est un calendrier de positions. Pour un modèle de probabilités, ce sont des prévisions datées. Le moteur connaît les particularités de la famille et son test statistique. L’exécution commune peut imposer le registre et l’archivage. L’auteur d’une nouvelle étude peut réutiliser un moteur existant. Toute famille réellement nouvelle demande un lecteur du résultat.

### 3. Un catalogue de faits observés

```sql
SELECT id, titre, statut, type_resultat
FROM hypothese
ORDER BY id
```

Le catalogue relie une hypothèse à zéro, un ou plusieurs comptes, chaque compte à une période, un scénario et une suite de soldes, et les études sans portefeuille à leurs mesures. La lecture est rapide et peut fonctionner sans environnement de calcul. Une base de lecture ne contrôle pas à elle seule une expérience, la chronologie des ordres ou le choix de l’échantillon.

## Choix retenu

Garder **la simplicité de la fiche**, associer un moteur à la nouvelle étude et générer un catalogue en lecture séparée. Le registre et les résultats figés font autorité. SQLite est un index qu’on peut reconstruire. Le HTML embarque ses données pour rester utilisable en ouvrant le fichier sans serveur.

```text
Registre + protocole
        │
        ├── Nouvelle étude → choix datés → mesures et témoins → archive vérifiée
        │                                                        │
        └── Anciennes études → lecture des archives ──────────────┤
                                                                 ↓
                                               Catalogue SQLite et pages hors ligne
```

Le test scientifique et la vérification d’une archive sont deux opérations distinctes. Le test répond à la question déclarée. La vérification contrôle les fichiers et leurs cohérences. Une vérification réussie d’un essai négatif ne change pas son verdict. Afficher une période plus courte ne relance aucun calcul. Le site doit distinguer un véritable redémarrage, une courbe ramenée à 10 000 $ et un solde seul.

## Limites à garder explicites

Les journaux anciens n’ont pas tous la même granularité. Un verdict peut concerner un test d’événement ou un seul portefeuille parmi plusieurs centaines. Une fiche doit séparer les témoins et les variantes du résultat jugé. Le calendrier du test, les sources et le niveau de preuve restent attachés à la fiche. Une nouvelle hypothèse qui modifie les règles après observation des résultats reçoit son propre identifiant.

## Interface livrée le 21 décembre 2026

Les deux pages utilisent le même export des résultats archivés. Le [catalogue](../../web/catalogue.html) montre une fiche par entrée du registre. Le [comparateur](../../web/toutes_hypotheses.html) superpose les trajectoires disponibles, y compris les travaux exploratoires. La [base SQLite](../../web/hypotheses.sqlite) répond aux requêtes sans charger ni moteur ni données de marché brutes. Chaque montant et chaque filtre garde sa signification.

| Niveau | Ce qu’on peut demander | Cas concret |
|---|---|---|
| Étude et protocole | Verdict prévu, origine des données, antériorité des pièces | H51 reste non concluante quel que soit le calendrier affiché |
| Série | Règle principale, témoin ou variante | `h51-base` et `h51-delay` sont deux séries de H51 |
| Compte | Période, montant initial, valeur finale, frais, source | `h55-base` a quatre départs et fins archivés |
| Observations | Soldes, années, décisions, ordres, mesures dans leur unité | H26 publie des probabilités, H10 des soldes sans courbe |
| Vérifications | Niveau de relecture, réserves, comparaisons, décomposition de la valeur | L’origine des 21 639,27 $ d’écart de H51 décalée est vérifiable par poste ou par année |

### Lire les archives

Exemple exécutable depuis la racine du dépôt avec `venv/bin/python -IB`. Le [lecteur](../../src/catalogue.py) n’ouvre que la base en lecture seule. La bibliothèque standard Python suffit.

```python
import sys
sys.path.insert(0, "src")
from catalogue import Catalogue

with Catalogue() as db:
    fiche = db.fiche("H51")
    print(fiche["titre"], fiche["verdict"], fiche["verification"]["limite"])
    compte = next(c for c in fiche["comptes"] if c["serie"] == "h51-delay")
    identifiant = compte["compte_id"]
    print(compte["final"], compte["benefice"], compte["avance"])
    print(db.annuel(identifiant)[-1])
    print(db.journal("H51", "2018-01")[0])
    print(db.ordres("H51", "2018-01", scenario="delay")[0])
    print(db.situations("H51", scenario="delay")[0])
    controle = db.diagnostics(identifiant)
    print(controle["tresorerie"])
    print(controle["temoins"])
    print(db.comparaison_spy()["capital"])
    print(db.fiche("H26")["mesures"][0])
```

Utiliser le triplet `serie, debut, fin` pour retrouver le même compte après reconstruction. Un identifiant numérique est local à une base donnée. Les capitaux, gains, avances, montants d’ordre et contributions sont en dollars américains. Les soldes de `tresorerie` et les colonnes portant le suffixe `_centimes` sont en centimes. Une mesure sans portefeuille a sa propre unité. Une valeur p est une fraction entre 0 et 1.

```sql
SELECT c.serie, c.debut, c.fin, round(c.final,2) AS capital,
       round(c.benefice,2) AS benefice, round(c.avance,2) AS ecart_indice,
       h.verdict, c.test_reussi, v.niveau
FROM comparaison AS c
JOIN hypothese AS h ON h.id=c.hypothese_id
LEFT JOIN verification AS v USING(hypothese_id)
WHERE c.serie IN ('h51-base', 'h51-delay', 'h51-spy')
ORDER BY c.serie
```

Le [schéma](../catalogue.sql) sépare `regle_reussie` du résultat `test_reussi` sur les bornes exactes de l’étude. La colonne `principal` désigne la règle centrale de la série. Elle peut avoir échoué. Les filtres de validation se fondent sur le verdict du registre et la portée de l’épreuve, jamais sur la hauteur de la courbe. La table `verification` et la table `chronologie` décrivent le travail de contrôle. Les tables `diagnostic`, `probabilite`, `sensibilite_indice`, `indice_historique`, `tresorerie`, `droit`, `attribution` et `contribution_annuelle` concernent le compte exact. Une table absente du diagnostic d’un compte apparaît comme une liste vide ou une valeur nulle dans le lecteur.

### Contrôles au niveau d’un compte

Le paramètre de `diagnostics` est le numéro d’un compte dans la base ouverte. Une liste vide ou une valeur absente signale une question non traitée pour cette combinaison de période et de variante. Il n’y a pas de report automatique de la réponse du compte central sur une autre variante.

| Question | Tables principales |
|---|---|
| Le texte précède-t-il les résultats ? | `verification` et `chronologie` par étude |
| Comment le solde d’une ancienne étude a-t-il été retrouvé ? | `relecture_compte` pour 419 comptes |
| Les courbes de sept ans restent-elles convaincantes ensemble ? | `diagnostic`, 528 comptes et le contraste des calendriers H51 |
| Quels montants et titres H51 possédait-elle juste avant la décision ? | `situation_choix`, `ordre`, `reglement`, `droit`, `tresorerie` |
| Sur quelles années H51 devance-t-elle SPY ? | `comparaison_passive`, `comparaison_passive_an`, `comparaison_passive_bloc` |
| Où se situent les comptes tirés au hasard de H51 ? | `groupe_aleatoire` rattaché à la règle centrale |
| À quoi tient l’avance finale ? | `attribution` et `contribution_annuelle` pour H51, `segment_rotation` et `contribution_rotation` pour H53 et H55 |
| Quelles ambiguïtés de cotation, de taille ou de financement subsistent ? | `ecart_cotation`, `financement`, `quantite_implicite` |
| Le résultat dépend-il de la référence et des blocs ? | `probabilite`, `indice_historique`, `sensibilite_indice`, `indice_cumule`, `rendement_spy` |

Exemple de lecture des sept années du compte H51 décalé dans SQLite.

```sql
SELECT a.an, round(a.compte_pct,2) AS h51,
       round(max(CASE WHEN a.reference='spy' THEN a.temoin_pct END),2) AS spy,
       round(max(CASE WHEN a.reference='sp500' THEN a.temoin_pct END),2) AS sp500
FROM comparaison_passive_an AS a
JOIN comparaison AS c USING(compte_id)
WHERE c.serie='h51-delay' AND c.debut='2018-01' AND c.fin='2024-12'
GROUP BY a.an, a.compte_pct ORDER BY a.an
```

### Tester et vérifier

Seule **H55** utilise à ce stade le [contrat commun de calcul](../../src/hypotheses.py) de bout en bout. Les études antérieures gardent leurs lanceurs et leurs archives pour que leur résultat reste reproductible. Les trois opérations du [moteur de H55](../run_long_rotation.py) sont `resoudre()`, `tester(choix, dossier)` et `verifier(dossier)`.

- `Hypothese.charger("H55")` lit la déclaration au registre. L’objet représente une étude identifiée.
- `hypothese.tester(moteur, sources=..., code=...)` orchestre la résolution, le test économique, le manifeste et la vérification pour une étude autorisée au calcul. Il ne faut pas s’en servir pour consulter une étude achevée.
- `hypothese.verifier(moteur)` vérifie les sorties déjà publiées. L’option `sources=True` confronte aussi les empreintes des fichiers locaux d’entrée et du code avec le manifeste. La commande de simple contrôle est `venv/bin/python -IB reports/run_long_rotation.py --verify`.

### Importer une archive existante

Le [lecteur commun](../overview_native.py) part du protocole et de son répertoire voisin `results/`. Il recoupe la déclaration, le verdict et les empreintes des sorties lues avec `manifest.json`. Le [fichier de libellés de H55](long_rotation/catalogue.json) est une aide à la lecture. Il ne produit aucun chiffre.

- Pour un portefeuille, fournir `monthly.csv` ou `monthly.csv.gz` avec `period,case,month,net`. Chaque compte commence à 10 000 le mois précédant la première période rémunérée. Les mois se suivent sans trou. La règle centrale s’appelle `base`. La période globale s’appelle `full` par défaut. Le sommaire `accounts.csv` donne `period,case,net`. Les autres champs éventuels comprennent `fees,orders,drawdown,sp500,income`.
- Pour une étude de prévision, d’opération ou d’événement, fournir `mesures.csv` avec `periode,indicateur,valeur,unite,decimales`. Les mesures historiques déjà publiées restent référencées dans [le relevé des résultats sans portefeuille](mesures_sans_portefeuille.csv).
- Un succès nécessite encore l’identification explicite de la règle, des dates et du degré de validation dans `SUCCESSES` du [contrôle commun aux deux pages](../catalogue_verdicts.py). Aucun classement du graphique ne s’attribue ce rôle.

Le [guide du site](../../web/README.md) donne les commandes de reconstruction. Le [plan de vérification](controle_2026-12-21/METHODE.md) et les [contrôles historiques](controle_2026-12-21/RESULTATS.md) exposent les limites des calculs.
