# Contexte pour Claude — 9 novembre 2026

**Ce fichier suffit pour commencer la réflexion.** Synthèse des rapports, résultats CSV/JSON, protocoles et définitions des stratégies au commit `68fca68`, branche `etude-news`. Audit documentaire et contrôles des sorties enregistrées : aucun nouveau backtest ni accès supplémentaire à la validation. [Audit détaillé avec sources](AUDIT_METHODES.md) et [inventaire](INVENTAIRE_ESSAIS.csv) facultatifs ; `vault/` reprend les mêmes documents.

## Le problème à résoudre

Projet de master ASI en binôme, article scientifique et présentation, échéance envisagée février 2027 à confirmer. Comparer **heuristiques, apprentissage automatique et hybrides** à un placement passif, avec un **lien aux réseaux sociaux** exigé par le professeur. Les étudiants débutent en finance. Budget de l'énoncé : 10 000 € ; simulations en **USD**, sans fiscalité ni change.

Cette partie a commencé par **Musk/Tesla**, puis s'est élargie aux ETF/actions américaines. Trump/Dow Jones relève du camarade : aucun résultat de stratégie Trump retrouvé. Une ancienne référence passive `^DJI` existe sur `main`, sans sortie chiffrée archivée identifiée.

L'équipe espère intervenir après les robots rapides et avant les humains. **Qui négocie et l'existence de cette fenêtre n'ont pas été mesurés.** L'utilisateur veut choisir une meilleure direction après de nombreux résultats décevants.

**Aucune supériorité robuste validée.** Certaines règles gagnent en développement, certains écarts entre événements existent, certaines règles réduisent le risque. Comprendre un texte, expliquer une réaction déjà passée et prévoir un rendement encore négociable sont des objectifs distincts.

## Méthodes effectivement essayées

Capitaux issus de 10 000 USD, nets des frais prévus, sur **2018–2024 sauf précision**. SPY : **24 531 USD** dans le cadre quotidien principal. Univers et exécutions différents entre études : les capitaux seuls ne suffisent pas à comparer.

| Étude | Méthode | Résultat essentiel |
|---|---|---|
| Exploration | FinBERT/Jev sur 2 894 posts ; 546 événements, horizons 1/5/15/60 min et pertinence | Accord 54,6 %. Jev `impact` corrélé à +1 min (0,1275), mais depuis **avant** le post. Après minute du post/ouverture suivante : p corrigées 0,265/0,153. Aucun portefeuille démontré. |
| H01 | Logistique intraday, prix seuls / + activité Musk / FinBERT / Jev | Test 2022–2024 : 18 000 décisions, horizon 15 min, délai 60 s, réentraînement annuel. À 5 pb/côté : **1 755 / 1 560 / 1 656 / 1 810**, contre TSLA conservée **10 540**. Les modèles prix/FinBERT/Jev perdent aussi sans frais. Achat après Jev « up » à 1/5/15/60 min : tous perdants nets. |
| H02 | TimesFM-3, Chronos-2-Synth, Chronos-2, Kronos-small **figés** | 14 variantes, dont 2 contrôles sociaux nuls, mêmes décisions : direction correcte **48,42–50,31 %**, toujours hausse 50,46 %. Aucun gain net à 5 pb, même avec abstention sous +0,10 % prévu. **KiT** : pilote séparé, 24/36 contre toujours hausse 21/36 ; préentraînement jusqu'à fin 2025 incluant TSLA, donc contamination possible. |
| H03 | Laboratoire quotidien : 244 lignes d'essai ; quatre règles figées en validation | Résultats historiques parfois élevés ; aucun succès selon les critères prévus sur 2025–2026, voir plus bas. |
| H04 | Momentum 252 séances, top 50, mensuel | **18 160**, pire chute −59,9 %. Sous SPY et témoin liquide mensuel **19 982**, mais au-dessus du passif large initial **16 356** (univers proche, pas identique). Pas de supériorité robuste établie. |
| H05 | Top 50 P/E bas parmi 1 000 actions liquides, P/E ≥ 3 et bénéfice positif | **14 372** ; **EPS ensuite reconnu non causal**, résultat impropre à une conclusion causale. Non relancé. |
| H06 | Moyenne 200 quotidienne, chaque action contre elle-même, cohortes/horizons multiples | Cohorte janvier 2018 : **12 487 contre 16 490** sur 2 908 titres. Pire chute −15,4 % contre −36,6 %, exposition 51 % contre 87 %. Protection, sans avantage de rendement établi. |
| H07 | Bollinger 20/2 ; RSI 2 avec tendance 200 | **9 660 / 9 685 contre 16 490** ; exposition 20 % / 9 %. Ancien alpha positif avec cash rémunéré : intérêts du cash mal retirés, corrigé. |
| H08 | Gradient boosting de classement, 13 variables prix/liquidité, top 50 mensuel | **9 670**, **12 110 sans frais** ; rotation 20,9 fois/an. Corrélation de rang 0,034, résidu 0,006 après faible volatilité/liquidité (t = 0,86). Repère surtout les mauvais titres. Une seule architecture, sans réglage. |
| H09 | Résultats en quotidien : variation du BPA contre même trimestre précédent ; 40 comparaisons, horizons 1/5/20/60 séances | Réaction surtout avant entrée ; effet résiduel le plus net avec BPA connu **après coup**. Pas d'achat robuste démontré. Ni consensus antérieur vérifié ni IA lisant le document complet. |
| H10 | Dépêches de résultats minute, écart à l'estimation **citée**, 15 459 publications positives/négatives | Positifs moins négatifs ouverture→clôture : **+0,52 point**, Holm 0,002, porté surtout par les négatifs. Acheter les positifs : **−0,31 point net contre SPY** ; portefeuille **43 contre 24 372**. 93 % de l'écart final déjà présent à l'ouverture ; placebo veille non nul. Corrections après premiers résultats publiées. |
| H11 | Notes d'analystes : relèvements/abaissements à 20 séances ; objectifs de cours, 5/60 séances en secondaire | Écart +0,31 point, Holm 0,35. Achat des relèvements : **15 013**, contre passif large 16 356 et SPY 24 531. Rotation 32 fois/an ; placebo à −60 séances déjà positif. Dépêches, pas notes originales. |
| H12 | E1 : croissance EPS, top 100 trimestriel, EPS causal | **16 961 contre 19 249** pour le témoin éligible ; Holm 1. Frais peu déterminants. |
| H13 | E2 : croissance EPS + P/E bas sectoriel, même cadre causal | **16 805 contre 19 248**, Holm 1. E1/E2 relues quatre fois avant lancement pour réparer causalité/unités de l'EPS. |

**Détail des 244 essais :**

- **199 prix** : 14 règles × 10 actifs, 2 modèles × 10, 15 allocations, 24 robustesses. Actifs : TSLA, NVDA, AAPL, MSFT, AMZN, GOOGL, META, SPY, QQQ, IWM. Règles : moyennes 200 quotidienne/mensuelle et 100 ; croisement 50/200 ; momentum 252/126 ; Donchian 100/50 ; Bollinger ; RSI 2 ; volatilité cible 30 % ; tendance + cible ; régime de volatilité ; stop −25 % ; filtre QQQ 200. Modèles : logistique/boosting de direction à 5 séances, réentraînement annuel.
- Allocations déjà testées : dual momentum SPY/EFA/IEF ; tendance sur 5/9 classes d'actifs ; top 3 secteurs avec/sans tendance ; top 3 multi-actifs ; inverse volatilité ; QQQ→IEF/GLD, SPY→IEF selon tendance ; panier égal des 7 grandes valeurs ; leurs top 3 avec/sans tendance, top 1, top 3 corrigé de volatilité. Robustesses : top 2/3/4 × momentum 63/126/252 ; retrait successif des 7 valeurs ; filtre TSLA par SPY/QQQ à 100/150/200/250 séances.
- **45 sociaux = 15 règles/contrôles × 3 scénarios** (5 pb, 10 pb, cash BIL à 5 pb). Acheter après résultat positif 20 séances ; éviter négatif 10 ; éviter tout résultat 3 ; acheter avant date trimestrielle approximative 10 jours ; éviter ±3 jours autour ; éviter pics Musk, pics hors Tesla, FinBERT Musk négatif, Jev négatif, volume news élevé, FinBERT news négatif ; tendance + Musk/news ; contrôles tendance seule et moitié TSLA/cash. Date approximative = dernier résultat connu + 91 jours. Le filtre « hors Tesla » ne s'active jamais : doublons du passif/de la tendance.

Contrôles/sensibilités existants : cash, passif, toujours investi sur les mêmes plages intraday, aléatoire, social nul, placebos de dates/signes, frais doublés, cash rémunéré, départs glissants. **Ne pas compter ces lignes comme autant de méthodes indépendantes.**

FinBERT a aussi été testé comme lecteur des titres Benzinga : AUC beat/miss **0,72 contre 0,81** par mots ; analystes 0,94 contre 0,96 ; guidance 0,98 contre 0,996. Contrôles lexicaux, pas prévision des rendements.

## Validation consommée et limites

**2016–2017** : préchauffage/apprentissage. **2018–2024** : développement largement exploré. **2025–2026 déjà ouvert**, 02/01/2025–30/10/2026, 458 séances :

| Règle | Développement : stratégie / référence | Validation : stratégie / référence |
|---|---:|---:|
| Rotation top 3 / panier égal | 196 415 / 95 603 | **10 050 / 13 274** |
| Filtre QQQ / TSLA | 320 181 / 203 541 | **8 527 / 10 070** |
| Volatilité cible / TSLA | 81 105 / 203 541 | **10 178 / 10 070** |
| Sortie news négatives / TSLA | 327 218 / 203 541 | **8 090 / 10 070** |

Toutes p de Holm **1**. La volatilité cible réduit les chutes, mais Sharpe inférieur et alpha négatif. Les périodes n'ont pas la même durée. Ne pas réajuster ces règles sur la validation connue ; aucun nouveau découpage ne rend les années explorées vierges. **Aucun test prospectif terminé retrouvé ; confirmation à organiser après gel.**

Réserves indispensables :

- 5 pb = 0,05 % par côté. Grand univers : 5/15/40/100 pb selon liquidité, hypothèses non mesurées. Quotidien : décision clôture, exécution ouverture suivante. Comparer exposition, nuits, rotation et intérêts du cash. Pas de levier/short dans le cadre principal.
- `accepted` SEC original parfois faux : heures corrigées nécessaires. Barres datées par leur début ; tweets depuis identifiants. `available_at` news = borne prudente, pas première diffusion prouvée ; estimation citée ≠ consensus antérieur vérifié. Erreurs résiduelles de chiffres/émetteurs/versions.
- Ne pas réutiliser **`universe_data.eps_ttm`** : utiliser `pe_eps_study.causal_eps_matrix`, après `filed`, avec opérations sur actions documentées. La réparation d'E1/E2 ne répare pas H05.
- Nettoyage imparfait : quelques cours suspects filtrés avec connaissance du lendemain, métadonnées/secteurs parfois actuels, couverture moindre des disparues, pas de composition historique des indices. Le test anti-fuite ne certifie pas la préparation. Filtres prix/liquidité sur bruts, cours suspects manquants, trois hypothèses de sortie de cote.
- Corrections statistiques par familles différentes, pas globales au projet. Même rotation : p corrigée **0,080 contre SPY**, **0,858 contre le panier identique** ; le second test isole la sélection. Échec statistique ≠ preuve d'absence ; H10/H11 n'identifient pas un effet causal des dépêches.
- Préentraînement : risque explicite KiT, non résolu Jev ; FinBERT plus documenté. Un modèle récent peut mémoriser les conséquences d'anciens communiqués. Pas de bid/ask garantissant les exécutions, ni fiscalité/EUR-USD.

## Ce qui reste disponible et non testé

Ressources : `data/universe_clean/` (**18 745 titres, 20,9 M lignes, 8 119 actions utilisables dont 2 845 disparues**) ; **1 399 118** news Benzinga, **949 850** retenues/FinBERT, titres seuls sur toute la période ; SEC, heures 8-K et communiqués `data/events/exhibits/` ; fenêtres minute de résultats ; minute SPY/QQQ/DIA dans `data/events/index_bars/` ; caches Musk/Tesla, couverture sociale annoncée jusqu'au 08/05/2025. Couverture des documents complets à auditer.

Moteurs et modèles locaux déjà opérationnels : quotidien, grand univers, intraday, études spécialisées. Ryzen 5800X3D, 32 Go RAM, AMD RX 6750 XT 12 Go ; `venv/` CPU et `.venv-forecast/` ROCm. Pas de budget nouveau API/cloud fixé.

Registre : **13 échecs, 5 propositions, 2 protocoles figés** ; créé après les premières études, sans les préinscrire rétrospectivement.

- **H14** : protéger une position après mauvaise nouvelle, proposée, issue de H10.
- **H15/H16** : continuation/rebond après choc minute sur SPY/QQQ/DIA, **protocoles figés, aucun rendement de stratégie retrouvé** ; fréquences des chocs déjà vues. Six variantes chacune ; code/audit avant lancement restant à faire. Découpage prévu 2018–2021 / 2022–2024, contexte historique connu à signaler.
- **H17** : petit hybride prix/EPS/news/analystes. Validation annoncée 2023–2024 alors qu'inspiré de résultats 2018–2024 : **confirmation invalide, à recadrer**, malgré contrôle textuel du registre passant.
- **H18/H19** : grand modèle affiné/de zéro ; réseau de motifs prix/volume des 30–60 dernières minutes. Proposés, non testés.
- **H20** : short mauvaises nouvelles ; emprunt/exécution à établir, hors cadre principal.
- **IA de lecture des communiqués complets**, demandée : **non implémentée, non testée, pas encore d'identifiant propre**. PDF/HTML/texte → extraction sourcée chiffres/guidance/contexte → petit classifieur de probabilité de baisse. Comparer chiffres seuls/titre/document complet ; cible, horizon, délai et calibration à fixer. Distincte de H09/H10 ; peut alimenter H17.
- Éviter le mauvais décile de H08 avec faible rotation : déjà évoqué, non testé, idée issue des résultats.

## Réponse attendue maintenant

**Réfléchir avant de coder ou tester.** Pas de lecture générale du dépôt : ouvrir une source précise seulement si une incertitude change la décision.

1. Diagnostiquer signal absent/trop tôt, cible d'apprentissage, portefeuille/coûts, référence et données. Séparer faits et explications possibles.
2. Proposer **au plus trois directions différentes**, éventuellement une reformulation scientifique du projet. En prioriser une et dire quoi arrêter. Pour chacune : mécanisme, information nouvelle, données présentes/manquantes, lien social, coût de réalisation, baseline, délai d'exécution et critère d'abandon.
3. Décrire l'expérience minimale réfutable de la priorité, critères figés, comparaison équitable et confirmation sur données nouvelles. Examiner explicitement l'apport du **communiqué complet** au-delà du titre, après délai de lecture. Distinguer extraction, probabilité calibrée et gain net.

Pour cette phase : **aucun backtest, appel payant ni lecture des dossiers `*holdout_*`**. Les nouvelles hypothèses devront ensuite être inscrites avant calcul, protocole et code audités selon les règles existantes.

La [présentation Anthropic de Fable 5.2](https://www.anthropic.com/claude-fable-and-mythos-5-2) décrit des progrès de recherche/analyse et des retours quantitatifs ; cela ne démontre pas une rentabilité sur notre problème. Le rôle attendu ici est la conception de recherche.
