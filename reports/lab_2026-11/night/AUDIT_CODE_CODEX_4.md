# Quatrième audit du portage de nuit — commit eff2a38

**Verdict : les résultats publiés de H23 sont reproduits, et les principales corrections demandées sont effectives ; le moteur général ne permet toujours pas d'affirmer que tous les montants sont décidés avant 15 h 50 ni que la sensibilité de perte totale est correctement évaluée dans tous les cas.** Deux nouveaux contre-exemples bloquent cette qualification : réallocation selon les exécutions futures au même fixing et capital de sensibilité non fini néanmoins accepté par le verdict. Les limites de population et de sorties de cote de I5 restent expressément différées. KDP entre en août 2018 grâce à l'amplification d'un rendement par l'ajustement d'un dividende exceptionnel ; cette opération réelle ne démontre pas une erreur de prix du fournisseur.

Audit du 11/11/2026 sur `git diff c27ec55 eff2a38`, puis lecture du code complet pertinent, du troisième audit, du « Second amendement du 11/11/2026 » (`PROTOCOLE_PORTAGE_NUIT.md:213`) et de la dernière section des résultats (`RESULTATS_PORTAGE_NUIT.md:146`). Les statuts ci-dessous distinguent la correction du contre-exemple initial et les défauts nouveaux. Aucune correction du code de production ni aucun lancement complet de l'étude.

## Suivi des constats du troisième audit

| Constat | État | Localisation actuelle et preuve rejouée |
|---|---|---|
| **B1 — diagnostic futur dans les scores** | **Corrigé pour le mécanisme signalé** | `reports/run_night_study.py:125`, `:128`, `:130` : nuit non masquée pour H23, clôtures non masquées pour la volatilité ; masque réservé à la mesure à `:126`. `audit4/sondes.json`, clé `B1` : remplacer tous les diagnostics faux par vrais laisse identiques scores et trois groupes de H22a, H22b et H23. Le recalcul retrouve les changements annoncés : 23 ajouts et 23 retraits quotidiens top10, 21 et 21 dans le bas, aucun dans le haut. La définition économique des prix ajustés reste un autre sujet, analysé pour KDP plus bas. |
| **B2 — alertes futures dans les montants prudents** | **Corrigé** | `src/night_study.py:225`, `:229`, `:243`, `:252`, `:256` ; `reports/run_night_study.py:79`, `:87` : les mesures soustraient des montants au compte principal, sans financer les achats. Reprise de A 10→20 puis B 10→20 : trajectoire principale `[1, 2, 4, 4]`, prudente `[1, 1, 3, 3]` ; B reçoit bien **2** de budget dans les deux cas. La trace des achats, titres, montants et quantités est identique avec et sans alerte. Le prudent à 3 est le résultat attendu du nouveau journal commun, alors que le prudent de l'ancienne trajectoire autonome finissait à 2. |
| **I1 — seuil de 4 pb prudent absent** | **Corrigé** | `reports/run_night_study.py:104`, `:111`, `:190`, `:210`, `:211` : deux moyennes transmises et testées. Sonde avec principale 4,1 pb, prudente 3,9 pb : `seuil_de_4_pb=False`, `passe_en_validation=False`. Pour H23, les moyennes recalculées du haut sont 7,298034 et 7,347943 pb : les deux dépassent 4. Voir néanmoins le nouveau défaut de finitude du verdict, distinct du seuil. |
| **I2 — perte totale et compteur selon panier demandé** | **Corrigé pour le rattachement aux lots** | `src/night_study.py:234`, `:235`, `:236`, `:230`, `:257` ; `reports/run_night_study.py:89` : exposition effective, mémorisée jusqu'à vente et remise à zéro au nouvel achat. Sonde A bloquée puis remplacée par B : compteur **1** au lieu de 0, capital normal 2, capital de perte totale 0 à la vente. Deux nuits douteuses pour le même lot comptent **1**, deux lots successifs du même titre **2**, un achat sans prix **0**. La conversion ultérieure de ce capital nul en rendements pose le nouveau problème B5. |
| **I3 — gain de sortie de cote non plafonné** | **Corrigé** | `src/night_study.py:229`, `:242` : même fonction de vente pour le règlement et le marché, frais de vente nuls pour le règlement. Reprise d'une entrée marquée à 10 suivie d'une sortie à +50 % : principale `[1, 1,5, 1,5]`, prudente `[1, 1, 1]`. Le gain de sortie est désormais retiré ; la perte reste conservée. |
| **I4 — minimum de 10 observations non publié** | **Corrigé par clarification du protocole** | `PROTOCOLE_PORTAGE_NUIT.md:223` fixe explicitement le minimum de 10 ; calcul inchangé à `src/night_data.py:25` et `:114`. Recalcul indépendant avec 10 : reproduction exacte. Sensibilité avec 20 sur les **nouveaux scores** : 6 315 états d'admissibilité différents, 458 cellules top10, 2 224 observations, **+5,581844 pb, t=3,148098**. Le +5,56 cité par l'amendement vient de l'audit3 avec les anciens scores masqués ; ce n'est pas la sensibilité actualisée de causal2. |
| **I5 — population et sorties rétrospectives** | **Non corrigé, explicitement publié** | `src/night_data.py:62`, `:117`, `:119`, `src/night_study.py:217`, `:241` ; reconnaissance à `PROTOCOLE_PORTAGE_NUIT.md:223`. Reprise du contrôle : **67** actions/ADR `too_short`, dont BMR, BRCM, DYAX et PCP passent les seuls filtres prix/liquidité sur **32** séances avant exclusion. `too_short` reste fondé sur la durée totale ; le type reste rétrospectif ; la dernière cotation et le rendement de disparition règlent les liquidités selon une hypothèse et non une disponibilité attestée des fonds. Cela n'établit pas que ces quatre titres auraient été retenus par H23. |
| **I6 — vente au fixing finançant le même fixing** | **Partiellement corrigé : sonde initiale résolue, promesse générale encore fausse** | `src/night_study.py:243`, `:249`, `:250` : montant fixé avant crédit du produit de clôture. Reprise de la vente A à 20 ou 30, avec investissement initial total : **aucun achat B** faute de cash dans les deux cas. Avec une demi-place de cash disponible, B reçoit **0,5** dans les deux cas, indépendamment du prix de vente de A. Un titre détenu avant le fixing n'est pas racheté à ce fixing (`:245`). Cependant `buyable.sum()` connaît les clôtures futures et peut changer les montants d'autres achats : nouveau B4 ci-dessous. |

Les sondes figurent dans `audit4/sondes.py` et `audit4/sondes.json`. Elles lisent les variables internes au moment des achats par une trace Python, sans modifier le moteur. Les contrôles rétrospectifs de I5 sont dans `audit4/too_short.json`. Le blocage B3 de l'audit3, non demandé dans ce suivi, reste lui aussi ouvert : le lanceur est borné à 2024 (`reports/run_night_study.py:43`, `:255`) et ne constitue pas une chaîne de validation finale.

## Nouveaux constats bloquants

### B4 — Le nombre d'exécutions futures peut réallouer le budget au même fixing

**Localisation :** `src/night_study.py:245`, `:248`, `:249`, `:255`. **Preuve :** `audit4/sondes.json`, `nouveau_allocation_selon_executions_futures`.

Le capital et le cash sont correctement figés avant le produit des ventes du soir. Mais le nombre de titres parmi lesquels le cash est réparti dépend de `np.isfinite(closes[t])`, information de l'exécution au fixing. Un ordre refusé n'est donc pas seulement inexécuté : sa réserve peut être attribuée à un autre ordre au même fixing.

Sonde : capital 1, deux places, A immobilisée pour 0,5, cash 0,5 ; le panier demande B et C, à clôture B=10. Si C obtient une clôture, B reçoit **0,25** et C **0,25**. En changeant uniquement la clôture de C en manquante, B reçoit **0,5**, soit deux fois son ordre initial, avec exactement la même information avant 15 h 50. Les quantités B passent de 0,025 à 0,05 et le capital final de 1,25 à 1,50.

Avec `slots=None`, le calcul de `target` dépend aussi directement de ce nombre, même sans cash immobilisé. Avec `slots` fixé, la branche est exercée lorsque les liquidités limitent l'allocation. Il faut réserver les montants selon les demandes connues avant la clôture, puis laisser en cash la part des ordres inexécutés. Le code ne peut connaître le nombre effectif d'exécutions pour redimensionner d'autres ordres déjà envoyés.

**Effet sur H23 présent : aucun établi.** Le compte indépendant retrouve 22 311 ventes à l'ouverture, aucune vente de marché différée ni à la clôture, et 13 règlements définitifs. Cette absence d'exercice de la branche ne la rend pas correcte pour l'univers admissible, d'autres paniers ou de futures données.

### B5 — Une mesure qui atteint zéro puis remonte devient non finie ; le verdict peut quand même réussir

**Localisation :** `src/night_study.py:252`, `:253`, `:259`, `:260`, `:335`, `:336`, `:339` ; `reports/run_night_study.py:111`, `:112`, `:113`. **Preuve :** `audit4/sondes.json`, `nouveau_capital_nul_puis_gain` et `nouveau_verdict_accepte_capital_NaN`.

Sur le journal commun A 10→20 puis B 10→20, déclarer la nuit de A douteuse conserve le compte principal `[1, 2, 4, 4]` et soustrait définitivement le produit 2 de A. Les **niveaux** de la mesure « perdues » sont donc `[1, 0, 2, 2]`. C'est précisément la convention additive du second amendement ; aucune modification des achats n'est nécessaire.

Le moteur convertit pourtant ces niveaux en rendements `[0, -1, +inf, 0]`. Leur composition donne `0 × inf`, donc `NaN` : `performance` annonce un capital final **NaN**, au lieu de rendre le niveau final de cette mesure. Dans la sonde sans achat suivant, les divisions `0/0` produisent aussi des `NaN`, même si le remplacement des manquants par zéro conserve alors fortuitement un capital final nul.

La règle de passage utilise `min(principal, prudent, perte_totale)` sans contrôler la finitude. Comme la valeur `NaN` est en troisième position, Python peut garder le minimum des deux premières et l'ignorer. La sonde obtient effectivement **`passe_en_validation=True` avec un capital de perte totale NaN**, tous les autres critères synthétiques étant satisfaits. Le même risque de `min` existe pour une moyenne prudente non finie.

La mesure appliquée à un journal financé par le compte principal peut atteindre zéro ou devenir négative : ses rendements composés ne suffisent pas à la représenter dans tous les cas. Il faut conserver et évaluer les niveaux de capital de cette mesure, définir les indicateurs encore pertinents, et faire échouer explicitement un critère dont une entrée n'est pas finie. **Aucun effet numérique sur le H23 courant : il ne touche aucun lot douteux ni marqué.**

## Nouveau point important : KDP et la règle des scores

### I7 — L'ajustement du dividende exceptionnel fait entrer KDP, sans prouver un prix erroné

**Localisation :** `src/night_data.py:93`, `:105`, `:109`, `src/night_study.py:36`, `:83`, `reports/run_night_study.py:125`, `:130`. **Preuves :** `audit4/kdp.py`, `audit4/kdp.json`, `audit4/kdp_juillet2018.csv`, `audit4/formations_h23.parquet` et `audit4/groupes_h23_independants.csv`.

L'enchère rattachée est bien sous **DPS le 9 juillet**, puis **KDP le 10 juillet 2018**. Clôture brute précédente : **123,66 USD** ; ouverture d'enchère suivante : **20,50 USD**. Le facteur ajusté/brut passe de **0,1396309183 à 0,8672535454**, soit **×6,21104234**. Ce changement implique un dividende de **103,750298 USD**, à l'arrondi des prix ajustés près : `123,66 × (1 − 1/6,21104234)`. Ce n'est pas un saut arbitraire sans explication économique.

Les archives locales de news de **2018**, sans requête externe, annoncent **103,75 USD** : article 11092548 du 29/01/2018 à 12:31:14 UTC (fusion, distribution et participation conservée), puis article 11938860 du 26/06/2018 à 21:05:07 UTC (date de détention conditionnelle du 6 juillet et futur symbole KDP). L'article 11996821 du 10/07/2018 à 10:22:51 UTC annonce le début de cotation KDP. Les annonces précèdent la formation du panier d'août. En revanche, le fichier local `corporate_actions_dev.parquet` ne contient **aucune opération KDP/DPS datée de 2018** dans la recherche décrite au script : le diagnostic « inexpliqué » du nettoyage vient ici d'une archive incomplète, pas d'une preuve de fausseté du dividende.

Le rendement utilisé par H23 est **+2,964878 %** : `20,50 × facteur_10 / (123,66 × facteur_9) − 1`. Il correspond approximativement à `20,50 / (123,66 − 103,75) − 1`, un rendement sur le prix résiduel après distribution. Le rendement économique de l'actionnaire sur son capital initial, dividende compris, est **+0,477115 %** : `(20,50 + 103,75) / 123,66 − 1`, hors frais, fiscalité et délai de versement. Il existe donc un petit gain réel ; **l'amplitude supplémentaire du score est mécanique, due à la convention d'ajustement du fournisseur**. La baisse brute de −83,42 % ne serait pas davantage une perte économique correcte sans le dividende.

À la formation du 31/07/2018, KDP cumule **+10,943790 %**, rang **5**, contre EDU **+9,281431 %**, rang **11**. Retirer uniquement cette nuit donne à KDP **+7,749159 %**. Remplacer uniquement son rendement par le rendement économique, avec les autres nuits inchangées, donne **+8,263246 %**, rang **21** : **EDU entre et KDP sort du top10**. Cette sonde ne propose pas un nouveau résultat de stratégie ; elle identifie ce qui provoque le remplacement demandé.

**Réponse au point précis :** KDP entre grâce à l'amplification créée par l'ajustement du dividende, et non grâce à un gain de nuit économique de 2,965 % sur le capital engagé. Mais le dividende et les prix ont une explication réelle : il serait abusif d'en conclure que le fournisseur a inventé une transaction ou que tout le gain est fictif. Le second amendement est bien appliqué par le code ; c'est l'interprétation du score ajusté qui doit être assumée ou changée explicitement.

**Implication pour la règle :** réintroduire le masque rétrospectif rétablirait B1 et n'est pas une solution causale. Avant validation, fixer si H23 classe un rendement sur cours réajustés ou un rendement économique dividendes compris ; dans ce dernier cas, reconstruire les flux à partir d'opérations connues à la date, avec traitement distinct des fractionnements et distributions. Une politique pour les opérations absentes doit dépendre d'informations datées, pas des marques futures du nettoyage. Supprimer le masque supprime une fuite, mais ne certifie pas que toutes les variations des facteurs représentent des rendements réalisables sur le capital investi.

## Nouveau constat mineur

**M1 — Documentation du diagnostic restée obsolète.** `src/night_data.py:14` affirme encore qu'il est connu après sa clôture et « peut masquer un signal ». Sa construction peut lire des opérations ultérieures (`reports/clean_universe.py:121`) ou le lendemain (`src/universe_clean.py:196`) et les nouveaux scores ne le lisent plus. Le commentaire du lanceur est corrigé ; celui du chargeur doit suivre. La phrase de `RESULTATS_PORTAGE_NUIT.md:148` sur tous les montants fixés avant 15 h 50 reste également trop générale au regard de B4.

## Recalcul indépendant des chiffres publiés

`audit4/recalcul_independant.py` adapte le script d'audit3 sans importer aucun module du projet. Il lit seulement `prices_dev.parquet`, `securities_dev.parquet` et `auction_prices.parquet`, reconstruit admissibilité, prix d'exécution, scores non masqués, quintiles, membres de la veille et statistiques ; les résultats publiés ne sont lus qu'à la comparaison finale. Newey-West est recalculé par sommes de covariances, noyau de Bartlett, cinq retards. Le second calcul par produit direct des facteurs de nuit aux formations diffère du calcul logarithmique d'au plus **1,14 × 10⁻¹³**.

Les trois SHA-256 sont ceux du protocole et du lanceur : prix `c5aedca6…d5be15`, titres `d2f01bd5…f3161`, enchères `a2e0f3ed…a0739c2`. Calendrier : **2 264 séances**, du 04/01/2016 au 31/12/2024 ; **8 119** titres ; **1 261 775** séances-titres admissibles, dont 7 marquées et 5 douteuses. Le test H23 commence le 02/02/2016 ; le capital est mesuré sur 2018–2024 avec le préchauffage et la convention de fenêtre du protocole.

| H23 | `summary_causal2.json` | Recalcul indépendant |
|---|---:|---:|
| Observations | 2 244 | 2 244 |
| Écart haut moins bas, principale (pb) | 5,677375026156329 | **5,677375026156329** |
| t Newey-West, principale | 3,231322102704278 | **3,231322102704279** |
| Écart prudent (pb) | 5,724449532046740 | **5,724449532046740** |
| t Newey-West, prudent | 3,254877083189706 | **3,254877083189707** |
| Capital de nuit, principale (USD) | 26 238,00994975019 | **26 238,00994975052** |
| Capital prudent / nuits douteuses perdues (USD) | mêmes valeurs | **mêmes valeurs** |
| Paniers mensuels top10 | 1 070 lignes, 107 mois | **aucune ligne manquante ou supplémentaire** |

Aucun écart au publié n'approche 0,5 % : moyenne identique, t à l'arrondi machine, capital à **3,3 × 10⁻¹⁰ USD** près. Les moitiés principales sont **+4,368067 / +6,703589 pb**, et les prudentes **+4,354867 / +6,797906 pb**. La prudence retire les quatre mêmes observations que l'audit3 : HRI 05/07/2016, BHVN 04 et 05/10/2022, KDP 11/07/2018. Elle n'est pas une borne inférieure de l'écart haut moins bas.

`audit4/compte_independant.py` n'importe lui non plus aucun module du projet. Il utilise des lots explicites, quantités et cash, fige la dépense avant les ventes du soir et applique les deux corrections sur ces mêmes achats. Il retrouve **22 324 achats et ventes**, dont **22 311 ventes à l'ouverture et 13 règlements de disparition**, aucune vente touchée par une marque ni un ajustement douteux, aucune vente de marché retardée au-delà du lendemain, et **zéro** lot douteux. Les trois niveaux de capital sont identiques sur tout le journal. Les preuves détaillées sont dans `audit4/compte.json`, `ordres_h23_independants.csv`, `ventes_h23_independantes.csv` et `equity_h23_independante.csv`.

Le CSV de l'essai à blanc du code audité est aussi **strictement identique pour les trois hypothèses**, symboles et ordre des lignes compris, à `baskets_top10_causal2.csv` (`audit4/controles.json`). Cette comparaison complète celle, indépendante, des seuls paniers H23. Elle ne constitue pas un recalcul indépendant des scores H22.

## Vérifications, reproduction et limites

Les **42 tests officiels synthétiques passent**, dont les trois ajouts de ce commit (`audit4/tests_stdout.txt`). Un module `collect` de remplacement interdit toute collecte avant les imports susceptibles de lire `.env` ; les scripts installent un garde interdisant les chemins `.env`, les chemins de données interdits et les connexions réseau. Le wrapper des tests refuse tout appel au point d'entrée autre que `main(['--dry-run'])`. Le seul appel effectif au lanceur est cet essai à blanc, avec `OUT` détourné vers **`audit4/dry_run/`**, hors des fichiers suivis. Aucun `--correction` ni lancement complet.

Les 572 candidats d'enchères de l'audit2 sont également rejoués : **286 choix ambigus conformes, aucun symbole différent**. Les bornes des Parquet de news, calendrier et facteurs utilisés par le lanceur se terminent en 2024 (`audit4/controles.json`). Les archives de news complémentaires sont uniquement celles de janvier, juin et juillet **2018**. Les données 2025–2026 et les dossiers interdits n'ont pas été ouverts ; aucune API ni aucun secret utilisé.

Depuis la racine, avec `PYTHONDONTWRITEBYTECODE=1 venv/bin/python`, lancer les scripts de `reports/lab_2026-11/night/audit4/` dans cet ordre : `recalcul_independant.py`, `compte_independant.py`, `sondes.py`, `tests_proteges.py`, `essai_a_blanc.py`, `controles_complementaires.py`, `kdp.py`. Les scripts indépendants importent seulement des bibliothèques et le garde local ; les sondes et tests importent volontairement le code audité. Les artefacts et journaux sont tous dans ce nouveau dossier. Aucun fichier préexistant n'a été modifié et aucun commit n'a été créé ; le dossier non suivi `reports/audit_2026-11-09/` présent au départ est laissé intact.

N'ont pas pu être vérifiés :

- Le complément et les résultats de validation, qui restent hors périmètre et non préparés dans cette passe.
- L'identité historique et la disponibilité de chaque métadonnée, la disponibilité économique des produits de sorties, le financement et les contraintes réelles d'ordres aux enchères. Le rattachement d'une ouverture à partir aussi de la clôture de sa séance reste une attribution rétrospective, pas une preuve d'identité en temps réel.
- Une attestation primaire externe des droits et dates de paiement du dividende KDP : montant corroboré par les facteurs et deux news locales datées, sans consultation d'un communiqué, d'un avis de marché ou de l'API ; aucune preuve de paiement effectif reconstruite.
- Un recalcul indépendant complet des scores et performances H21/H22, du panier conservé, de tous les coûts, scénarios de sortie et de la famille de Holm. Seuls les statistiques, paniers et trois mesures centrales du compte de nuit H23 demandés sont intégralement reconstruits.
- L'absence générale de toute autre erreur : les nouveaux contre-exemples établissent des défauts de branches du moteur, même si le top10 H23 présent ne les exerce pas.

## Résumé final

1. H23 reproduit : **+5,677375 pb, t=3,231322** ; prudent **+5,724450 pb, t=3,254877**.
2. Les **1 070 lignes / 107 mois** et le capital **26 238,009950 USD** sont retrouvés indépendamment.
3. B1, B2, I1, I2 et I3 corrigés ; I4 clarifié ; I5 demeure ; I6 partiellement corrigé.
4. B4 : un ordre peut encore être augmenté selon les exécutions futures d'autres ordres au même fixing.
5. B5 : une sensibilité à capital nul peut devenir NaN ; le verdict peut néanmoins la laisser passer.
6. KDP : dividende réel de 103,75 USD ; amplification ajustée décisive pour son entrée, à traiter sans masque futur.
7. **42 tests passent**, essai à blanc et CSV complet conformes ; aucune donnée interdite ni API consultée.
8. Chiffres de conception confirmés ; ces résultats ne rendent pas encore la chaîne prête pour une validation causale.
