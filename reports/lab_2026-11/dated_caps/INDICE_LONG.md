# Clôtures de l’indice S&P 500 de 1970 à 2024

**Les 13 871 séances du calendrier de Kenneth French disposent toutes d’une clôture strictement positive.** L’extrait `data/dated_caps/gspc_long.parquet` commence le 2 janvier 1970 et se termine le 31 décembre 2024. Il couvre notamment les 7 552 séances de 1995 à 2024. Il contient uniquement les colonnes `date` et `close`, sans doublon ni interpolation. Les 6 825 clôtures de [l’archive antérieure](INDICE.md) sont conservées exactement, y compris toutes les décimales du fichier initial. Ce dernier reste inchangé.

L’indice de prix du S&P 500, appelé ^GSPC chez Yahoo Finance, sert à mesurer la sensibilité au marché. Il ne comprend aucun réinvestissement des dividendes. Aucun cours d’ETF, calcul de rendement, calcul de bêta ou lancement de stratégie n’intervient dans cette collecte du 21 décembre 2026.

## Sources retenues

| Période | Séances | Provenance |
|---|---:|---|
| 1970–1996 | 6 825 | Copie exacte de `gspc.parquet`, issue de [Yahoo Finance via OpenIntro](https://www.openintro.org/data/index.php?data=sp500_1950_2018). |
| 1997–2017 | 5 285 | Champ `close` du [jeu S&P 500 de Posit](https://posit-dev.github.io/great-tables/reference/data.sp500.html), dans cette [version épinglée du CSV](https://raw.githubusercontent.com/posit-dev/great-tables/175ddecfb6c4fa8c91fdae5a4863bf88b558e61e/great_tables/data/04-sp500.csv). Deux copies historiques de Yahoo confirment les clôtures au centième de point. |
| 2018–2024 | 1 761 | [S&P Dow Jones Indices via FRED](https://fred.stlouisfed.org/series/SP500). La [table quotidienne](https://fred.stlouisfed.org/data/SP500) documente cette période entière, y compris la fenêtre récente de comparaison du projet. |

Le [collecteur](../../collect_long_index.py) sélectionne les dates dans les octets reçus avant d’extraire les clôtures. Aucun cours postérieur à fin 2024 n’est converti ou conservé. Pour le calendrier de contrôle, seule la colonne `date` du fichier quotidien de [Kenneth French](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html) est lue, avec bornes appliquées au Parquet. Les jours sans observation de FRED, représentés par un point, sont écartés. Les dates restantes correspondent exactement aux 1 761 séances attendues.

## Comparaisons des prix de même date

Pour comparer les différentes précisions décimales, chaque clôture est arrondie au centième de point uniquement pour le contrôle. Le fichier livré conserve les nombres des sources choisies.

| Séries comparées | Séances communes | Écarts au centième | Plus grand écart absolu en points |
|---|---:|---:|---:|
| Archive 1970–1996 et Posit | 6 825 | 0 | 0,00 |
| [OpenIntro](https://www.openintro.org/data/csv/sp500_1950_2018.csv) et Posit du 2 janvier 1970 au 7 décembre 2018 | 12 346 | 0 | 0,00 |
| [Copie Yahoo de décembre 2019](https://raw.githubusercontent.com/fja05680/dow-sp500-100-years/f50e4612d69cf14e4ac8a20b7a42d29f0f081825/SP500.csv) et Posit du 2 janvier 1970 au 23 décembre 2019 | 12 608 | 0 | 0,00 |
| Posit et FRED de 2018 à 2024 | 1 761 | 9 | 5,29 |
| [Cboe SPX](https://cdn.cboe.com/api/global/us_indices/daily_prices/SPX_History.csv) et série retenue de 1975 à 2024 | 12 607 | 221 | 31,09 |

Les archives Yahoo ont un fournisseur commun. Leur concordance permet de vérifier les copies sans établir l’indépendance des sources. Posit offre aussi une série complète sur les 13 871 séances. Sur la partie récente, sa comparaison avec la série de S&P Dow Jones Indices a révélé neuf divergences, les 29 novembre 2018, 12 août 2019, 11 mai 2020, 2, 5, 6, 7 et 9 octobre 2020 et 11 août 2021. L’écart maximal intervient le 11 août 2021. Après ce contrôle, nous avons privilégié le fournisseur de l’indice via FRED pour **toutes** les séances de 2018 à 2024. Aucun remplacement au cas par cas n’a été effectué.

Cboe fournit une vérification complémentaire à partir de janvier 1975. Son fichier comporte une date supplémentaire le 27 septembre 1985 et omet le 31 décembre 1999. Sur les dates communes, les 221 écarts se répartissent en 105 jusqu’à fin 1996, 107 de 1997 à 2017 et 9 de 2018 à 2024. Pour quatre dates, la valeur Cboe concorde avec la clôture de la séance précédente de la série retenue, au centième de point. Il s’agit du 17 mars 1997, du 4 juin 1997, du 22 décembre 2000 et du 28 février 2019. Le 22 décembre 2000 concentre l’écart maximal. Ces coïncidences ne permettent pas d’en identifier la cause. Aucune valeur Cboe n’entre dans l’extrait final.

## Traçabilité

La commande `venv/bin/python -IB reports/collect_long_index.py` exige l’archive initiale, le calendrier de French et `curl`. Elle refuse d’écraser un extrait existant. Les empreintes SHA-256 des fichiers fixes sont vérifiées avant usage. Pour les sources évolutives, les empreintes portent sur les seules dates retenues par les filtres de chaque source et les clôtures au centième de point, triées par date, au format CSV sans en-tête.

| Fichier ou segment | SHA-256 |
|---|---|
| `gspc.parquet` initial | `811e216af1e798e262c3dfa76b88a9bce41328d1f369f6cc4533f30ec46efc20` |
| Posit | `4b8dc86d688e195c4da5f8d3b5e898cfac5aac9ac5a28fcc9cd65cc9cc886698` |
| FRED 2018–2024 | `6f5d63c33981b7b26fa01cf76b548b06a872353e41ec13b7223cf05b97bf841a` |
| Cboe 1975–2024 | `64b42c2fbb3d848adda06d089b87be8363688bf3c01fb661d8b3c4e7e1d80dea` |
| `gspc_long.parquet` livré | `deea39d81b33c44cc8e0e69cdd8e2ace2c3eaf5e3473e72e96c661997918ff55` |

La [fiche FRED](https://fred.stlouisfed.org/series/SP500) précise que l’historique quotidien en ligne est limité à dix ans et que la reproduction est restreinte. L’extrait reste local, hors Git. Une reconstruction ultérieure peut devenir impossible par ce canal lorsque les premières dates sortiront de cette fenêtre. Les empreintes des deux archives Yahoo figurent dans [la note antérieure](INDICE.md).
