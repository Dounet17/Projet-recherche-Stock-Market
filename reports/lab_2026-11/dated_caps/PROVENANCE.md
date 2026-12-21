# Actions américaines aux arrêtés semestriels de 1970 à 1995

**Les prix et quantités sont disponibles ensemble pour 25 977 des 26 000 positions attendues.** Ces observations permettent de reconstituer la valeur boursière de chaque ligne de l’indice. Elles n’attestent pas que le public connaissait déjà la quantité indiquée à la date d’arrêté. Le contrôle du 21 décembre 2026 porte uniquement sur la disponibilité et les identifiants. Il ne produit ni capitalisation, ni classement, ni rendement.

## Origine et bornes

- Le [dépôt public de meliodaz](https://www.kaggle.com/datasets/meliodaz/crsp-with-mkt-ret-68-24) fournit le [ZIP de la version 1](https://www.kaggle.com/api/v1/datasets/download/meliodaz/crsp-with-mkt-ret-68-24?datasetVersionNumber=1). Les [métadonnées de Kaggle](https://www.kaggle.com/api/v1/datasets/view/meliodaz/crsp-with-mkt-ret-68-24) indiquent le 31 mai 2025 comme date de dépôt et MIT comme licence déclarée par le déposant. Cette indication ne garantit pas les droits de redistribution des données CRSP sous-jacentes. L’extrait reste local, hors Git. Les auteurs de la [source des cours H40](https://raw.githubusercontent.com/Johnbrick123/sp500-data/snapshot-2026-12/fetch_crsp.py) citent cette même copie. Leur commentaire commence en 1986, mais l’extrait trouve bien les observations demandées dès juin 1970. Les deux sources partagent donc une partie de leur provenance.
- La [table des intervalles et identifiants permanents](https://raw.githubusercontent.com/Johnbrick123/sp500-data/snapshot-2026-12/pre1996/membership.csv) appartient à la version `snapshot-2026-12` de Johnbrick123. Ses 1 038 intervalles jusqu’à la borne exclusive du 2 janvier 1996 coïncident avec ceux de [H40](../historical_members/sources.json), observés sur la même période. À chacun des 1 015 identifiants permanents de titre, ou `PERMNO`, correspond une seule étiquette et réciproquement. L’intervalle inclut le début et exclut la fin.
- Les 52 dates retenues sont les dernières séances de juin et de décembre du 30 juin 1970 au 29 décembre 1995. Elles viennent de la seule colonne `date` du calendrier quotidien de [Kenneth French](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html) déjà présent dans le projet. Sur chaque arrêté, 500 lignes de l’indice sont attendues. L’ensemble couvre 998 identifiants distincts.
- Le ZIP temporaire de 1 124 381 503 octets contenait le seul fichier `crsp_data_dump_daily.csv` de 5 263 006 843 octets. Après vérification de l’empreinte, la décompression en flux avec `unzip` et le filtre `awk` sélectionnent les paires date–PERMNO attendues avant de transmettre les quatre champs nécessaires à Python. Il n’y a pas de colonne de nom ni de symbole d’époque dans le CSV. Le ZIP a été supprimé. Ni séries réservées, ni cours d’ETF, ni autres colonnes financières n’entrent dans l’extrait.

## Lecture et contrôles

Le fichier local `data/dated_caps/caps.parquet` contient `date`, `ticker`, `PERMNO`, `PRC` et `SHROUT`. Il est trié par date puis par étiquette, sans tri économique. L’étiquette `ticker` est ajoutée par la table de correspondance. Elle est rétrospective, parfois suffixée d’une date ultérieure. Elle sert au raccord avec les données H40. Elle n’établit pas le symbole affiché à l’époque et ne doit pas servir de critère économique ni départager des ex æquo.

| Vérification | Effectif |
|---|---:|
| Positions attendues | 26 000 |
| Lignes effectivement fournies | 25 992 |
| Couples prix et quantité présents | 25 977 |
| Prix manquants, y compris les huit lignes absentes | 23 |
| Quantités manquantes, toutes associées à des prix absents | 11 |
| Prix enregistrés avec un signe négatif | 206 |
| Prix strictement positifs avec quantité renseignée | 25 771 |
| Prix nuls ou quantités renseignées non positives | 0 |

Les positions manquantes sont préservées, sans imputation. De 498 à 500 couples sont complets suivant l’arrêté. Les 23 manques touchent 19 identifiants et 19 arrêtés, le dernier en juin 1987. Les 206 prix négatifs se rapportent à 52 titres, jusqu’en juin 1988. Les seuls arrêtés de décembre comptent 11 prix manquants et 88 prix avec signe négatif.

**Unité et signe.** Selon le [guide des données CRSP, p. 74 et 125](https://wrds-www.wharton.upenn.edu/documents/396/CRSP_US_Stock_Indices_Data_Descriptions.pdf#page=74) et la [description des champs par Lo, Petrov et Wierzbicki, p. 36 du PDF](https://web.mit.edu/~alo/www/Papers/JOIM2003_Final.pdf#page=36), `SHROUT` exprime le nombre d’actions du titre en milliers. Un `PRC` négatif signale une moyenne des cours acheteur et vendeur. Son module peut contribuer à une estimation de taille. Cette cotation ne prouve aucune transaction réalisable. Les signes d’origine sont conservés.

Le produit de `abs(PRC)` et `SHROUT` serait exprimé en milliers de dollars et porterait sur le titre. L’extrait ne regroupe pas les classes d’une même société et ne mesure pas spécialement le flottant, c’est-à-dire la part des titres disponible pour les échanges sur le marché. Il ne faut pas substituer une clôture ajustée des dividendes ou de divisions futures à ce prix pour l’associer à la quantité nominale.

**Limite temporelle.** La date du fichier est une date d’observation. Le [guide des observations de quantités du CRSP](https://wrds-www.wharton.upenn.edu/documents/404/Data_Descriptions_Guide_tswkcih.pdf#page=16) distingue les quantités d’un titre de celles d’un émetteur. Le fichier reçu ne documente ni la première publication ni les révisions de ces quantités. Pour une étude ultérieure, il serait prudent de figer un délai d’un semestre et de contrôler séparément un délai d’un an. Aucun de ces délais ne prouve une publication au public. La période a déjà été exploitée dans H40. Une autre règle peut y subir une contre-épreuve historique, sans en faire une période vierge du projet.

## Reproduction

Le [collecteur](../../collect_dated_caps.py) exige `unzip` et `awk`, les intervalles H40 et le calendrier local de French. Il refuse de remplacer un extrait existant. Les [cinq tests](../../../tests/test_dated_caps.py) utilisent uniquement des exemples fictifs. L’archive temporaire complète n’est requise que pour l’extraction.

```bash
venv/bin/python -IB tests/test_dated_caps.py
venv/bin/python -IB reports/collect_dated_caps.py
```

Le manifeste local `data/dated_caps/sources.json` énumère les 52 dates, les contrôles et les empreintes des fichiers. Les empreintes SHA-256 de référence sont les suivantes.

| Source ou extrait | SHA-256 |
|---|---|
| ZIP public | `0aaf4f22aca6525ddf8500314b019dda65f4a21649a0b57b602dc244d2985ecc` |
| Correspondance `membership.csv` | `5824e89f86d36f89d0b84a7ead19ba06f2c3f249233a11855d6e27614ac9eed6` |
| Intervalles H40 | `eaee47be3e7d7c7ed364d06e7b0ec4fd60d2a319b1d2e74a3bd7eb4aa229b786` |
| Extrait `caps.parquet` | `8d59fe2d6996a7137c2b58259f3c52c57093d547b087cb9d58ae14479cfe0daf` |
