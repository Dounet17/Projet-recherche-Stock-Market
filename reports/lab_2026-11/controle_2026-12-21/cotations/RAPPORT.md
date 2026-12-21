# H53 et H55 · Les titres détenus et leurs cotations

**Une quotité de scission peut modifier le classement de H55.** Le 8 avril 1998, la série valorise une action Ford comme si elle distribuait 0,277731 action Associates First Capital. Les documents destinés aux porteurs ordinaires indiquent 0,262085. Au cours nominal du titre reçu, l’écart de variation atteint **200,05 points de base sur Ford**. Le [contrôle distinct du classement](../classements/FORD.md) situe la conséquence un an plus tard, au seuil de conservation. Aucune trajectoire n’a été recalculée ici.

**La couverture quotidienne indépendante est beaucoup plus solide depuis 2016.** Sur 45 563 variations de titres détenus, 66 diffèrent de plus d’un point de base entre l’étude et le calcul par cotations nominales et droits détachés. Aucun de ces écarts ne coïncide avec un ordre ordinaire. Les 66 cas concernent 30 titres et 37 dates. Un même prix intermédiaire peut affecter deux variations successives en sens inverse.

Sur H53, avant 1997, les pièces publiques confortent plusieurs mouvements, avec des réserves sur **Grumman et General Dynamics**. Les archives locales ne permettent pas d’établir une seconde série quotidienne indépendante sur l’ensemble de cette période. La [vérification des classements](../classements/RAPPORT.md) distingue les conséquences sur les choix. Les effets monétaires des incertitudes de prix restent ouverts.

## Ce qui a été vérifié

Le [programme](../../../audit_held_prices.py) contrôle dix empreintes des [archives H53](../../early_rotation/results/manifest.json) et [H55](../../long_rotation/results/manifest.json). Il reconstitue la présence de chaque titre à partir des cibles et des opérations des comptes centraux. Une vente partielle d’un titre maintenu dans la cible n’éteint pas la détention. Une vente bloquée la prolonge. Un achat ordinaire entre à la clôture. La première variation contrôlée se termine à l’observation utilisable suivante, la dernière à la cession si le prix existe. Le programme utilise le calendrier de French et vérifie l’appartenance à l’indice jusqu’à la veille du retrait, avec une date de fin exclusive.

| Compte et dates | Titres distincts | Variations observées | Ordres ordinaires | Dont sans volume positif dans l’étude | Retraits sans prix |
|---|---:|---:|---:|---:|---:|
| H53, 1972–1996 | 459 | 125 504 | 2 846 | 2 708 | 24 |
| H55, 1972–2024 | 845 | 265 807 | 6 172 | 3 109 | 46 |
| H55, 1997–2024 | 568 | 140 265 | 3 333 | 407 | 22 |
| H55, 1997–2017 | 468 | 105 138 | 2 498 | 407 | 18 |
| H55, 2018–2024 | 230 | 35 087 | 846 | 0 | 4 |

Les lignes se chevauchent. Les ordres ordinaires comprennent les liquidations finales. Un prix reporté ou absent ne vaut pas une nouvelle transaction. Pour le compte continu, 185 séances de titre hors retrait restent sans nouvelle observation. Les 46 [retraits sans prix](../sorties/RAPPORT.md) relèvent d’un contrôle séparé. Les [choix anciens](../../early_rotation/CHOIX.md) et la [relecture des journaux](../../long_rotation/RELECTURE.md) ne suffisent pas à établir l’exactitude des cotations d’origine.

## Les trois écarts historiques à examiner

### Ford, 8 avril 1998

Les journaux concernés portent Ford depuis le 2 avril. Les clôtures nominales de la société mère retrouvées en annulant les facteurs Yahoo valent 65,50 puis 44,50 USD à moins de 0,00001 USD près. La filiale `AFS-A-200011`, série CRSP, cote 84,375 le 7 et 83,75 le 8. Les distributions ordinaires suivantes des deux séries sont datées du 29 avril. L’[avis au porteur](https://www.sec.gov/Archives/edgar/vprr/0202/02020231.pdf#page=21) et la [note 3 du 10-Q de Ford](https://www.sec.gov/Archives/edgar/data/37996/0000037996-98-000043.txt) établissent la quotité de 0,262085 et le traitement distinct des plans d’épargne salariés. La somme de 22,12 USD de ces plans repose sur le prix moyen pondéré de 84,3849 USD du 7 avril. Elle ne s’ajoute pas aux actions du porteur ordinaire.

Le [fichier du fournisseur, ligne 205](https://github.com/Johnbrick123/sp500-data/blob/25b21604fdd167824c32370070232971c0391de0/spinoffs.csv#L205) infère la quotité du rendement CRSP. Sa [formule, lignes 140 à 193](https://github.com/Johnbrick123/sp500-data/blob/25b21604fdd167824c32370070232971c0391de0/compute_adjusted.py#L140-L193) retrouve exactement `(44,50 + 0,277731 × 83,75) / 65,50 = 1,03450338`. Avec le droit annoncé, on obtient 1,01449800. Le dernier chiffre de la [pièce numérique](divergences.csv) varie légèrement, car elle conserve les cours dénormalisés avant arrondi au centime. Il faudrait valoriser la filiale à 88,74972 USD pour retrouver le facteur de l’archive avec la quotité publiée.

Le [guide du CRSP](https://wrds-www.wharton.upenn.edu/documents/399/Data_Descriptions_Guide.pdf#page=15) décrit une valorisation à la clôture du détachement. Le fichier événementiel CRSP qui permettrait de comprendre la convention ou l’erreur d’origine n’est pas disponible. Le [dossier Ford](../classements/FORD.md) examine les dates de transmission, les prix publiés et la marge d’incertitude.

### General Dynamics, 30 mars 1993

Le [tableau de l’émetteur](https://s22.q4cdn.com/891946778/files/doc_downloads/shares/history-of-events-affecting-cost-basis-of-general-dynamics-shares.pdf#page=1) date les distributions spéciales de 20, 18 et 12 USD des 30 mars, 15 juin et 22 septembre 1993. Pour la première, les deux colonnes « GnDyn » du *Times-News* des [30 mars, p. 23](https://tfpl.sfo2.digitaloceanspaces.com/Newspapers/Times-News_TN520/PDF/1993_03_30.pdf#page=23) et [31 mars, p. 24](https://tfpl.sfo2.digitaloceanspaces.com/Newspapers/Times-News_TN520/PDF/1993_03_31.pdf#page=24) sont compatibles avec 115 ¾ puis 98 ¼. La lecture des petites fractions reste délicate. Les facteurs de la série et le repère nominal de décembre 1992 donnent ces deux prix à moins de 0,001 USD.

Le [complément](complement.csv) compare `(98,25 + 20) / 115,75` au facteur 1,02466237, soit **30,64 points de base** d’écart. Le facteur de 1,2036 de la série et son versement de 0,02957 en unités modifiées conduisent ensemble à l’équivalent de 20,35467 USD. La ligne ordinaire suivante figure déjà le 12 avril. La raison de l’excédent reste inconnue. Les deux autres distributions spéciales impliquent environ 18 et 12 USD. En avril 1994, le changement d’échelle de 2,016518 est compatible avec la [division par deux et le dividende de 35 cents par action nouvelle](https://www.latimes.com/archives/la-xpm-1994-03-05-fi-30267-story.html).

### Grumman, 7 mars 1994

L’[offre de Northrop](https://investor.northropgrumman.com/static-files/47a46de9-677e-4011-ae7a-05c60f599848#page=24) et le [*Los Angeles Times* du 8 mars](https://www.latimes.com/archives/la-xpm-1994-03-08-fi-31392-story.html) permettent de rapprocher les prix 39 ⅞ et 54 ⅛. La variation de cours est de +35,74 %. La variation ajustée de +37,20 % inclut l’équivalent de 0,5833 USD, soit **146,28 points de base** de plus. L’archive `dated_members` de la période commune indique bien ce montant au 7 mars, en plus de 0,30 USD au 2 février. Dans le [traitement amont des valeurs CRSP](https://github.com/Johnbrick123/sp500-data/blob/25b21604fdd167824c32370070232971c0391de0/fetch_crsp.py#L237-L267), un montant peut être déduit du rendement et des prix. Ce champ ne démontre donc pas un versement distinct. La référence `prix_seuls` du CSV reste conditionnelle.

## Ce que les autres archives permettent de confirmer

### 1972–1995, vérification semestrielle

Le [second extrait CRSP](../../dated_caps/PROVENANCE.md) donne 953 observations portant sur 391 identifiants permanents PERMNO et 48 fins de semestre durant la détention. Chaque étiquette pointe vers un seul PERMNO et réciproquement. La valeur absolue de `PRC` coïncide à un demi-centime avec `close` dans 618 cas. Huit valeurs `PRC` négatives désignent des milieux de fourchette, toutes en dehors des ordres. **932 des 953 données comparées proviennent déjà de CRSP ou de raccords CRSP** dans l’étude.

Parmi 278 paires d’arrêtés sans interruption de détention, 29 montrent un changement d’échelle de plus de 10 points de base. Le rapport est de 2 dans 18 cas, 1,5 dans cinq et 3 dans trois, à quatre décimales. Le nombre d’actions en circulation ne confirme pas toujours une division, notamment s’il existe des rachats ou émissions simultanés. Les trois rapports restants concernent les deux opérations de General Dynamics évoquées ci-dessus et Newmont. Le passage entre les échelles de juin et décembre 1987 de Newmont est compatible, au 8 ou au 9 octobre, avec la [distribution exceptionnelle de 33 USD](https://www.washingtonpost.com/archive/business/1987/11/15/board-room-battle-notes-finish-him/c41f9d95-cb6d-4f40-9726-006f357028fe/). Les chiffres ne départagent pas les deux séances.

Les huit variations absolues de 30 % ou plus de H53 figurent dans [le contrôle précédent](../../early_rotation/CHOIX.md). En complément, le [*Times-News* du 20 octobre 1987, p. 25](https://tfpl.sfo2.digitaloceanspaces.com/Newspapers/Times-News_TN455/PDF/1987_10_20.pdf#page=25) et [celui du 21 octobre, p. 30](https://tfpl.sfo2.digitaloceanspaces.com/Newspapers/Times-News_TN455/PDF/1987_10_21.pdf#page=30) donnent des repères pour Tiger International, Ingersoll-Rand et Kodak. Le programme contrôle les prix d’archive du 19, respectivement 9 ⅛, 26 ¾ et 62 ⅞ USD. Pour Ingersoll-Rand, la clé `TT` est rétrospective et l’échelle est ancrée au prix de décembre. Les scans sont dégradés, en particulier la ligne Kodak. Ils ne certifient pas les fractions au huitième. La chute de 1974 et les deux variations d’Unilever en octobre 1987 restent sans seconde cote précise. Pour McKesson, le [*Los Angeles Times* du 12 juillet 1994](https://www.latimes.com/archives/la-xpm-1994-07-12-fi-14534-story.html) confirme en revanche le passage de 73 ¼ à 98 USD.

### 1974–1989, une seconde série quotidienne sur Union Carbide

L’[archive de l’émetteur](https://s23.q4cdn.com/981382065/files/doc_financials/union_historical/Union-Carbide-1974-1989.pdf) distingue 4 029 cours de clôture et 151 cours du droit spécial. Pour `UK-200102`, le portefeuille couvre 318 séances du 2 juillet 1974 au 2 octobre 1975 et 254 du 3 janvier 1986 au 5 janvier 1987. **Sur les 572 dates, 563 prix coïncident exactement, y compris les onze dates d’ordre.** La provenance des cours reproduits par l’émetteur n’est pas indiquée. Une source de données commune en amont reste possible.

Le 4 mars 1986, la clôture passe de 97,75 à 19,50 USD. Une action ancienne donne trois actions à 19,50 et un droit coté 39,625 USD, soit un total de 98,125 USD. Les [deux cotations du 4 mars, p. 60](https://s23.q4cdn.com/981382065/files/doc_financials/union_historical/Union-Carbide-1974-1989.pdf#page=60) et le [tableau des divisions et dividendes, p. 2–3](https://s23.q4cdn.com/981382065/files/doc_financials/union_historical/Union-Carbide-Dividend-Stock-Split-History.pdf#page=2) confirment les termes. Les distributions ultérieures propres au droit ne sont pas ajoutées une seconde fois. Les neuf dividendes ordinaires sont rapprochés quatre séances avant les dates d’inscription de ce tableau. Sur les **557 variations sur 570** dont les deux prix concordent, dont huit détachements et l’opération de mars 1986, l’écart résiduel maximal est de 0,00256 point de base.

Les treize variations restantes touchent trois dates absentes du PDF, les 10 octobre 1974, 14 avril et 13 juin 1975, ou six cours litigieux. Du 21 au 28 octobre 1974, les [pages 4 et 5](https://s23.q4cdn.com/981382065/files/doc_financials/union_historical/Union-Carbide-1974-1989.pdf#page=4) indiquent 34 à 35,50 USD, entre 43,50 le 18 et 44,25 le 29. L’étude reste entre 41,50 et 43,25 dans l’intervalle. Les prix de 11 h et variations de la ligne « UnCarb » du *Times-News* des [22](https://tfpl.sfo2.digitaloceanspaces.com/Newspapers/Times-News_TN307/PDF/1974_10_22.pdf#page=17), [23](https://tfpl.sfo2.digitaloceanspaces.com/Newspapers/Times-News_TN307/PDF/1974_10_23.pdf#page=17), [24](https://tfpl.sfo2.digitaloceanspaces.com/Newspapers/Times-News_TN307/PDF/1974_10_24.pdf#page=8), [28](https://tfpl.sfo2.digitaloceanspaces.com/Newspapers/Times-News_TN307/PDF/1974_10_28.pdf#page=14) et [29 octobre](https://tfpl.sfo2.digitaloceanspaces.com/Newspapers/Times-News_TN307/PDF/1974_10_29.pdf#page=21) favorisent l’échelle de l’étude. Les scans n’établissent pas les six clôtures au huitième. La ligne manque dans le tableau du 25. Faute de référence de clôture fiable, ces écarts restent isolés du fichier des variations.

### Avant 1992, autres ajustements de grande ampleur

En l’absence de champs détaillés de distribution, on calcule une contrepartie implicite par action avec la formule `(1 + rendement ajusté) × clôture précédente − clôture du jour`. Cet équivalent peut combiner espèces, titres et changement d’unité. Trois autres cas de H53 illustrent ce que l’on peut vérifier.

| Étiquette et date | Contrepartie implicite en USD | Confirmation et limite |
|---|---:|---|
| Owens-Corning, `OWENQ-200610`, 6 novembre 1986 | 69,6969 | Après l’[approbation du 5 novembre](https://dcpd6wotaa0mb.cloudfront.net/mdms/dms/Corporate/10025994/10025994-Owens-Corning-Milestones.pdf?v=1673521473000#page=22), le [plan](https://www.latimes.com/archives/la-xpm-1986-08-30-fi-14402-story.html) prévoyait une action nouvelle, 52 USD et une obligation de nominal 35 USD. Sa valeur implicite de 17,6969 USD reste sans vérification indépendante. |
| Santa Fe Southern Pacific, `SFX-199509`, 17 février et 15 mars 1988 | 25,0000 puis 5,5375 | L’[historique BNSF](https://www.bnsf.com/about-bnsf/financial-information/pdf/SF_history.pdf#page=1) indique les paiements des 16 février et 1ᵉʳ mars, en espèces puis en obligation, de valeur nominale 5 USD et de valeur de marché estimée à 5,53 USD. Il ne confirme pas la séance de valorisation du second droit. |
| Interco, `ISS-199206`, 30 novembre et 23 décembre 1988 | 38,6000 puis 27,0000 | [UPI](https://www.upi.com/Archives/1988/12/15/Rales-brothers-turn-profit-on-Interco-shares/9785598165200/) confirme le premier paiement du 29 novembre. La seconde contrepartie explique le passage du cours de 30,375 à 3,25 USD dans la série ajustée. Sa valeur reste sans seconde preuve. |

### 1994–2024, vérification par les inventaires du SPDR

Les [48 dépôts archivés du trust SPDR](../../dated_spy/filings.csv) sont vérifiés par empreinte. Après intégration des trois lignes répétées une seule fois dans le dépôt de septembre 2019 et rapprochement des situations identiques, les 46 arrêtés distincts comportent 23 100 lignes. Le nombre de lignes, la valeur totale et celle des dix premiers placements sont contrôlés par déclaration. Le premier inventaire, au 31 décembre 1994, est reproduit dans un [prospectus du 19 janvier 1996](https://www.sec.gov/Archives/edgar/data/884394/000095013096000194/0000950130-96-000194.txt). Les pièces sont utilisées après coup.

La [table des noms](noms_spy.csv) propose, date par date, une correspondance manuelle avec les libellés de l’inventaire, classe comprise. Le prix n’intervient pas dans la jointure. Aucun doublon accepté par date et par clé. Les 917 observations de détention couvertes ont trouvé une ligne. Pour 49 d’entre elles, les quantités et valeurs concordent aussi avec le [relevé antérieur des dix premières lignes](../../dated_members/statement_checks.csv). Deux libellés identiques recouvrent chacun deux historiques différents.

- `MONSANTOCO` désigne l’ancien Monsanto devenu Pharmacia (`PHA-200304`) en 1994 et 1996, puis le [nouveau Monsanto](https://www.sec.gov/Archives/edgar/data/1110783/000095013000005145/0001.txt) (`MON-201806`) en 2005 et 2008.
- `TIMEWARNERINC` correspond à `TWX-200101` avant le [rapprochement avec AOL](https://www.sec.gov/Archives/edgar/data/1105705/000095015701500021/aol-8k.txt), puis à `TWX-201806` en 2013, après la [reprise du nom et du symbole en 2003](https://www.sec.gov/Archives/edgar/data/1105705/000110570503000096/timewarnerinc8k.txt).

Le prix de référence est la valeur déclarée divisée par le nombre d’actions à la dernière séance de l’arrêté. La tolérance est d’un demi-centime par action, augmentée de l’arrondi de la ligne à un demi-dollar divisé par le nombre d’actions. Sur une série issue de Yahoo, y compris les journées raccordées, le deuxième contrôle multiplie `close` par les facteurs d’unité postérieurs à l’arrêté jusqu’au 31 décembre 2024. Cette opération rétrospective sert uniquement à comprendre les différences de prix.

| Période | Observations | Concordance directe | Après remise à l’échelle uniquement | Autres écarts |
|---|---:|---:|---:|---:|
| 1994–1996 | 59 | 32 | 19 | 8 |
| 1997–2015 | 498 | 306 | 147 | 45 |
| 2016–2017 | 79 | 64 | 12 | 3 |
| 2018–2024 | 281 | 236 | 34 | 11 |
| **Ensemble** | **917** | **638** | **212** | **67** |

Pour les 40 points communs aux deux premiers arrêtés et à `PRC`, 35 coïncident et cinq diffèrent de ⅛ ou ¼ USD. Parmi les 136 paires d’arrêtés successifs durant la détention, quatre présentent une variation du rapport entre prix remis à l’échelle et prix déclaré de plus de 10 points de base. Le maximum est de 41,84 points de base pour Nike en décembre 1996.

Depuis 2016, les 360 prix nominaux de la seconde archive, 359 enchères et une barre journalière, concordent avec les inventaires à moins de 0,00001 USD par action. Les 14 différences de `close` non résolues par les facteurs sur cette période sont donc des alertes d’unité. Par exemple, le rapport entre le prix du fonds et `close` vaut environ 10 pour Netflix et 15 pour O’Reilly. Un facteur constant entre deux dates s’annule dans le rapport des cours. Les documents ne valident ni chaque cotation intermédiaire, ni toutes les filiations de sociétés.

### 1997–2015, contrôle des opérations complexes

Sur le départ de 1997, 462 variations passent d’une source à l’autre. La plus forte est +15,84 % le 27 octobre 2011 sur la clé `CTRA`, alors Cabot Oil & Gas, à la transition de `tiingo` à `archive-patch`. La [publication des résultats de Cabot](https://www.sec.gov/Archives/edgar/data/858470/000110465911058129/a11-28487_1ex99d1.htm) le 26 apporte un contexte. Elle ne confirme pas le prix lui-même.

Les deux variations absolues d’au moins 30 % depuis 1997 sont documentées. Pour LSI Logic, le [compte rendu du 26 juillet 2000](https://www.wired.com/2000/07/stocks-hurt-by-tech-earnings/) donne la baisse de 48 13/16 à 32 ¾ USD. Pour Apple, l’[avertissement du 28 septembre](https://www.apple.com/newsroom/2000/09/28Apple-to-Report-Lower-than-Expected-Fourth-Quarter-Earnings/) et la [presse de l’époque](https://www.theregister.com/on-prem/2000/10/14/apple-shares-slump/979726) concordent avec le passage de 53,50 à 25,75 USD le lendemain. L’inventaire SPDR du 30 septembre valorise aussi Apple à 25,75 USD. Les facteurs postérieurs observés jusqu’à fin 2024 donnent un multiplicateur de 56.

Sur les 166 342 variations de 1992–2024 disposant des champs de distribution, huit s’écartent de plus de 1 point de base des deux calculs ordinaires, avec et sans facteur du jour appliqué à la clôture, dividende ajouté. Ce contrôle interne signale des scissions. Il peut manquer un droit absent à la fois du prix ajusté et des métadonnées.

- Outre Ford, deux cas précèdent 2016. Pour [Marathon Oil, 1ᵉʳ juillet 2011](https://www.sec.gov/Archives/edgar/data/101778/000119312511151791/dex991.htm), la clôture de 32,95 USD plus une demi-action MPC à 42,20 USD après prise en compte de sa [division de 2015](https://ir.marathonpetroleum.com/investor/news-releases/news-details/2015/Marathon-Petroleum-Corporation-Announces-Dividend-and-Two-for-One-Stock-Split/default.aspx) retrouve le mouvement. Pour [Abbott, 2 janvier 2013](https://www.sec.gov/Archives/edgar/data/1551152/000104746914001154/a2217723z10-k.htm), 32,05 USD et une action AbbVie à 35,12 USD le retrouvent également. Les écarts sont inférieurs à 0,001 point de base. Les prix de filiales viennent du même jeu multi-sources.
- Les cinq cas suivants disposent du contrôle journalier ci-dessous.

## 2016–2024, test quotidien sur les prix et les droits

La série étudiée vient de l’[extraction de Johnbrick123](../../dated_members/PROVENANCE.md). La seconde extraction provient des flux Alpaca du projet. Les barres et les enchères SIP ont des conventions de clôture différentes et partagent ce fournisseur. Elles ne constituent donc pas deux sources indépendantes entre elles.

Pour chaque observation, on sépare la clé de la série mère, le segment `security_id` de `data/universe_clean/prices_dev.parquet` et le symbole historique. Les 45 732 enchères retenues sont vérifiées par symbole, date locale de New York, prix et quantité directement dans `data/night/auctions_raw`. Le fichier consolidé `auction_prices.parquet` rapproche lui-même les symboles à l’aide du cours de la barre. Le contrôle rétrospectif retrouve les lots bruts et n’exige pas le champ `matched`. En mars 2020, cinq enchères rejetées par ce champ s’accordent avec les prix remis à l’échelle de l’étude. Le 18 mars, NextEra vaut par exemple 210,64 USD à l’enchère, contre 223 USD dans la barre. Aucune des cinq n’est à une date d’ordre sur ce titre.

**Un symbole repris ne prolonge pas l’ancienne position.** Pour `TT` en 2019, le lot d’origine donne les enchères du symbole [IR avant le changement de nom](https://www.sec.gov/Archives/edgar/data/1466258/000114036120004470/nc10009348x1_ex99-1.htm). En 2021, `WBD` correspond à [Discovery classe A](https://www.sec.gov/Archives/edgar/data/1437107/000119312522103051/d328161d8k.htm) sous `DISCA`. `DISCK` reste la classe C. `CTRA` utilise le segment `CTRA#1`. Sur la clé `SW#0`, seules les trois séances sous `WRK` du 2 au 5 juillet 2024 sont retenues. Les identifiants historiques Fox s’arrêtent le 19 mars 2019. Les 13 dates sans prix indépendant concernent CVC, SE, les deux anciennes Fox, TSS et WRK. L’étude manque aussi d’une cotation à ces dates.

### Mesure des écarts

La référence est le rapport entre les droits à la clôture du jour et le cours nominal précédent. Pour une action initiale, le numérateur est le cours du parent multiplié par le nombre d’actions conservées, plus la distribution brute et la valeur des titres reçus. On compare deux enchères si toutes les cotations nécessaires existent. Sinon les deux extrémités utilisent leurs barres. On soustrait cette référence du rapport des `adj_close` de l’étude. Un point de base représente 0,01 point de pourcentage. Le résultat concerne une variation de titre, sans pondération par le compte.

| Expositions dès 2016 | Variations comparées | Dont enchères aux deux dates | Dividendes | Divisions et scissions | Écarts > 1 pb | > 10 pb | > 100 pb |
|---|---:|---:|---:|---:|---:|---:|---:|
| Départ 1997 à fin 2024 | 45 130 | 44 896 | 591 | 11 | 66 | 12 | 2 |
| Départ 1997 à fin 2017 | 10 003 | 10 003 | 134 | 1 | 12 | 0 | 0 |
| Départ 2018 à fin 2024 | 35 087 | 34 853 | 457 | 10 | 54 | 12 | 2 |
| **Réunion des quatre comptes H55 sans doublons** | **45 563** | **45 329** | **596** | **11** | **66** | **12** | **2** |

- **Garmin.** Le 7 décembre 2021, la série de l’étude clôture à 137,96 USD, contre 136,44 USD pour la barre et l’enchère. Les deux sources se rejoignent sur 134 USD le 6 et 138,97 USD le 8. Les écarts de variations sont donc +113,43 puis −112,22 points de base. Le [transfert au NYSE](https://www.garmin.com/en-US/blog/general/garmin-announces-move-to-new-york-stock-exchange/) coïncide avec cette date. Rien ne démontre à lui seul la cause de la divergence.
- **Écart groupé.** Les 12 et 13 août 2019 concentrent 28 des 66 différences, sur des comparaisons par barres faute d’enchère à l’une des deux dates. Realty Income atteint +33,02 puis −32,89 points de base. Parmi les 66 cas, 34 utilisent les barres et 32 disposent des deux enchères.
- **Dividendes.** Dans `data/universe/cash_dividends_dev.parquet`, les doublons stricts sont retirés. Les deux composantes des versements de [Coterra](https://www.sec.gov/Archives/edgar/data/858470/000085847022000027/ctra-6302022xxexx991earnin.htm) et [Diamondback](https://www.sec.gov/Archives/edgar/data/1539838/000153983824000147/diamondbackex991-8x5x24.htm) sont additionnées. Après conversion des montants de l’étude dans l’unité du cours nominal, les [quatorze différences supérieures à 0,001 USD](dividendes.csv) ont chacune une pièce publique. Six avis portent sur un montant absent du fichier local. Pour les huit autres, Eaton et Trane, le montant du fichier vaut 75 % du montant déclaré. La cause n’est pas présumée. Le contrôle brut des variations présente 80 écarts de plus de 1 point de base avant prise en compte des avis et 66 ensuite. Sur les quatorze dates, l’écart résiduel maximal est de 0,000732 point de base. Ce rapprochement a été fait après observation des différences.
- **Dates des dividendes.** Pour ces quatorze distributions ordinaires, le calendrier retenu avance de deux séances par rapport à la date d’inscription en 2016, puis d’une séance après le [passage à T+2](https://www.finra.org/sites/default/files/notice_doc_file_ref/Regulatory-Notice-17-19.pdf#page=8) et de zéro après le [passage à T+1](https://www.finra.org/sites/default/files/2024-02/Regulatory_Notice_24-04.pdf#page=4). Les annonces utilisées sont antérieures à la fin de 2024. Certaines concernent un paiement ultérieur. Pour Allstate, l’avis du 14 novembre juxtapose le symbole dollar et le mot « cents ». Le montant de 0,92 USD s’accorde avec les [dividendes trimestriels publiés](https://www.sec.gov/Archives/edgar/data/899051/000089905124000083/all-20240930.htm). Aucun versement futur n’est observé ou réinvesti ici.

### Divisions, scissions et classes de titres

Le contrôle utilise `data/universe/corporate_actions_dev.parquet` et des pièces d’émetteur. Six divisions sont rapprochées, Hormel ×2, Apple ×4, Rollins ×1,5, Fortinet ×5, Copart ×2 et Nvidia ×10. La [division de Hormel du 10 février 2016](https://www.sec.gov/Archives/edgar/data/48465/000110465916163147/R28.htm) manque dans cet extrait. Elle est renseignée séparément.

| Date | Société et traitement pour une action initiale | Justification |
|---|---|---|
| 19 mars 2019 | Les classes A et B de 21CF reçoivent chacune ⅓ de la même classe de Fox. La fraction résiduelle est 0,736817 sous TFCFA ou TFCF. | [Avis de Disney et de 21CF, note 1](https://www.sec.gov/Archives/edgar/data/1744489/000095015719000301/ex99-1.htm) |
| 3 août 2021 | De LB à BBWI, plus ⅓ de Victoria’s Secret. La filiale est rapprochée dans les lots bruts VSCO. | [Bath & Body Works](https://www.sec.gov/Archives/edgar/data/701985/000114036121026658/nt10026698x7_ex99-1.htm) |
| 5 juillet 2023 | Une action BorgWarner et ⅕ de PHINIA. | [BorgWarner](https://www.sec.gov/Archives/edgar/data/908255/000110465923079180/tm2320751d1_8-k.htm) |
| 2 avril 2024 | Une action GE et ¼ de GE Vernova. | [General Electric](https://www.sec.gov/Archives/edgar/data/40545/000004054524000088/ge-20240402.htm) |

L’écart maximal sur les onze événements atteint 0,002618 point de base. Pour BorgWarner, le calcul indépendant donne `(43,18 + 36,75 / 5) / 49,92`. Le simple rapport des deux barres ajustées du second fournisseur aurait laissé une différence de 288,47 points de base. Les droits à la date de la scission et le traitement économique ultérieur restent deux questions différentes.

### Les observations aux ordres

Sur 3 293 opérations des quatre comptes depuis 2016, on compte 1 125 couples distincts titre et date. Parmi eux, 1 120 ont une enchère et cinq uniquement une barre, pour NWS ou DISCK. Le départ de 2018 compte 841 enchères sur 846 ordres ordinaires. Trois écarts entre barre et enchère aux dates d’ordre dépassent 1 point de base, avec un maximum de 4,04 pour Intel le 3 juillet 2018. Sur les 1 125 couples, le rapport de clôtures est contrôlé avec l’observation précédente pour 761 et la suivante pour 364, avec un écart maximal de 0,790 point de base.

Les heures et tailles observées ne garantissent pas la possibilité d’exécuter les ordres. Parmi les 1 120 enchères distinctes, 437 sont horodatées après 16 h 01 à New York et 28 avant 16 h. Le maximum atteint 16 h 07 min 35 s. Ces heures ne donnent pas l’heure limite d’entrée des ordres ni le prix disponible au moment de leur dimensionnement. La compatibilité des quantités avec des ordres en actions entières relève d’un [contrôle distinct](../financement/RAPPORT.md).

## Reproduction et données publiées

Depuis la racine du dépôt, ces commandes fonctionnent hors ligne et ne modifient pas les pièces.

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 venv/bin/python -IB reports/audit_held_prices.py
venv/bin/python -IB tests/test_audit_held_prices.py
```

Le premier appel compare les [contrôles agrégés](controles.json), les [68 différences initiales](divergences.csv) et le [complément General Dynamics](complement.csv). Les options `--table controles`, `--table divergences` et `--table complement` produisent les pièces sur la sortie standard. Dans les deux CSV, `archived` et `reference` sont les facteurs, 1 plus la variation, et `gap_bp` leur différence multipliée par 10 000. Les indicateurs de compte valent 1 si la position était détenue avant la clôture. `H55` désigne le continu, `H55_97` le départ en 1997, `H55_97_17` la période terminée en 2017 et `H55_18` le redémarrage de 2018. Les bases `prix_seuls`, `filiale` et `presse_et_avis` identifient les trois rapprochements historiques conditionnels.

Les options locales `--table arretes` et `--table ordres` détaillent les observations sans publier de fichier de prix. La fonction Python `order_evidence()` renvoie les opérations avec leur clé `period, date, ticker, side`, les volumes, la nature du rapprochement et le quotient du montant absolu de l’ordre par le cours nominal. L’indicateur `identity` signale une correspondance directe, une classe, un alias ou un risque de réemploi du code. Ces catégories ne garantissent pas l’identité juridique. Les [tests synthétiques](../../../../tests/test_audit_held_prices.py) ne lisent pas les données de marché.

Le rapprochement facultatif Union Carbide lit le PDF public de 1974–1989 sur l’entrée standard. Le programme contrôle son empreinte avant de le transmettre à `pdftotext`. La seconde commande restitue les ajustements de plus de 5 USD sur les quatre identifiants anciens examinés.

```bash
curl -fsSL 'https://s23.q4cdn.com/981382065/files/doc_financials/union_historical/Union-Carbide-1974-1989.pdf' \
  | venv/bin/python -IB reports/audit_held_prices.py --table union

venv/bin/python -IB - <<'PY'
import sys
sys.path.insert(0, "reports")
from audit_held_prices import manifest, study
manifest()
_, daily, _ = study()
selected = daily[daily.H53 & daily.date.lt("1992") & daily.ticker.isin(
    ["UK-200102", "ISS-199206", "OWENQ-200610", "SFX-199509"]
)].copy()
selected["droit"] = selected.relative * selected.prev_close - selected.close
print(selected.loc[selected.droit.gt(5), ["ticker", "date", "droit"]].to_string(index=False))
PY
```
