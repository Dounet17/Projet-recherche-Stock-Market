# Portage de nuit : résultats de conception (H21, H22, H23)

Lancement unique du 10/11/2026, code du commit `c97563d`, protocole figé `PROTOCOLE_PORTAGE_NUIT.md`. Empreintes des données conformes. **Le code n'a pas été relu par Codex avant le lancement** (écart à la règle 4 du registre, décidé par DavidTom). Il l'a été après : `night/AUDIT_CODE_CODEX.md` reproduit les trois capitaux clés par un calcul indépendant et demande des corrections, faites le 11/11/2026. **Les chiffres de référence sont ceux de la version « dividendes documentés »** (dernière section) ; les tableaux du corps du rapport sont ceux du lancement d'origine, qui en diffèrent d'au plus 1,1 %. Résultats bruts : `night/summary.json` (origine) et `night/summary_audit_codex.json` (corrigé).

```bash
venv/bin/python tests/test_night_study.py                               # 52 tests
venv/bin/python reports/run_night_study.py --correction NOM            # nouvelle relance ; audit_codex, causal, causal2, causal3 et dividendes sont déjà pris
```

**Ces résultats portent sur 2016-2024, période de conception : ils ne prouvent rien.** Les hypothèses sont nées de résultats déjà vus.

## En bref

1. **Détenir TSLA seulement la nuit ne bat pas TSLA conservée (H21, échec)** : 77 328 USD contre 194 528. La nuit rapporte bien (+15,8 pb par nuit, t = 3,4), mais le jour n'a pas perdu sur 2018-2024. Le témoin de H01 reflétait surtout l'année 2022.
2. **Les paniers « forte attention » et « forte volatilité » échouent (H22)** : l'écart entre le haut et le bas du classement n'est pas distinguable de zéro (t = 0,6 et 1,4).
3. **La persistance des nuits gagnantes passe la règle de passage (H23)** : écart de +5,7 pb par séance (t = 3,25, p de Holm 0,004), positif chaque année de 2016 à 2024. Le portefeuille de nuit finit à **25 987 USD** après correction (25 706 au lancement), contre 21 430 pour le même panier conservé et 24 486 pour SPY.
4. **Cette marge est mince.** Elle disparaît au-delà de 1,55 pb de frais par côté, le Sharpe reste sous celui de SPY (0,57 contre 0,64), et l'écart quotidien avec le panier conservé n'est pas significatif (t = -0,2).
5. **Sur les indices, la nuit seule perd nettement** : SPY 14 035 USD contre 24 486 conservé.
6. **Les barres quotidiennes auraient trompé** : aux prix des barres, le portefeuille H23 afficherait 36 894 USD au lieu de 25 987.

Aucune supériorité robuste sur le buy and hold n'est donc établie. Il reste un écart statistiquement net sur la période de conception, conforme à un résultat déjà publié, dont la valeur pour un petit compte dépend entièrement des frais.

## Test d'existence : haut du classement moins bas, nuit moins jour

Points de base par séance ; t de Newey-West à 5 retards.

| | Écart | t | Jusqu'à fin 2019 | 2020-2024 | p de Holm | Nuit seule | Jour seul |
|---|---:|---:|---:|---:|---:|---:|---:|
| H22a, attention | +2,13 | 0,59 | +1,12 | +2,52 | 0,56 | +1,51 | -0,63 |
| H22b, volatilité | +4,90 | 1,35 | +6,00 | +4,07 | 0,35 | +2,82 | -2,09 |
| **H23, nuits gagnantes** | **+5,71** | **3,25** | +4,35 (t = 2,8) | +6,77 (t = 2,3) | **0,004** | +2,49 (t = 2,3) | -3,20 (t = -2,1) |

Pour H23, les titres gagnants la nuit gagnent ensuite plus la nuit et perdent plus le jour que les autres : c'est le « tir à la corde » de Lou, Polk et Skouras (2019), retrouvé sur des années postérieures à leur échantillon (1993-2013), mais cinq à six fois plus faible ici (quintiles de titres très liquides, contre des déciles de tout le marché chez eux).

Par année, H23 : +7,1 (2016), +7,0, +0,9, +2,6, +4,3, +12,4 (2021), +4,8, +6,3, +6,1 (2024). H22a et H22b changent de signe : fortement positifs en 2020-2021, négatifs en 2022-2023.

Analyses secondaires : avec les prix des barres, l'écart de H23 monte à +6,08 (t = 3,5) ; sur les actions ordinaires seules, +5,53 (t = 3,1). Sur tout l'univers admissible, nuit moins jour vaut +3,41 pb (t = 1,45).

## Portefeuilles de 10 000 USD, 2018-2024

Dix titres, coût central de 1 pb par côté. Sharpe au-delà du taux sans risque.

| | Nuit seule | Sharpe | Pire chute | Panier conservé | Sharpe | Pire chute | Jour seul (placebo) |
|---|---:|---:|---:|---:|---:|---:|---:|
| H22a, attention | 17 448 | 0,34 | -70 % | 9 108 | 0,18 | -85 % | 3 751 |
| H22b, volatilité | 7 270 | -0,04 | -84 % | 2 762 | -0,06 | -95 % | 2 416 |
| **H23, nuits gagnantes** | **25 706** | 0,57 | -45 % | 21 376 | 0,41 | -54 % | 5 059 |
| Tout l'univers admissible | 15 072 | 0,31 | -33 % | 19 747 | 0,45 | -39 % | 6 709 |
| **SPY** | 14 035 | 0,26 | -32 % | **24 486** | 0,64 | -34 % | 8 626 |
| QQQ | 15 805 | 0,35 | -31 % | 34 522 | 0,76 | -35 % | 10 799 |
| DIA | 12 576 | 0,13 | -30 % | 19 740 | 0,48 | -37 % | 7 761 |
| TSLA (H21) | 77 328 | 0,87 | -49 % | 194 528 | 0,95 | -74 % | 12 437 |

H22a et H22b « battent » leur panier conservé seulement parce que ce panier est désastreux : ce sont les titres les plus agités du marché, et les détenir en continu a ruiné le capital.

**Sensibilité de H23 aux frais :**

| Coût par côté | 0 à l'achat, 0,3 pb à la vente | 1 pb | 2 pb | 5 pb |
|---|---:|---:|---:|---:|
| Nuit seule | 34 618 | **25 706** | 18 111 | 6 334 |

Coût d'équilibre : **1,53 pb par côté** contre le panier conservé, 3,7 pb pour ne pas perdre d'argent. Sorties pessimistes : 22 758 contre 19 079 pour le panier. Aux prix des barres : 36 494.

TSLA seule : coût d'équilibre de 6,8 pb pour ne pas perdre ; nuit moins jour +10,2 pb (t = 1,5), dont +1,5 jusqu'à fin 2019 et +17,2 ensuite. Par année : -4,5 (2018), -20,8 (2019), +44,8 (2020), +11,4, +39,9 (2022), -23,0 (2023), +12,7.

## Verdicts de la règle de passage

| | Existence | Seuil de 4 pb | Bat le panier conservé | Suite |
|---|---|---|---|---|
| H21, TSLA | non (t = 1,5) | oui (10,2) | **non** | `echec` |
| H22a | non | oui (5,8) | oui | `echec` |
| H22b | non | oui (7,0) | oui | `echec` |
| **H23** | **oui** | oui (7,3) | oui | passe en validation |

## Lecture

- **La prime de nuit existe, mais elle ne suffit pas.** Sur SPY, QQQ, DIA et TSLA, la nuit rapporte en moyenne (t de 2,5 à 3,4). Le jour rapporte aussi un peu : ne garder que la nuit fait donc perdre le rendement du jour, plus les frais de deux ordres par séance.
- **Notre point de départ était un cas particulier.** Le témoin de H01 (2022-2024) reflétait surtout 2022. En 2019 et en 2023, TSLA a monté le jour.
- **L'attention mesurée par les news et la volatilité ne désigne pas les bons titres** de façon stable : l'effet de 2020-2021 s'inverse ensuite.
- **Le seul signal stable est le rendement de nuit passé du titre lui-même** (H23), comme dans la littérature.
- **Le résultat dépend du prix d'exécution.** Aux prix des barres, le capital final de H23 serait supérieur de 42 %, l'équivalent de 2 pb de rendement par nuit. Cet écart mêle ouvertures, clôtures et cas de repli : ce n'est pas une mesure du seul biais d'ouverture.

## Réserves

- Période de conception, idée née de résultats vus : seule une période non regardée peut confirmer.
- Code relu de façon indépendante seulement après le lancement ; corrections relancées le 11/11/2026.
- Coût de 1 pb supposé, non mesuré : aucun ordre réel, et le compte Alpaca Paper ne simule pas les enchères. Avec 2 pb, H23 passe sous son panier et sous SPY.
- Dix titres très volatils : pire chute de 45 %.
- Fractions d'action permises dans la simulation, refusées en réel aux enchères.
- Le capital de H23 dépasse celui de son panier, mais leur écart quotidien moyen n'est pas significatif (t = -0,2). Une volatilité plus faible, qui améliore la croissance composée, est compatible avec ces chiffres sans être démontrée.

## Suite prévue par le protocole

1. **Relecture des corrections et de la chaîne de validation avant de consommer 2025-2026.** Cette période a déjà été ouverte une fois pour H03 ; son usage ici, unique, est autorisé pour ces hypothèses.
2. Préparer 2025-2026 avec les mêmes scripts (nettoyage de l'univers, prix d'enchère), sans réglage.
3. Validation unique de H23 ; statut `reussie`, `nulle` ou `echec` selon le tableau du protocole.
4. Temps réel jusqu'au 29/01/2027 : paniers publiés avant chaque mois, jugés sur les prix d'enchère officiels.

**Puissance de la validation, dite d'avance.** L'écart de H23 vaut 5,7 pb par séance avec une erreur de 1,76 pb sur 2 244 séances. Sur les 458 séances de 2025-2026, l'erreur serait d'environ 3,9 pb : si l'effet réel est celui mesuré ici, le test a environ **une chance sur trois** d'être significatif à 5 %, et moins si l'effet réel est plus faible. Un résultat `nulle` ou `echec` en validation ne prouverait donc pas l'absence d'effet.

## Corrections du 11/11/2026 : avant et après

Corrections demandées par l'audit de Codex et décrites dans le protocole (section « Corrections après l'audit de Codex »). Aucune règle des hypothèses ne change. Deux causes expliquent l'écart sur H23 : le rattachement des enchères, revu sur les 286 séances de 7 titres où plusieurs symboles étaient conformes (222 rattachements changés), qui modifie une ligne de panier sur 1 070 (mars 2018), et la sortie de cote soldée sans frais de vente.

| 10 000 USD, 2018-2024, 1 pb par côté | Lancement | Après correction |
|---|---:|---:|
| H23, écart haut moins bas (pb par séance, t) | +5,707 (3,25) | +5,704 (3,24) |
| H23, p de Holm | 0,0035 | 0,0036 |
| H23, nuit seule | 25 706 | **25 987** |
| H23, panier conservé | 21 376 | 21 430 |
| H23, jour seul (placebo) | 5 059 | 5 018 |
| H23, nuit seule à 2 pb / à 5 pb | 18 111 / 6 334 | 18 311 / 6 406 |
| H23, coût d'équilibre contre le panier à 1 pb | 1,53 pb | 1,55 pb |
| H23, Sharpe nuit / panier | 0,568 / 0,410 | 0,574 / 0,411 |
| H23, sorties pessimistes, nuit / panier | 22 758 / 19 079 | 23 007 / 19 127 |
| H23, nuit seule aux prix des barres | 36 494 | 36 894 |
| H22a, nuit seule / panier conservé | 17 448 / 9 108 | 17 449 / 9 109 |
| H22b, nuit seule / panier conservé | 7 270 / 2 762 | 7 272 / 2 762 |
| Univers admissible, nuit seule / conservé | 15 072 / 19 747 | 15 067 / 19 746 |
| TSLA, nuit seule / conservée | 77 328 / 194 528 | 77 328 / 194 528 |
| SPY, QQQ, DIA | inchangés | inchangés |

**Les quatre verdicts sont inchangés** : H21, H22a et H22b en échec, H23 passe la règle de passage. Les pires chutes ne changent pas à trois décimales.

Deux mesures ajoutées par la correction, pour H23 : en comptant la nuit jusqu'à la vente réelle ou la sortie de cote quand l'ouverture manque, l'écart vaut +5,73 pb (t = 3,26) ; 484 séances-titres du quintile du haut et 362 du bas n'ont pas de prix et sortent du test principal, sur environ 250 000 chacune.

## Version causale du 11/11/2026 : avant et après

Amendement de méthode décrit au protocole (« décisions causales, deux mesures ») : aucune marque du nettoyage ne supprime plus un ordre, les prix ne sont plus rabaissés, la règle de passage est exigée avec les prix tels quels **et** avec la mesure prudente. Résultats : `night/summary_causal.json`, paniers `night/baskets_top10_causal.csv`.

| 10 000 USD, 2018-2024, 1 pb par côté | Corrigé (audit) | Causal |
|---|---:|---:|
| H23, écart haut moins bas (pb, t) | +5,70 (3,24) | **+5,66 (3,22)** |
| H23, même écart, mesure prudente | | +5,70 (3,24) |
| H23, p de Holm | 0,0036 | 0,0039 |
| H23, moitiés (jusqu'à 2019 / 2020-2024) | +4,31 / +6,80 | +4,32 / +6,70 |
| H23, nuit seule (prix tels quels = prudente) | 25 987 | **25 987** |
| H23, panier conservé | 21 430 | 21 430 |
| H23, nuits à ajustement douteux | | 0 |
| H22a, nuit seule / panier conservé | 17 449 / 9 109 | 17 404 / 9 209 |
| H22b, nuit seule / panier conservé | 7 272 / 2 762 | 7 535 / 2 754 |
| TSLA, SPY, QQQ, DIA | | inchangés |

**Verdicts inchangés** : H21, H22a, H22b en échec ; H23 passe sous les deux mesures. Les paniers de H23 sont identiques ; 3 séances-titres de son quintile du haut et 1 du bas touchent une séance marquée.

## Journal d'ordres causal (second amendement du 11/11/2026) : avant et après

Après la troisième relecture (`night/AUDIT_CODE_CODEX_3.md`) : scores sans aucun diagnostic du nettoyage, un seul journal d'ordres dont les montants sont fixés avant 15 h 50, mesures prudentes appliquées à ce journal sans dimensionner d'achat. Résultats : `night/summary_causal2.json`, paniers `night/baskets_top10_causal2.csv`.

| 10 000 USD, 2018-2024, 1 pb par côté | Causal | Journal causal |
|---|---:|---:|
| H23, écart haut moins bas (pb, t) | +5,66 (3,22) | **+5,68 (3,23)** |
| H23, même écart, mesure prudente | +5,70 (3,24) | +5,72 (3,26) |
| H23, p de Holm | 0,0039 | 0,0038 |
| H23, nuit seule (= prudente = nuits douteuses perdues) | 25 987 | **26 238** |
| H23, panier conservé | 21 430 | 21 568 |
| H23, nuit seule à 2 pb / 5 pb | 18 311 / 6 406 | 18 488 / 6 468 |
| H23, coût d'équilibre contre le panier à 1 pb | 1,55 pb | 1,56 pb |
| H23, sorties pessimistes, nuit / panier | | 23 229 / 19 250 |
| H22a, nuit seule / panier conservé | 17 404 / 9 209 | 17 404 / 9 209 |
| H22b, nuit seule / panier conservé | 7 535 / 2 754 | 7 518 / 2 696 |
| TSLA, SPY, QQQ, DIA, univers admissible | | inchangés |

**Verdicts inchangés** : H21, H22a, H22b en échec ; H23 passe sous les deux mesures. Retirer le masque des scores change les paniers de H23 (voir le fichier des paniers) ; aucun lot de ses paniers ne traverse une nuit à ajustement douteux.

## Opérations sur titres (troisième amendement du 11/11/2026) : avant et après

Après la quatrième relecture (`night/AUDIT_CODE_CODEX_4.md`) : montants fixés sur les ordres envoyés, mesures prudentes en niveaux de capital, et **nuits d'opération sur titres** (facteur d'ajustement qui varie de plus de 2 %, 467 nuits admissibles sur 2016-2024) retirées des scores et traitées comme des alertes en mesure prudente. Résultats : `night/summary_causal3.json`, paniers `night/baskets_top10_causal3.csv`.

| 10 000 USD, 2018-2024, 1 pb par côté | Journal causal | Opérations sur titres |
|---|---:|---:|
| H23, écart haut moins bas (pb, t) | +5,68 (3,23) | **+5,68 (3,24)** |
| H23, même écart, mesure prudente | +5,72 (3,26) | +5,73 (3,26) |
| H23, p de Holm | 0,0038 | 0,0037 |
| H23, nuit seule | 26 238 | **26 341** |
| H23, nuit seule, mesure prudente | 26 238 | 26 021 |
| H23, panier conservé | 21 568 | **22 880** |
| H23, nuit seule à 2 pb / 5 pb | 18 488 / 6 468 | 18 560 / 6 493 |
| H23, coût d'équilibre contre le panier à 1 pb | 1,56 pb | **1,40 pb** |
| H23, sorties pessimistes, nuit / panier | 23 229 / 19 250 | 23 320 / 20 420 |
| H22a, nuit seule / panier conservé | 17 404 / 9 209 | 17 046 / 8 633 |
| H22b, nuit seule / panier conservé | 7 518 / 2 696 | 7 293 / 2 679 |
| TSLA, nuit seule / prudente / conservée | 77 328 / 77 328 / 194 528 | 77 328 / 75 512 / 194 528 |

**Verdicts inchangés** : H21, H22a, H22b en échec ; H23 passe sous les deux mesures. 26 lignes de paniers changent, dont 7 pour H23 : sortent KDP (août 2018), ZIM (avril 2022), FANG (juin 2022), PBR (mai 2023), titres à gros dividendes exceptionnels. **La marge de H23 sur son panier conservé se réduit** : 3 461 USD au lieu de 4 670, coût d'équilibre 1,40 pb par côté. SPY conservé : 24 486.


## Dividendes documentés (quatrième amendement du 13/11/2026) : avant et après

**Correction d'un constat faux de la section précédente** : le fichier d'opérations ne contenait aucun dividende en numéraire parce que son téléchargeur ne les demandait pas ; Alpaca les fournit (`data/universe/cash_dividends_dev.parquet`, 281 068 lignes sur 2016-2024). Une nuit de dividende documenté, rattaché au titre et confirmé par l'ajustement du fournisseur à 0,5 % près, compte désormais le rendement de l'actionnaire (prix du matin plus dividende, sur le prix de la veille), dans les scores, les deux portefeuilles et les tests. Restent hors des scores et en alerte prudente 148 nuits admissibles d'opérations non résolues (au lieu de 468). Code relu par Sol avant la relance (`night/AUDIT_CODE_CODEX_5.md`, refus puis autorisation après corrections), règle de passage appliquée telle quelle. Résultats : `night/summary_dividendes.json`, paniers `night/baskets_top10_dividendes.csv`, journal `night/run_dividendes.log`.

| 10 000 USD, 2018-2024, 1 pb par côté | Opérations sur titres | Dividendes documentés |
|---|---:|---:|
| H23, écart haut moins bas (pb, t) | +5,68 (3,24) | **+5,71 (3,25)** |
| H23, moitiés 2016-2019 / 2020-2024 (pb) | +4,31 / +6,75 | +4,45 / +6,71 |
| H23, même écart, mesure prudente | +5,73 (3,26) | +5,73 (3,26) |
| H23, p de Holm | 0,0037 | 0,0035 |
| H23, nuit seule | 26 341 | **26 126** |
| H23, nuit seule, mesure prudente | 26 021 | 25 984 |
| H23, panier conservé | 22 880 | **21 575** |
| H23, nuit seule à 2 pb / 5 pb | 18 560 / 6 493 | 18 409 / 6 440 |
| H23, coût d'équilibre contre le panier à 1 pb | 1,40 pb | **1,55 pb** |
| H23, Sharpe / pire chute | 0,581 / -44 % | 0,577 / -45 % |
| H23, aux prix des barres | 37 292 | 37 129 |
| H23, sorties pessimistes, nuit / panier | 23 320 / 20 420 | 23 130 / 19 256 |
| H22a, nuit seule / panier conservé | 17 046 / 8 633 | 17 047 / 8 633 |
| H22b, nuit seule / panier conservé | 7 293 / 2 679 | 7 217 / 2 665 |
| TSLA, nuit seule / prudente / conservée | 77 328 / 75 512 / 194 528 | 77 328 / 76 056 / 194 528 |
| SPY, nuit seule / conservé (Sharpe 0,64) | 14 035 / 24 486 | 14 034 / 24 505 |

**Verdicts inchangés** : H21, H22a, H22b en échec ; H23 passe sous les deux mesures. Paniers H23 : 4 lignes sur 1 070 changent (ZIM, FANG, PBR et GEN entrent). Le panier conservé baisse de 1 305 USD : la version précédente gardait la convention du fournisseur sur les nuits de gros dividendes, qui gonfle le rendement. La marge de la nuit sur son panier conservé remonte à 4 551 USD, coût d'équilibre 1,55 pb par côté. La nuit de H23 finit au-dessus de SPY conservé (26 126 contre 24 505), mais avec un Sharpe plus bas (0,58 contre 0,64) et une pire chute plus forte (-45 % contre -34 %) ; l'écart quotidien moyen entre la nuit et le panier conservé reste non significatif (-1,1 pb, t = -0,2), le gain en capital vient de la volatilité bien plus faible du compte de nuit (25 % par an contre 41 % pour le panier conservé, Sharpe 0,58 contre 0,41). **Version de référence pour la suite.**
