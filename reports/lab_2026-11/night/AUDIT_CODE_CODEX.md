# Audit adverse du portage de nuit H21–H23

**Verdict : validation 2025–2026 lançable après corrections. Ne pas consommer cette période avec le code actuel.**

Audit indépendant de Codex, le 10/11/2026, état de travail `cdc5c13`, protocole figé `c97563d`. Les trois capitaux demandés sont reproduits à l'arrondi publié près. Cela valide leur reproduction numérique, pas la sûreté du moteur lorsqu'un titre devient invendable, ni la préparation d'une validation unique. Le moteur de conception applique correctement la règle de passage et H23 la franchit dans les résultats publiés ; les défauts ci-dessous doivent être corrigés et relus sur développement et données inventées avant toute ouverture de validation. Aucun réglage du score H23, des paniers ou des coûts n'est proposé.

Une fuite d'information signifie ici qu'une décision utilise un fait encore inconnu à son heure. Un titre bloqué est une position qu'on ne peut pas vendre : son argent ne peut pas financer un nouvel achat. Le Sharpe mesure le rendement moyen au-delà du placement sans risque, rapporté à ses fluctuations ; une baisse de volatilité peut améliorer la croissance composée sans augmenter le rendement quotidien moyen.

## Périmètre et preuves conservées

Lecture de `CLAUDE.md`, des cinq fichiers demandés, du chargeur, de Newey-West/Holm, du protocole, du registre, du nettoyage, du cadre et du rapport de résultats. Aucun fichier situé dans un dossier dont le nom contient `holdout` n'a été ouvert et aucune donnée 2025–2026 n'a été lue. Écart de procédure à signaler : la recherche initiale de fichiers `AGENTS.md` utilisait `find ..` avec exclusion des résultats `*holdout*`, sans élaguer leur parcours ; elle a donc pu énumérer des métadonnées de répertoires exclus, sans lire leurs fichiers. Les lectures de données ont ensuite ciblé exclusivement les chemins de développement indiqués. Aucun appel d'API, aucun commit, aucune modification des sources, tests, protocole, registre ou rapports préexistants.

- `venv/bin/python tests/test_night_study.py` : **27 tests réussis**, 2,475 s.
- Essai à blanc du lanceur via `audit/essai_a_blanc.py` : **réussi**, sept empreintes conformes ; sortie redirigée dans `audit/dry_run/` pour ne pas écraser le CSV existant. Les paniers sont identiques au CSV publié, ligne par ligne. Le lanceur complet n'a pas été relancé.
- `audit/recalcul_independant.py` : reconstruction depuis les trois Parquet demandés, sans importer `night_study`, `run_night_study` ou `universe_data`. Résultats dans `audit/recalcul.json`, série quotidienne dans `audit/h23_daily_independent.csv`.
- `audit/sondes_moteur.py` : contre-exemples synthétiques aux cas non couverts par les tests ; résultats `audit/sondes.json`. Ce script distinct importe volontairement le moteur pour démontrer son comportement.
- `audit/controle_suspects.py` : repérage indépendant des flags dépendant du lendemain ; résultat `audit/suspects.json`.

## Constats bloquants

### B1 — Les ventes différées sont créditées avant leur exécution et le panier conservé peut vendre sans prix

**Localisation :** `src/night_study.py:43`, `src/night_study.py:46`, `src/night_study.py:158`, `src/night_study.py:175`, `src/night_study.py:178`.

**Preuve :** `executed_night` cherche correctement le premier prix suivant, mais inscrit immédiatement son rendement à la séance suivant l'achat, même si la vente n'arrive que plusieurs séances plus tard. `leg_returns` redistribue ensuite tout le capital chaque soir sans conserver de position bloquée. Contre-exemple enregistré : achat A à 10, deux séances sans aucun prix, reprise à 20 ; le moteur crédite +100 % dès la première séance sans prix. Si le panier passe à B, ce gain finance B avant la vente de A. Le problème est un usage prématuré du produit futur d'une vente, pas la recherche du prix de sortie en elle-même.

Le panier conservé présente l'autre face du problème : `purchasable` ne limite que les **achats**. Au changement de panier, `weights = target` supprime les anciennes positions même sans prix de vente. Sur le même exemple A→B, sa série est `[0, 0, 0, 0]` : A est réputée sortie à sa dernière valeur, et sa reprise à +100 % est perdue. Avec une reprise en baisse, la perte serait évitée.

**Effet attendu :** sens indéterminé, capital réinvestissable, pertes, volatilité et comparaison au panier conservé potentiellement faux. Dans le recalcul H23 top10 2018–2024, **aucune vente à un prix de marché différée à une séance ultérieure** n'a été trouvée ; ce défaut ne suffit donc pas à invalider son capital reproduit. Ce contrôle ne valide pas les quintiles, les autres paniers, les délais de paiement des sorties définitives ou la période future.

**Correction proposée :** un compte chronologique avec positions, liquidités et dates réelles de vente ; garder l'exposition et immobiliser le capital jusqu'à la vente ou au règlement de sortie prévu par le protocole. Empêcher la vente du panier conservé sans prix, et réduire les nouveaux achats au capital disponible. Ajouter des contre-exemples A bloquée→B gagnante et A bloquée→reprise en perte, avec changement de mois et fin de fenêtre. Publier ensuite l'avant/après sur développement.

### B2 — Un gain de nuit traversant une séance suspecte n'est pas toujours neutralisé

**Localisation :** `src/universe_data.py:54`, `src/universe_data.py:62`, `reports/run_night_study.py:53`, `src/night_study.py:43`.

**Preuve :** la neutralisation du chargeur compare deux **clôtures** valides entourant le trou suspect, puis multiplie les prix repris par ce facteur. Elle n'impose pas que le rendement effectivement vendu à une ouverture soit non positif. Exemple : dernière clôture 10, séance suspecte entièrement masquée, reprise ouverture 20 et clôture 10. Le facteur correcteur vaut 1 ; `executed_night` crédite malgré tout **+100 %** à travers la séance suspecte. Le même problème existe si le facteur neutralise seulement une partie de la hausse jusqu'à l'ouverture. `execution_prices` conserve ce facteur dans les enchères, sans contrôle supplémentaire.

**Effet attendu :** gains de nuit artificiellement positifs possibles malgré la règle explicite « un gain à travers un cours suspect est annulé, une perte gardée ». Pas d'effet chiffré établi sur le portefeuille H23 publié : aucune vente au marché différée d'une séance ni achat H23 top10 sur une séance suspecte dans le contrôle effectué. Le défaut reste réel pour une validation où ce cas peut survenir.

**Correction proposée :** suivre le franchissement d'un flag suspect par chaque position et plafonner le **rendement de sortie réalisé** à zéro si le trajet en franchit un ; garder toutes les pertes. Éviter de doubler la neutralisation déjà appliquée. Tester les quatre combinaisons gain/perte à l'ouverture et à la clôture, avec enchère et avec repli sur barre.

### B3 — La chaîne de validation unique n'existe pas encore et le cache de téléchargement ne distingue pas les périodes

**Localisation :** `reports/run_night_study.py:28`, `reports/run_night_study.py:39`, `reports/run_night_study.py:107`, `reports/run_night_study.py:224`, `reports/download_auction_prices.py:31`, `reports/download_auction_prices.py:59`, `src/universe_data.py:112`.

**Preuve :** le lanceur ne possède que `--dry-run`, les fichiers/empreintes de développement, une fin au 31/12/2024 et le verdict de **passage** à trois conditions. Il exige également H21, H22 et H23 figées, alors que seule H23 doit être validée. Le chargeur lit exclusivement les fichiers `*_dev`, même avec son verrou levé. Aucun verdict `reussie/nulle/echec` conforme au tableau de validation n'est implémenté.

Changer simplement les dates de téléchargement serait dangereux : les lots `batch_0000.parquet`, etc. sont réutilisés sur leur seule existence, sans vérifier période, symboles, `asof` ou paramètres. Une extension de période, ou une modification de la liste des symboles, peut donc réutiliser silencieusement les anciens lots. Les prix absents seraient ensuite remplacés par les barres, masquant une préparation incomplète.

**Effet attendu :** validation non exécutable telle quelle ; adaptation improvisée pouvant tester la mauvaise période, écraser le développement ou produire une couverture d'enchères erronée. Le cache n'affecte pas les fichiers actuels dont les empreintes ont été vérifiées.

**Correction proposée :** préparer et faire relire **avant toute lecture de rendements de validation** un lanceur séparant préchauffage, fenêtre de mesure, entrées, empreintes et répertoire de sortie. Tester le verdict final sur données inventées : p corrigée significative et capital supérieur→réussie ; capital supérieur seulement→nulle ; sinon→échec. Figer aussi la famille de Holm utilisée pour la seule H23 admissible, sans choisir après résultats ; le protocole de conception emploie trois tests. Utiliser des caches isolés par période avec un manifeste des symboles/paramètres et des contrôles de couverture. Préserver les règles H23 et publier toute clarification du protocole ainsi que les corrections avant/après développement.

## Constats importants

### I1 — Les flags de nettoyage ne sont pas tous causaux ; le contrôle d'invariance s'arrête après nettoyage

**Localisation :** `src/universe_clean.py:196`, `src/universe_data.py:180`, `src/universe_data.py:192`, `src/universe_data.py:201`, `reports/run_night_study.py:121`, `tests/test_night_study.py:103`.

**Preuve :** `suspect_print` dépend parfois de `ret_adj.shift(-1)`. Il modifie les prix, la liquidité et l'admissibilité dont proviennent les scores et paniers. Le test de troncature des scores manipule des matrices déjà construites, sans recalculer ces flags depuis les données disponibles à la date de décision. Le contrôle indépendant retrouve **75 flags dépendant uniquement du retournement suivant sur common/adr** (572 sur tous les types).

Pour les fins de mois, seuls deux common/adr sont repérés : VVUS le 31/03/2020 (prix 3,60 USD, médiane dollar 0,213 M USD), VRAX le 29/07/2022 (médiane non disponible, moins de dix observations). Aucun ne serait admissible aux seuils H23. Il n'y a donc **pas de preuve ici d'un panier H23 de développement modifié à sa formation par ces deux flags**. Les exclusions quotidiennes d'exécution sur flag connu seulement après clôture restent, elles, rétrospectives ; le rapport donne zéro achat suspect dans le top10, chiffre confirmé.

**Effet attendu :** biais généralement favorable lorsque des envolées suivies de chutes sont évitées ; ampleur sur les quintiles et futurs cas non déterminée. `too_short` et le type de titre utilisent aussi la période entière ou des métadonnées de 2026, limite déjà déclarée au protocole.

**Correction proposée :** distinguer masque de qualité rétrospectif et information disponible avant l'ordre ; aucun flag dépendant de l'avenir ne doit décider d'un achat ou d'un panier. Décrire séparément la correction comptable prudente des gains suspects. Faire l'invariance sur des données brutes tronquées et perturbées, jusqu'aux paniers et ordres ; documenter ce traitement avant validation, sans régler les seuils sur cette dernière.

### I2 — Les 10 000 USD du début de fenêtre héritent de positions antérieures et ne paient pas leurs frais d'entrée

**Localisation :** `reports/run_night_study.py:89`, `reports/run_night_study.py:91`, `src/night_study.py:174`, `src/night_study.py:209`, `tests/test_night_study.py:251`.

**Preuve :** les portefeuilles sont construits depuis 2016, puis seuls leurs rendements 2018–2024 sont composés sur 10 000 USD. Le panier conservé hérite donc de ses poids dérivés de décembre 2017 ; ses frais d'achat antérieurs à 2018 disparaissent de la fenêtre. Pour TSLA, le chiffre publié est exactement `10 000 × clôture_2024-12-31 / clôture_2017-12-29`, sans frais d'entrée dans la fenêtre. L'achat correspondant à la première nuit mesurée précède également le 02/01/2018. Les tests imposent même une croissance passive sans frais d'entrée dans cette fenêtre.

**Effet attendu :** convention de rendement de période défendable si annoncée, mais différente d'un nouveau compte recevant 10 000 USD au début de la fenêtre ; potentiellement plus d'effet sur les poids H23 que sur TSLA. Pour TSLA seule, un achat facturé 1 pb ramènerait 194 527,94 à **194 508,49 USD** ; liquidation finale non facturée non plus.

**Correction proposée :** annoncer la convention exacte et figer la date du premier ordre et du dernier dénouement avant validation. Si l'intention est un nouveau compte, préchauffer les scores seulement, réinitialiser liquidités/positions au début, facturer les transactions d'entrée et prévoir explicitement la fin de fenêtre ; publier l'écart de développement. Ne pas changer cette convention après observation des résultats de validation.

### I3 — Le rattachement par proximité de prix reste ambigu entre plusieurs anciens symboles

**Localisation :** `src/auction.py:19`, `src/auction.py:62`, `src/auction.py:65`, `reports/download_auction_prices.py:47`.

**Preuve :** `largest` choisit bien le plus gros print O/6, avec départage déterministe ; il n'impose ni bourse de cotation historique ni fenêtre horaire. `match_to_bars` valide la clôture dans ±2 %, ou l'ouverture si la clôture manque ; plusieurs anciens symboles peuvent satisfaire cette condition. Il privilégie le symbole propre, puis garde une seule ligne, sans diagnostic d'ambiguïté ni contrôle de la proximité de l'ouverture lorsque la clôture est disponible. La liste d'alias ne porte pas de dates de validité.

**Effet attendu :** un symbole erroné aux prix fortuitement voisins peut modifier les nuits et le classement H23 ; le sens est inconnu. Ce n'est pas la preuve d'un mauvais rattachement réel et le contrôle à 2 % est explicitement prévu au protocole. Les empreintes garantissent la reproductibilité du fichier, pas l'identité économique de chaque ligne.

**Correction proposée :** publier les cas à plusieurs candidats `matched`, départager par historique daté d'identité/bourse, ou les signaler comme non résolus avec la politique de repli déjà figée. Contrôler les heures et les tailles non positives. Ne pas optimiser la tolérance de 2 % sur les rendements.

### I4 — La description du résultat dépasse ce qu'établit summary.json

**Localisation :** `reports/lab_2026-11/RESULTATS_PORTAGE_NUIT.md:81`, `reports/lab_2026-11/RESULTATS_PORTAGE_NUIT.md:90`, `reports/lab_2026-11/RESULTATS_PORTAGE_NUIT.md:22`, `reports/lab_2026-11/RESULTATS_PORTAGE_NUIT.md:94`.

**Preuve :** le JSON établit 36 493,87 USD aux barres contre 25 705,77 aux enchères, soit +41,97 %, mais ne publie pas un biais moyen d'**ouverture** de 2 pb sur les achats H23. L'écart logarithmique de capital équivaut à environ **1,99 pb par séance** sur 1 761 séances : ce n'est pas une mesure isolée des ouvertures, puisque clôtures et cas de repli changent aussi. De même, t = −0,2197 et p = 0,8261 pour nuit moins panier ne démontrent pas que l'avantage de capital est causalement « dû » à une volatilité plus faible. Le JSON est compatible avec cette explication, sans la prouver. « Effet statistique réel » est trop affirmatif pour une période de conception déjà exploitée ; « seule période encore utilisable » doit rappeler qu'elle a déjà été ouverte pour H03, comme l'indiquent CLAUDE.md et le registre.

**Effet attendu :** aucun effet sur les capitaux, mais surestimation de la force des conclusions et confusion entre biais de prix, croissance composée et causalité. Les tableaux numériques, les sensibilités et les verdicts du rapport concordent en revanche avec le JSON à leurs arrondis près.

**Correction proposée :** présenter 2 pb comme équivalent de croissance composée, ou publier la mesure appariée des seuls prix d'ouverture ; qualifier l'explication par la volatilité et l'inférence exploratoire ; rappeler l'ouverture antérieure de 2025–2026 pour une autre étude et l'usage nouveau autorisé ici.

## Constats mineurs

### M1 — La pire chute ignore la perte de la première séance

**Localisation :** `src/night_study.py:217`.

**Preuve :** le maximum cumulé commence après le premier rendement. Une série `[−50 %, 0 %, 0 %]` retourne une pire chute de **0 %** dans la sonde, au lieu de −50 % depuis les 10 000 USD initiaux.

**Effet attendu :** risque sous-estimé si le sommet initial reste pertinent ; aucun effet sur le capital ou le verdict. **Correction :** inclure la richesse initiale 1 dans le maximum cumulé et tester une perte initiale.

### M2 — La couverture dite « nuits au prix d'enchère » n'apparie pas les deux dates d'exécution

**Localisation :** `reports/run_night_study.py:63`, `reports/run_night_study.py:145`, `reports/run_night_study.py:152`.

**Preuve :** `from_auction[t]` impose ouverture **et clôture de t** ; une nuit exécutée à t utilise clôture **t−1** et ouverture **t**. Le ratio publié de 98,97 % pour H23 ne mesure donc pas exactement la part de nuits avec les deux enchères réellement utilisées.

**Effet attendu :** couverture descriptive légèrement fausse, aucun effet direct sur les rendements. **Correction :** garder deux masques distincts et mesurer `auction_close.shift(1) & auction_open`, avec les membres décalés.

### M3 — Les frais du panier conservé sont approchés et son coût d'équilibre ne réévalue pas le coût du témoin

**Localisation :** `src/night_study.py:179`, `src/night_study.py:180`, `reports/run_night_study.py:94`.

**Preuve :** le rééquilibrage applique `1 − coût × somme des écarts de poids`, puis impose les poids cibles, sans résoudre le financement exact des achats et des frais. L'écart est de second ordre pour 1 pb. Le coût d'équilibre compare ensuite la nuit à différents coûts à un panier conservé fixé au coût central.

**Effet attendu :** écart de frais minuscule aux coûts actuels ; le seuil 1,53 pb désigne bien le croisement avec le **témoin facturé 1 pb**, pas le croisement de deux stratégies facturées au même coût variable. **Correction :** calculer les transactions en montants avec financement exact, et nommer explicitement le coût fixe du témoin ; conserver la définition publiée pour l'avant/après.

## Vérifications positives et conformité statistique

`monthly_members` (`src/night_study.py:133`) utilise la dernière séance du mois précédent. Les calculs glissants de volatilité, de cumul logarithmique des nuits et de news n'ajoutent pas de décalage négatif. Le cumul logarithmique conserve le classement du rendement cumulé. Le rang d'attention porte sur les admissibles de la formation ; le top10 départage les égalités alphabétiquement. Les quintiles sont définis par rang, avec groupes éventuellement inégaux en cas d'égalité, ce qui correspond à leur définition dans le code.

`leg_returns` et `group_mean` utilisent bien `members.shift(1)` : au changement de mois, la première ouverture vend encore le panier acheté le mois précédent. Aucun accès direct au cours ou au volume du jour d'achat ne **reclasse** les paniers. La disponibilité effective des prix filtre ensuite les exécutions ; il faut conserver la distinction entre ordre figé, absence réelle de transaction et exclusion rétrospective d'un prix suspect (I1). Pour le top10, le diviseur reste dix et les places non exécutées restent en cash. Le recalcul trouve **100 places/séances H23 sans clôture achetable**, toutes sans flag suspect, principalement après acquisitions. Pour le témoin « univers », le diviseur variable choisit au contraire les rendements disponibles : sa pondération mérite le même compte chronologique que B1.

Les frais de chaque jambe sont correctement `prix_vente/prix_achat × (1−frais_vente)/(1+frais_achat) − 1`. Le dernier achat d'un titre définitivement disparu reçoit bien son rendement de sortie, selon les trois scénarios, si aucune vente ultérieure n'existe dans l'échantillon. Les effets des dates de liquidation restent soumis à B1. `close_to_close` conserve la dernière valeur à travers les trous, puis constate la variation à la reprise et la sortie après la dernière cote.

Le facteur d'exécution reprend `data.close/data.raw_close`, incluant la neutralisation ; le repli sur barre et le garde-fou [1/3, 3] sont présents. Les prix ajustés attribuent le dividende à la nuit et annulent le changement d'échelle d'un fractionnement. L'identité `(1+nuit) × (1+jour) = clôture_exécution[t]/clôture_exécution[t−1]` est vérifiée indépendamment à **4,44 × 10⁻¹⁶** près sur les titres reconstruits. Quand une clôture d'enchère diffère de la barre, cette identité concerne la clôture d'exécution ajustée, pas nécessairement `adj_close` de la barre.

Newey-West (`src/events.py:154`) utilise correctement les cinq retards et les poids de Bartlett ; `mean_test` publie la p bilatérale de Student, approximation explicite. Holm (`src/events.py:185`, lanceur ligne 196) porte bien sur H22a, H22b et H23. Les deux moitiés finissent/démarrent aux dates figées, et les tests utilisent 2016–2024 tandis que les capitaux utilisent les 1 761 séances de 2018–2024. Le Sharpe retranche RF avant moyenne et volatilité ; le rendement du portefeuille en cash est bien nul, sans RF ajouté au capital. L'annualisation calendaire de la croissance est cohérente avec une convention de période, sous réserve de I2.

Le verdict de **conception** est conforme : signes positifs dans chaque moitié et t≥2, haut du classement nuit−jour≥4 pb, capital nocturne central supérieur au panier conservé. Il ne requiert pas de significativité de la différence de capitaux, ni de battre SPY ; ne pas ajouter ces exigences après résultats. Pour H23, le JSON donne +5,7066 pb, t=3,2487, p brute=0,0011765 et Holm=0,0035294 ; les moyennes par année sont toutes positives, sans que chaque année soit significative. Seul le verdict de validation reste à écrire (B3).

Les news sont affectées à la première clôture suivant `available_at`, doublons titre/article supprimés et liens `conflict` exclus. J'ai contrôlé les catégories du fichier effectivement utilisé : **aucun** `market_commentary` ni `evergreen` ; les quatre catégories conservées sont company_news, analyst, earnings, guidance. L'absence d'un filtre de catégorie supplémentaire dans le lanceur n'est donc pas un défaut sur le fichier figé.

## Recalcul indépendant obligatoire

Sources exclusives du recalcul : `prices_dev.parquet`, `securities_dev.parquet`, lignes `matched` de `auction_prices.parquet`, plus le CSV de paniers H23 fourni. Traitement séparé des cours suspects, de leur neutralisation, du repli sur barre, des facteurs d'ajustement, des sorties et des frais. Initialisation conforme à la **convention publiée** de rendements datés dans la fenêtre ; cela n'efface pas I2. Le recalcul ne refait pas la sélection des paniers depuis les scores : leur conformité au lanceur est contrôlée séparément par l'essai à blanc.

| Cas, 10 000 USD, 02/01/2018–31/12/2024 | Publié, arrondi | Recalcul indépendant | Écart relatif au publié |
|---|---:|---:|---:|
| TSLA nuit seule, 1 pb par côté | 77 328 | **77 328,0191** | +0,000025 % |
| TSLA conservée, convention publiée | 194 528 | **194 527,9383** | −0,000032 % |
| H23 top10 nuit seule, 1 pb par côté | 25 706 | **25 705,7667** | −0,000908 % |

**Aucun écart supérieur à 1 % : seules les différences d'arrondi subsistent.** Le capital H23 reproduit coïncide également avec la précision complète de `summary.json`. Les défauts bloquants montrent néanmoins que cette reproduction ne suffit pas à certifier des cas futurs absents de ce portefeuille de développement.

## Ce qui n'a pas été vérifié

- Les résultats, fichiers, couverture et qualité de 2025–2026 ; aucun n'a été ouvert.
- La possibilité effective d'exécuter un ordre réel avant les limites horaires, les règles de compte et de règlement, les fractions d'action ou le niveau réel des coûts ; limites du protocole, pas des performances mesurées ici.
- L'identité historique de chaque enchère/alias auprès d'une source externe, les versions initiales de chaque dépêche et les modalités économiques de chaque disparition.
- Un recalcul indépendant intégral des quintiles, des statistiques et du panier conservé H23, ou l'avant/après de toutes les corrections proposées. Les statistiques ont été contrôlées par lecture des formules et du JSON, pas réestimées sur toute la coupe.
- L'impact chiffré des défauts sur les autres portefeuilles ou sur un moteur corrigé. Aucun source/test n'a été modifié pour les mesurer ; le lancement unique de conception n'a pas été répété.

Avant consommation de validation, corriger B1/B2 et construire la chaîne B3, décider explicitement les conventions I1/I2, faire relire les changements et publier leur effet sur développement. Les 27 tests actuels ne suffisent pas : leurs assertions couvrent les prix de sortie différés (`tests/test_night_study.py:41`), mais pas l'immobilisation du capital ; le test de chaîne vérifie surtout la cohérence interne, sans compte indépendant pour les positions bloquées.

## Résumé final

1. Validation lançable après corrections, pas avec le moteur actuel.
2. TSLA nuit : 77 328,02 USD ; conservée : 194 527,94 USD.
3. H23 nuit : 25 705,77 USD ; tous les écarts demandés sont inférieurs à 0,001 %.
4. 27 tests réussis ; empreintes conformes ; essai à blanc et paniers identiques.
5. Bloquants : liquidités créditées avant vente, gains suspects imparfaitement neutralisés, chaîne de validation absente.
6. Clarifier aussi causalité du nettoyage, initialisation et cache des enchères avant validation.
7. Aucune donnée de validation lue ; écart limité à une possible énumération initiale de métadonnées de dossiers exclus.
8. Aucun code existant modifié, aucun commit ; corrections proposées et preuves dans cet audit.
