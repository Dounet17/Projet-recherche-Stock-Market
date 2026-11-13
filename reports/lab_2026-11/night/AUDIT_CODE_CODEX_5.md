# Cinquième audit du portage de nuit

Audit du 13/11/2026, branche `etude-news`, HEAD `ceb1e3a`. Relecture des commits `dc3d678`, `973304b` et `ceb1e3a`, du protocole et de ses quatre amendements, du quatrième audit et du troisième tour du débat Astra.

**Verdict : ne pas relancer `--correction dividendes` en l'état.** Le versement économique et le retrait du saut sont correctement implémentés, mais un dividende désormais documenté peut rester un « ajustement douteux » : KDP est encore exclu du test d'existence de H23. Le traitement de `factor_jump` pénalise aussi des lots achetés après l'opération. Corriger ces deux points puis relire les changements avant l'unique relance ; aucun résultat nouveau de stratégie n'a été calculé ici.

## Périmètre et protections

- Aucun téléchargement, lancement complet, appel de `--correction`, accès aux dossiers `*holdout_*`, affichage de secret, modification du code source ou du protocole, ni commit.
- `venv/bin/python tests/test_night_study.py` : **48 tests réussis**, en 19,888 secondes. Journal : `audit5/tests.log`.
- Essai à blanc de `main(["--dry-run"])` par `audit5/development.py` : empreintes d'origine conformes, sortie redirigée vers `audit5/`, sans écraser le fichier de paniers déjà modifié dans l'espace de travail.
- Les lectures des fichiers mixtes ont été filtrées avec Arrow **avant conversion pandas** : cours, enchères, news et calendrier limités à 2016-2024 ; opérations limitées aux lignes dont toutes les dates renseignées sont dans cette période ; dividendes limités au détachement de développement, avec projection sur `symbol`, `ex_date`, `rate`. Les liens de news sont limités aux identifiants d'articles autorisés. Les empreintes portent sur les octets opaques des fichiers épinglés, sans décodage des observations hors période.
- Les quantités contrôlées sont des effectifs, des appartenances aux paniers, des événements et des rendements unitaires d'actions. Aucun capital de stratégie réel, test statistique agrégé nouveau, ni verdict recalculé. Les capitaux ci-dessous proviennent exclusivement de marchés inventés.
- L'état initial comportait déjà une modification de `night/baskets_top10.csv` et un dossier non suivi `reports/audit_2026-11-09/` ; ils n'ont pas été modifiés par cet audit.

## Constats bloquants

### B6. Un dividende confirmé conserve le diagnostic de facteur douteux et peut encore disparaître du test

**Localisation :** `src/night_data.py:150`, `src/night_data.py:159`, `src/night_data.py:192` ; propagation dans `reports/run_night_study.py:134`, `reports/run_night_study.py:77`, `reports/run_night_study.py:190` et `src/night_study.py:251`.

`undetermined` est construit avant la résolution des dividendes, en comparant le rendement brut au rendement ajusté historique du fournisseur. La résolution retire ensuite le saut et crée `cash`, mais ne retire ni ce diagnostic devenu expliqué ni l'alerte correspondante. La mesure continue donc de traiter une distribution documentée comme une opération inconnue. Le nettoyage initial ajoutait précisément ce type d'alerte faute de dividende connu (`reports/clean_universe.py:119`, `reports/clean_universe.py:124`).

**Scénario reproduit.** Clôture de 123,66 USD, D documenté de 103,75 USD, ouverture suivante de 20,50 USD, et `suspect_print=True` au détachement. Le chargeur rend `cash=103,75`, `factor_jump=False`, mais **`undetermined=True`**. Le rendement de l'actionnaire est bien **+0,4771146693 %**, tandis que le rendement transmis au test devient **NaN**. Pour un lot acheté la veille, le compte principal est correct, mais le prudent finit à 1 au lieu de 1,0047711467 et la mesure de perte totale à **0**, avec **1 lot douteux** compté.

**Présence réelle, sans calcul de stratégie.** Sur le développement, **29 nuits résolues** conservent à la fois `alert` et `undetermined`. **KDP le 10/07/2018 appartient au quintile du bas de H22b et de H23** : cette observation économique reste exclue de leurs tests principaux et prudents. Aucun de ces 29 cas ne touche directement les paniers top10 demandés ; cela ne répare pas l'entrée du verdict par le test d'existence.

**Correction proposée.** Construire les diagnostics après résolution, distinguer l'alerte due au seul écart brut/ajusté désormais expliqué des autres anomalies de prix, et retirer pour une distribution confirmée le diagnostic de facteur inconnu. Ne pas effacer indistinctement une autre anomalie de prix indépendante. Appliquer les diagnostics effectifs de manière commune aux quintiles, au prudent, au compteur et à la perte totale. Ajouter le cas « dividende confirmé + ancienne alerte d'écart brut/ajusté » et la présence de KDP dans le bas aux contrôles avant relance. Cette correction ne doit modifier ni les scores ni les montants du journal d'ordres.

## Constats importants

### I8. Une opération de la nuit précédente marque aussi le lot acheté après son détachement

**Localisation :** `reports/run_night_study.py:77`, `src/night_study.py:254`, `src/night_study.py:275` ; comparaison avec `reports/run_night_study.py:190`.

`factor_jump` décrit la **nuit menant à t**. Le lanceur l'unit à une alerte de séance, puis `touched[buyable] = flagged[t]` marque les achats de la clôture de t. Ces lots ne détenaient pas l'action pendant cette nuit. Le test prudent, lui, masque `factor_jump[t]` sans le décaler : le compte et le test n'appliquent donc pas la même fenêtre d'exposition à l'opération.

**Scénario reproduit.** Opération à l'ouverture de t, achat à sa clôture pour 10, revente le lendemain à 11, aucune autre alerte. Capital principal **1,10**, prudent **1,00** ; la règle portant sur la nuit d'opération donne **1,10** dans les deux mesures pour ce lot.

**Présence réelle.** Un rejeu des seules détentions et possibilités de vente, sans montants ni rendements, trouve **5 achats après opération dans H23**, aux dates suivantes : ITUB le 28/11/2018, TSLA le 31/08/2020, NVO le 20/09/2023, AVGO le 15/07/2024, MSTR le 08/08/2024. Il en trouve 5 dans H22a et 0 dans H22b. Ce sont des expositions au marquage indu, pas un décompte de gains effectivement retirés : ce dernier n'a pas été calculé.

**Correction proposée.** Passer séparément l'alerte de séance et l'opération nocturne au compte. Marquer une opération seulement sur les positions déjà détenues au début de t ; conserver la règle historique des alertes de prix sur les jours d'achat et de vente. Tester un achat après opération, un lot détenu pendant celle-ci et un lot bloqué qui la traverse. Si l'intention était au contraire de pénaliser toute la séance, cette extension doit être explicitée et rendue cohérente avec le test ; le texte actuel parle d'une nuit d'opération.

Ce retrait indu est conservateur en montant absolu, mais peut changer la condition de passage qui exige aussi le capital prudent. Il ne constitue pas une fuite dans les décisions.

### I9. La sensibilité aux ventes différées oublie les dividendes après la première nuit

**Localisation :** `src/night_study.py:59`, `src/night_study.py:63` ; utilisation dans `reports/run_night_study.py:194` et `reports/run_night_study.py:217`.

Le prix de vente est cherché jusqu'au premier prix valide ultérieur, mais `paid[1:]` ne crédite que le dividende de la première séance suivant l'achat. Les distributions ultérieures pendant la détention sont oubliées. Le remplacement par `exit_return` efface également un éventuel droit acquis transmis par `cash`.

**Scénario reproduit.** Achat à 10 ; séance suivante sans aucun prix ; réouverture un jour plus tard à 9 avec D=1. `night_account` accumule correctement D et rend un capital de **1,00**. `executed_night` rend un produit de **0,90** pour le même achat.

**Correction proposée.** Cumuler les distributions de chaque lot entre l'achat et la vente effective, en incluant le jour de vente et les éventuels droits acquis avant règlement de sortie. Partager cette logique avec le compte ou vérifier leur égalité sur des lots isolés. Le rejeu des top10 ne retrouve pas de dividende après la première nuit d'un lot ; les autres populations restent à contrôler. **Cette sensibilité descriptive n'entre pas dans le verdict actuel**, contrairement à B6 et au capital prudent concerné par I8.

## Constats mineurs

### M1. Le réinvestissement du dividende dans le panier bénéficie implicitement de frais d'achat nuls

**Localisation :** `src/night_study.py:297`, `src/night_study.py:305`, `src/night_study.py:323` ; convention à `reports/lab_2026-11/PROTOCOLE_PORTAGE_NUIT.md:265`.

Le dividende est incorporé directement à la valeur du titre par le rendement total ; seuls les changements ultérieurs de poids déclenchent des frais. La réception sans frais du dividende est explicite au protocole, mais l'exemption de son réinvestissement en actions ne l'est pas.

**Scénario reproduit.** Cours constant de 100, dividende de 10, position conservée, coût amplifié à 1 % pour rendre l'écart visible. Le code termine à **1,0891089109**, contre **1,0881286148** si l'achat financé par le dividende paie le même coût d'achat que les autres. Au coût central, l'écart de ce seul exemple est d'environ **0,10 USD pour 10 000 USD**.

**Correction proposée.** Préciser l'exemption si c'est la convention voulue, ou comptabiliser le dividende séparément puis facturer son achat d'actions. Distinguer la réception en espèces, gratuite, de l'ordre de réinvestissement. Ce point avantage le panier conservé relativement à la nuit et n'est pas le motif principal du refus de relance.

### M2. La borne `end` ne protège pas les lectures annexes

**Localisation :** `src/night_data.py:90`, `src/night_data.py:95`, `src/night_data.py:125` ; `reports/run_night_study.py:58` ; `reports/download_cash_dividends.py:57`.

La borne de développement est vérifiée sur les prix. Les opérations et le calendrier sont chargés intégralement avant rattachement, et le chargeur de dividendes ne reçoit pas cette borne. Une opération hors période pourrait être décodée même si la matrice finale ne garde que les séances de développement. Le téléchargement neuf borne les détachements, mais cela ne garantit pas que chaque autre date de chaque ligne ou chaque fichier annexe reste dans cette période.

**Scénario concret.** Un fichier annexe contenant une ligne future est entièrement lu par `pd.read_parquet`, puis cette ligne disparaît au rattachement. Cela respecte éventuellement le résultat numérique final, mais pas une consigne stricte de lecture aveugle. C'est pourquoi l'essai à blanc de cet audit utilise un adaptateur de lecture filtrée, sans consulter les valeurs exclues.

**Correction proposée.** Projeter les champs nécessaires et filtrer les dates dans la couche de lecture, puis ajouter un contrôle explicite du périmètre de chaque entrée. Aucune fuite dans un score n'est déduite de la seule existence de ce chargement intégral.

## Vérifications positives et reproductions

### Quatrième amendement : rattachement, retrait du saut et unités

- `_symbol_owners` (`src/night_data.py:76`) déduplique les paires titre/symbole puis refuse les symboles partagés, y compris quand un propriétaire n'est pas dans l'univers retenu. L'alias DPS de KDP peut donc être utilisé sans choisir arbitrairement entre propriétaires.
- `_documented` (`src/night_data.py:84`) additionne les distributions d'un même symbole et d'une même date, refuse une date couverte sous deux symboles différents, et marque séparément les opérations de quantité. Les changements de nom seuls ne les bloquent pas. Les sondes couvrent alias partagé, deux symboles, nom inconnu, fractionnement et changement de nom.
- La confirmation est bien une erreur relative du **rapport de facteurs** à 0,5 % (`src/night_data.py:158`). Une erreur de 0,49 % est acceptée, 0,51 % refusée. Ce contrôle ne signifie pas une erreur relative de 0,5 % sur D lui-même.
- Le retrait utilise le saut observé, et D reste le montant documenté : aucun dividende n'est inventé à partir du facteur. `cash = amount * factor` conserve les unités des prix corrigés (`src/night_data.py:163`).
- Recalcul indépendant sur le périmètre protégé : **281 068 distributions**, **12 132 opérations** dont toutes les dates sont autorisées ; **70 737 nuits documentées sans opération de quantité**, **70 469 résolues**, et **aucune différence** entre les paires date/titre résolues indépendamment et les cellules non manquantes de `cash`.
- **8 972** nuits dépassent 2 % avant résolution ; **6 550** de ces sauts sont résolus ; **2 422** restent dans la matrice complète. Le nombre admissible retrouve exactement **148**. Les compteurs globaux auxiliaires du protocole, notamment 71 092 et 6 582, ne sont donc pas tous reproduits avec ce périmètre et le rattachement final ; ne pas les présenter comme des compteurs vérifiés à l'identique.
- Pour **24 995 couples** disposant des deux enchères rattachées, contrôle du rendement unitaire contre `(open_brut + D_brut) / close_brut_précédent - 1` ; erreur maximale sur les rapports calculables : **6,66 × 10⁻¹⁶**. KDP le 10/07/2018 : D=103,75, ouverture=20,50, clôture précédente=123,66, rendement économique **0,0047711466925441925**. B6 concerne le masque appliqué ensuite, pas cette formule.

### Causalité et unités lors d'une opération future

Le produit `later` applique aux facteurs antérieurs une constante commune pour chaque saut futur résolu (`src/night_data.py:161`). Pour une date passée t et un événement futur u, cette constante multiplie ensemble `open[t]`, `close[t-1]` et `cash[t]`. Elle s'annule donc dans le rendement de nuit, le rendement de clôture à clôture et la volatilité. Le prix brut d'admissibilité ne change pas. Dans le compte, le rapport du dividende au prix d'entrée ne change pas non plus.

La sonde comporte un dividende passé et un deuxième dividende futur, alternativement documenté ou non. Les anciens prix **et l'ancien dividende** sont multipliés par **1,2531645569620253** ; nuits, volatilité et paniers passés restent identiques à 10⁻¹⁴ près. Ce mécanisme n'est donc pas, à lui seul, une fuite du futur. Des quantités exprimées en unités ajustées changent de représentation ; leur conversion en actions brutes et les montants économiques restent invariants.

Cela ne prouve pas l'absence de révisions historiques non proportionnelles du fournisseur ni l'heure passée de publication des événements. Les limites déjà publiées sur les versions de données, identités, types de titres, `too_short` et sorties de cote ne sont pas levées par cet audit.

### Comptabilité des lots et frais

- `night_account` acquiert D avant la vente du matin, seulement si le lot est déjà détenu ; un achat à la clôture du détachement ne le reçoit pas (`src/night_study.py:250`, `src/night_study.py:255`).
- `received` cumule les droits jusqu'à la vente. Sur un lot acheté à 10, deux droits de 0,4 et 0,6, puis vendu à 9, frais d'achat 0,1 % et de vente 0,2 %, capital **0,9972027972**, exactement `(0,9 × 0,998 + 0,1) / 1,001`. Les frais de vente ne portent pas sur le dividende. Avec une alerte, la neutralisation du gain conserve les frais : **0,9970029970**.
- Pour une sortie de cote transmise à l'interface après acquisition d'un droit, le compte ajoute ce droit au règlement sans frais de vente : sortie de -50 % et D=10 % donnent **0,60**. Cette sonde valide l'interface du compte ; elle ne démontre pas la résolution d'un dividende réel sans cotation le jour du détachement, que le chargeur ne permet pas.
- Un dividende sur un titre non détenu ne crée de gain ni dans le compte nocturne ni dans le panier conservé.
- `basket_account` utilise le rendement économique de clôture à clôture, avec réinvestissement au détachement ; les titres non détenus restent à valeur nulle. La réserve de frais est M1.
- Les quintiles et la sensibilité aux barres reçoivent bien `panel.cash`. La comptabilité principale est cohérente au niveau du rendement unitaire ; B6 vient de leurs diagnostics résiduels, I9 du cumul incomplet dans la sensibilité différée.

### B4, B5 et paniers

**B4 corrigé :** `src/night_study.py:262`, `src/night_study.py:266`, `src/night_study.py:267` fixent le montant d'après `ordered`, avant de connaître les exécutions. La place sans prix reste liquide ; les produits des ventes de clôture arrivent après fixation du budget. Le contre-exemple de l'audit 4 est devenu un test réussi.

**B5 corrigé pour le défaut signalé :** les sensibilités sont des niveaux de capital (`src/night_study.py:280`), leur fenêtre est évaluée par `window_capital` (`src/night_study.py:355`), et les seuils et capitaux non finis font échouer le verdict (`reports/run_night_study.py:116`, `reports/run_night_study.py:120`). Le niveau qui passe par zéro reste représentable ; une base de fenêtre nulle donne NaN et échoue. La trajectoire synthétique attendue `[1, 0, 2, 2]` est testée.

L'essai à blanc retrouve 2 264 séances, du 04/01/2016 au 31/12/2024, et une médiane de 555 titres admissibles. Comparaison des listes avec `baskets_top10_causal3.csv` :

| Hypothèse | Lignes mensuelles | Remplacements |
| --- | ---: | --- |
| H22a | 830 | Aucun |
| H22b | 1 050 | Avril 2020 : OKE remplacé par OXY |
| H23 | 1 070 | Avril 2016 : WMB → GEN ; avril 2022 : EPAM → ZIM ; juin 2022 : BEKE → FANG ; mai 2023 : LVS → PBR |

## Pièces et suite nécessaire

- `audit5/probes.py`, `audit5/probes.json`, `audit5/probes.log` : contre-exemples et contrôles synthétiques, exécutables sans données réelles.
- `audit5/development.py`, `audit5/development.json`, `audit5/development.log` : adaptateur de lecture protégée, rapprochement indépendant et comptages sans rendement de stratégie.
- `audit5/dry_run.log`, `audit5/baskets_top10.csv` : sortie de l'essai à blanc et listes comparées.
- `audit5/tests.log` : 48 tests réussis.

**Avant relance : résoudre B6 et I8, ajouter leurs régressions et vérifier les observations des quintiles, puis revoir les corrections.** I9 doit être corrigé pour publier une sensibilité fidèle aux ventes différées ; M1 demande une convention explicite et M2 un durcissement de lecture. L'impact sur le verdict de H23 reste volontairement inconnu : les résultats déjà publiés ne permettent pas d'affirmer celui de la version corrigée.

## Contre-relecture de a7c4f48

**Verdict du 13/11/2026 : relance de `--correction dividendes` autorisée pour l'étude de conception 2016-2024 au commit `a7c4f489aeaacaf07f1ecac910463ec2c83d5bf4`.** B6 et I8 sont corrigés. Aucun autre défaut bloquant n'a été trouvé dans le chemin alimenté par le chargeur actuel. Cet avis remplace le refus formulé plus haut pour `ceb1e3a` ; la relance n'a pas été effectuée par l'auditeur et son verdict statistique reste inconnu.

Lecture du diff complet depuis `ceb1e3a`, des fonctions modifiées et de la section « Corrections après la cinquième relecture » du protocole. **52 tests réussis**, en **21,616 secondes**. Les nouvelles sondes et l'essai à blanc protégé sont dans `audit5/counter_a7c4f48.py`, `audit5/counter_a7c4f48.log`, `audit5/counter_a7c4f48/checks.json`, `audit5/counter_a7c4f48/dry_run.log` et `audit5/tests_a7c4f48.log`. Les pièces de la première passe sont conservées. Aucun rendement de stratégie réel, lancement complet, téléchargement, accès aux données de validation, changement de code source ou du protocole, ni commit.

### B6 et équivalence de la règle de prix : corrigés

`src/night_data.py:204` lève `undetermined` sur les seuls dividendes confirmés. `src/night_data.py:205` conserve alors l'alerte uniquement si la règle indépendante des cours aberrants la justifie ; les opérations non résolues gardent leurs diagnostics. La hausse ajustée extrême testée reste bien signalée : la correction ne retire pas toute alerte indistinctement.

**`_price_rule` reproduit `universe_clean.flag_suspect_prints` avec ses paramètres par défaut.** Les comparaisons sont inclusives aux mêmes seuils : +100 % suivi d'au plus -50 %, ou l'inverse, +300 %, -90 %. Le pointeur de `src/night_data.py:89` vise la ligne suivante effectivement présente du même titre, et non simplement le prochain rendement non manquant. Une séance présente sans échange et à rendement NaN interrompt donc le test de retournement, comme le `groupby(...).shift(-1)` du nettoyage (`src/universe_clean.py:196`). Une absence de ligne est sautée ; la fin du titre ne fournit pas de rendement suivant.

Comparaison différentielle en appelant réellement la fonction du nettoyage : **0 différence sur 10 700 lignes synthétiques**, avec seuils, NaN, lignes absentes et fins de série, puis **0 différence sur 11 452 607 lignes présentes de développement retenues par le chargeur**. Ce contrôle dépasse le seul exemple KDP.

Sur les **70 469 nuits résolues**, **0** reste douteuse et **2** conservent une alerte indépendante : MXPT le 26/04/2016 et BCRH le 18/03/2020. **KDP le 10/07/2018 n'est ni en alerte, ni douteux, ni `factor_jump`**. Il est toujours dans le quintile du bas de H23 et son rendement transmis au test est désormais **0,0047711466925441925**. Le montant `cash` de **103,67955485776649** est dans les unités ajustées du panneau ; il correspond au montant brut documenté de **103,75 USD**, sans changement du rendement économique.

### I8, journal d'ordres et paniers : corrigés

Le lanceur transmet séparément `alert`, `doubtful` et `operation` (`reports/run_night_study.py:77`, `reports/run_night_study.py:81`). `src/night_study.py:265` applique l'opération aux seuls lots déjà détenus ; l'initialisation d'un achat à `src/night_study.py:286` ne reprend que l'alerte de séance.

Les sondes retrouvent **1,10** de capital prudent pour un achat après opération, **1,00** pour un lot gagnant qui la traverse, et **1,00** pour un lot immobilisé qui la traverse avant sa vente différée. L'ajout du diagnostic d'opération laisse les rendements principaux identiques sur la même sonde. Les opérations ne changent ni le budget, ni les achats, ni leurs montants ; les mécanismes B4 et B5 ne sont pas modifiés par ce commit.

L'essai à blanc donne **exactement les mêmes listes mensuelles que la première passe de l'audit 5**, et toujours **148 nuits d'opération admissibles**. Les calculs de facteurs, de dividendes normalisés et de scores n'ont pas été changés par ces corrections de mesure. Les limites déjà publiées sur les versions de données et les métadonnées restent celles du protocole.

### I9 : ventes différées corrigées, limite résiduelle hors du chemin courant

`src/night_study.py:61` à `src/night_study.py:71` cumule les droits depuis le lendemain de l'achat jusqu'à la séance de vente comprise, sans attribuer ceux acquis après la vente. L'exemple à 10, vente différée à 9 et D=1 donne désormais **0 %**. Un oracle à boucles, indépendant de cette vectorisation, retrouve le résultat sur **2 595 achats synthétiques**, avec ouvertures ou clôtures manquantes et disparitions finales, pour des dividendes compatibles avec le chargeur : **0 différence**.

**Réserve non bloquante sur l'interface générique :** quand aucun prix de vente ne revient, `src/night_study.py:64` choisit encore la fin du fichier comme borne des dividendes, puis ajoute cette somme au rendement de sortie. Si un appelant fournit artificiellement un droit après le règlement de sortie, il est compté. Exemple : achat à 10, disparition, sortie de -50 % à la séance suivante, D=1 cette séance puis D=5 deux séances plus tard : rendement du helper **+10 %**, contre **-40 %** en arrêtant les droits au règlement. La correction générale serait de borner la branche de sortie à sa vraie séance de règlement.

Ce scénario **ne peut pas être produit par `load_panel` actuellement** : un dividende résolu exige une clôture valide et un facteur fini au détachement (`src/night_data.py:183`, `src/night_data.py:196`). Un dividende après la dernière cotation ne peut donc pas apparaître dans `panel.cash` ; s'il y a une clôture valide ultérieure, la vente différée y arrive et la branche sans prix n'est pas utilisée. Cette réserve ne change aucun résultat du chemin actuel ni le verdict, qui n'utilise pas cette sensibilité descriptive. Elle devra être corrigée avant une extension à des droits acquis après la dernière cotation.

### M1 et M2 : conventions et portée du filtrage

**M1 résolu comme convention explicite**, à `PROTOCOLE_PORTAGE_NUIT.md:278` : le réinvestissement du panier est exempté de frais d'achat. Le code et le texte concordent désormais ; aucun changement de calcul n'était demandé sur ce point.

**M2 corrigé pour les champs utiles des annexes avant conversion pandas** : `_read_until` projette symbole, date et champs nécessaires, filtre la date pertinente et le type d'opération, puis convertit les seules lignes retenues (`src/night_data.py:105`). Les sondes vérifient la borne inclusive, une date nulle et un champ absent. Les autres dates, par exemple la date de paiement, ne sont pas projetées pour résoudre un dividende.

La portée exacte mérite d'être conservée dans la documentation : `pq.read_table` charge d'abord les colonnes dans Arrow, puis le filtrage est appliqué ; ce n'est pas un filtrage des lignes en amont de toute lecture Arrow. Le calendrier est également encore lu intégralement par le lanceur. Pour respecter le périmètre strict de cet audit, l'adaptateur protège **aussi `pq.read_table`**, en plus des lectures pandas et du calendrier, avant tout retour de données au code relu. Il n'a pas été nécessaire de consulter les valeurs exclues. Ce durcissement de lecture reste distinct de l'absence de fuite dans les décisions, et ne constitue pas un nouveau blocage économique de la relance autorisée ci-dessus.
