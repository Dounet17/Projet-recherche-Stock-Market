# Protocole : portage de nuit (H21, H22, H23)

**Figé le 10/11/2026, avant tout calcul de rendement de stratégie.** Rédigé par Claude ; gel et lancement demandés par DavidTom le 10/11/2026 (« commit et passe en protocole_fige, puis lance »). **Écart à la règle 4 du registre : le code n'a pas été relu par Codex avant le lancement.** Il a été relu par son auteur et testé sur données inventées ; une relecture indépendante reste à faire après coup, et toute correction sera publiée avec les résultats avant et après. Toute modification après ce commit doit être datée ici et dite « changement de règle » si elle en est un.

## Vocabulaire

- **Nuit** d'une séance : de la clôture de la séance précédente à l'ouverture de cette séance. **Jour** : de l'ouverture à la clôture. Le rendement d'une action sur une séance est le produit des deux.
- **Enchère d'ouverture, enchère de clôture** : à 9 h 30 et à 16 h (heure de New York), la bourse rassemble tous les ordres en attente et fixe un prix unique. Un ordre « au marché à l'enchère » obtient ce prix, sans écart entre prix d'achat et de vente.
- **Portage de nuit** : acheter à l'enchère de clôture, revendre à l'enchère d'ouverture suivante, rester en liquidités pendant la séance.
- **Point de base (pb)** : 0,01 %.
- **Panier** : liste d'actions choisie une fois par mois. **Quintile** : un cinquième des actions classées par un score.
- **Panier conservé** : le buy and hold des mêmes actions, la référence qui isole l'effet du moment de détention.
- **Placebo** : ici, détenir le même panier seulement le jour. Si la nuit rapporte, le jour doit perdre.

## Question

Détenir des actions seulement la nuit rapporte-t-il plus que les conserver, après frais ? Pour quelles actions ?

C'est l'hypothèse de l'équipe (« agir avant la masse des humains ») prise à l'envers : les particuliers passent leurs ordres le soir et le matin, exécutés à l'ouverture. Il faudrait donc être acheteur la veille et vendeur à l'ouverture.

## Ce qui a déjà été vu

Ces hypothèses sont nées de résultats connus. **2016-2024 ne peut donc servir que de conception, jamais de preuve.**

1. **Notre témoin de H01.** `intraday_always_long` (TSLA détenue de 9 h 45 à 15 h 45, jamais la nuit) finit à 4 357 USD sans frais sur 2022-2024, contre 10 550 pour TSLA conservée. Le reste du temps a donc rapporté environ ×2,42 (division de deux lignes du journal, approximative).
2. **Elm Wealth, « Night Shift », mars 2025**, sur cinq ans, sans frais : TSLA ×0,59 le jour, ×10,08 la nuit, ×5,91 conservée ; SPY ×1,25, ×1,66, ×2,07 ; NVDA ×1,98, ×9,18, ×18,14. Liste de 23 titres choisie après coup. L'effet est donc absent sur NVDA et faible sur l'indice.
3. **Lou, Polk et Skouras (2019)**, données 1993-2013 : les actions gagnantes la nuit sur un mois gagnent encore 3,47 % par mois la nuit (t = 16,6) et perdent 3,02 % le jour. Berkman et al. (2012) relient l'effet à l'attention des particuliers.
4. **Contrôle des prix du 09/11/2026, sans aucun rendement** (`night/auction_prices_qc.json`), sur 1 723 titres et 3,08 millions de séances :

| | Ouverture | Clôture |
|---|---:|---:|
| Barre quotidienne identique au prix d'enchère | 80,1 % | 99,5 % |
| Écart absolu moyen | 5,95 pb | 0,20 pb |
| Écart absolu au 90e centile | 15,1 pb | 0 pb |
| Biais moyen de la barre | +0,46 pb | 0,00 pb |

L'ouverture d'une barre est parfois une petite transaction d'une autre bourse, pas le prix de l'enchère. Le biais (jusqu'à +1,1 pb en 2020) est du même ordre que les coûts : **l'étude utilise les prix d'enchère**. La clôture diffère surtout pour les titres cotés sur Cboe et NYSE American.

5. **Sonde du compte Alpaca Paper du 09/11/2026.** Deux ordres d'achat d'une action à l'enchère de clôture (TSLA, QQQ) ont été acceptés, puis ont expiré sans exécution. Le simulateur ne reproduit pas les enchères (limite reconnue par Alpaca sur son forum). **Le compte Paper ne peut donc pas mesurer l'exécution** : le test en temps réel se juge sur les prix d'enchère officiels (voir plus bas).
6. **Essai à blanc du 10/11/2026**, sans rendement : paniers et effectifs de la section « Paniers ».

## Données figées

| Données | SHA-256 |
|---|---|
| `data/universe_clean/prices_dev.parquet` | `c5aedca65969b2867935fd2a6fe328f00462afd45a052f6383b3713cf3d5be15` |
| `data/universe_clean/securities_dev.parquet` | `d2f01bd582c3687e8f5c67e4721e0fe478edf85215979cd6bf14dd38129f3161` |
| `data/night/auction_prices.parquet` | `a2e0f3edd7930318478b162564796ca4bdb074e40b53a466f7515e226a0739c2` (amendement du 11/11/2026 ; au gel : `99be4121…7f88f3faf7d1b383` ; après le premier audit : `660e1d65…0e9b70cbff078ac`) |
| `data/news/news_scored.parquet` | `c0edb81e0d1750aed370f40267cb4c368fd8b3ee2f1528faab6107a12e357285` |
| `data/news/news_links.parquet` | `4d7fe4152650453164a641ee2ebb0f190319857578a0b5ca78e600fd3c80f161` |
| `data/calendar.parquet` | `87d0bbb94b61e3f5d48d45bf5065ba921f45c5506bf2b03ebf683bf80cc76f03` |
| `data/french/factors_data.parquet` | `d5d5175d471a9b430cafa471a7fc7333704fc70c2354919a597cd8c2b974b0fe` |

Le lanceur vérifie ces empreintes avant tout calcul. Les prix d'enchère viennent de l'historique des enchères d'Alpaca (`reports/download_auction_prices.py`) : pour chaque séance, la plus grosse impression marquée `O` (ouverture) et `6` (clôture). Chaque symbole est interrogé pour lui-même (`asof=-`), anciens symboles compris ; une séance est rattachée au titre si le prix d'enchère est à moins de 2 % de la barre (99,4 % des séances).

## Définitions

**Prix d'exécution.** Achat au prix de l'enchère de clôture, vente au prix de l'enchère d'ouverture suivante. Sans enchère rattachée, ou si le prix sort de [1/3, 3] fois la clôture brute, le prix de la barre le remplace (0,5 % des séances admissibles ; part publiée). Les prix sont ajustés des fractionnements et des dividendes par le facteur du jour (`adj_close / close`) : un dividende est donc acquis au détenteur de la nuit, comme en réalité.

**Rendements.** Nuit de t : ouverture de t / clôture de t − 1. Jour de t : clôture de t / ouverture de t. Les séances `suspect_print` sont manquantes (pas d'achat ce soir-là) ; un gain à travers un cours suspect est annulé, une perte gardée, comme dans le cadre existant.

**Vente impossible.** Sans ouverture valide, la vente se fait au premier prix valide suivant (clôture du jour, puis la suite). Si le titre ne cote plus jamais, l'achat reçoit le rendement de sortie du titre, sous les trois hypothèses du nettoyage (centrale, optimiste, pessimiste). Une faillite annoncée la nuit est donc subie en entier.

**Univers.** Actions ordinaires et ADR de `universe_clean` (`common`, `adr`, hors `too_short`). Admissible à une séance : cours brut d'au moins 5 USD et montant échangé médian sur 20 séances d'au moins 100 M USD. Médiane de 555 titres admissibles par mois.

**Paniers.** Formés à la **dernière séance de chaque mois**, avec les seules données de cette séance et des précédentes. Le panier du mois m s'achète aux clôtures des séances de m, de la première à la dernière : la liste est connue une séance entière avant le premier ordre, qui doit partir avant 15 h 50.

**Coûts**, par côté, sur le montant échangé :

| Scénario | Achat | Vente | Rôle |
|---|---:|---:|---|
| Plancher | 0 pb | 0,3 pb | Taxes réglementaires seules (commission nulle chez Alpaca, taxe SEC de 0,28 pb au plus en 2024-2025) |
| **Central** | **1 pb** | **1 pb** | **Verdict** |
| Sensibilités | 2 pb, 5 pb | 2 pb, 5 pb | 5 pb est le forfait des autres études du projet |

Le **coût d'équilibre** est publié : le coût par côté pour lequel le portefeuille de nuit finit au niveau du panier conservé.

## Les hypothèses et leurs variantes

| Id | Panier | Score connu à la formation |
|---|---|---|
| H21 | TSLA seule, toutes les nuits | aucun |
| H22a | Forte attention | moyenne des rangs de la volatilité (écart-type des rendements sur 60 séances, 40 au moins) et du nombre de news Benzinga retenues sur 20 séances |
| H22b | Forte volatilité | la volatilité seule |
| H23 | Nuits gagnantes | rendement de nuit cumulé sur 20 séances (15 au moins) |

Une news compte pour la première séance dont la clôture suit son heure `available_at` ; les commentaires de marché sont déjà écartés du tri ; liens `conflict` exclus. Les news commencent en 2018 : premier achat de H22a le 01/02/2018, de H22b le 01/04/2016, de H23 le 01/02/2016.

Pour chaque score : **quintile du haut** et **quintile du bas** des titres admissibles (112 à 117 titres en médiane), et **panier des 10 premiers** (à égalité, ordre alphabétique des identifiants).

Mesures de l'essai à blanc sur les paniers des 10 premiers : 192, 314 et 552 titres distincts ; 98,3 à 99,6 % des nuits au prix d'enchère ; enchère d'ouverture médiane de 1,4 à 4,6 M USD, et au moins 130 000 USD dans 99 % des cas, contre 1 000 USD par ligne ; aucun achat écarté par un cours suspect. Liste des paniers : `night/baskets_top10.csv`.

## Mesures sur 2016-2024 (conception)

**Test d'existence.** Série quotidienne : (nuit moins jour) moyen du quintile du haut, moins celui du quintile du bas. Moyenne contre 0, t de Newey-West à 5 retards, p bilatérale, Holm sur H22a, H22b et H23. Pour H21 : nuit moins jour de TSLA. Publiés aussi : nuit seule, jour seul, par moitié (jusqu'à fin 2019, puis 2020-2024) et par année.

**Portefeuille de 10 000 USD, du 02/01/2018 au 31/12/2024**, comme les autres études :

- **Nuit seule** : chaque soir, un dixième du capital par titre du panier ; une place sans prix reste en liquidités ; liquidités à 0 % pendant la séance. Fractions d'action permises, comme dans le reste du projet.
- **Panier conservé** : mêmes titres, parts égales à chaque changement de panier, puis les poids dérivent ; frais centraux sur les montants échangés.
- **Jour seul** (placebo), **nuit seule sur tout l'univers admissible** (isole le choix des titres), **SPY, QQQ et DIA** conservés et de nuit (références d'indice).
- Sharpe mesuré au-delà du taux sans risque de French.

**Règle de passage en validation, figée d'avance.** Une hypothèse ne consomme la validation que si les trois conditions sont réunies :

1. **Existence** : moyenne du test positive sur chacune des deux moitiés, et t d'au moins 2 sur l'ensemble.
2. **Seuil** : nuit moins jour du quintile du haut (de TSLA pour H21) d'au moins 4 pb par séance, soit deux fois l'aller-retour central.
3. **Bat le panier conservé** : capital de nuit, net au coût central, supérieur à celui du panier conservé sur 2018-2024.

Sinon l'hypothèse est en `echec` dès la conception. Tous les résultats sont publiés, y compris ceux des hypothèses écartées.

## Validation

**2025-2026, une seule fois**, pour les hypothèses passées. Décision de DavidTom du 09/11/2026, sans attendre l'avis du professeur ; à signaler dans l'article. Les données 2025-2026 (cours, enchères, news) sont préparées avec les mêmes scripts, sans réglage ; si une source ne peut pas l'être à l'identique, l'hypothèse concernée ne se valide qu'en temps réel. Mêmes règles, mêmes coûts, même code, relu avant lancement.

| Test d'existence (p de Holm < 0,05) | Capital de nuit > panier conservé | Statut |
|---|---|---|
| oui | oui | `reussie` |
| non | oui | `nulle` : gain non distingué du hasard |
| indifférent | non | `echec` |

**Puissance, dite d'avance.** Sur une action seule, l'écart-type quotidien de (nuit moins jour) est de l'ordre de 4 % : sur 458 séances, l'erreur de la moyenne est proche de 19 pb, autant que l'effet espéré. **H21 a donc peu de chances d'être significative, même si l'effet est réel** ; elle sert d'illustration. La confirmation statistique repose sur les tests en coupe (H22, H23), où le marché s'annule entre les deux quintiles.

**Temps réel, du gel au 29/01/2027.** Les paniers de chaque mois sont publiés et commités avant le premier achat du mois ; TSLA n'a pas de décision à prendre. Les rendements sont calculés ensuite avec les prix d'enchère officiels, comme dans l'étude. Environ 55 nuits : cela ne prouvera rien, cela peut seulement contredire ou non.

## Analyses secondaires, descriptives

1. Test d'existence avec les prix des barres au lieu des enchères, et capital de nuit aux prix des barres : mesure l'effet de l'erreur de prix.
2. Test d'existence sur les actions ordinaires seules, sans ADR (leur nuit contient la séance de leur marché d'origine).
3. Portefeuilles sous les hypothèses de sortie optimiste et pessimiste.
4. Résultats par année.

## Contrôles prévus d'avance

1. Le lanceur s'arrête si une hypothèse n'a pas le statut `protocole_fige`, si une empreinte diffère, ou si une date dépasse le 31/12/2024.
2. Tests sur données inventées (`tests/test_night_study.py`, 27 tests) : découpage nuit/jour, vente sans ouverture, disparition, panier formé le mois précédent, insensibilité aux données postérieures à la formation, frais des deux côtés, dérive et rééquilibrage du panier conservé, rattachement des enchères, chaîne complète du lanceur sur un marché inventé.
3. Relecture du code par Codex : **non faite avant le lancement**, sur décision de DavidTom du 10/11/2026. À faire après coup.

## Limites connues avant calcul

- **Exécution non vérifiée en réel.** Le prix d'enchère est celui qu'obtient un ordre au marché à l'enchère d'après les règles des bourses ; aucun ordre réel n'a été passé et le compte Paper ne le simule pas. L'enchère d'ouverture est grande devant nos ordres, mais ce n'est pas une preuve.
- **Ordres entiers.** Alpaca refuse les fractions d'action aux enchères : en réel, le capital ne serait pas investi en entier. Non simulé.
- **Règles de compte non simulées** : règlement des ventes le lendemain, compte sur marge de moins de 25 000 USD. Acheter le soir et vendre le lendemain n'est pas un aller-retour dans la journée, mais ce point reste à vérifier avant tout usage réel.
- **Coûts supposés**, même s'ils reposent sur des taxes connues ; pas de fiscalité, pas de change EUR/USD.
- **Métadonnées de 2026** pour le type de titre ; 0,5 % des séances admissibles au prix de la barre.
- **Risque des paniers.** Les titres choisis sont les plus agités du marché (GME, AMC, MARA, COIN...). Une suspension ou une faillite de nuit se subit en entier.
- **Période.** L'effet est documenté surtout pendant l'essor des particuliers de 2020-2021 ; rien ne garantit qu'il dure.

## Gel et exécution

1. Figé par ce commit, avec les empreintes des données ; statut `protocole_fige` pour H21, H22 et H23.
2. Pas de relecture du code par Codex avant le lancement (écart signalé en tête).
3. Lancement unique : `venv/bin/python reports/run_night_study.py`, résultats dans `night/summary.json`, rapport `RESULTATS_PORTAGE_NUIT.md`.
4. Validation 2025-2026 des hypothèses passées, une fois ; temps réel jusqu'au 29/01/2027.

## Décisions prises au gel

1. **Coût central de 1 pb par côté**, le forfait de 5 pb en sensibilité.
2. **Seuils d'admissibilité** : 5 USD et 100 M USD par jour.
3. **Paniers de 10 titres**, quintiles pour les tests.
4. **Deux définitions de l'attention** (H22a et H22b), une seule pour la persistance.
5. **Règle de passage** à trois conditions, verdict sur le capital au coût central.
6. **2025-2026 utilisée une fois** pour ces hypothèses, sans l'avis du professeur.

## Corrections après l'audit de Codex (11/11/2026)

L'audit `night/AUDIT_CODE_CODEX.md` a reproduit les trois capitaux publiés par un calcul indépendant, puis demandé des corrections avant toute validation. **Aucune règle de H21, H22 ou H23 ne change** : ni les scores, ni les paniers, ni les coûts, ni la règle de passage. Ce sont des corrections d'erreurs du moteur et des données. L'étude est relancée avec `--correction audit_codex` ; les chiffres d'origine restent dans `night/summary.json`, les nouveaux dans `night/summary_audit_codex.json`, et le rapport donne l'avant et l'après.

**Corrections d'erreurs.**

1. **Argent immobilisé jusqu'à la vente réelle (B1).** Le portefeuille de nuit est désormais un compte tenu séance par séance (`night_account`). Une position qui ne peut pas être vendue garde son argent : il ne finance aucun nouvel achat avant la vente. Avant, le gain d'une vente différée était crédité dès la séance suivant l'achat. Le panier conservé (`basket_account`) ne peut plus vendre un titre sans prix : il le garde, puis le vend à sa première clôture valide.
2. **Gain à travers un cours suspect (B2).** Un gain réalisé après avoir franchi une séance `suspect_print` est ramené à zéro au moment de la vente ; une perte est gardée. Avant, la neutralisation ne portait que sur les clôtures.
3. **Rattachement des enchères (I3).** Quand plusieurs symboles d'un titre passent le contrôle à 2 %, le plus proche de la barre l'emporte, et non plus le symbole actuel du titre. 286 séances de 7 titres étaient concernées (AXON, COR, DD, DOC, HR, NKLA, PSTG), dont 222 rattachements changés : un symbole porté autrefois par une autre société avait un prix voisin par hasard. Le fichier des enchères change donc d'empreinte. Effet sur les paniers : une ligne sur 1 070 pour H23 (mars 2018), aucune pour H22.
4. **Pire chute (M1).** Le capital de départ compte comme premier sommet.
5. **Part des nuits au prix d'enchère (M2).** Mesurée sur la clôture de la veille et l'ouverture du jour, les deux prix réellement utilisés.
6. **Frais du panier conservé (M3).** Financés exactement, au lieu d'une approximation au premier ordre.
7. **Sortie de cote.** Soldée à la séance suivante au rendement de sortie, sans frais de vente : aucun ordre n'est passé. Avant, les frais de vente étaient comptés.

**Précisions, sans changement de calcul.**

- **Coût d'équilibre contre le panier conservé** : coût par côté de la nuit pour lequel elle finit au niveau du panier conservé **facturé 1 pb**.
- **Convention de fenêtre (I2).** Les portefeuilles tournent depuis leur premier panier. Le capital de 10 000 USD est la composition des rendements datés dans la fenêtre : le premier achat mesuré est celui de la dernière clôture avant la fenêtre, et il n'y a ni frais d'entrée ni liquidation propres à la fenêtre. Pour TSLA conservée, des frais d'entrée de 1 pb changeraient 194 528 en 194 508 USD.
- **Cours suspects non causaux (I1).** 75 flags `suspect_print` d'actions dépendent du retournement du lendemain. Aucun n'a modifié un panier à sa formation, et aucun achat des paniers de 10 titres n'est écarté par un cours suspect. La limite reste : elle est publiée avec le nombre d'achats écartés.

**Ajouts descriptifs.** Test d'existence où la nuit va jusqu'à la vente réelle ou la sortie de cote quand l'ouverture manque ; nombre de séances-titres sans prix, donc hors du test.

**Reste à faire avant la validation.** La chaîne de validation n'existe pas encore (B3) : données 2025-2026 préparées avec les mêmes règles, cache des enchères séparé par période, verdict final, famille de Holm, traitement des cours suspects. Elle fera l'objet d'un complément figé et relu **avant** toute lecture de rendement de 2025-2026.

## Amendement de méthode du 11/11/2026 : décisions causales, deux mesures

Sources : la seconde relecture (`night/AUDIT_CODE_CODEX_2.md`, réserve B2) et le débat de méthode (`night/DEBAT_VALIDATION_ASTRA.md`). **C'est un changement de règle**, décidé avant toute lecture de 2025-2026, et non une simple correction.

**Le défaut.** Le nettoyage marque des séances `suspect_print`. Certaines marques dépendent du lendemain (hausse d'au moins 100 % effacée le jour suivant). La règle d'origine en faisait des séances manquantes : une information du lendemain pouvait donc supprimer un achat de la veille, ou retirer une observation du test. De plus, le chargeur rabaissait les prix après une séance marquée, ce qui pouvait fabriquer une perte.

**Règle remplacée.** « Les séances `suspect_print` sont manquantes (pas d'achat ce soir-là) ; un gain à travers un cours suspect est annulé, une perte gardée. »

**Nouvelle règle, en trois couches.**

1. **Décision.** Aucune marque du nettoyage ne supprime un ordre ni ne change un panier. Chaque soir, un ordre d'achat part pour chaque titre du panier ; il est exécuté si la clôture a un prix. Les scores et l'admissibilité se calculent sur les prix tels quels. Seule exception : un **ajustement douteux** (séance marquée dont le rendement brut et le rendement ajusté diffèrent de plus de 0,5) ; la nuit qui y mène est alors inconnue et sort du score. **Ce masque n'est pas entièrement causal** : la marque « écart inexpliqué » consulte les opérations sur titres jusqu'à 7 jours après la séance. Mesuré à blanc le 11/11/2026 : sans ce masque, les paniers de 10 titres de H23 diffèrent sur 46 séances-titres et son quintile du bas sur 42 ; son quintile du haut est identique. Limite publiée, à traiter dans le complément de validation.
2. **Prix d'exécution.** Prix de l'enchère rattachée, sinon de la barre, ajusté des seules opérations sur titres. Aucun prix n'est effacé ni rabaissé (`src/night_data.py`). Le garde-fou [1/3, 3] ne s'applique plus qu'à l'ouverture d'une barre : une enchère rattachée est une vraie transaction de grande taille. Contrôle : 15 ouvertures d'enchère sur 3,07 millions sortent de cet intervalle, aucune un jour admissible, et la barre donne le même prix (DWAC, LUNR : vrais mouvements).
3. **Mesure, faite deux fois.** *Prix tels quels* : mesure principale. *Mesure prudente* : une position qui touche une séance marquée (jour d'achat, jour de vente ou entre les deux) voit son gain ramené à zéro, sa perte gardée ; dans le test d'existence, les observations qui touchent une séance marquée sont retirées. Les titres achetés sont les mêmes dans les deux mesures ; les montants peuvent différer, car le capital de la mesure prudente dimensionne ses propres achats.

**Nuits à ajustement douteux.** Hors du test d'existence. Dans le compte, elles sont comptées et le capital est redonné en supposant qu'elles perdent tout. **Au-delà de 5 pour un panier, les données sont jugées insuffisantes** et l'hypothèse ne peut pas passer.

**Règle de passage.** Ses trois conditions ne changent pas, mais elles sont désormais exigées **sous les deux mesures** : existence avec les prix tels quels et avec la mesure prudente ; capital de nuit supérieur au panier conservé avec les prix tels quels, avec la mesure prudente et en supposant perdues les nuits à ajustement douteux. C'est plus strict qu'au gel. L'ancienne version ne peut pas sauver une hypothèse que la nouvelle écarte.

**Constaté à blanc, sans rendement de stratégie.** Sur 2016-2024, 7 séances admissibles portent une marque et 5 un ajustement douteux, sur plus d'un million. Aucun achat des paniers de 10 titres ne tombe un jour marqué, aucune de leurs nuits ne mène à un ajustement douteux. Trois lignes de panier changent : H22a en mai 2020, H22b en février et mars 2021, où AMC entre parce que sa hausse réelle de 301 % du 27/01/2021 n'est plus effacée. **Les paniers de H23 sont identiques.**

**Rattachement des enchères.** Entre symboles conformes, la clôture départage, puis l'ouverture ; parmi les lignes refusées, le symbole du titre reste prioritaire. Nouvelle empreinte du fichier ci-dessus.

L'étude est relancée avec `--correction causal` ; l'avant et l'après sont au rapport. La règle de passage est réappliquée à cette version : si H23 ne passe plus, la validation n'est pas consommée.

## Second amendement du 11/11/2026 : journal d'ordres causal

Source : la troisième relecture (`night/AUDIT_CODE_CODEX_3.md`), qui reproduit indépendamment l'écart de H23 (+5,6567 pb, t = 3,2196) et ses 1 070 lignes de paniers, mais montre que des informations tardives entrent encore dans des décisions. **Changement de règle**, décidé avant toute lecture de 2025-2026.

1. **Scores sans aucun diagnostic du nettoyage (B1).** Le masque d'ajustement douteux, en partie non causal, ne touche plus les scores ni la volatilité : ils lisent les prix tels quels. Les nuits à ajustement douteux ne sortent plus que des mesures (test d'existence et compte).
2. **Un seul journal d'ordres (B2).** Les ordres et leurs montants sont fixés par le compte aux prix tels quels. La mesure prudente et la mesure « nuits douteuses perdues » s'appliquent à ce même journal : elles retirent du capital, respectivement, le gain réalisé d'un lot qui touche une séance d'alerte et la totalité du produit d'un lot détenu pendant une nuit à ajustement douteux. Elles ne dimensionnent plus aucun achat.
3. **Budget fixé avant 15 h 50 (I6).** Le budget du soir comprend les liquidités après les ventes du matin et les sorties de cote, plus les positions encore détenues à leur prix d'achat. Une position vendue à la clôture faute d'ouverture rapporte son produit après les achats du soir. Un titre encore détenu n'est pas racheté.
4. **Sortie de cote en mesure prudente (I3).** Son gain est retiré comme celui d'une vente.
5. **Nuits douteuses rattachées aux lots réellement détenus (I2)**, non plus aux paniers demandés.
6. **Seuil de 4 pb exigé sous les deux mesures (I1).**
7. **Précisions sans changement de calcul.** La médiane du montant échangé « sur 20 séances » demande au moins 10 séances (I4 ; la lecture stricte de 20 donnerait +5,56 pb, t = 3,14, selon l'audit). Le filtre `too_short`, le type de titre et les sorties de cote restent des métadonnées lues sur toute la période (I5) : limite publiée, à traiter dans le complément de validation.

L'étude est relancée avec `--correction causal2`. La règle de passage est réappliquée à cette version ; l'ancienne ne peut pas sauver une hypothèse que la nouvelle écarte.

## Troisième amendement du 11/11/2026 : opérations sur titres et dividendes exceptionnels

Source : la quatrième relecture (`night/AUDIT_CODE_CODEX_4.md`) : B4 et B5 corrigés (montants fixés sur les ordres envoyés, mesures prudentes en niveaux de capital, une valeur non finie fait échouer le verdict), et cas KDP (I7). **Changement de règle**, décidé avant toute lecture de 2025-2026. Le débat prévu avec Astra n'a pas pu avoir lieu (quota Codex épuisé) : la règle ci-dessous est celle de Claude, à soumettre à la prochaine relecture.

**Le problème.** Le facteur d'ajustement du fournisseur donne, la nuit d'un dividende D, P1 / (P0 − D) − 1 au lieu du rendement de l'actionnaire (P1 + D) / P0 − 1. L'écart est négligeable pour un dividende courant, énorme pour un dividende exceptionnel : KDP en juillet 2018 affiche +2,96 % au lieu de +0,48 %, ce qui le fait entrer dans le panier H23 d'août 2018. Le fichier des opérations Alpaca ne contient **aucun dividende en numéraire** (fractionnements, fusions, scissions seulement) : on ne peut donc pas recalculer le rendement économique ni distinguer un dividende d'un fractionnement non documenté.

**Règle.** Une **nuit d'opération** est une nuit où le facteur d'ajustement (`adj_close / close`) varie de plus de 2 % par rapport à la séance échangée précédente. Le rapport entre deux facteurs voisins ne dépend pas des opérations ultérieures, et la date d'effet d'une opération est annoncée d'avance : l'information est disponible à la formation du panier.

1. **Scores** : les nuits d'opération sortent du score H23 et de la volatilité de H22, comme une observation manquante.
2. **Mesure principale** : inchangée, convention du fournisseur.
3. **Mesure prudente** : une nuit d'opération compte comme une alerte (gain retiré pour un lot détenu, observation retirée du test prudent). La règle de passage, exigée sous les deux mesures, couvre donc le biais.

Sur 2016-2024, 468 nuits admissibles dépassent 2 % de variation du facteur, dont 108 plus de 25 % (surtout des fractionnements). L'étude est relancée avec `--correction causal3`.


**Résultat de cet amendement** (`night/summary_causal3.json`, détail dans `RESULTATS_PORTAGE_NUIT.md`) : verdicts inchangés, H23 de nuit 26 341, panier conservé 22 880, coût d'équilibre 1,40 pb.

## Quatrième amendement du 13/11/2026 : dividendes documentés

Source : le troisième tour du débat avec Astra (`night/DEBAT_VALIDATION_ASTRA.md`, 13/11/2026), qui recommande de corriger la mesure économique avec des distributions documentées plutôt que de garder une erreur connue dans le capital. **Correction d'un constat faux du troisième amendement** : le fichier des opérations ne contient aucun dividende en numéraire parce que son téléchargeur (`download_universe_gaps.py`) ne les demandait pas, pas parce qu'Alpaca n'en fournit pas. Décidé avant toute lecture de 2025-2026 et avant tout calcul de rendement de cette version ; les paniers seuls ont été comparés (essai à blanc).

**Données.** `data/universe/cash_dividends_dev.parquet` (`reports/download_cash_dividends.py`) : 281 068 dividendes en numéraire d'Alpaca, détachement du 01/01/2016 au 31/12/2024, fichier séparé (celui des opérations, épinglé par l'étude P/E, n'est pas réécrit). Le champ `special` n'est pas fiable (faux pour les 103,75 USD de DPS / KDP) et n'est pas utilisé.

**Constats, sans rendement de stratégie.** Le facteur du fournisseur traite un dividende D comme un détachement rétroactif : le rapport des facteurs de part et d'autre du détachement vaut 1 / (1 − D / clôture de la veille), à 0,1 % près pour 99 % des 71 092 nuits à dividende documenté sans opération de quantité. Sur les 8 972 nuits (tous titres retenus) où le facteur varie de plus de 2 %, 6 582 sont des dividendes documentés et confirmés, 1 976 des opérations de quantité documentées (fractionnements, distributions d'actions, scissions, fusions), 57 les deux, 319 rien de documenté.

**Règle.** Une nuit est **à dividende documenté** quand, à la date de détachement :
- un dividende en numéraire d'Alpaca porte sur un symbole du titre : son symbole ou un alias qui ne désigne aucun autre titre (le dividende de KDP est publié sous DPS) ; une date où le titre reçoit des dividendes sous deux symboles reste non résolue ;
- aucune opération de quantité documentée ne tombe ce jour-là (un changement de nom ne compte pas) ;
- le rapport des facteurs confirme le montant à 0,5 % près, ce qui empêche un rattachement erroné d'inventer un dividende.

Pour ces nuits seulement :
1. le saut est retiré du facteur : les prix d'exécution gardent cette nuit-là leur rapport brut, et D, exprimé dans les unités des prix, est versé au détenteur de la clôture précédente. Le rendement de nuit devient (P1 + D) / P0 − 1, prix d'enchère bruts, D documenté et non déduit du facteur ;
2. **une seule définition du score** : le score H23 et la volatilité de H22 utilisent ce rendement de l'actionnaire ; le montant et la date de détachement sont annoncés avant la formation mensuelle ;
3. **même comptabilité partout** : compte de nuit, panier conservé (le rendement de clôture à clôture traverse aussi le détachement), quintiles et test d'existence, mesure aux prix des barres ;
4. ces nuits ne sont plus des nuits d'opération : la mesure prudente ne les traite plus comme des alertes.

Les autres nuits où le facteur varie encore de plus de 2 % restent des **opérations non résolues**, traitées comme au troisième amendement (hors des scores, alertes en mesure prudente) : 148 nuits admissibles au lieu de 468. Les opérations de quantité ne sont pas recalculées : le facteur du fournisseur les traite correctement quand elles ne sont que des changements de quantité, mais aucune vérification de leur montant n'est faite ici.

**Convention de trésorerie.** Le dividende est encaissé, sans frais, avec le produit de la vente du lot (en pratique l'ouverture de la séance de détachement) ; dans le panier conservé, il est réinvesti le jour même. Le paiement réel arrive plus tard (date de paiement connue pour 63 % des lignes) : cette avance de trésorerie est ignorée, ce qui avantage légèrement les deux portefeuilles.

**Lancement.** Une seule relance, `--correction dividendes`, après relecture du code par Sol (règle 4), qui portera aussi sur les commits `dc3d678` et `973304b`. La règle de passage s'applique telle quelle : si H23 ne passe plus, c'est le résultat, et la règle n'est pas retouchée. L'essai à blanc change 4 lignes des paniers H23 sur 1 070 (ZIM, FANG et PBR entrent, WMB, EPAM, BEKE et LVS sortent ; GEN entre) et 1 de H22b.

**Pour la validation 2025-2026** : le même téléchargement de dividendes devra être fait, dans le cache séparé de la validation, avec les mêmes règles.

### Corrections après la cinquième relecture (13/11/2026)

Source : `night/AUDIT_CODE_CODEX_5.md` (Sol), qui déconseillait la relance en l'état. Aucune ne change un score, un panier ni un montant d'ordre ; l'essai à blanc donne les mêmes paniers.

- **B6** : un dividende confirmé gardait le diagnostic d'ajustement douteux (et l'alerte du nettoyage qui en venait) : KDP sortait encore des tests de H22b et H23 (quintile du bas). Les diagnostics sont désormais établis après résolution : à la nuit d'un dividende documenté, l'ajustement douteux est levé, et l'alerte ne reste que si la règle des cours aberrants du nettoyage (hausse de 100 % effacée, +300 %, −90 %) la donne d'elle-même. Sur 2016-2024 : plus aucune nuit résolue n'est douteuse, 2 gardent une alerte de cours aberrant.
- **I8** : une opération non résolue porte sur la nuit qui mène à la séance ; elle ne marque plus, en mesure prudente, un lot acheté à la clôture de cette séance. Seuls les lots détenus pendant cette nuit sont concernés, comme dans le test prudent. Les alertes de séance gardent leur règle (achat, vente ou entre les deux).
- **I9** : la sensibilité aux ventes différées compte tous les dividendes acquis jusqu'à la vente effective, ou jusqu'à la sortie de cote.
- **M1, convention explicite** : dans le panier conservé, le dividende est réinvesti dans le titre sans frais d'achat (écart d'environ 0,10 USD pour 10 000 USD par dividende de 10 % au coût central, en faveur du panier).
- **M2** : les fichiers d'opérations et de dividendes ne sont lus que jusqu'à la dernière séance des prix, filtrés avant conversion.
- **Compteurs** : Sol retrouve 148 nuits d'opération admissibles non résolues, mais 6 550 sauts résolus sur 8 972 (et non 6 582) avec le rattachement final ; les comptes 71 092 et 6 582 de ce quatrième amendement viennent d'un contrôle préalable au périmètre un peu différent.
