# Audit des méthodes et résultats du projet

État au **9 novembre 2026**, branche `etude-news`, commit `68fca68`. Version détaillée de l'audit ; le fichier [CONTEXTE_CLAUDE.md](CONTEXTE_CLAUDE.md) en donne la lecture courte et autonome à transmettre à Claude. Les liens servent à vérifier un point précis ; inutile de parcourir le dépôt, les notebooks ou le coffre `vault/`, qui reprend les mêmes sources.

Audit documentaire : rapports, sorties enregistrées CSV/JSON, protocoles, registre et définitions des stratégies recoupés. Aucun backtest relancé, aucune donnée de validation supplémentaire ouverte. Les résultats ci-dessous sont historiques et ne constituent pas des recommandations d'investissement. Le détail des configurations est dans [INVENTAIRE_ESSAIS.csv](INVENTAIRE_ESSAIS.csv) ; les contrôles et empreintes des sources sont dans [VERIFICATION.json](VERIFICATION.json).

## 1. Le projet et le besoin actuel

Master ASI, travail en binôme, article scientifique et présentation ; échéance envisagée vers février 2027, à confirmer. L'énoncé demande de comparer **heuristiques, apprentissage automatique et hybrides**, avec un budget virtuel de 10 000 €, sur un indice ou équivalent. Le professeur demande aussi un lien avec les réseaux sociaux. Les membres débutent en finance : expliquer les termes nécessaires.

La partie présente est partie de **Musk → Tesla**, puis a été élargie aux ETF et à un univers d'actions américaines. **Trump / Dow Jones relève du camarade : aucun résultat de stratégie Trump retrouvé dans les sources examinées.** La branche `main` contient aussi un ancien script de référence passive sur `^DJI` (`src/backtest_engine.py`, commit `448c169`), sans sortie chiffrée archivée identifiée ; il ne constitue pas une étude supplémentaire validée.

Question : l'IA améliore-t-elle un placement passif, après frais ? Hypothèse particulière de l'équipe : intervenir après les robots les plus rapides, mais avant les humains. **Cette attribution des transactions aux robots/humains n'a jamais été mesurée.** L'utilisateur veut maintenant choisir une meilleure direction de recherche, avant d'empiler d'autres tests.

**Bilan : aucune supériorité robuste validée à ce jour. Cela ne veut pas dire que tout signal est absent.** Certaines règles ont mieux fait sur le passé, certains événements présentent un écart mesurable, et certaines règles réduisent les pertes. Il faut distinguer compréhension du texte, réaction déjà survenue, rendement futur encore accessible et rentabilité du portefeuille.

## 2. Études terminées : ce qui a réellement été essayé

Sauf mention contraire : 10 000 **USD**, 2018–2024, résultats nets des frais prévus par chaque protocole. Les comparaisons portent sur des univers parfois différents. « Échec » est le statut du registre pour l'objectif recherché, pas une preuve que toute la famille de méthodes est inutile.

| Étude | Méthode et résultat à retenir | Interprétation et source |
|---|---|---|
| Avant H01 | FinBERT contre Jev sur 2 894 posts Musk/Tesla ; 546 événements intraday sur 351 jours. Accord 54,6 %, kappa 0,20 ; FinBERT neutre sur 81,8 %. Jev `impact` : corrélation 0,1275 à « +1 min ». | La fenêtre commence **avant** le post. Après la minute du post : 0,0980, p corrigée 0,265 ; ouverture suivante : 0,1065, p corrigée 0,153. Signal initial non transformé en gain réalisable. [Audit initial](../Etat_projet_et_etat_art_2026-10-25.md), [chiffres](../audit_metrics_2026-10-25.json). |
| H01 | Régression logistique intraday : prix seuls, prix + activité Musk, prix + FinBERT, prix + Jev. Apprentissage 2018–2021, réentraînement annuel, test 2022–2024 ; 18 000 décisions à horizon 15 min, délai 60 s. À 5 pb/côté : **1 755 / 1 560 / 1 656 / 1 810 USD**, contre **10 540** pour Tesla conservée. | Prix, FinBERT et Jev perdent aussi **sans frais** : −21,10 / −24,28 / −18,54 %. Acheter seulement après Jev « up », à 1/5/15/60 min, donne 9 082 / 9 422 / 9 302 / 8 777 USD nets. Tweets classés présents dans seulement 4,14 % des décisions. [Rapport H01](../Backtest_Musk_Tesla_2026-10-25.md). |
| H02 | Modèles figés **TimesFM-3, Chronos-2-Synth, Chronos-2, Kronos-small** sur les mêmes 18 000 décisions : 14 variantes, dont 2 contrôles sociaux nuls. Bonne direction **48,42–50,31 %** ; toujours hausse : 50,46 %. | Aucune variante rentable à 5 pb/côté, avec achat au signe ou seulement au-dessus de +0,10 % prévu. Entrées et budgets limités : ce n'est pas un test de leur potentiel maximal. KiT : pilote distinct, **24/36** bonnes directions contre **21/36** pour toujours hausse ; préentraînement déclaré jusqu'à fin 2025 et TSLA connu, donc contamination possible. [Rapport H02](../Resultats_modeles_preentraines_2026-10-25.md). |
| H03 | Laboratoire quotidien : **244 lignes d'essai**, dont contrôles et sensibilités ; quatre règles ensuite figées et évaluées sur 2025–2026. | **Les quatre échouent à leurs critères prévus**, toutes p de Holm = 1. Détail des règles en section 3 et de la validation en section 4. [Validation H03](../lab_2026-11/RAPPORT_VALIDATION.md). |
| H04 | Momentum : acheter chaque mois les 50 actions ayant le plus monté sur 252 séances. **18 160 USD**, pire chute −59,9 %. | Sous SPY (24 531) et le témoin mensuel des 500 plus liquides (19 982), mais **au-dessus** du buy and hold initial de toutes les achetables (16 356), univers proche et non identique. Aucune supériorité robuste établie. [Tests A/B](../lab_2026-11/RESULTATS_TESTS_A_B.md), [références](../lab_2026-11/REFERENCE_BUY_AND_HOLD.md). |
| H05 | P/E bas : 50 plus faibles ratios parmi les 1 000 actions ordinaires les plus liquides, bénéfice positif et P/E ≥ 3. **14 372 USD**. | Sous les repères ; **l'EPS utilisé est ensuite reconnu non causal**. Ce résultat ne permet pas une conclusion propre sur une stratégie P/E réalisable. Non relancé. [Tests A/B](../lab_2026-11/RESULTATS_TESTS_A_B.md), [réserve EPS](../lab_2026-11/RESULTATS_PE_EPS.md). |
| H06 | Chaque action contre elle-même : conserver si cours > moyenne 200 séances, sinon cash ; départs mensuels, horizons 1/3/5 ans et fin 2024. Cohorte janvier 2018 : **12 487 contre 16 490 USD** sur 2 908 titres. | Pire chute du portefeuille −15,4 % contre −36,6 %, mais exposition 51 % contre 87 % ; alpha proche de zéro. Protection, sans avantage de rendement établi. [Étape 3](../lab_2026-11/RESULTATS_ETAPE_3.md). |
| H07 | Mêmes comparaisons : **Bollinger** (20 séances, 2 écarts-types), **RSI 2** (< 10 pour entrer avec tendance 200 positive ; > 70 ou fin de tendance pour sortir). **9 660 / 9 685 contre 16 490 USD**. | Exposition 20 % / 9 % ; forte réduction du risque, rendement insuffisant. Un ancien alpha positif avec cash rémunéré venait du taux sans risque non retiré : corrigé. [Étape 4](../lab_2026-11/RESULTATS_ETAPE_4.md). |
| H08 | Classement mensuel des actions par `HistGradientBoostingRegressor`, réentraînement annuel ; 13 variables prix/liquidité, achat des 50 premiers. **9 670 USD**, **12 110 sans frais**. | Corrélation de rang 0,034, mais 0,006 après retrait des effets faible volatilité/liquidité (t = 0,86). Le modèle repère surtout les mauvaises actions, pas les meilleures. Rotation 20,9 fois/an. Une seule architecture, aucun réglage. [Étape 5](../lab_2026-11/RESULTATS_ETAPE_5.md). |
| H09 | Étude quotidienne des résultats : surprise = variation du BPA contre même trimestre un an avant, normalisée par sa variabilité passée. 40 comparaisons : différents moments de disponibilité, univers, horizons 1/5/20/60 séances ; vraies heures SEC ajoutées après premiers résultats. | Réaction avant entrée ; l'effet résiduel le plus net utilise un BPA connu après coup. Pas d'avantage d'achat robuste démontré. **Pas de consensus d'analystes vérifié, ni de lecture IA du communiqué complet.** [Événements](../lab_2026-11/RESULTATS_EVENEMENTS.md). |
| H10 | Dépêches de résultats à la minute, signe de l'**écart à l'estimation citée**. Groupe principal : 15 459 publications positives/négatives. Positifs moins négatifs, ouverture→clôture : **+0,52 point**, p de Holm 0,002. | Écart surtout porté par les mauvaises nouvelles ; acheter les positives fait **−0,31 point net contre SPY** et le portefeuille finit à **43 USD**, contre 24 372 pour SPY. 93 % de l'écart final est déjà présent à l'ouverture ; placebo de la veille non nul. Première version puis correction après audit : ce n'est pas une nouvelle validation. [Dépêches minute](../lab_2026-11/RESULTATS_DEPECHES_MINUTE.md). |
| H11 | Relèvements/abaissements d'analystes : dérive à 20 séances, hors proximité immédiate des résultats ; objectifs de cours et horizons 5/60 en secondaire. Écart **+0,31 point**, p de Holm 0,35. Achat des relèvements 20 séances : **15 013 USD**, contre 16 356 pour le buy and hold large et 24 531 pour SPY. | Pas de résultat confirmatoire positif ; placebo à −60 séances déjà positif. Rotation 32 fois/an. Dépêches, pas notes originales reçues par les clients des banques. [Analystes](../lab_2026-11/RESULTATS_NOTES_ANALYSTES.md). |
| H12 | **E1** : 100 plus fortes croissances de l'EPS ; EPS causal, opérations sur actions documentées, rééquilibrage trimestriel. **16 961 contre 19 249 USD** pour l'univers éligible. | Pas d'avantage de sélection : p de Holm 1. Même sans forte rotation, les frais n'expliquent pas tout. [EPS/P/E](../lab_2026-11/RESULTATS_PE_EPS.md). |
| H13 | **E2** : croissance EPS et E/P élevé (P/E faible) au sein du secteur, 100 titres, même cadre causal. **16 805 contre 19 248 USD** pour son témoin ; SPY 24 531. | p de Holm 1. E1/E2 ont été relues quatre fois avant lancement, notamment pour réparer les fuites de l'EPS historique. [EPS/P/E](../lab_2026-11/RESULTATS_PE_EPS.md). |

## 3. Variantes du laboratoire à ne pas redécouvrir

Les **199 essais prix** se décomposent exactement en :

- **140** = 14 règles sur **TSLA, NVDA, AAPL, MSFT, AMZN, GOOGL, META, SPY, QQQ, IWM** : moyenne 200 quotidienne, moyenne 200 mensuelle, moyenne 100, croisement 50/200, momentum positif 252 ou 126 séances, Donchian 100/50, Bollinger 20/2, RSI 2, volatilité cible 30 %, tendance + volatilité cible, filtre de régime de volatilité, stop à −25 % du sommet 126 séances avec retour au plus haut 50, filtre de tendance QQQ 200.
- **20** = régression logistique et gradient boosting de classification sur les 10 mêmes actifs ; direction à 5 séances, réentraînement annuel, variables prix/volume/marché.
- **15 allocations** : dual momentum SPY/EFA/IEF ; suivi de tendance sur 5 ou 9 classes d'actifs ; top 3 secteurs avec/sans filtre de tendance ; top 3 multi-actifs ; pondération inverse de volatilité sur SPY/TLT/GLD/DBC ; QQQ→IEF, QQQ→GLD, SPY→IEF selon tendance ; panier égal des 7 grandes valeurs ; leurs top 3 avec/sans filtre, top 1 et top 3 corrigé de volatilité.
- **24 robustesses** : top 2/3/4 × momentum 63/126/252 séances ; exclusion successive de chacune des 7 grandes valeurs ; filtre TSLA par SPY ou QQQ à 100/150/200/250 séances.

Les **45 essais sociaux** = **15 règles/contrôles × 3 scénarios** (5 pb, 10 pb, 5 pb avec cash approché par BIL) :

- Résultats TSLA : acheter après bonne surprise 20 séances ; sortir après mauvaise 10 ; sortir après tout résultat 3 ; acheter avant date trimestrielle approximative 10 jours ; éviter ±3 jours autour de cette date. La date approximative = dernière publication connue + 91 jours, pas calendrier futur réel.
- Musk : éviter pics d'activité ; pics avec > 75 % de sujets hors Tesla ; sentiment FinBERT négatif ; impact Jev négatif. Fenêtres de 5 séances.
- News : éviter pics de volume ; sentiment FinBERT négatif sur 5 séances.
- Hybrides : tendance 200 + filtre Musk ; tendance 200 + filtre news. Contrôles : tendance seule ; moitié TSLA/moitié cash.

Exemple de résultat séduisant en développement : sortie sur news négatives **327 218 contre 203 541 USD** pour TSLA ; en validation **8 090 contre 10 070**. Le filtre lexical « hors Tesla » ne se déclenche jamais : sa règle reproduit le passif, son hybride reproduit la tendance seule.

Les contrôles incluent cash, achat passif, achat systématique sur les mêmes plages intraday, portefeuilles aléatoires, signal social nul, placebos de dates/signes, frais doublés, cash rémunéré et fenêtres glissantes. Ce sont des contrôles ou sensibilités, **pas autant de méthodes indépendantes**. Sources : `src/price_lab.py`, `src/social_lab.py`, [rapport social](../lab_2026-11/social/RAPPORT.md), journaux dans l'inventaire.

## 4. Ce que la validation permet encore

**2016–2017** : préchauffage/apprentissage. **2018–2024** : développement largement exploré, sur plusieurs actifs et familles. Un nouveau découpage chronologique ne rend pas les années déjà regardées vierges.

**2025–2026 : validation unique déjà consommée**, du 02/01/2025 au 30/10/2026, 458 séances :

| Règle figée | Capital net à 5 pb | Référence | Point utile |
|---|---:|---:|---|
| Rotation top 3 des 7 grandes valeurs | 10 050 | Panier égal 13 274 | Pas de prolongement de l'avantage historique |
| Filtre QQQ sur TSLA | 8 527 | TSLA 10 070 | Échec |
| Volatilité cible sur TSLA | 10 178 | TSLA 10 070 | Chute réduite (−30,2 % contre −48,3 %), mais Sharpe inférieur et alpha négatif |
| Sortie sur news négatives | 8 090 | TSLA 10 070 | Échec ; candidat ajouté à titre exploratoire |

Toutes les p de Holm valent **1**, y compris le test de Sharpe prévu pour le ciblage de volatilité. Les sensibilités à 10 pb ne changent pas les verdicts. Le léger surplus de capital du ciblage de volatilité empêche d'écrire que toutes les règles sont simplement « sous leur référence ».

Ne pas ajuster ces règles puis les retester sur cette période comme preuve. Pour une autre stratégie, les tendances générales de 2025–2026 sont désormais partiellement connues. Les dossiers `*holdout_*` restent interdits à la recherche courante ; leur existence ne vaut pas autorisation de lecture. Une confirmation sur de nouvelles données **collectées après gel** reste à organiser ; aucune expérience prospective terminée n'a été retrouvée.

## 5. Ressources déjà disponibles

| Ressource | Contenu utile et limite |
|---|---|
| `data/universe_clean/` | Quotidien 2016–2024 : 18 745 titres, 20,9 M de lignes ; 8 119 actions utilisables, dont 2 845 disparues. Pas une composition historique du Dow/S&P. |
| `data/news/` | 1 399 118 articles Benzinga, 949 850 retenus et classés par FinBERT. Titres disponibles sur toute la période ; aucun résumé en 2018–2019. Pas un corpus garanti de communiqués complets. |
| `data/events/` | Événements SEC, heures 8-K corrigées, extraits/communiqués `exhibits/`, barres minute autour des publications (`minute_bars/`, `minute_bars_extra/`). Couverture documentaire à auditer avant un nouvel usage. |
| `data/events/index_bars/` | DIA, QQQ, SPY à la minute, 2018–2024, 1 761 fichiers de séance selon le protocole H15/H16. |
| Musk/Tesla | Posts et scores FinBERT/Jev en cache ; barres minute TSLA/QQQ ; news TSLA ; résultats trimestriels. Couverture Musk annoncée seulement jusqu'au 08/05/2025. |
| Code | `lab.py` : portefeuille quotidien ; `experiment.py` / `universe_data.py` : grand univers ; `backtest.py` : premier intraday ; `minute_study.py`, `analyst_study.py`, `pe_eps_study.py` : études spécialisées. |
| Calcul | Ryzen 5800X3D, 32 Go RAM, AMD RX 6750 XT 12 Go ; Python `venv/` CPU et `.venv-forecast/` ROCm déjà opérationnels. Pas de budget d'API/cloud nouveau fixé. |

## 6. Réserves importantes pour raisonner correctement

1. **Frais et exposition.** 5 pb = 0,05 % par côté ; sur le grand univers, coûts hypothétiques de 5/15/40/100 pb selon liquidité. Comparer aux mêmes actifs et à une exposition comparable : le passif garde les nuits, certaines stratégies restent presque toujours en cash. Les pertes intraday ne viennent pourtant pas seulement des frais.
2. **Pas de preuve par le seul taux de réussite.** Direction, taille des gains/pertes, calibration et portefeuille sont distincts. Le hasard doit avoir le même univers/coût ; les tirages aléatoires existants sont souvent désavantagés par les petites valeurs.
3. **Information disponible.** Heures des tweets reconstruites depuis leurs identifiants ; barres étiquetées par leur début. Le champ SEC `accepted` original comporte des erreurs de fuseau : utiliser les heures corrigées. `available_at = max(created_at, updated_at)` est une borne prudente, **pas la première diffusion prouvée**. L'estimation citée par Benzinga n'est pas un consensus antérieur vérifié.
4. **Fondamentaux.** `data.eps_ttm` de `universe_data` contient des effets de dépôts futurs et d'ajustements inadaptés. Pour un nouveau travail, utiliser `pe_eps_study.causal_eps_matrix` avec les opérations documentées, après `filed`. La causalité de H05 n'est pas rétablie par les corrections d'E1/E2.
5. **Nettoyage imparfait.** Certains cours suspects sont masqués avec connaissance du lendemain (environ 70–75 séances selon le sous-ensemble). Métadonnées/secteurs parfois actuels, rattachements SEC imparfaits, couverture plus faible des disparues. `check_no_lookahead` ne voit pas toutes les fuites de la préparation. Filtres prix/liquidité sur bruts, cours suspects manquants, trois hypothèses de sortie de cote obligatoires dans ce cadre.
6. **Statistiques.** Les corrections couvrent des familles différentes, pas une correction universelle de tout le projet. Exemple : même rotation, même capital, p corrigée **0,080 contre SPY**, **0,858 contre le panier des mêmes titres**. Le second test isole la sélection. L'alpha doit retirer la rémunération du cash ; les nombreux événements et fenêtres recoupées ne sont pas indépendants.
7. **Formulations anciennes à rectifier.** Le registre résume trop largement « aucune stratégie ne bat son buy and hold » : H04 dépasse un repère large ; certaines règles gagnent en développement ; le ciblage de volatilité gagne 108 USD en validation. La formulation soutenue est **aucune supériorité robuste validée**. Certains anciens rapports disent encore « validation jamais ouverte » : lire la chronologie ci-dessus.
8. **Modèles et comptabilité.** Préentraînement postérieur à l'événement = risque de mémorisation, explicite pour KiT, non résolu pour Jev ; demander d'ignorer le futur ne suffit pas. FinBERT a une provenance plus documentée et ne doit pas être assimilé automatiquement à KiT. Fiscalité et EUR/USD non simulés ; les USD ne sont pas des euros. Aucun bid/ask historique ne garantit les exécutions.

FinBERT a aussi été évalué comme **lecteur de titres**, sans test de portefeuille : AUC d'environ 0,72 sur beat/miss, contre 0,81 par mots ; 0,94 contre 0,96 sur relèvement/abaissement ; 0,98 contre 0,996 sur guidance. Ces étiquettes sont lexicales : cela ne mesure pas une prévision des rendements. Le tri et la vérification des BPA laissent passer des erreurs ; un contrôle par extraits 8-K ne certifie ni le consensus ni l'heure. [Tri des news](../lab_2026-11/TRI_NEWS.md), [nettoyage](../lab_2026-11/NETTOYAGE_DONNEES.md), [cadre du moteur](../lab_2026-11/CADRE_EXPERIENCES.md).

## 7. Pistes ouvertes : proposées, pas résultats acquis

Le [registre canonique](../lab_2026-11/registre_hypotheses.csv) contient **20 hypothèses : 13 en échec, 5 proposées, 2 avec protocole figé**. Le registre a été créé après les premières études : il documente leur historique, sans leur conférer une préinscription rétrospective.

| Piste | État réel |
|---|---|
| H14 : protéger une position après mauvaise dépêche | Proposée, issue des résultats H10 ; vendre après 5 min puis racheter à la clôture de la séance suivante. Ni gain réel ni causalité établis. |
| H15 / H16 : continuation / rebond après choc sur SPY, QQQ, DIA | **Protocoles figés**, mesures de fréquence des chocs déjà vues, mais aucun rendement de stratégie retrouvé. Six variantes par hypothèse, délai d'une minute après connaissance du choc, conception 2018–2021 puis test 2022–2024 prévu. Code/audit avant lancement encore à faire. [Protocole](../lab_2026-11/PROTOCOLE_CHOCS_INDICES.md). |
| H17 : petit modèle hybride | Proposé : prix, fondamentaux causaux, news, analystes, surprises. **Attention : le plan mentionne 2023–2024 en validation alors que l'idée est inspirée de résultats vus sur 2018–2024. Cette confirmation serait invalide ; à recadrer.** Le contrôle textuel du registre passe malgré cela. |
| H18 : grand modèle affiné ou entraîné de zéro | Proposé ; les modèles de fondation précédents étaient figés, donc ce travail n'a pas été fait. Pas de justification acquise d'un gain avec plus de paramètres. |
| H19 : motifs prix/volume sur les 30–60 dernières minutes | Proposé, aucun entraînement/test retrouvé. |
| H20 : vendre à découvert les mauvaises nouvelles | Proposé ; coût/disponibilité de l'emprunt et exécution à établir, extension du cadre principal sans vente à découvert. |
| IA lisant le communiqué complet | **Demandée par l'utilisateur, non implémentée, non testée, pas encore d'identifiant propre au registre.** PDF/HTML/texte → extraction sourcée des chiffres, guidance et contexte → petit classifieur de probabilité de baisse ; comparer chiffres seuls/titre/document complet. Horizon, délai, calibration et validation à définir. [Note existante](../lab_2026-11/PISTE_IA_COMMUNIQUES_RESULTATS.md). |

Autre idée déjà évoquée après H08 : retirer le décile le moins bien classé d'un portefeuille large avec peu de rotation. Non testée, née des résultats vus. La mention d'une piste dans ce dossier ne lance aucune expérience.

## 8. Travail demandé à Claude maintenant

**Réfléchir à partir de ce contexte, avant de coder ou tester.** Ne pas consacrer la session à relire tout le projet. Ouvrir une source précise seulement si une incertitude change la décision ; nommer alors cette incertitude.

1. Diagnostiquer séparément absence de signal observé, signal trop tôt pour être acheté, mauvais objectif d'apprentissage, frais/rotation, comparaison inadéquate et données insuffisantes. Distinguer constats locaux et hypothèses explicatives.
2. Proposer **au plus trois directions réellement différentes**, y compris une reformulation scientifique du projet si elle paraît plus défendable. Dire laquelle prioriser et lesquelles arrêter. Ne pas présenter une simple variation d'une méthode testée comme une idée neuve.
3. Pour chaque direction : mécanisme attendu, information nouvelle par rapport aux essais précédents, données nécessaires/déjà présentes, lien avec les réseaux sociaux, coût de réalisation, baseline pertinente, délai d'exécution et critère d'abandon.
4. Pour la direction retenue, décrire l'expérience minimale qui pourrait la réfuter : cible/horizon, comparaison équitable, découpage temporel honnête, coûts, critères de succès figés et confirmation prospective. Ne pas inventer un historique encore vierge.
5. Examiner explicitement la lecture des **communiqués complets** : apporte-t-elle une information absente des titres et encore exploitable après lecture ? Séparer performance d'extraction, probabilité calibrée de baisse et valeur économique. Un modèle de langage plus intelligent ne garantit aucun avantage de marché.

Les nouvelles hypothèses devront ensuite être inscrites avant calcul, avec leur provenance et leur lien aux résultats déjà vus ; protocole et code audités avant lancement selon les règles existantes. **Pour cette session : aucune nouvelle simulation, aucun appel payant, aucune lecture de holdout.**

La [page Anthropic transmise par l'utilisateur](https://www.anthropic.com/claude-fable-and-mythos-5-2), consultée le 09/11/2026, décrit des progrès en recherche/analyse et des retours d'acteurs quantitatifs. En déduire une rentabilité boursière pour notre protocole ne serait pas justifié : le rôle attendu ici est l'aide à la conception de recherche.
