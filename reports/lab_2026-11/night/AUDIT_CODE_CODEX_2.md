# Seconde relecture adverse — corrections du portage de nuit H21–H23

**Verdict : corrections acceptées avec réserves. La correction B2 reste partielle ; ce verdict n'autorise pas un lancement de validation.**

Audit du 11/11/2026, code `8f58a2f2d65f35cfcef2a50d8963a738db609c52`, comparé à `cdc5c13`. Les nouveaux comptes corrigent l'utilisation anticipée de l'argent et les ventes sans prix. Les deux capitaux H23 corrigés sont reproduits indépendamment : **25 986,9608 USD de nuit et 21 430,3225 USD pour le panier conservé**. Cependant, la composition du nettoyage et de la nouvelle correction des gains suspects ne respecte pas toujours « gain annulé, perte gardée ». B3 et la décision sur la causalité du nettoyage restent également à traiter avant validation, comme le reconnaît le complément de protocole.

## Périmètre et preuves

Lecture dans l'ordre demandé : `CLAUDE.md`, premier audit, puis complément de protocole. Examen du diff demandé, des sources, tests, tableaux avant/après et JSON de développement. Aucun dossier dont le nom contient `holdout` n'a été lu, parcouru ou énuméré ; aucune donnée 2025–2026 n'a été lue. Aucun appel d'API, aucun contenu de `.env` affiché, aucun commit. Les sources, tests, protocole, registre et rapports préexistants restent inchangés.

Preuves conservées dans `reports/lab_2026-11/night/audit2/` :

- `recalcul_independant.py`, `recalcul.json`, `equity_independent.csv` : comptes indépendants depuis les trois sources demandées, sans importer les modules du projet ; quantités d'actions et argent, frais du panier résolus par dichotomie.
- `sondes.py`, `sondes.json` : sondes synthétiques qui, elles, importent volontairement le moteur pour confronter son comportement aux règles. Sur 35 comparaisons chiffrées, 29 sont conformes et six matérialisent les deux contre-exemples B2 sous trois chemins de calcul ; deux sondes supplémentaires concernent les enchères.
- `controle_encheres.py`, `auction_candidates.csv`, `auction_changes.csv`, `auction_check.json` : reconstruction du départage depuis les lots locaux d'enchères, sans téléchargement.
- `tests.log` : **35 tests officiels réussis**, 12,111 s. Les sondes B2 ne sont pas couvertes par ces tests.
- `essai_a_blanc.py`, `dry_run.log`, `dry_run/baskets_top10.csv` : lanceur exécuté uniquement avec `--dry-run`, sept empreintes conformes, paniers identiques au CSV courant. Seul `OUT` est redirigé vers `audit2/dry_run/`, pour préserver le CSV suivi par Git.
- `basket_changes.csv`, `verification_summary.json` : comparaison des paniers et synthèse numérique.

## Suivi de chaque constat du premier audit

| Constat | État | Fichier:ligne et preuve |
|---|---|---|
| **B1 — argent crédité avant vente ; panier vendu sans prix** | **Corrigé** | `src/night_study.py:199`, `:203`, `:214`, `:238`, `:246`, `:251`. Positions et liquidités explicites ; achat limité au cash ; position sans prix conservée. Sondes de changement de mois, reprise en hausse/baisse, fin tronquée et capital insuffisant conformes. |
| **B2 — gain traversant un suspect** | **Partiellement corrigé** | `src/night_study.py:56`, `:206`, `:212`, mais aussi `src/universe_data.py:63` et `reports/run_night_study.py:54`. Le plafonnement existe dans les deux fonctions demandées ; son interaction avec les prix déjà neutralisés déforme encore certains rendements réalisés. Contre-exemples ci-dessous. |
| **B3 — chaîne de validation et cache sans période** | **Non corrigé, explicitement reporté** | `reports/run_night_study.py:40`, `:116`, `:234`, `:250` ; `reports/download_auction_prices.py:31`, `:59`. Toujours un lanceur de conception, aucune chaîne de validation avec verdict final ; lots réutilisés sur leur existence. Le protocole `:187` reconnaît ce travail restant. |
| **I1 — nettoyage non causal** | **Non corrigé dans le code ; limite documentée** | `src/universe_clean.py:196`, `src/universe_data.py:180`, `:192`, `:201` ; protocole `:183`. Le lendemain intervient toujours dans certains flags ; le masque décide toujours des prix et de l'admissibilité. L'essai à blanc confirme zéro achat top10 écarté pour cours suspect pour les trois paniers, sans démontrer la causalité du traitement général. |
| **I2 — fenêtre héritant des positions antérieures** | **Partiellement corrigé : convention clarifiée, calcul maintenu** | `reports/run_night_study.py:95`, `:104` ; protocole `:182`. Le capital publié compose les rendements datés de la fenêtre d'un compte préchauffé ; il ne représente pas un compte nouvellement ouvert le 02/01/2018. Absence de frais d'entrée et liquidation propres à la fenêtre désormais déclarée. |
| **I3 — plusieurs symboles conformes** | **Partiellement corrigé** | `src/auction.py:65`, `:68`, `:69`, `:70`. La distance précède désormais le symbole actuel ; les ambiguïtés sont comptées. Départage reproduit pour les 286 cas, tous au prix exact de clôture de la barre. L'identité économique et la qualité de l'ouverture ne sont toujours pas garanties par ce seul critère. |
| **I4 — conclusions dépassant les chiffres** | **Corrigé** | Rapport de résultats `:10`, `:81`, `:90`, `:94`. Période exploratoire explicitée ; 2 pb présentés comme équivalent de croissance mêlant les deux prix ; volatilité donnée comme explication compatible ; ouverture antérieure pour H03 rappelée. |
| **M1 — première perte absente de la pire chute** | **Corrigé** | `src/night_study.py:302`, test `tests/test_night_study.py:268`. Le sommet initial 1 est inclus par le plancher du maximum cumulé ; une perte initiale de 50 % donne bien −50 %. |
| **M2 — couverture d'enchères mal décalée** | **Corrigé pour la mesure prévue** | `reports/run_night_study.py:145`, `:155`, `:162`, `:219`. Clôture de la veille et ouverture du jour, membres de la veille. La mesure porte sur les places demandées, y compris les nuits non exécutables, et non sur un journal de transactions filtré après exécution. |
| **M3 — financement approché ; témoin du coût d'équilibre** | **Corrigé et clarifié** | `src/night_study.py:258`, `:260`, `:265` ; `reports/run_night_study.py:87`, `:107` ; protocole `:181`. Frais sur les montants effectivement échangés, financement résolu ; témoin explicitement fixé à 1 pb. Le compte indépendant utilise une autre résolution et reproduit le capital du panier. |

### B1 : vérification des cas limites

**Changement de mois avec position bloquée.** Dans `sondes.json`, `night_month_change_blocked` et `basket_month_change_blocked` achètent A à 10 le 30 janvier ; A n'a aucun prix les 31 janvier et 1er février ; le panier passe à B le 1er février. B monte pendant l'immobilisation mais aucun capital libéré fictivement ne la finance. A est vendue à 20 le 2 février : série `[0, 0, 0, +100 %, 0]`. Une reprise à 5 donne `[0, 0, 0, −50 %, 0]`. Le gain ou la perte est donc inscrit à la date réelle de vente.

**Fin d'échantillon.** Les mêmes comptes tronqués avant la reprise gardent A à sa dernière valeur comptable ; aucun produit futur n'est crédité. La nuit n'achète pas à la dernière séance (`:215`). Une position sans prix ni rendement de sortie reste immobilisée dans les deux comptes. Cela préserve l'argent disponible, sans prétendre connaître la valeur économique de liquidation d'une position invendable.

**Titre encore détenu, rachat et cash insuffisant.** La nuit exclut du nouvel achat toute position encore présente (`basis == 0`, `:214`). Si une clôture devient valide, la position est d'abord vendue dans la boucle des ventes ; un rachat ce soir-là est alors possible et facturé normalement. La sonde `night_repurchase_after_release` donne exactement le doublement à la reprise puis +50 % sur le rachat, sans position en double. `spend = min(target, cash / nombre)` borne la dépense globale. Les sondes avec une moitié immobilisée montrent que les achats suivants utilisent uniquement les liquidités restantes.

**Places contre parts égales.** Avec `slots=2`, une seule action disponible reçoit la moitié du capital ; avec `slots=None`, elle reçoit toutes les liquidités disponibles. Le cas avec une autre position bloquée distingue également ces deux conventions. Le panier conservé réserve la valeur des positions gelées avant de financer ses cibles et ses frais (`:251` à `:265`).

**Sortie de cote.** La nuit utilise le dernier instant valide parmi ouvertures et clôtures (`:198`, `:209`) ; le panier utilise sa dernière clôture (`:237`, `:243`). Le versement intervient à la séance suivante, conformément à l'hypothèse ajoutée au protocole, et ne supporte aucun frais de vente (`:210`, `:244`). Le coût d'achat déjà payé subsiste. Avec une sortie de −40 %, les sondes retrouvent 0,6 du montant placé, sans appliquer le facteur de frais de vente. Sans rendement connu, aucune liquidation automatique.

**Date du capital.** Pour la nuit, `equity[t]` est bien relevé après les ventes et règlements, avant les achats du soir (`:213`). Les frais de ces achats apparaissent donc dans le rendement daté du lendemain. Le panier est relevé après son éventuel rééquilibrage de clôture (`:267`). Le script indépendant applique ces mêmes dates de relevé ; les confondre déplacerait les frais de bord de fenêtre.

## Réserve importante sur B2 : nettoyage et rendement réalisé

**Localisation :** `src/universe_data.py:63`, `:68`, `reports/run_night_study.py:54`, `src/night_study.py:47`, `:57`, `:205`, `:206`.

Sur des prix d'exécution auxquels aucune neutralisation préalable n'a été appliquée, la correction est correcte : achat 10, séance suspecte masquée, vente 20 → gain annulé ; vente 5 → perte de 50 % conservée. Les deux fonctions passent ces contrôles. La séance suspecte est suivie par position pour le compte, par intervalle entre achat et vente pour l'analyse descriptive.

Mais le lanceur reçoit déjà les prix transformés par `_neutralize`. Exemple sans dividende ni fractionnement :

| Prix après une séance suspecte, achat initial à 10 | Règle sur la vente réalisée | Chaîne actuelle |
|---|---:|---:|
| Ouverture 15, clôture 20 | gain de +50 % ramené à **0 %** | **−25 %** |
| Ouverture 5, clôture 20 | perte de **−50 %** gardée | **−75 %** |
| Ouverture 30, clôture 20 | gain ramené à **0 %** | 0 % |
| Ouverture 15, clôture 5 | gain ramené à **0 %** | 0 % |
| Ouverture 5, clôture 5 | perte de **−50 %** gardée | −50 % |

Lorsque la clôture de reprise vaut 20, le chargeur multiplie tous les prix repris par 10/20. L'ouverture 15 devient 7,5, et l'ouverture 5 devient 2,5. Le nouveau plafonnement ne peut pas réparer ces pertes déjà fabriquées ou amplifiées. Le facteur `data.close / data.raw_close` transmet aussi cette transformation aux enchères. Les six sondes divergentes couvrent `night_account`, `executed_night` et `execution_prices` avec enchères, pour les deux premières lignes du tableau.

Il ne s'agit pas d'une deuxième multiplication aveugle du facteur de nettoyage : **deux corrections différentes s'empilent sur des points de référence différents**, et leur composition n'équivaut pas au plafonnement du rendement réalisé demandé par le premier audit. Le facteur de clôture était déjà présent dans `cdc5c13` ; le nouveau code ferme le cas de gain résiduel signalé en B2, mais n'achève pas le traitement demandé de cette interaction.

**Correction proposée :** distinguer les prix ajustés des seules opérations sur titres des prix neutralisés pour les séries descriptives ; calculer le rendement effectif d'une position avec les premiers, puis appliquer une seule fois `min(rendement, 0)` si le trajet franchit un suspect. Une solution équivalente peut conserver et annuler explicitement le facteur de neutralisation pour cette position. Ne pas supprimer indistinctement les ajustements de dividendes ou de fractionnements. Ajouter un contrôle de chaîne chargeur → enchères/repli → vente sur ces combinaisons avant de considérer B2 soldé.

**Impact établi ici :** aucun écart sur les capitaux H23 reproduits. Le compte indépendant ne rencontre aucune vente de marché retardée au-delà de la séance suivante sur ce top10 ; les achats écartés pour suspect sont nuls. L'existence de contre-exemples interdit toutefois de conclure que cette règle sera correctement appliquée dans un futur échantillon.

## I3 : correction correcte, garantie d'identité encore limitée

Reconstruction depuis `data/night/auctions_raw/batch_*.parquet`, les alias du fichier de titres et les barres conservées dans le fichier d'enchères :

| Titre | Séances à plusieurs symboles conformes |
|---|---:|
| AXON | 16 |
| COR | 101 |
| DD | 18 |
| DOC | 10 |
| HR | 96 |
| NKLA | 20 |
| PSTG | 25 |
| **Total** | **286** |

Le choix par distance reproduit **toutes** les lignes stockées. Chaque candidat choisi a un écart de clôture de **0 %** avec la barre ; l'écart absolu maximal à l'ouverture est de 1,518 %. Sur les 286 ambiguïtés, **222 choix changent réellement** par rapport à la priorité à `own_symbol`, les 64 autres étaient déjà sur le même symbole. Le seul changement de panier H23 est bien en mars 2018 : **COR remplace QRVO** ; H22a et H22b sont identiques.

La règle implémentée est donc correcte en tant que minimum de distance relative à la clôture, ou à l'ouverture faute de clôture. Elle ne suffit pas à certifier l'identité : la sonde `closest_close_wrong_open` propose une barre ouverture/clôture à 10, un candidat ouverture 20/clôture 10 et un autre ouverture 10/clôture 10,01. Le premier gagne malgré son ouverture incohérente ; le garde-fou [1/3, 3] ne l'élimine pas. La bourse, les dates de validité des alias, les heures et les tailles positives ne sont toujours pas contrôlées. Cette limite prolonge I3 ; elle n'établit pas un mauvais choix réel parmi les 286 cas contrôlés.

Avant validation : conserver le diagnostic, confronter les ambiguïtés à une identité historique datée ou signaler les cas non résolus avec une politique de repli figée. Ne pas ajuster la tolérance aux rendements.

## Nouveautés du lanceur et constats supplémentaires

**`--correction`.** `reports/run_night_study.py:240` vérifie que les trois hypothèses ont déjà été lancées ou jugées, conserve les dates et contrôles d'empreintes, puis écrit `summary_NOM.json` (`:271`). `summary.json` n'est pas réécrit par le chemin `audit_codex`. Aucun rendement n'alimente une sélection nouvelle et aucun accès supplémentaire à la validation n'est ajouté. L'annonce de la correction au protocole reste une obligation de procédure, non une condition vérifiée par le programme ; un nom réutilisé écraserait sa sortie précédente. Le CSV de paniers reste commun aux versions (`:258`) : pour une conservation complète des entrées de chaque résultat, proposer aussi un CSV suffixé ou un manifeste de version. Dans cet audit, son état d'origine est récupérable dans `cdc5c13` et son état corrigé est vérifié dans `8f58a2f`.

**`ecart_avec_ventes_differees`.** `reports/run_night_study.py:181`, `:182`, `:202`. `executed_night` utilise effectivement un prix futur de vente, mais uniquement comme **résultat à mesurer**, après constitution des paniers. Il ne fournit ni score, ni ordre, ni verdict : ce n'est pas une nouvelle fuite d'information vers les décisions. Attention à l'interprétation : le rendement étendu reste daté du lendemain de l'achat ; le jour soustrait est celui de cette date, remplacé par zéro s'il manque. Ce chiffre mélange donc des horizons variables et ne représente pas un rendement quotidien de portefeuille ni une comparaison à durée de détention identique. Il reste affecté par la réserve B2. Le JSON publie bien +5,7346 pb et t = 3,2599, conformément au texte arrondi ; ces statistiques n'ont pas été réestimées intégralement ici.

**`seances_titres_hors_test`.** `reports/run_night_study.py:195`, `:203`. Le compteur croise les membres de la veille avec les valeurs manquantes de `night - day` : le décalage est cohérent avec le test principal. Il ne retire aucune observation supplémentaire et ne modifie pas les paniers. Le mot « sans prix » couvre aussi le cas où c'est la clôture précédente qui manque. Les 484/362 sont les compteurs du test principal sur 2016–2024, pas ceux de la sensibilité aux ventes différées ; le rapport gagnerait à le préciser explicitement.

Classement des constats de cette passe :

| Gravité | Constat, origine et correction proposée |
|---|---|
| **Important** | Interaction du nettoyage avec B2 : cas démontrés ci-dessus. Défaut préexistant du facteur, insuffisamment résolu par la correction ; calculer puis plafonner le rendement réalisé sur une échelle non déjà neutralisée. |
| **Mineur — nouvelle régression** | `src/auction.py:70` place maintenant `distance` avant `own_symbol` même quand **aucun** candidat n'est conforme. Contrairement à la docstring `:61`, le symbole actuel n'est alors plus prioritaire : la sonde choisit OLD à 12 plutôt que OWN à 13 face à une barre à 10, tous deux refusés. Aucun effet direct sur les exécutions, qui ignorent `matched=False`. Corriger le tri des lignes refusées, ou sa documentation. |
| **Mineur — précision documentaire** | Rapport de résultats `:103` : « rattachement […] corrigé sur 286 séances » confond les 286 ambiguïtés et les **222 rattachements changés**. Écrire les deux effectifs. Le protocole `:173`, qui dit seulement « concernées », n'est pas faux sur ce point. |
| **Mineur — traçabilité** | Le nouveau mode préserve le JSON initial, mais pas un jeu de paniers propre à chaque version. Versionner la liste ou l'identifier dans le manifeste du résultat ; refuser l'écrasement accidentel d'un suffixe déjà utilisé. |

**Aucun nouveau défaut bloquant introduit par le diff n'a été établi.** B3 reste le blocage connu de préparation de validation ; I1 doit y recevoir un traitement explicite avant lecture des rendements. Les réserves B2 et I3 doivent être résolues ou précisément arbitrées et figées avant ce lancement, sans réglage sur cette période.

## Recalcul indépendant obligatoire

Sources : `prices_dev.parquet`, `securities_dev.parquet`, lignes `matched` de `auction_prices.parquet`, et paniers H23 du CSV au commit `8f58a2f`. Aucun import de `src/night_study.py`, de `reports/run_night_study.py`, ni de `universe_data` dans le script indépendant. Le script de sondes et celui d'essai à blanc sont distincts de ce recalcul.

Les comptes tournent depuis les paniers de février 2016. Pour respecter la convention explicitée en I2, les 10 000 USD multiplient le rapport entre le capital au 31/12/2024 et celui de la dernière séance avant le 02/01/2018. Le compte de nuit garde chaque lot jusqu'au prix réellement disponible, réserve son argent, paie les achats et ventes et liquide les sorties définitives sans frais de vente. Le panier suit des quantités d'actions, marque les positions aux clôtures disponibles et finance chaque changement de panier avec ses liquidités et ventes ; la dichotomie diffère de l'itération du code audité.

| H23 top10, 1 pb par côté, 1 761 séances de 2018–2024 | Publié arrondi | Recalcul indépendant | Écart relatif à l'arrondi |
|---|---:|---:|---:|
| Nuit seule | 25 987 USD | **25 986,9607788192 USD** | −0,000151 % |
| Panier conservé | 21 430 USD | **21 430,3224511272 USD** | +0,001505 % |

L'écart au JSON de pleine précision est inférieur à **3 × 10⁻¹⁰ USD** pour chacun. Aucun écart ne dépasse 0,5 % ; il n'y a donc pas d'écart matériel à expliquer. Le changement de capital de nuit par rapport aux 25 705,77 USD du premier audit est bien présent dans les données et paniers corrigés, sans nécessiter de créditer une vente future.

Sur tout le préchauffage et la fenêtre, le compte de nuit trouve 13 règlements de sorties définitives, dont **10 dans 2018–2024**, et aucune vente de marché différée au-delà de la séance suivant l'achat. Le panier ne rencontre aucune sortie de position différée faute de clôture dans ce top10. Les contre-exemples synthétiques restent donc nécessaires : les bons capitaux de développement n'exercent pas toutes les branches corrigées.

## Ce qui n'a pas pu être vérifié

- Aucune donnée, couverture, chaîne ou performance de 2025–2026 ; ce périmètre est resté fermé.
- Aucune vérification externe des identités historiques, des heures et bourses des enchères ou des modalités et dates effectives de paiement des disparitions. Le règlement à la séance suivante est une hypothèse du protocole, pas une date économique démontrée.
- Aucun recalcul indépendant complet des quintiles, de leurs statistiques, de toutes les sensibilités ou des autres portefeuilles H21/H22. Les 484/362 et le test descriptif différé ont été contrôlés par lecture de leur construction et du JSON, pas par reconstruction intégrale de la coupe.
- Le nombre de 75 flags dépendant du lendemain n'a pas été recalculé dans cette seconde passe. La dépendance future du code est toujours directement observable ; l'essai à blanc vérifie uniquement les exclusions top10 nulles et les paniers courants.
- Aucun contrôle causal complet depuis données brutes tronquées jusqu'aux ordres ; aucune simulation du règlement réel, de la marge, des fractions d'action ou des limites horaires des enchères.

## Résumé final

1. Corrections acceptées avec réserves ; aucune autorisation de lancer la validation.
2. B1 corrigé : positions bloquées, cash et dates de vente correctement conservés.
3. B2 partiel : le nettoyage préalable peut fabriquer ou amplifier une perte réalisée.
4. H23 indépendant : 25 986,96 USD de nuit ; 21 430,32 USD conservés.
5. Aucun écart matériel avec les capitaux corrigés publiés.
6. 35 tests officiels réussis ; six sondes de chaîne documentent la réserve B2.
7. I3 : 286 ambiguïtés vérifiées, 222 rattachements changés ; identité historique encore à garantir.
8. M1, M2, M3 et sortie de cote sans frais validés ; I2 et I4 clarifiés.
9. B3 et le traitement causal I1 restent à figer et relire avant validation.
10. Aucune donnée interdite lue ; seules les nouvelles preuves d'audit et ce rapport sont ajoutés.
