# Troisième audit du portage de nuit — commit 7303bbd

**Verdict : les chiffres et les paniers H23 sont reproduits, mais la chaîne ne peut pas encore être qualifiée de causale ni utilisée telle quelle pour la validation.** Le chargeur corrige bien la neutralisation de prix signalée précédemment. Le masque d'ajustement douteux conserve une dépendance future explicitement reconnue au protocole ; la mesure prudente réinjecte aussi des alertes tardives dans les montants des ordres. Des branches non exercées par le top10 H23 appliquent incomplètement les protections annoncées. Ces réserves ne réfutent pas les résultats arithmétiques de conception.

Audit du 11/11/2026, de `git diff 63fadda 7303bbd` et du code complet des quatre fichiers demandés. Lecture de l'amendement du protocole, de la dernière section des résultats et des audits antérieurs. Aucune correction du code de production, aucun commit et aucun lancement complet de l'étude.

## Recalcul indépendant et comparaison aux chiffres publiés

`audit3/recalcul_independant.py` ne charge **ni `night_data`, ni `night_study`, ni `run_night_study`, ni `universe_data`**. Il reconstruit les prix d'exécution, les ajustements, l'admissibilité, le signal, les quintiles et les paniers depuis les trois Parquet de conception autorisés. Le CSV publié n'intervient qu'à la comparaison finale. Les trois SHA-256 recalculés correspondent au protocole, notamment `a2e0f3ed…a0739c2` pour les enchères.

La reconstruction couvre 2 264 séances du 04/01/2016 au 31/12/2024 et 8 119 titres `common`/`adr` hors `too_short`. Elle retrouve 1 261 775 séances-titres admissibles, dont 7 marquées et 5 à ajustement douteux ; le masque compte 449 séances-titres au total dans cet univers.

Le score est le produit des facteurs de nuit sur les 20 dernières séances, avec au moins 15 observations non manquantes. Le moteur stocke son logarithme (`src/night_study.py:81`), transformation monotone qui conserve exactement les classements. Une seconde vérification par produit direct aux formations donne un écart absolu maximal de **1,14 × 10⁻¹³** sur le rendement cumulé. Les formations utilisent la dernière séance du mois ; les achats commencent le mois suivant et les observations du test utilisent les membres de la veille. La première observation H23 du test est ainsi datée du 02/02/2016.

Pour le contrôle de reproduction, l'admissibilité applique la convention effective du chargeur : clôture brute ≥ 5 USD, médiane du montant brut `close × volume` sur les 20 séances, **10 observations au moins**, ≥ 100 M USD ; séances présentes sans échange comptées à zéro. La réserve sur les 10 observations est détaillée plus bas.

Pour le t de Newey-West, le script calcule lui-même la variance HAC de la moyenne avec noyau de Bartlett et 5 retards, sans appeler `events`. Les moyennes de chaque quintile excluent les observations manquantes et sont calculées avant soustraction.

| Mesure H23, 2016–2024 | `summary_causal.json` | Recalcul indépendant | Écart relatif |
|---|---:|---:|---:|
| Observations quotidiennes | 2 244 | 2 244 | 0 % |
| Écart haut moins bas, prix tels quels | +5,656699776106 pb | +5,656699776106 pb | 0 % |
| t Newey-West, prix tels quels | 3,219645538780 | 3,219645538780 | < 10⁻¹² % |
| Écart haut moins bas, mesure prudente | +5,703774281996 pb | +5,703774281996 pb | 0 % |
| t Newey-West, mesure prudente | 3,243209965937 | 3,243209965937 | < 10⁻¹² % |
| Moyennes principale avant 2020 / depuis 2020 | +4,321013 / +6,703589 pb | +4,321013 / +6,703589 pb | 0 % |
| Moyennes prudentes avant 2020 / depuis 2020 | +4,307813 / +6,797906 pb | +4,307813 / +6,797906 pb | 0 % |
| Paniers H23 de 10 titres | 1 070 lignes, 107 mois | 1 070 lignes, 107 mois | aucune différence |

Les valeurs attendues **+5,657 pb, t = 3,22**, et **+5,704 pb, t = 3,24** sont donc confirmées. Aucun écart au résultat publié ne dépasse 0,5 %. Les statistiques de scénarios différents ci-dessous ne sont pas des erreurs de reproduction ; leur cause est explicitée.

La hausse de +5,656700 à +5,703774 pb entre mesures représente **+0,8322 %**. Elle provient de quatre observations retirées par la prudence : HRI le 05/07/2016, BHVN les 04 et 05/10/2022 dans le quintile haut, KDP le 11/07/2018 dans le bas. Leurs valeurs individuelles de nuit moins jour sont respectivement +570,85, −11 103,68, −3 740,16 et −795,08 pb. Les dénominateurs quotidiens sont ensuite recalculés ; on ne soustrait pas simplement ces quatre nombres à la moyenne générale. La prudence ne constitue donc pas une borne inférieure de l'écart comparatif.

Le quintile haut donne indépendamment **+7,298034 pb** en mesure principale et **+7,347943 pb** en mesure prudente : le seuil de 4 pb est effectivement franchi dans les deux cas sur ces données, malgré le défaut général du verdict décrit en I1.

Preuves : `audit3/recalcul.json`, `h23_quotidien_independant.csv`, `groupes_h23_independants.csv`, `formations_h23.parquet`, `observations_prudentes_retirees.csv`.

**Contrôle complémentaire du compte et des montants H23.** `audit3/compte_independant.py` utilise des lots et quantités, exclusivement sur les prix et paniers reconstruits ci-dessus ; il n'importe aucun module interdit. Il retrouve **25 986,9607788193 USD** pour la nuit principale et prudente, contre **25 986,9607788192 USD** publiés : écart inférieur à 2 × 10⁻¹⁰ USD. Sur tout le préchauffage et la fenêtre, les **22 324 achats exécutés** ont les mêmes montants dans les deux comptes, aucune vente ne touche d'alerte et aucune vente de marché n'est retardée au-delà de la séance suivant l'achat. Les comptes appliquent 13 règlements de sorties définitives. Ce contrôle explique l'absence d'effet numérique de B2 dans ce top10, sans prouver cette branche correcte pour d'autres données. Preuves : `audit3/compte.json`, `equity_h23_independante.csv`, `ordres_h23_independants.csv`.

## Constats bloquants avant une validation dite causale

### B1 — Le masque d'ajustement douteux reste une décision utilisant le futur

**Localisation :** `src/night_data.py:96`, `reports/run_night_study.py:126`, `reports/run_night_study.py:128`, `src/night_study.py:81` ; origine dans `reports/clean_universe.py:121` et `src/universe_clean.py:196`.

Le diagnostic croise l'écart brut/ajusté avec `suspect_print`. Cette marque peut dépendre d'une opération jusqu'à sept jours plus tard, et certaines marques de retournement lisent la séance suivante. Passer le diagnostic à `night_day` retire ensuite la nuit du signal H23 ; masquer les clôtures le transmet aussi à la volatilité de H22. Les groupes ne sont donc pas formés exclusivement avec des informations disponibles à leur date. Le calendrier mensuel correct ne suffit pas à rendre cette entrée causale.

**L'effet annoncé est confirmé indépendamment.** Retirer le masque des scores change le top10 sur 46 cellules de séances-titres : 23 retraits et 23 ajouts. Le bas change sur 42 cellules : 21 retraits et 21 ajouts. Le haut ne change pas. Ce sont des différences symétriques de matrices quotidiennes, pas 46 lignes mensuelles remplacées ni 46 titres distincts.

En conservant la mesure masquée mais en démasquant uniquement les scores, l'écart devient **+5,677375 pb, t = 3,231322**. En retirant le masque des scores et de la mesure, il devient **+5,679484 pb, t = 3,232521**. La faible ampleur de ces écarts ne supprime pas la dépendance future des paniers.

Cette exception est **conforme au compromis publié dans le protocole:199**, qui la reconnaît et la reporte au complément de validation. Ce n'est donc pas un écart dissimulé au protocole. En revanche, les commentaires affirmant que le diagnostic est connu à sa clôture (`src/night_data.py:14`, `reports/run_night_study.py:123`) sont faux pour sa construction actuelle. Avant validation, figer une disponibilité datée des diagnostics et reconstruire les signaux selon cette disponibilité, ou adopter une politique causale des nuits indéterminées.

### B2 — Les montants prudents utilisent aussi les alertes futures

**Localisation :** `src/night_study.py:202`, `src/night_study.py:206`, `src/night_study.py:212`, `src/night_study.py:215`, `src/night_study.py:218` ; appel `reports/run_night_study.py:88`.

`flagged[t]` peut annuler le gain d'une vente de ce matin ; le capital ainsi corrigé sert aussitôt au dimensionnement des achats du soir. Or une alerte de retournement de t n'est connue qu'après la clôture de t+1. La liste de titres peut rester identique tout en changeant une décision économique : son montant. Le flag du jour d'achat est également mémorisé dès l'entrée, même s'il n'était pas encore disponible.

**Sonde reproductible :** A est achetée à 10, vendue à 20 le lendemain ; B est achetée ce même soir à 10 puis vendue à 20. Sans alerte, B reçoit 2 unités et le compte finit à 4. Avec une alerte tardive sur A, B ne reçoit que 1 unité et le compte prudent finit à 2. Aucun prix ni panier n'a changé. Le montant d'un ordre antérieur à la disponibilité du diagnostic a changé.

L'amendement `protocole:201` **autorise explicitement** que le capital prudent dimensionne ses propres achats : le code lui est fidèle. Cette convention reste une sensibilité rétrospective, pas une seconde trajectoire d'ordres causale. Avant validation, soit figer les ordres et quantités à partir du compte de décision puis appliquer les deux mesures à ce journal, soit intégrer les diagnostics seulement lorsqu'ils deviennent disponibles. Toute solution doit être annoncée comme un choix de méthode ; cet audit ne remplace pas silencieusement la règle autorisée.

L'absence d'alertes touchées par le top10 H23 explique pourquoi ses deux comptes publiés restent égaux ; elle ne teste pas la causalité générale de cette branche. Voir le contrôle indépendant du compte et les sondes dans `audit3/`.

### B3 — Le complément de validation reste à construire et à relire

**Localisation :** `reports/run_night_study.py:43`, `reports/run_night_study.py:252`, `reports/run_night_study.py:268`, `reports/download_auction_prices.py:31`, `reports/download_auction_prices.py:59` ; protocole:187.

Le lanceur reste celui de conception, borné à 2024 ; le cache des enchères utilise des numéros de lots sans période. Il n'existe ici ni chaîne de validation finale, ni politique de disponibilité corrigeant B1/B2. Blocage déjà connu et explicitement différé, pas une régression introduite par ce commit. Le « passe en validation » du JSON signifie que les critères numériques de conception passent ; il ne signifie pas que cette chaîne est prête. Aucune donnée de validation n'a été ouverte pour cet audit.

## Constats importants

### I1 — Le seuil de 4 pb n'est contrôlé que dans la mesure principale

**Localisation :** `reports/run_night_study.py:105`, `reports/run_night_study.py:112`, `reports/run_night_study.py:189`, `reports/run_night_study.py:208`.

Le protocole:205 annonce les trois conditions sous les deux mesures. `verdict` reçoit les deux tests d'existence, mais **un seul** `top_gap_bps`. La moyenne prudente du haut n'est ni transmise ni testée. Un haut primaire à 4,1 pb peut donc suffire avec un haut prudent inférieur à 4 pb, dès lors que les autres conditions passent. La sonde montre que l'interface renvoie effectivement `passe_en_validation=True` sans pouvoir examiner cette seconde moyenne. Corriger l'interface ou préciser explicitement au protocole que le seuil reste commun et primaire. **Pas d'effet sur H23 présent : 7,298034 et 7,347943 pb dépassent tous deux 4.**

### I2 — Le scénario « ces nuits perdent tout » suit les membres demandés, pas les positions réelles

**Localisation :** `reports/run_night_study.py:89`, `reports/run_night_study.py:90`, `reports/run_night_study.py:91`.

Le compteur et le prix nul reposent sur `members.shift(1) & undetermined`. Après une vente différée et un changement de panier, une position encore détenue peut donc toucher un ajustement douteux sans être comptée ni perdre sa mise dans cette sensibilité.

**Sonde :** achat de A, absence de prix le lendemain, remplacement de A par B dans le panier, puis ouverture A à 20 avec `undetermined=True`. Le compte détient toujours A. Le compteur vaut pourtant **0**, et le capital de la sensibilité reste égal au normal, **19 996,00 USD**, au lieu de traiter la mise exposée comme perdue. À l'inverse, une demande non exécutée peut être comptée comme une nuit. Il faut rattacher le diagnostic au journal des lots effectivement achetés et à leur période d'exposition, sans créer artificiellement une ouverture quand l'absence de prix aurait immobilisé le capital. **Aucune nuit douteuse du top10 H23 courant n'exerce ce défaut.**

### I3 — Un gain de sortie de cote échappe au plafonnement prudent

**Localisation :** `src/night_study.py:206`, `src/night_study.py:209`, `src/night_study.py:210`.

Le plafonnement de `gross` s'applique aux ventes à un prix, mais la branche de règlement d'une disparition crédite directement `basis × (1 + exits)`. Elle ignore `touched`. Une position achetée un jour marqué puis réglée avec `exit_return=+0,5` produit donc **+50 % en mesure prudente**, au lieu de zéro avant frais. La sonde donne les capitaux `[1 ; 1,5 ; 1,5]`, contre `[1 ; 1 ; 1]` selon la règle annoncée. Des rendements positifs de sortie sont possibles dans le modèle pour certaines fusions (`src/universe_clean.py:249`). Appliquer le même plafonnement au règlement, sans modifier les pertes ni ajouter des frais de vente fictifs.

### I4 — La médiane « sur 20 séances » admet dès 10 observations

**Localisation :** `src/night_data.py:25`, `src/night_data.py:114` ; définition au protocole:64.

Le minimum de 10 est explicite dans le chargeur mais absent du protocole, qui précise pourtant séparément le minimum de 15 pour H23. C'est une convention héritée, pas une fuite future ni nécessairement une nouvelle régression. Elle doit être fixée explicitement avant validation, en particulier pour les introductions et le début de période.

**Sensibilité indépendante à la lecture stricte « 20 observations » :** 6 315 états d'admissibilité diffèrent ; le top10 diffère sur 458 cellules quotidiennes, le haut sur 2 507 et le bas sur 2 398. Le test compte alors 2 224 observations et donne **+5,560983 pb, t = 3,136429**, soit environ **−1,69 %** sur la moyenne et **−2,58 %** sur le t. Ces écarts supérieurs à 0,5 % s'expliquent par le minimum d'historique et les groupes qu'il modifie, notamment la perte du premier mois de test. Ils ne viennent pas des enchères ni de Newey-West. Le résultat principal de reproduction applique bien les 10 observations du code audité.

### I5 — D'autres informations rétrospectives subsistent dans la population et les liquidités

**Localisation :** `src/night_data.py:62`, `src/night_data.py:117`, `src/night_data.py:119`, `src/night_study.py:197`, `src/night_study.py:209` ; construction `reports/clean_universe.py:132`, `reports/clean_universe.py:368`.

`too_short` dépend du nombre total de séances échangées du titre, pas de l'ancienneté connue à la formation. Il s'agit donc d'un filtre utilisant la durée de vie ultérieure. Le contrôle retrouve **67** titres courts `common`/`adr`, dont **4** auraient ensemble **32** séances passant les seuls filtres de prix et liquidité avant leur exclusion : BMR, BRCM, DYAX, PCP. Cela ne démontre pas qu'ils auraient intégré un panier H23 : leur score et les formations doivent encore être examinés. Remplacer en validation le filtre de durée totale par une ancienneté connue serait un choix de méthode à figer, pas un simple changement de chemin.

Le type du titre et les alias restent également des métadonnées rétrospectives, dont la datation historique n'est pas certifiée ici ; la limite de type 2026 est déjà publiée. `alive_at_end`, les valeurs de sortie et le dernier instant valide sont lus sur l'échantillon complet. La connaissance qu'il n'existera plus de prix déclenche le règlement dès la séance suivante et libère du cash pour de nouveaux achats. C'est l'hypothèse de sortie expressément autorisée par le protocole, pas une preuve de disponibilité réelle des fonds à cette date. Les prix ajustés ne présentent pas à eux seuls la même objection : leur normalisation commune se simplifie dans les rapports, et l'admissibilité utilise les prix et montants bruts.

### I6 — Une vente au fixing finance un achat dimensionné avec ce même fixing

**Localisation :** `src/night_study.py:203`, `src/night_study.py:207`, `src/night_study.py:212`, `src/night_study.py:215`.

Sans ouverture valide, une ancienne position est vendue à la clôture ; son produit exact entre dans `equity[t]`, puis détermine les nouveaux montants d'achat à cette clôture. L'ordre devait pourtant partir avant 15 h 50. Une sonde change seulement cette clôture future de A de 20 à 30 : le montant de B acheté au même fixing passe de 2 à 3. L'immobilisation est correctement respectée jusqu'à la vente, mais le prix exact de cette vente n'est pas disponible avant la limite d'envoi des nouveaux ordres. Figer les budgets avant le fixing et expliciter le financement des ventes du soir. Ce cas peut concerner une vente à la clôture de la séance suivante, même sans délai supplémentaire d'une séance entière.

Le contrôle des achats H23 retrouve **zéro** ouverture manquante suivie d'une clôture valide le lendemain, et 13 absences des deux prix correspondant aux règlements de sorties ; aucun effet de cette branche de vente au fixing n'est donc établi sur ce compte (`audit3/ventes_h23.json`).

## Constats mineurs et points validés

- **Documentation causale contradictoire :** `src/night_data.py:10` affirme que les alertes ne servent jamais à une décision, puis `:96` les transmet au masque ; `:14` et `reports/run_night_study.py:123` donnent à tort le diagnostic comme connu à sa clôture. Corriger ces affirmations pour refléter l'exception publiée et le dimensionnement prudent. C'est une incohérence documentaire établie, distincte du choix de méthode autorisé.
- **Le masque de volatilité a une portée différente du seul retrait d'une nuit :** `reports/run_night_study.py:128` masque une clôture, ce qui rend manquants deux rendements de clôture adjacents pour H22. Le protocole:199 décrit uniquement la nuit qui mène au diagnostic. Clarifier cette convention de score et la mesurer pour H22 avant de la reconduire ; elle n'affecte pas le recalcul H23 demandé.
- **Traçabilité améliorée, avec un CSV commun encore mutable :** `reports/run_night_study.py:241` refuse l'écrasement d'un JSON de correction existant et `:260` archive le CSV suffixé. Le CSV générique est toujours réécrit à `:258`, même à blanc. C'est pourquoi cet audit détourne `OUT` vers `audit3/dry_run` avant le seul appel `main(['--dry-run'])`.

**Nouveau chargeur validé sur les branches examinées.** Il n'efface pas les séances marquées, ne rabaisse pas les prix suivants, utilise `adj_close / raw_close` et conserve une enchère valide même hors de l'intervalle du garde-fou. Le garde-fou ne porte plus que sur l'ouverture de barre. Une hausse véritable marquée de 10 à 40 reste à 40, admissible, et n'est pas confondue avec un ajustement douteux. La nuit menant à un ajustement douteux est retirée, tandis que le jour de cette séance reste mesurable sur deux prix avec le même facteur. L'ancien empilement de neutralisations B2 n'est plus présent dans cette chaîne.

**Départage des enchères validé.** `src/auction.py:70` et `:71` masquent les distances des lignes refusées, puis `:73` trie conformité, clôture, ouverture et symbole propre. Les sondes retrouvent l'ancien symbole quand les clôtures sont égales mais son ouverture meilleure, et le symbole propre quand tous les candidats sont refusés. Le contrôle des 572 candidats archivés lors de l'audit 2 reproduit les **286** choix ambigus stockés, sans différence de symbole. Il confirme la correction du départage et de la régression sur les refusés, sans certifier l'identité historique des sociétés ni refaire une collecte indépendante.

L'identification de l'ouverture utilise encore la clôture de sa séance (`src/auction.py:68`). C'est une attribution rétrospective du prix de vente, pas une information à utiliser pour envoyer l'ordre à l'ouverture. Le choix du symbole doit être justifié par une identité historique ; une proximité de prix ne prouve pas cette identité. Cette réserve reste particulièrement pertinente pour les liquidités calculées à partir de la vente avant les ordres suivants.

## Vérifications effectuées et limites

Les **39 tests synthétiques officiels passent** via `audit3/tests_proteges.py`. Leur import de `auction` aurait normalement chargé `collect`, qui appelle `load_dotenv` : un module `collect` de remplacement interdit donc toute collecte avant cet import. Un garde-fou interdit les ouvertures de `.env`, les chemins de validation interdits et les connexions réseau dans les sondes, les tests et l'essai à blanc. Aucun secret n'a été lu et aucune API n'a été appelée.

L'essai à blanc passe les empreintes et reproduit exactement le CSV causal des **trois** hypothèses, avec ses sorties dans `audit3/dry_run/`. Les bornes Parquet de `news_scored`, du calendrier et des facteurs se terminent en 2024. Les fichiers suivis audités sont identiques au commit `7303bbd`. Les seuls ajouts de cette tâche sont ce rapport et `audit3/` ; le dossier d'audit antérieur déjà non suivi n'a pas été modifié.

La partie statistique indépendante et les sondes sont séparées : les secondes importent le code audité pour lui opposer des contre-exemples synthétiques ; elles ne servent pas au calcul indépendant des scores et statistiques. Les fonctions de portefeuille sont exercées dans les tests sur données inventées. **Écart procédural limité :** lors de la première suite, le test officiel de verrouillage a appelé `main([])` pour vérifier son refus ; le registre l'a rejeté avant le contrôle des empreintes et toute lecture de prix. Aucune étude complète n'a tourné. Le wrapper interdit désormais lui-même cet appel avant d'entrer dans `main` ; le seul lancement atteignant le chargement des données utilise `--dry-run`, avec les sorties détournées.

N'ont pas pu être vérifiés dans cette passe :

- Aucune donnée, performance ou préparation de validation ; aucun dossier interdit ouvert.
- Aucune attestation externe de l'identité des titres, des opérations sur titres et de leurs heures de disponibilité, ni des dates économiques de versement des sorties de cote.
- Aucun recalcul indépendant complet de H21/H22, de leurs scores de news ou de volatilité, de toutes les sensibilités, de la famille de Holm sous les deux mesures ou du panier conservé. Le recalcul exigé des quintiles, paniers et statistiques H23 est en revanche intégral.
- Aucune preuve d'exécution réelle, de financement avant 15 h 50, de règlement des ventes, de fractions d'action acceptées aux enchères ou de faisabilité du compte. Les sondes établissent des défauts du moteur général ; elles ne prétendent pas que chacun survient dans le top10 H23 courant.
- Aucun contrôle complet de reconstruction depuis des sources brutes historiquement tronquées jusqu'aux ordres. En particulier, une invariance du programme après formation ne rend pas causales des métadonnées déjà construites avec le futur.

Les scripts, entrées reconstruites et preuves numériques sont conservés dans `reports/lab_2026-11/night/audit3/`. Depuis la racine du dépôt, exécuter chaque script avec `PYTHONDONTWRITEBYTECODE=1 venv/bin/python reports/lab_2026-11/night/audit3/NOM.py`, en remplaçant `NOM` successivement par `recalcul_independant`, `compte_independant`, `sondes`, `tests_proteges`, `essai_a_blanc` et `controles_complementaires`. Rediriger les sorties vers les journaux correspondants dans `audit3/` ; le recalcul doit précéder le compte et l'essai à blanc doit précéder les contrôles complémentaires.

## Résumé final

1. H23 reproduit : +5,656700 pb, t = 3,219646 ; prudent +5,703774 pb, t = 3,243210.
2. Les 1 070 lignes des 107 paniers mensuels H23 sont identiques au CSV publié.
3. Aucun écart au publié ne dépasse 0,5 % ; les écarts de scénarios sont expliqués.
4. Chargeur et départage corrigés ; 39 tests officiels et essai à blanc réussis.
5. Le masque reste non causal : 46 cellules top10 et 42 cellules du bas changent sans lui.
6. Les alertes tardives peuvent changer les montants prudents ; la vente au fixing pose aussi un problème de budget.
7. Seuil prudent, scénario de perte totale et gain de sortie demandent des corrections ou arbitrages figés.
8. Validation non prête ; aucun accès aux données interdites ni modification de fichiers préexistants.
