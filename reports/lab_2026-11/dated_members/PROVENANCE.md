# Actions du S&P 500 de 1992 à 2024

**La clôture de la séance suivante est le seul des deux horaires étudiés qui couvre presque toute la période.** L’archive ne fournit aucune ouverture de membre avant janvier 1995. Trois grands titres des premiers états SPDR n’ont jamais d’ouverture disponible. L’étude de couverture du 21 décembre 2026 ne calcule aucun rendement, ne classe aucun titre en fonction de sa performance et ne lance aucune stratégie.

## Extraction

Les intervalles et les cours sont issus de la [version datée de Johnbrick123](https://github.com/Johnbrick123/sp500-data/releases/tag/snapshot-2026-12). Leurs deux empreintes SHA-256 sont identiques à celles de [H40](../historical_members/sources.json). Les instantanés de composition et le contrôle de recyclage des codes viennent de la même version. Les empreintes des téléchargements et des extraits bornés figurent dans [sources.json](sources.json).

Le collecteur écarte les ETF. Il filtre les Parquet dans Arrow avant lecture des prix en Python, du 1ᵉʳ janvier 1992 au 31 décembre 2024 inclus et pour les seules étiquettes des membres. Les fichiers complets temporaires sont supprimés. Au repérage initial de cette nouvelle source, avant le rappel de la réserve H30/H31, une requête sur le symbole SPY avait servi à contrôler les dates et le nombre d’observations disponibles. Aucun cours de cet ETF n’a été affiché ou conservé, aucun rendement n’a été calculé. Aucune archive réservée du projet n’a été ouverte. Les états du fonds ne servent ici qu’à identifier les actions détenues.

Les données brutes restent localement dans `data/dated_members/`.

| Fichier | Sens |
|---|---|
| `calendar.csv` | 8 311 dates de cotation du 2 janvier 1992 au 31 décembre 2024. Seule la colonne des dates du fichier quotidien de [Kenneth French](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html) du projet est lue. |
| `membership.parquet` | 1 292 intervalles `ticker, start, end`. Début inclus, fin exclue. Débuts antérieurs ramenés au 1ᵉʳ janvier 1992 et fins au-delà de la borne masquées par `NaT`. |
| `members.parquet` | Instantanés fournis aux dates de changement. Les 1 374 108 couples date-code de 2 743 séances concordent exactement avec les intervalles. Il s’agit d’un contrôle interne à la source. |
| `prices.parquet` | 6 321 463 couples distincts `date, ticker` sur le calendrier. Les autres champs sont `open, high, low, close, volume, adj_close, dividends, stock_splits, source`. Prix avant entrée et après sortie conservés lorsqu’ils existent, par exemple pour une moyenne historique ou une vente ultérieure. |
| `statement_checks.csv` | Contrôle indépendant des lignes SEC, avec détail local des prix. Les quantités détenues dans les états du fonds ne donnent pas le nombre total de titres en circulation des sociétés. |

Les 1 258 étiquettes couvrent 1 256 membres au moins une séance. Les deux intervalles de `CVN-199112` et `MHC-199112` s’achèvent le 2 janvier 1992, date exclue. La composition varie de 498 à 508 lignes par séance. Ni la première ni la dernière date de prix ne définit l’appartenance. Un dépôt n’est connaissable qu’après publication, même quand son tableau porte une date antérieure. Ainsi, l’annexe arrêtée au 31 décembre 1994 n’a été déposée que le 19 janvier 1996.

## Couverture et horaires d’ordre

| Couples action-séance | Effectif attendu | Clôture disponible | Ouverture disponible |
|---|---:|---:|---:|
| Toutes les séances d’appartenance | 4 166 432 | 4 166 265 | 3 158 270 |
| Deuxième séance du mois, pour chaque membre de la première | 198 520 | 198 484 | 150 463 |

La deuxième ligne conserve la demande potentielle de vente même si le titre sort de l’indice entre les deux séances. Les effectifs ne sont ni des ordres ni un choix de titres. Les détails sont fournis [par année](by_year.csv), [par symbole](by_symbol.csv) et [par origine des données](by_source.csv). Dans ces fichiers, `all_rows` inclut les observations hors indice. Les contrôles hors `next` et les colonnes d’événements portent sur les séances d’appartenance. Les dates extrêmes de prix et la première ouverture indiquent la disponibilité de l’historique entier du titre dans la fenêtre.

- `valid_close` exige une clôture et une clôture ajustée finies, strictement positives, hors `carried-patch`. Il manque 131 lignes, plus 36 valeurs reconduites sans transaction. `valid_open` exige en plus une ouverture finie positive. Ce sont des contrôles de disponibilité comptable. Une ouverture observée sort de la fourchette haute-basse et 502 autres ont un volume nul. Les métriques de couverture ne garantissent pas la négociabilité. Le volume manque dans 1 007 764 cas.
- Sur les 37 étiquettes du contrôle SPDR, seules deux clôtures font défaut pendant les intervalles. La valeur de `MO` a été reconduite le 25 mai 1994 et la ligne de `EMC-201609` est absente le 7 septembre 2016, juste avant le retrait.
- À partir du 3 janvier 1995, les ouvertures manquent sur toute l’appartenance de `T-200511`, `RDS-A` et `LU-200611`. Il en manque six pour `EMC-201609`, dont la dernière séance sans barre, et une pour `WMT` le 27 novembre 1995. Les 32 autres codes ont une ouverture à chaque séance d’appartenance depuis 1995.

**Convention proposée.** Former la décision après la clôture de J. Un ordre au marché à la clôture de J+1 peut être déposé avant l’heure limite de la place concernée, avec une quantité déterminée sans le cours de J+1. Une simulation en fractions à budget fixe suppose en plus la disponibilité de ce service, ou approxime une exposition théorique. Les mécanismes de clôture du [NYSE](https://www.nyse.com/trade/auctions) et du [Nasdaq](https://www.nasdaqtrader.com/content/ETFs/closing_cross_faqs.pdf) documentent le principe actuel. Les barres historiques n’attestent ni le prix exact de l’enchère ni les règles de chaque année. Conserver les mêmes conventions pour les comparateurs, inclure des frais et vérifier séparément la concordance avec les enchères disponibles sur la période récente.

Un contrôle distinct à l’ouverture J+1 doit garder les décisions initiales, prévoir avant calcul les cas d’échec et signaler les ordres sans prix. La disponibilité ultérieure d’une ouverture n’est pas un critère de sélection. Une valeur reconduite ne permet pas une exécution. Une disparition exige d’examiner l’opération sur titres ou de déclarer une convention explicite de sortie. Il ne faut pas simuler une vente à la dernière clôture en sachant rétrospectivement qu’elle sera la dernière.

## Unités et opérations sur titres

D’après la [description de la version](https://raw.githubusercontent.com/Johnbrick123/sp500-data/snapshot-2026-12/README.md) et le [calcul de la clôture ajustée](https://raw.githubusercontent.com/Johnbrick123/sp500-data/snapshot-2026-12/compute_adjusted.py), Yahoo exprime les prix dans une unité tenant déjà compte des divisions d’actions. CRSP, Tiingo et WIKI utilisent normalement les prix de l’époque. Un préfixe raccordé ou une correction isolée peut avoir été remis dans l’unité de la série principale.

- Une décision fondée sur des rapports de prix d’un même titre ou une moyenne de clôtures peut utiliser `adj_close` de manière homogène. Un ajustement futur commun s’annule dans ces comparaisons. Les révisions rétrospectives du fournisseur demeurent possibles. Le niveau ajusté ne donne ni le cours nominal de l’époque ni une capitalisation.
- La série ajustée incorpore les divisions et les distributions selon le fournisseur. Les ajouter à nouveau entraînerait un double compte. L’extrait contient 52 300 mentions de dividendes positifs et 1 085 facteurs de division positifs différents de 1 en séance d’appartenance. Une opération complexe peut être traitée par une correction du fournisseur.
- Pour rapprocher ouverture et clôture d’une même barre, `open × adj_close / close` donne une ouverture dans l’unité ajustée. Cette conversion rétrospective ne peut pas servir à dimensionner un ordre avant la clôture. Les jours de détachement, de fusion ou de scission, contrôler séparément les droits de l’ancien détenteur et du nouvel acheteur. Le produit d’une vente à l’ouverture peut différer de l’hypothèse d’un réinvestissement des distributions à la clôture.
- Le nombre d’actions figurant sur un relevé de fonds et la clôture d’une autre base doivent être exprimés dans la même unité. Les divisions ultérieures utilisées au contrôle ci-dessous sont strictement réservées à la vérification documentaire. Ne jamais alimenter une règle de décision avec ce contrôle.

## Correspondances et vérification des relevés

Les [45 états](../dated_spy/holdings.csv) et [l’annexe de 1994](../dated_spy/supplement_1994.csv) couvrent dix positions chacun. Un contrôle distinct du premier parseur a relu chaque ligne de texte ou de tableau HTML à partir du numéro indiqué. Il vérifie la dénomination, la classe, le nombre d’actions et la valeur en dollars. Il neutralise les espaces, la ponctuation et la note `(a)`. Les 460 lignes concordent. Les 460 étiquettes sont uniques dans leur relevé, membres et dotées d’une clôture à la dernière séance de l’arrêté. Cette vérification ne réextrait pas le classement de l’ensemble du portefeuille.

Le fichier `recycled_tickers.csv` de la version téléchargée ne contient qu’un en-tête malgré la mention de 17 cas dans la documentation. Dans l’extrait, 51 racines correspondent à plusieurs étiquettes après retrait du suffixe `-AAAAMM`. La colonne `same_root` sert d’alerte. Le suffixe doit rester dans la clé. Un ancien symbole recouvre parfois plusieurs sociétés ou plusieurs classes.

| Libellé de l’état et années observées | Étiquette archive | Motif du choix |
|---|---|---|
| AT & T Corp, 1994 et 1995 | `T-200511` | L’ancienne action disparaît lors du [rachat par SBC](https://investors.att.com/stockholder-services/cost-basis-guide/worksheet/att-corp) le 18 novembre 2005. |
| SBC Communications, 2001 et AT&T Inc, 2007–2017 | `T` | Société repreneuse de l’ancienne AT&T. |
| Royal Dutch Petroleum, 1994–1997 | `RDS-A` | L’ancien code [RD](https://www.sec.gov/Archives/edgar/data/842512/000111183005000427/npx-0605.htm) est rattaché à cette série, dont la dernière séance coïncide avec le [retrait en novembre 2005](https://www.sec.gov/rules-regulations/exchange-delistings/securities-exchange-act-1934-release-no-52805). L’intervalle d’indice se termine en juillet 2002. |
| Lucent Technologies, 1999 | `LU-200611` | Le [rapport de Lucent](https://www.sec.gov/Archives/edgar/data/1006240/000095012306015189/y27905e10vk.htm) confirme LU et la fusion de novembre 2006. |
| Citigroup, 1999–2007 | `C` | Relevés postérieurs à la [fusion de Travelers avec Citicorp](https://www.sec.gov/Archives/edgar/data/831001/000095017201000127/0001.txt). Les anciens codes `CCI-199810` et `C-199811` sont distincts. [Chrysler employait également C](https://www.sec.gov/Archives/edgar/data/1067318/000091205701509243/a2044963zex-99_1.txt). |
| Bank of America, 2004–2010 | `BAC` | Relevés postérieurs au [changement de nom de NationsBank](https://www.sec.gov/Archives/edgar/data/70858/000007085816000137/bac-1231201510xkex3a.htm). L’ancienne ligne `BAC-199809` s’arrête en 1998. |
| JPMorgan Chase, 2006–2021 | `JPM` | Le [communiqué de fusion](https://www.sec.gov/Archives/edgar/data/19617/000095012300011818/y43877ex99-1.txt) confirme le passage de CMB à JPM. `JPM-200012` est distincte. |
| Wells Fargo, 2010–2016 | `WFC` | Ces états suivent la [fusion impliquant Norwest](https://www.sec.gov/Archives/edgar/data/72971/000091205700036695/a10-q.txt). `WFC-199811` s’arrête en 1998. |
| Google classe A, 2012 à mars 2014 | `GOOGL` | L’ancien GOOG désigne alors la classe A. Lors de la [création de la classe C en avril 2014](https://www.sec.gov/files/rules/sro/nysearca/2014/34-72102.pdf), GOOG passe à la classe C. En mars 2014, la classe de l’arrêté reste A malgré un dépôt postérieur à ce changement. |
| Alphabet classes A et C | `GOOGL` et `GOOG` | Deux classes distinctes dans les relevés. L’historique de GOOG avant avril 2014 ne prouve pas l’existence de deux lignes négociables. |
| Exxon XON, Facebook FB, Berkshire BRK.B, EMC | `XOM`, `META`, `BRK-B`, `EMC-201609` | Étiquettes rétrospectives de l’extrait pour ces dénominations. `MOB-199911` désigne une autre ligne. |

Les [contrôles par ligne](statement_checks.csv) indiquent les quantités, valeurs, dates, références SEC et les prix implicites des seules actions du portefeuille. Les [empreintes de contrôle](statement_inputs.json) identifient les fichiers relus. Pour comparer à la clôture, le prix implicite est la valeur déclarée divisée par le nombre d’actions. Sur une série de base Yahoo, on réexprime la clôture dans les unités de l’époque avec le produit des facteurs postérieurs à cette séance, bornés à fin 2024. La base est la source principale hors corrections et raccordements. Les autres séries de ce contrôle utilisent leur clôture telle quelle. Aucune extrapolation au-delà de la borne.

L’écart absolu de prix simultanés, rapporté à la clôture comparable, est au plus d’un point de base pour 414 lignes sur 460. Un point de base vaut 0,01 %. Quatre écarts dépassent 0,5 %. Le plus grand atteint 1,23 %. Les différences peuvent provenir des prix de valorisation retenus par le fonds, de l’unité reconstituée ou d’une erreur de source. Leur cause exacte reste inconnue. Aucune correction ni exclusion.

| Action | Arrêté | Séance rapprochée | Écart absolu en points de base |
|---|---|---|---:|
| Exxon | [31 décembre 1995](https://www.sec.gov/Archives/edgar/data/884394/000091205796003840/0000912057-96-003840.txt) | 29 décembre 1995 | 123,27 |
| Exxon | [30 septembre 1998](https://www.sec.gov/Archives/edgar/data/884394/000095013598006321/0000950135-98-006321.txt) | 30 septembre 1998 | 61,95 |
| IBM | [30 septembre 2001](https://www.sec.gov/Archives/edgar/data/884394/000095013501503664/b41052ssn-30d.txt) | 28 septembre 2001 | 63,24 |
| Microsoft | [30 septembre 2009](https://www.sec.gov/Archives/edgar/data/884394/000095012309066888/b77788a1nv30d.txt) | 30 septembre 2009 | 66,10 |

## Reproduction

Le premier appel exige un répertoire sans extrait de prix existant et le calendrier local de French. Le deuxième suppose les états et tableaux SPDR déjà archivés. Les sept tests de la dernière commande utilisent uniquement des exemples artificiels.

```bash
venv/bin/python -IB reports/collect_dated_members.py
venv/bin/python -IB reports/collect_dated_members.py --check-statements
venv/bin/python -IB tests/test_dated_members.py
```
