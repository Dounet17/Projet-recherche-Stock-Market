# Clôtures de l’indice S&P 500 de 1970 à 1996

**Les 6 825 clôtures correspondent aux 6 825 séances du calendrier de Kenneth French.** L’extrait local `data/dated_caps/gspc.parquet` contient seulement `date` et `close`, du 2 janvier 1970 au 31 décembre 1996. Aucune séance manquante ou supplémentaire, aucun doublon et aucune clôture nulle ou négative. Aucune interpolation.

La série est destinée au seul indicateur de sensibilité au marché de H53, appelé bêta. Il s’agit du [S&P 500 de prix, symbole ^GSPC](https://finance.yahoo.com/quote/%5EGSPC/history/), sans réinvestissement des dividendes. Cet indice ne fournit ni le prix d’exécution d’un fonds ni une référence de placement à dividendes réinvestis. L’extraction du 21 décembre 2026 n’a calculé aucun rendement ni aucun indicateur.

## Sources et contrôle

L’API Yahoo a répondu HTTP 429. Les archives suivantes conservent deux extractions datées de Yahoo Finance.

- [OpenIntro](https://www.openintro.org/data/index.php?data=sp500_1950_2018) identifie Yahoo Finance comme fournisseur de ses observations quotidiennes. Le [CSV source](https://www.openintro.org/data/csv/sp500_1950_2018.csv) fournit la colonne `Close`, conservée sans arrondi.
- Le [dépôt historique de fja05680](https://github.com/fja05680/dow-sp500-100-years) identifie explicitement le symbole ^GSPC. Sa [copie arrêtée en décembre 2019](https://raw.githubusercontent.com/fja05680/dow-sp500-100-years/f50e4612d69cf14e4ac8a20b7a42d29f0f081825/SP500.csv) sert de contrôle sur chaque séance.
- Seule la colonne des dates du fichier quotidien de [Kenneth French](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html) du projet est utilisée, avec bornes appliquées à la lecture Parquet.

Le [collecteur](../../collect_early_index.py) vérifie les empreintes des CSV téléchargés en mémoire. Il reconnaît la date au début de la ligne avant d’en extraire la seule clôture si l’année appartient à 1970–1996. Aucune clôture extérieure à cette fenêtre n’est convertie ou enregistrée. Les prix de même date concordent au centième de point pour les 6 825 séances. L’écart absolu maximal est inférieur à 0,0000005 point. Ce contrôle vérifie la cohérence de deux copies d’un même fournisseur. Une éventuelle erreur commune de Yahoo resterait indétectable.

## Reproduction

La commande `venv/bin/python -IB reports/collect_early_index.py` exige le calendrier local de French, `curl` et l’absence d’un extrait existant. Les empreintes SHA-256 permettent de détecter un changement de version.

| Fichier | SHA-256 |
|---|---|
| CSV OpenIntro | `71835dbbd3b35058dc673db07b6500b9146034dde765225120a203ef1b2ae667` |
| CSV de contrôle | `6836bc88f522e1e204c1c703baff5667ea2b3586c8711052deb689c52e2c6d17` |
| `gspc.parquet` | `811e216af1e798e262c3dfa76b88a9bce41328d1f369f6cc4533f30ec46efc20` |
