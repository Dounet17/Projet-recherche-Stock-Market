# H51 · Pièces et rapprochement des comptes du 21 décembre 2026

[Résultats et limites](RESULTATS.md) · [Graphique](lecture.html) · [Protocole](PROTOCOLE.md) · [Préparation des données](CONTROLE_AVANT_MESURE.md)

## Chronologie vérifiable dans le dépôt local

| Étape du 21 décembre 2026 | Révision | Objet |
|---|---|---|
| 16 h 10, heure de Paris | `ac5e5e2` | Fenêtres, règle principale, comparaison et transparence sur les dates déjà vues |
| 16 h 22, avant le calcul | `6641f71` | Programmes, [empreintes des entrées](sources/manifest.json), contrôle du passé et essais artificiels |
| 16 h 22, après le calcul | `5a04d6a` | [Archive unique des résultats](results/manifest.json) des deux fenêtres |
| 16 h 26 | `71afcee` | [Recalcul des comptes](audit.json) sur les pièces brutes avec une autre implémentation |

Ces révisions locales permettent de vérifier l’ordre des opérations. Elles ne constituent pas un préenregistrement auprès d’un tiers. Le [lecteur](../../../h51_extension_inputs.py) construit les tableaux des nouvelles dates. Le [lanceur](../../../extend_h51.py) appelle directement les fonctions de la [règle initiale](../../../../src/retail.py). L’identité des quatre fichiers de méthode avec le [manifeste de 2018–2024](../results/manifest.json) est obligatoire. Les autres variantes ne sont pas calculées.

## Quel document le compte pouvait-il utiliser ?

La date de dépôt doit précéder le premier jour civil du mois. La situation comptable seule ne suffit pas. Les liens SEC et les [résultats du contrôle des lignes](sources/holdings.csv) permettent de retrouver les rangs.

| Situation du fonds | Dépôt N-30D, heure de New York | Mois d’utilisation | Contrôle du même portefeuille |
|---|---|---|---|
| 30 septembre 2024 | [27 novembre 2024 à 10 h 51](https://www.sec.gov/Archives/edgar/data/884394/000119312424266771/d814670dn30d.htm) | Janvier à mai 2025 | [NPORT-P](https://www.sec.gov/Archives/edgar/data/884394/000175272424264697/0001752724-24-264697-index.htm) |
| 31 mars 2025 | [29 mai 2025 à 15 h 49](https://www.sec.gov/Archives/edgar/data/884394/000119312525130577/0001193125-25-130577-index.htm) | Juin à novembre 2025 | [NPORT-P](https://www.sec.gov/Archives/edgar/data/884394/000175272425125179/0001752724-25-125179-index.htm) |
| 30 septembre 2025 | [25 novembre 2025 à 17 h 03](https://www.sec.gov/Archives/edgar/data/884394/000119312525297563/0001193125-25-297563-index.htm) | Décembre 2025 à mai 2026 | [NPORT-P](https://www.sec.gov/Archives/edgar/data/884394/000141036825031962/0001410368-25-031962-index.htm) |
| 31 mars 2026 | [29 mai 2026 à 13 h 25](https://www.sec.gov/Archives/edgar/data/884394/000119312526247066/0001193125-26-247066-index.htm) | Juin à novembre 2026 | [NPORT-P](https://www.sec.gov/Archives/edgar/data/884394/000141036826055357/0001410368-26-055357-index.htm) |
| 30 septembre 2026 | [27 novembre 2026 à 15 h 59](https://www.sec.gov/Archives/edgar/data/884394/000119312526480231/d149828dn30d.htm) | Exclu | En-tête seulement |

Les fichiers complets des dépôts sont conservés localement. Le [collecteur](../../../collect_h51_extension.py) réutilise la pièce archivée si elle existe, sinon il télécharge la copie du dépôt via le miroir EDGAR de SEC-API. Il vérifie l’identifiant du fonds, le numéro du dépôt, le formulaire, la date de situation et la date de dépôt dans chaque en-tête. Le NPORT-P sert uniquement au contrôle, sans avancer le signal. Le classement respecte les lignes distinctes du fonds, y compris les actions de classe A et C d’Alphabet.

Les fichiers publics d’[appartenance au S&P 500](https://github.com/Johnbrick123/sp500-data/releases/tag/snapshot-2026-12) sont une reconstitution historique de tiers téléchargée en décembre. Les empreintes des fichiers correspondent à celles du projet. Les intervalles et les 42 listes vérifiées proviennent de la même publication. Leur accord est un contrôle de cohérence interne. Les classements individuels reposent sur les documents SPY publiés à chaque époque. Aucun nom de 2026 ne complète une liste antérieure.

## Pouvait-on remonter avant 1997 ?

Le [fonds SPY](https://www.ssga.com/us/en/intermediary/etfs/state-street-spdr-sp-500-etf-trust-spy) existe depuis janvier 1993. Dans les [pièces antérieures du projet](../../dated_spy/holdings.csv), le premier rapport N-30D utilisable est déposé le 4 mars 1996. Le premier signal possible à partir de ce rapport tombe donc en avril 1996.

Le 21 décembre 2026, une interrogation de couverture de l’[historique Alpaca](https://docs.alpaca.markets/us/reference/stockauctions-1) entre le 1ᵉʳ janvier 1993 et le 31 décembre 1996 a renvoyé **zéro date** pour chacun des huit codes d’époque `SPY, GE, T, XON, KO, MRK, MO, RD`. Pour SPY seul jusqu’au 31 décembre 2015, les 22 dates retournées vont du 1ᵉʳ au 31 décembre 2015. Les deux requêtes utilisent `feed=sip`, `asof=-`, `limit=1000` et n’ont aucune page suivante. Seules les bornes et les quantités de dates ont été examinées.

La documentation de [NYSE Daily TAQ, page 4](https://www.nyse.com/publicdocs/nyse/data/Daily_TAQ_Client_Spec_v4.3.pdf#page=4) signale des archives sous licence depuis 1993. Cette possibilité ne prouve pas que toutes les impressions d’enchère requises seraient identifiables pour les huit codes. Aucun fichier de cette source n’a été utilisé. L’année 1996 est déjà incluse dans l’[étude H53](../../early_rotation/RESULTATS.md). La conclusion porte donc sur les périodes et données identifiées ici, sans exclure l’existence d’autres archives.

## Prix, droits et indice

- Les [enchères SIP](https://docs.alpaca.markets/us/reference/stockauctions-1) donnent l’heure, le prix et la taille. Les [barres quotidiennes brutes](https://docs.alpaca.markets/us/reference/stockbars) peuvent pallier une absence de cours dans un signal ou une valorisation. Elles ne permettent aucune exécution. Le [calendrier NYSE](https://www.nyse.com/trade/hours-calendars) sert à contrôler les horaires. Aucun des 24 ordres des quatre comptes n’exploite un prix de secours. Les ventes finales de Microsoft et SPY sont communes aux deux fenêtres, ce qui donne 22 couples titre-date distincts.
- Après l’archivage des soldes, une [seconde collecte de clôtures](../../../check_h51_closes.py) chez Yahoo Finance couvre les neuf actions admissibles et SPY. Les 24 prix d’ordre concordent à moins d’un demi-centime. Sur 7 310 cours contrôlés, 7 309 sont à moins de 0,0051 $ de la première source, marge qui tient compte des demi-centimes et de leur représentation numérique. Un écart de 0,06 $ porte sur GOOG le 11 septembre 2025, sans impression d’enchère de type 6. Le prix brut utilisé est 240,72 $ contre 240,78 $ chez Yahoo. Ce jour figure dans la moyenne du 1ᵉʳ juin 2026 pour GOOG. Le second contrôle retrouve les 161 décisions de position par rapport à la moyenne et les 23 premiers titres. Les clôtures alternatives ne sont pas utilisées pour les performances. Les deux fournisseurs peuvent s’appuyer sur les mêmes transactions de marché.
- Les [opérations sur titres](https://docs.alpaca.markets/us/reference/corporateactions-1) ont été contrôlées par date de détachement, y compris les paiements traités plus tard. Les six dividendes crédités à H51 sur le compte continu correspondent aux annonces de [Meta en mars](https://investor.atmeta.com/investor-news/press-release-details/2025/Meta-Announces-Increase-in-Quarterly-Cash-Dividend/default.aspx) et [juin 2025](https://investor.atmeta.com/investor-news/press-release-details/2025/Meta-Announces-Quarterly-Cash-Dividend/default.aspx), de [Nvidia en septembre 2025](https://nvidianews.nvidia.com/news/nvidia-announces-financial-results-for-second-quarter-fiscal-2026), d’Alphabet en [décembre 2025](https://www.sec.gov/Archives/edgar/data/1652044/000165204425000087/googexhibit991q32025.htm) et [mars 2026](https://www.sec.gov/Archives/edgar/data/1652044/000165204426000012/googexhibit991q42025.htm), puis de [Microsoft en novembre 2026](https://news.microsoft.com/source/2026/09/15/microsoft-announces-quarterly-dividend-increase-7/). Le témoin SPY utilise [sept distributions](sources/spy_distributions.csv) du [classeur de State Street](https://www.ssga.com/library-content/products/fund-data/etfs/us/spdr-etf-historical-distributions.xlsx).
- Le S&P 500 Total Return utilise les 480 niveaux de clôture de [^SP500TR](https://finance.yahoo.com/quote/%5ESP500TR/history/), séance de départ comprise. Les bulletins de la Bourse de Lima, page 2, donnent [12 911,82 le 31/12/2024](https://documents.bvl.com.pe/pubdif/boldia/20241231.pdf#page=2), [15 220,45 le 31/12/2025](https://documents.bvl.com.pe/pubdif/boldia/20251231.pdf#page=2), [17 011,14 le 30/10/2026](https://documents.bvl.com.pe/pubdif/boldia/20261030.pdf#page=2) et [16 500,53 le 30/11/2026](https://documents.bvl.com.pe/pubdif/boldia/20261130.pdf#page=2). Utiliser ces niveaux publiés arrondis retrouve les deux capitaux de référence au centime. La ligne de l’indice de [State Street](https://www.ssga.com/us/en/intermediary/etfs/state-street-spdr-sp-500-etf-trust-spy) confirme les rendements arrondis de −3,00 % sur novembre et +8,41 % depuis fin 2025.

## Lire les journaux

Les [comptes](results/accounts.csv), [fins de mois](results/monthly.csv), [positions](positions.csv) et [contributions](contributions.csv) donnent leurs montants en dollars. Les rendements sont des fractions. Dans les fichiers, `base` désigne H51 et `spy` le témoin conservé. La colonne `window` distingue le départ fin 2024 et celui de fin octobre 2026.

Dans le [journal des ordres](results/orders.csv), `budget`, `limit`, `fee` et `flow` sont en centimes, `price` et `last` en dix-millièmes de dollar. Dans le [journal quotidien](results/daily.csv.gz), `mark` suit la même unité de prix, `benchmark` est en dollars et les autres montants sont en centimes. Une position vide indique des espèces. Dans les [décisions](results/decisions.csv), les listes séparées par une barre verticale respectent le rang du rapport.

Le [vérificateur séparé](../../../verify_h51_extension.py) n’importe aucun des modules de H51. Il relit les rapports de contrôle XML, les cours, les opérations et les écritures. En arithmétique décimale, il retrouve les 161 scores, les 23 choix, les 24 ordres et les 1 002 soldes des quatre comptes, y compris les quatre observations initiales. Aucun écart au centime. Une vérification logicielle distincte ne garantit pas une période indépendante ni une exécution réelle.

## Vérifier sans réexécuter la stratégie

Depuis la racine du dépôt, les deux premières commandes ne nécessitent aucune donnée de marché brute. Le premier test fonctionne avec la seule bibliothèque standard de Python.

```bash
python3 -IB tests/test_h51_extension_archive.py
venv/bin/python -IB reports/analyse_h51_extension.py
```

Pour les contrôles approfondis, les fichiers de marché sont conservés hors Git dans `data/h51_extension/pieces` et `data/h51_extension/controle`. La comparaison des dates de H24 utilise les colonnes d’identification du dossier de préparation du 2 décembre. Les commandes suivantes lisent les fichiers locaux, sans téléchargement ni simulation des deux nouvelles fenêtres.

```bash
venv/bin/python -IB reports/extend_h51.py --verify
venv/bin/python -IB reports/verify_h51_extension.py
venv/bin/python -IB reports/audit_h51_dates.py
venv/bin/python -IB tests/test_h51_extension.py
```

Les scripts de collecte conservent leurs requêtes dans le code. Une nouvelle collecte pourrait différer des pièces gelées, notamment si un fournisseur corrige un cours ou actualise un classeur. Il faut alors conserver séparément les deux versions pour expliquer l’écart. Aucune cotation brute de l’une des études antérieures n’est nécessaire pour le test de l’archive publiée.
