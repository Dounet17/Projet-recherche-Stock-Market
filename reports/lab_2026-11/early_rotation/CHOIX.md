# Vérification indépendante des choix H52 et H53 de 1972 à 1996

**Les 1 600 décisions publiées concordent.** J’ai retrouvé les titres et les classements de H53 avec les données archivées, y compris les 374 reconductions au-delà du vingtième rang. Aucun des huit mouvements absolus d’au moins 30 % sur les titres détenus ne coïncide avec un changement de source. L’incertitude la plus manifeste concerne les 24 sorties sans clôture observée. Les documents publics rendent des opérations de rapprochement plausibles dans les 24 cas. Ils ne valident ni la décote de 10 %, ni la date d’encaissement, ni les conditions d’exécution.

## Périmètre et méthode

Depuis la racine du dépôt, exécuter `venv/bin/python -IB reports/verify_early_picks.py`. Le [programme indépendant](../../verify_early_picks.py) vérifie les empreintes des cinq sources et des deux journaux à l’aide du [manifeste](results/manifest.json). Il lit les décisions et uniquement les colonnes d’identification, de date et de mouvement des ordres. Aucun moteur importé, aucune nouvelle simulation, aucun recalcul de capital ou de test statistique. H54 reprend ces deux listes sans décision de titre supplémentaire.

| Séries de décisions vérifiées | H52 | H53 |
|---|---:|---:|
| Historique central | 300 | 100 |
| Contrôle de données, décalage d’un an pour H52 et marché de French pour H53 | 300 | 100 |
| Deux sous-périodes avec redémarrage | 300 | 100 |
| Cinq tranches de cinq ans avec redémarrage | 300 | 100 |
| Total | 1 200 | 400 |

Les 6 825 séances de l’indice de prix et du marché de French coïncident, dont 507 avant 1972. La première clôture du mois pour H52 et du trimestre pour H53 donne le signal. L’ordre intervient à la clôture suivante, par exemple les 3 et 4 janvier 1972. Le contrôle des intervalles de détention inclut la variation jusqu’à la clôture de cession et exclut celle qui précède un nouvel achat.

## H53 et la sélection des vingt titres

J’ai reconstruit les 500 membres de chaque séance à partir des intervalles d’appartenance, début inclus et fin exclue. Les 52 listes de fin de semestre comportent exactement les mêmes 500 étiquettes à leurs dates. La correspondance avec le numéro permanent d’émission PERMNO y est bijective. Chaque ligne retenue par H53 possède au moins une telle correspondance dans ses 505 observations précédant l’exécution. Ce rapprochement a lieu après le choix.

Le classement ne consulte ni la survie à la dernière date, ni une cotation à venir, ni la date inscrite dans certaines étiquettes historiques. **Sur 459 titres effectivement détenus, 172 sont absents de l’indice à la fin de 1996.** Les exclusions pour historique incomplet privilégient toutefois les titres déjà anciens et régulièrement observés. La vérification ne peut déceler les omissions communes à toutes les tables du fournisseur.

| Filtre successif, 100 décisions centrales | Lignes |
|---|---:|
| Membres les jours de décision | 50 000 |
| Présence discontinue sur les 505 séances ou entrée récente | −4 011 |
| Au moins une clôture absente ou simplement reportée | −1 318 |
| Au moins un rapport de clôtures ajustées inférieur ou égal à 0,5 ou supérieur ou égal à 2 | −8 |
| Dispersion des résidus insuffisante | 0 |
| Lignes classées | **44 663** |

Pour chaque série retenue, j’estime la pente par moindres carrés avec constante sur les 252 premières variations logarithmiques du titre et du marché. Sur les 231 suivantes, je retranche uniquement le produit de la pente par la variation du marché. Les 21 dernières variations sont contrôlées pour l’admissibilité et exclues du score. Le score est la moyenne des 231 résidus divisée par leur écart type d’échantillon. J’ai repris séparément les variations logarithmiques de l’indice de prix et celles de French calculées à partir de `Mkt-RF + RF`.

À dix décimales, aucun ex æquo sur l’ensemble des titres classés. Les effectifs, l’ordre et les **8 000 scores publiés** concordent pour les 40 premiers de chaque trimestre et des deux séries de marché. Au-delà du rang 40, les scores individuels sont absents du journal et seuls les effectifs sont comparables.

Chaque redémarrage commence sans titre. Je garde d’abord les lignes de la cible précédente encore classées parmi les 40 premières, puis je complète par ordre de score jusqu’à 20. Sur 2 000 places, 1 121 reconductions dont 374 aux rangs 21 à 40, et 879 entrées ou retours. Le suivi des titres réellement détenus est distinct de cette mémoire de décision. Les quatre ventes bloquées concernent CYM, CRF, COE et RCC. Ces lignes restent en portefeuille jusqu’au retrait de l’indice.

## Continuité des cours pendant la détention

Le journal central H53 comporte 1 306 achats, 1 521 ventes, 32 sorties de l’indice, 4 blocages et 19 liquidations finales. Chacun des 2 846 achats, ventes et liquidations ordinaires possède une clôture utilisable. **Le volume est absent sur 2 708 de ces 2 846 opérations.** Une clôture publiée ne suffit donc pas à établir qu’un ordre aurait pu être entièrement exécuté au prix retenu.

Sur 125 700 observations titre-séance en portefeuille, 125 504 ont une nouvelle clôture comparable à la dernière disponible et 196 sont manquantes ou reportées. Aucun rapport observé ne sort de l’intervalle ouvert de 0,5 à 2. Parmi les 28 changements de source, le plus grand mouvement absolu atteint 7,337 % sur NEM le 31 juillet 1996. À ces raccords, les variations des colonnes `close` et `adj_close` diffèrent au plus de 2,23 × 10⁻¹⁶.

Le seuil de 30 % sert uniquement à documenter les mouvements après calcul. Les huit cas viennent tous d’une source inchangée d’une observation à l’autre. Les documents externes servent à situer les événements. Tous les pourcentages viennent des données de l’étude.

| Date | Étiquette et variation ajustée | Éléments de contrôle |
|---|---|---|
| 8 mai 1974 | CSP-199001 −38,10 % | Combustion Engineering, PERMNO 18999. Comparaison avec le 6 mai, car la séance du 7 est reportée. Le [Commercial and Financial Chronicle du 11 mai, p. 9](https://fraser.stlouisfed.org/files/docs/publications/cfc/cfc_19740511.pdf#page=9) relie la chute du mercredi aux risques contractuels du nucléaire révélés par la presse. Les [plaignants dans l’affaire Wood](https://law.justia.com/cases/federal/appellate-courts/F2/643/339/454281/) situent leurs découvertes au 7 mai. Un [témoignage au Congressional Record, p. 14175](https://www.govinfo.gov/content/pkg/GPO-CRECB-1977-pt12/pdf/GPO-CRECB-1977-pt12-2-2.pdf#page=37) rapporte une suspension, sans en établir les horaires. |
| 19 et 20 octobre 1987 | UN-202011 −35,54 % puis +37,18 %. TGR-198902 −34,23 %, TT −30,29 % et EKDKQ-201309 −30,24 % le 19. | Ces cinq mouvements correspondent à la période du [krach du 19 octobre et de la reprise du lendemain](https://www.federalreservehistory.org/essays/stock-market-crash-of-1987). La source macroéconomique ne certifie pas les prix individuels. |
| 7 mars 1994 | GQ-199404 +37,20 % | Grumman, PERMNO 21274. [Annonce de l’accord avec Martin Marietta](https://investor.northropgrumman.com/node/34951/html). La variation de la colonne `close` vaut +35,74 %. La cause de l’écart d’ajustement reste indéterminée. |
| 11 juillet 1994 | MCK-199411 +33,79 % | Ancien McKesson, PERMNO 25646. [Annonce de la vente de PCS Health Systems à Eli Lilly](https://www.upi.com/Archives/1994/07/11/Lilly-to-purchase-PCS-for-4-billion/3487773899200/). |

Les deux colonnes donnent les mêmes mouvements à l’arrondi présenté pour les sept cas autres que Grumman. Deux variations plus petites peuvent aussi être rapprochées d’annonces. Les nouvelles sur [les résultats de Lotus](https://www.sec.gov/enforcement-litigation/administrative-law-judges-decisions/151) accompagnent la baisse du 21 juin 1994 (−27,98 %). La presse rapporte [l’offre de McCaw sur LIN](https://www.latimes.com/archives/la-xpm-1989-06-07-fi-1757-story.html) le 7 juin 1989 (+25,12 %). Un changement d’identité ou un mauvais ajustement interne à une même série peuvent échapper au contrôle des seuls raccords.

## Les 24 retraits sans cours de H53

Huit des 32 retraits comportent une clôture exploitable à la première séance d’absence. Pour les 24 autres, le délai depuis la dernière observation utilisable va de 1 à 30 séances, avec une médiane de 6. Les dates de retrait viennent des listes de l’étude. Les noms historiques ont été rapprochés par PERMNO via la [table des anciennes sociétés](https://raw.githubusercontent.com/Johnbrick123/sp500-data/snapshot-2026-12/pre1996/departed_labels.csv) jusqu’en 1995 et le dépôt Hilton pour Bally en 1996. Les étiquettes du fournisseur peuvent avoir été attribuées rétrospectivement.

| Étiquette (PERMNO) | Dernière clôture | Retrait | Séances | Contexte documenté |
|---|---|---|---:|---|
| BF-197804 (18331) | 1978-04-25 | 1978-05-04 | 7 | [Budd, filiale de Thyssen le 25 avril 1978](https://www.sec.gov/news/digest/1978/dig101978.pdf#page=2) |
| PPI-197804 (45663) | 1978-04-28 | 1978-05-11 | 9 | [Peter Paul, rachat par Cadbury-Schweppes en avril 1978](https://www.ftc.gov/system/files/documents/reports/statistical-report-mergers-acquisitions-1978/statistical_report_on_mergers_aug1980.pdf#page=63) |
| CYM-197909 (42657) | 1979-09-21 | 1979-10-11 | 14 | [Cyprus Mines, fusion avec Amoco CYM le 21 septembre 1979](https://law.justia.com/cases/california/court-of-appeal/4th/35/814.html) |
| BEL-198012 (50534) | 1980-12-10 | 1980-12-18 | 6 | [Belden, fusion avec Crouse-Hinds le 10 décembre 1980](https://fliphtml5.com/mlruc/ptgi/Belden-History-Book/65/) |
| CRF-198107 (27342) | 1981-07-01 | 1981-08-13 | 30 | [Copeland, participation du groupe Hillman signalée à la SEC](https://www.sec.gov/news/digest/1981/dig031781.pdf#page=7). [Rachat en 1981 selon la plainte citée dans une décision de justice](https://www.supremecourt.ohio.gov/rod/docs/pdf/3/2026/2026-Ohio-525.pdf#page=3). Date exacte incertaine. |
| IBP-198108 (46252) | 1981-08-12 | 1981-09-10 | 20 | [Iowa Beef Processors, rachat par Occidental en août 1981](https://www.sec.gov/Archives/edgar/data/52477/000005247701500029/form10k2000.txt) |
| ID-198208 (48434) | 1982-08-17 | 1982-08-19 | 2 | [Ideal Toy, reprise par CBS en août 1982](https://www.worldradiohistory.com/Archive-All-Music/Cash-Box/80s/1982/CB-1982-08-28.pdf#page=6) |
| SX-198312 (14496) | 1983-12-23 | 1983-12-29 | 3 | [Southern Pacific et Santa Fe, holding commune le 23 décembre 1983](https://www.dol.gov/sites/dolgov/files/EBSA/about-ebsa/our-activities/resource-center/advisory-opinions/1984-36a.pdf#page=1) |
| HYST-198402 (43132) | 1984-02-16 | 1984-03-01 | 9 | [Hyster, rachat avec effet de levier en 1984](https://www.fundinguniverse.com/company-histories/hyster-company-history/) |
| COE-198403 (24707) | 1984-03-27 | 1984-04-12 | 12 | [Cone Mills, rachat avec effet de levier le 27 mars 1984](https://law.justia.com/cases/federal/appellate-courts/F3/6/1028/576562/) |
| RCC-198406 (21303) | 1984-06-29 | 1984-07-19 | 13 | [Royal Crown Cola, rachat par Southeastern Public Service en 1984](https://www.encyclopedia.com/books/politics-and-business-magazines/triarc-companies-inc-formerly-dwg-corporation) |
| MB-198409 (43510) | 1984-09-07 | 1984-09-13 | 4 | [Milton Bradley, rachat par Hasbro en 1984](https://www.sec.gov/Archives/edgar/vprr/0202/02029742.pdf#page=52) |
| SRT-198411 (23325) | 1984-11-20 | 1984-11-23 | 2 | [St. Regis Paper, accord avec Champion en septembre 1984](https://www.govinfo.gov/content/pkg/CHRG-109hhrg22849/pdf/CHRG-109hhrg22849.pdf#page=16), [reprise en 1984](https://law.justia.com/cases/massachusetts/court-of-appeals/volumes/28/28massappct961.html) |
| CMK-198501 (30365) | 1985-01-21 | 1985-01-31 | 8 | [Carnation, filiale de Nestlé en janvier 1985](https://law.justia.com/cases/federal/appellate-courts/F3/152/83/543748/) |
| ANG-198505 (24141) | 1985-05-15 | 1985-05-23 | 6 | [American Natural Resources, rachat par Coastal le 15 mai 1985](https://www.sechistorical.org/collection/papers/1980/1987_0313_WinchTakeovers.pdf#page=9) |
| NB-198509 (63255) | 1985-09-09 | 1985-09-12 | 3 | [Nabisco Brands, fusion avec R.J. Reynolds en septembre 1985](https://www.latimes.com/archives/la-xpm-1985-09-11-fi-7359-story.html) |
| OI-198703 (13661) | 1987-03-23 | 1987-03-26 | 3 | [Owens-Illinois, rachat par KKR en mars 1987](https://www.ftc.gov/sites/default/files/documents/commission_decision_volumes/volume-115/ftc_volume_decision_115_january_-_december_1992pages_179-335.pdf#page=7) |
| DM-198708 (11690) | 1987-08-12 | 1987-08-27 | 11 | [Dome Mines, fusion de trois minières approuvée le 12 août 1987](https://www.upi.com/Archives/1987/08/12/Shareholders-approve-merger-of-three-miners/9855555739200/) |
| BUR-198709 (20677) | 1987-09-03 | 1987-09-10 | 4 | [Burlington Industries, rachat avec effet de levier le 3 septembre 1987](https://law.justia.com/cases/federal/district-courts/FSupp/796/866/1559453/) |
| NWA-198907 (21485) | 1989-07-26 | 1989-07-27 | 1 | [NWA, reprise par le groupe Checchi le 27 juillet 1989](https://www.upi.com/Archives/1989/07/27/Northwest-Airlines-36-billion-sale-completed/4649617515200/) |
| HIA-199002 (39669) | 1990-02-07 | 1990-02-26 | 12 | [Holiday Corp., opération Bass et séparation de Promus approuvées en janvier 1990](https://www.upi.com/Archives/1990/01/17/Holiday-Inn-shareholders-approve-Bass-buyout/4161632552400/) |
| SFX-199509 (66069) | 1995-09-21 | 1995-09-22 | 1 | [Santa Fe Pacific, rapprochement avec Burlington Northern le 22 septembre 1995](https://www.sec.gov/Archives/edgar/data/934612/000093461210000016/d10k.htm) |
| FFB-199512 (52505) | 1995-12-29 | 1996-01-02 | 1 | [First Fidelity Bancorporation, acquisition par First Union le 1er janvier 1996](https://www.sec.gov/municipal/uwriter) |
| BLY-199612 (58480) | 1996-12-18 | 1996-12-19 | 1 | [Bally Entertainment, fusion avec Hilton le 18 décembre 1996](https://www.sec.gov/Archives/edgar/data/47580/000091205701514134/a2044438z424b5.htm) |

Ce faisceau d’indices appuie l’interprétation de disparitions liées à des opérations sur titres. Le cas le plus incertain est Copeland, avec 30 séances sans nouveau prix. Une annonce, l’approbation du traité ou la date de prise de contrôle ne prouvent pas le dernier jour de cotation. Faute de reconstituer les échanges de titres, les versements et leurs dates, les sensibilités de décote du [protocole](PROTOCOLE.md) demeurent essentielles.

## H52 et la liste des sept

J’ai classé chaque liste semestrielle par valeur absolue de PRC multipliée par SHROUT, puis PERMNO croissant en cas d’égalité. Les sept lignes de juin et décembre de l’année précédente donnent les deux semestres centraux. Le décalage d’un an emploie respectivement décembre de l’avant-dernière année et juin de l’année précédente. Les arrêtés, bornes d’utilisation, candidats et choix concordent. La [date de publication des quantités](../dated_caps/PROVENANCE.md) reste inconnue.

Sur 2 100 places mensuelles centrales, six ne sont plus membres et 43 n’ont pas l’historique complet. Le champ `admissible` compte les 2 094 présences avant ce second filtre. Les 2 051 progressions utilisables sur 126 intervalles concordent. Seule la meilleure ligne est soumise aux conditions de hausse positive et de dépassement de sa moyenne sur 200 clôtures. Le compte vise les espèces 20 mois.

Quatorze titres sont détenus, dont un absent de l’indice à la fin de 1996. Aucun retrait forcé. Sur 5 897 observations en portefeuille, 5 896 clôtures sont comparables. Les trois changements de source concernent KO, avec au plus 0,995 % de variation absolue. La plus forte variation en détention est −21,25 % pour T-200511 le 19 octobre 1987. Le volume manque sur 241 des 260 achats, ventes et liquidations.
