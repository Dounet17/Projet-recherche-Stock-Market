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
