# Les dix premières lignes publiées par le trust SPDR S&P 500

Le [tableau principal](holdings.csv) contient **45 états N-30D, soit 450 positions** entre décembre 1995 et septembre 2024. Le premier état a été déposé le **4 mars 1996** et le dernier le **27 novembre 2024**. Les 22 600 lignes d’actions figurant dans ces états ont été lues pour déterminer les dix plus grosses positions de chaque édition. Aucun rendement, prix extérieur ou critère de survie n’intervient.

## Utiliser les dates

Pour une décision fondée sur les documents déjà déposés, retenir le dernier `filed` **strictement antérieur** au jour de décision. La colonne `as_of` mesure l’ancienneté du portefeuille. Elle ne donne aucune autorisation d’utiliser la liste à cette date. Le délai entre les deux dates va de 52 à 97 jours, avec une médiane de 60 jours. L’acceptation enregistrée par EDGAR peut avoir lieu après la clôture. L’heure de diffusion effective de chaque rapport reste inconnue.

| Portefeuilles observés | Rapports initiaux | Dépôts |
|---|---:|---|
| 31 décembre 1995 et 1996 | 2 | Mars 1996 et février 1997 |
| 30 septembre 1997 à 2009 | 13 | Novembre ou décembre, sauf le 30 septembre 2004 déposé le 5 janvier 2005 |
| 31 mars et 30 septembre 2010 à 2024 | 30 | Mai ou juin, novembre ou décembre |

Les dix positions du [premier N-30D](https://www.sec.gov/Archives/edgar/data/884394/000091205796003840/0000912057-96-003840.txt) représentent 17,73 % des actions du fonds. En tête figure General Electric, avec 364 696 actions pour 26 258 112 USD. Les dix positions du [dernier N-30D retenu](https://www.sec.gov/Archives/edgar/data/884394/000119312524266771/d814670dn30d.htm) pèsent 34,64 % et Apple arrive en tête, avec 184 097 666 actions pour 42 894 756 178 USD.

Le [premier prospectus électronique retrouvé](https://www.sec.gov/Archives/edgar/data/884394/000095013096000194/0000950130-96-000194.txt) reproduit un tableau au 31 décembre 1994. Le dépôt S-6EL24/A date du 19 janvier **1996**, plus d’un an après la situation. Le [supplément séparé](supplement_1994.csv) documente ses dix premières positions. Ce document ne permet pas de dater une sélection de 1994 ou 1995. L’index du trust consulté ne donne aucune liste de départ publique de 1993.

## Lecture des fichiers

| Champ du tableau principal | Interprétation |
|---|---|
| `as_of`, `filed`, `accession` | Date de situation dans le tableau, date officielle de dépôt et identifiant EDGAR |
| `rank` | Rang de la ligne par valeur de marché décroissante, de 1 à 10. Les classes restent distinctes. |
| `name` | Nom historique du titre. Le nettoyage enlève la ponctuation finale, les points de conduite, les astérisques et les appels de notes. |
| `symbol`, `symbol_at_filing` | Symboles ajoutés manuellement à la date du tableau et à la date du dépôt. Les états donnent le nom et la classe. |
| `shares`, `value_usd` | Nombre d’actions et valeur en USD tels que déclarés à la date de situation |
| `weight` | Fraction du total de marché des actions du tableau, avant autres actifs et passifs, sans renormaliser les dix lignes |
| `source`, `raw_line` | Lien SEC et numéro de ligne dans le **dépôt complet** du miroir, numéroté à partir de 1. Il s’agit de la ligne des montants en texte ou du début du rang HTML. |

[filings.csv](filings.csv) réunit les 45 originaux, deux amendements et le prospectus. Il donne le total des actions, le montant des dix premières lignes, les valeurs des rangs 10 et 11, le nombre de lignes, l’heure d’acceptation de l’en-tête quand elle existe et l’empreinte SHA-256 du dépôt complet. Chaque fichier indique sa source SEC. Le manifeste ajoute le lien du miroir.

## Contrôles sur pièces

1. La liste de dépôts vient de l’[index EDGAR du trust, CIK 884394](https://www.sec.gov/edgar/browse/?CIK=884394&owner=exclude), via le fichier local `data/sec/raw/submissions.zip`. Le collecteur refuse d’inclure un dépôt postérieur au 31 décembre 2024. Les téléchargements directs ont renvoyé une erreur HTTP 403. Les originaux complets proviennent de la [route publique documentée du miroir SEC-API](https://github.com/SEC-API-io/sec-edgar-mcp/blob/master/docs/tools/get-edgar-file.md). L’en-tête de chaque fichier est rapproché du CIK, du formulaire, de l’identifiant, de la date de dépôt et, quand elle est renseignée, de la période officielle.
2. La date de situation est relue dans le tableau des placements. Le [dépôt du 1er décembre 2014](https://www.sec.gov/Archives/edgar/data/884394/000119312514428689/0001193125-14-428689-index.htm) indique le 30 septembre **2013** en métadonnée. Le [tableau lui-même](https://www.sec.gov/Archives/edgar/data/884394/000119312514428689/d813757dn30d.htm) est daté du 30 septembre **2014**. Le manifeste conserve les deux dates. Le lecteur accepte également la faute « SCEDULE » dans le [rapport de 1999](https://www.sec.gov/Archives/edgar/data/884394/000095013599005434/0000950135-99-005434.txt).
3. La somme de chaque tableau de 499 à 506 positions retrouve exactement le total publié en dollars. Le [rapport de septembre 2019](https://www.sec.gov/Archives/edgar/data/884394/000119312519302203/d818891dn30d.htm) répète successivement United Rentals, United Technologies et UnitedHealth. Ces trois doublons identiques en nom, quantité et valeur expliquent exactement 3 619 448 116 USD d’écart. Le collecteur exige cette identité avant de conserver le premier bloc. Aucune autre ligne n’est dédoublonnée de cette façon.
4. Les deux amendements relatifs à septembre 2004 et septembre 2011 reproduisent les 500 lignes de leurs originaux en nom nettoyé, quantité et valeur. Le calendrier conserve le premier dépôt. Le seuil des dix premières positions ne présente aucune égalité. Les 460 couples quantité et montant des deux tableaux livrés ont aussi été retrouvés à leur emplacement dans le texte brut.
5. [nport_check.csv](nport_check.csv) confronte séparément les onze états de septembre 2019 à septembre 2024 aux [déclarations NPORT-P du même trust](https://www.sec.gov/Archives/edgar/data/884394/000175272424264697/xslFormNPORT-P_X01/primary_doc.xml) aux mêmes dates de situation. Les 110 positions ont le même nom normalisé au même rang. Les identifiants ISIN confirment les deux classes d’Alphabet. Les prix implicites, obtenus en divisant les valeurs par les quantités, concordent à moins de 0,00000016 USD. Les **quantités diffèrent dans les 110 cas**, entre −1,27 % et +0,78 % par rapport au N-30D. L’origine exacte de ces écarts demeure incertaine. Les dates, quantités et valeurs du tableau principal sont celles des N-30D. Un dépôt NPORT-P plus précoce ne les avance jamais.

## Identités à surveiller

Les 52 variantes de libellé sont reliées à 39 symboles historiques dans le [collecteur](../../collect_dated_spy.py). Les correspondances sont explicites, sans approximation automatique. Elles ne constituent pas une base exhaustive d’identifiants permanents. Les opérations intervenues entre le dépôt et un achat éventuel exigent un contrôle supplémentaire.

| Cas | Traitement et justificatif |
|---|---|
| AT&T et SBC | Le T d’AT&T Corp. en 1995 et celui d’AT&T Inc. à partir de 2007 concernent des entités différentes. En 2001, SBC Communications est SBC. Voir l’[accord d’acquisition](https://www.sec.gov/Archives/edgar/data/5907/000095012305000926/y05276exv99w1.htm) et le [calendrier d’AT&T](https://investors.att.com/stockholder-services/cost-basis-guide/worksheet/att-corp). |
| Exxon | L’[accord de fusion](https://investor.exxonmobil.com/sec-filings/all-sec-filings/content/0000950103-99-000260/0000950103-99-000260.pdf#page=30) documente XON puis XOM. Le rapport déposé le 29 novembre 1999 cite Exxon, juste avant le [passage à XOM au 1er décembre](https://www.thestreet.com/investing/exxon-mobil-complete-merger-after-ftc-approval-830056). |
| Royal Dutch et Lucent | Le titre américain Royal Dutch Petroleum est [RD](https://www.shell.com/investors/information-for-shareholders/share-information/share-unification-information/_jcr_content/root/main/section/simple_copy_copy/link_list_copy_copy/links/item1.stream/1663599537485/779779da113b1f14161e0289a0e100fe2534778d/rds-f4.pdf#page=33). Lucent Technologies figure sous [LU](https://memorial.bellsystem.com/pdf/lucent_1999.pdf#page=67). |
| Philip Morris | Philip Morris Companies devient Altria et [conserve le code MO](https://www.sec.gov/Archives/edgar/data/764180/000095011703000284/a34316.txt). |
| Google et Alphabet | Au 31 mars 2014, GOOG désigne la classe A. Lors du dépôt du 30 mai elle est déjà GOOGL. [Nasdaq date le changement du 3 avril](https://www.nasdaqtrader.com/TraderNews.aspx?id=ETA2014-24). Depuis, la classe C porte GOOG. Les deux lignes restent séparées. |
| Berkshire Hathaway | La classe B conserve la graphie [BRK.B publiée par Berkshire](https://www.sec.gov/Archives/edgar/data/1067983/000115752310000241/a6150737ex99_1.htm). |
| Facebook et Meta | La déclaration déposée le 27 mai 2022 porte déjà le nom Meta Platforms. L’ancien symbole FB reste applicable jusqu’au [changement du 9 juin 2022](https://investor.atmeta.com/investor-news/press-release-details/2022/Meta-Platforms-Inc.-to-Change-Ticker-Symbol-to-META-on-June-9/default.aspx). |

## Reproduction

Le téléchargement se limite aux 59 dépôts nécessaires. Les textes bruts restent dans `data/dated_spy/`, hors Git. Les commandes suivantes utilisent l’archive locale de soumissions SEC. La première complète le cache à cadence séquentielle et contrôle les fichiers livrés. La deuxième refait le contrôle hors ligne. Les tests fonctionnent également avec les seuls CSV et les exemples synthétiques.

```bash
venv/bin/python -IB reports/collect_dated_spy.py --download --verify
venv/bin/python -IB reports/collect_dated_spy.py --verify
venv/bin/python -IB tests/test_dated_spy.py
```

Sans `--verify`, le programme génère à nouveau les quatre CSV. Si le miroir devient indisponible, le lien EDGAR demeure dans chaque ligne. Les données décrivent le portefeuille de SPY aux dates de ses états. Elles ne reconstituent pas la liste quotidienne des membres de l’indice S&P 500.
