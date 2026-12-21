# Registre des hypothèses

Créé le 08/11/2026. **Toute idée de stratégie est inscrite ici avant le moindre calcul de rendement**, qu'elle vienne de l'équipe, de la littérature ou d'un agent d'IA. Le fichier canonique est `registre_hypotheses.csv` ; ce texte en donne les règles.

```bash
venv/bin/python src/registry.py              # contrôle du registre et résumé par statut
venv/bin/python tests/test_registry.py
```

## Pourquoi

Un agent d'IA produit des hypothèses beaucoup plus vite qu'on ne peut les vérifier. Tester mille idées sur le même passé garantit d'en trouver une qui « marche » par hasard. Le registre garde la trace de **tous** les essais, réussis ou non, pour que la correction statistique et l'article les comptent tous.

## Règles

1. **Inscrire avant de calculer.** Une ligne par hypothèse : énoncé testable, source de l'idée, données, périodes de conception et de validation, nombre maximal de variantes. Statut `proposee`.
2. **Dire d'où vient l'idée.** `inspiree_de_resultats_vus = oui` si elle découle de résultats déjà regardés : elle ne peut **pas** se valider sur la période qui l'a inspirée. Le contrôle du registre l'interdit pour 2018-2024.
3. **Figer un protocole** (comme `PROTOCOLE_RESULTATS_MINUTE.md`) avant le passage au statut `protocole_fige`. Un lanceur appelle `registry.require("Hxx")` et s'arrête sinon.
4. **Relecture adverse avant lancement** : un agent auditeur (Codex) cherche les fuites d'information sans calculer de rendement ; tests automatiques d'invariance au futur.
5. **Un seul lancement.** Toute correction ensuite est annoncée, avec les résultats avant et après.
6. **Inscrire le résultat**, quel qu'il soit : statuts `echec`, `nulle`, `reussie` ou `abandonnee`. Une hypothèse abandonnée avant calcul est gardée.
7. **Ne jamais réutiliser silencieusement une période.** 2018-2024 a servi à toutes les études jusqu'ici ; 2025-2026 a été consommée une fois par le laboratoire (H03).

## Périodes et validations

| Période | Usage |
|---|---|
| 2016-2017 | Préchauffage des indicateurs, apprentissage des modèles |
| 2018-2024 | Développement, très utilisé. Pour un nouveau modèle : apprentissage jusqu'en 2021, réglage en 2022, test unique sur 2023-2024 |
| 2025-2026 | Validation, déjà ouverte une fois. À nettoyer avec les mêmes règles ; usage soumis à l'accord du professeur |
| Temps réel | **Test décisif** : stratégie gelée qui tourne pendant des mois sur le compte Alpaca Paper Trading, sur des données que personne n'a pu voir |

## Statuts

| Statut | Sens |
|---|---|
| `proposee` | Inscrite, aucun protocole figé, aucun calcul de rendement autorisé |
| `protocole_fige` | Protocole commité et relu ; lancement autorisé une fois |
| `lancee` | Lancement fait, résultat en cours de lecture |
| `echec`, `nulle`, `reussie` | Résultat inscrit, avec le lien vers le rapport |
| `abandonnee` | Retirée, avec la raison |

## État au 08/11/2026

13 études terminées, toutes en `echec` : aucune stratégie ne bat le buy and hold de son univers ni SPY sur 2018-2024 (H01 à H13).

7 pistes proposées :

| Id | Piste | Idée née de résultats vus ? | Validation prévue |
|---|---|---|---|
| H14 | **Règle de protection** : vendre 5 minutes après une mauvaise nouvelle de résultats, racheter à la clôture suivante | Oui (décomposition de H10) | 2025-2026 ou temps réel |
| H15 | Suivre les robots sur QQQ, SPY, DIA après une minute brutale | Non | 2022-2024 une fois, puis temps réel |
| H16 | Parier sur le rebond après une minute brutale | Non | 2022-2024 une fois, puis temps réel |
| H17 | Petit modèle hybride sur les variables des heuristiques | Oui | 2023-2024 une fois, puis 2025-2026 |
| H18 | Grand modèle (affinage ou de zéro) | Non | 2023-2024 une fois, puis 2025-2026 |
| H19 | Modèle de motifs intraday | Non | 2022-2024 une fois, puis temps réel |
| H20 | Vente à découvert sur mauvaises nouvelles | Oui | 2025-2026 ou temps réel ; hors du cadre principal (sans vente à découvert), accord à demander |

## Ajouts du 09/11/2026 : portage de nuit

Cinq hypothèses inscrites après l'audit du 09/11/2026 (`reports/audit_2026-11-09/`). Idée : le rendement d'une action se découpe en **nuit** (clôture vers ouverture suivante) et **jour** (ouverture vers clôture) ; sur les actions très suivies par les particuliers, la hausse se ferait la nuit et le jour la reprendrait. Toutes sont nées de résultats déjà vus : le témoin `intraday_always_long` de H01 (4 357 USD sans frais contre 10 550 pour TSLA conservée sur 2022-2024), un article d'Elm Wealth de 2025 et Lou, Polk et Skouras (2019). **2016-2024 ne peut donc servir que de conception.**

| Id | Piste | Validation prévue |
|---|---|---|
| H21 | TSLA détenue seulement la nuit, ordres aux enchères de clôture et d'ouverture | 2025-2026 une fois, puis temps réel |
| H22 | Actions liquides à forte attention (news, volatilité) détenues seulement la nuit | 2025-2026 une fois, puis temps réel |
| H23 | Persistance : actions au plus fort rendement de nuit sur 20 séances, détenues seulement la nuit | 2025-2026 une fois, puis temps réel |
| H24 | Modèle de classement des nuits (gradient boosting) | Temps réel |
| H25 | Le même modèle avec l'attention sociale (posts de Musk, news) | Temps réel |

Protocole de H21 à H23 : `PROTOCOLE_PORTAGE_NUIT.md`, figé puis lancé le 10/11/2026, sans relecture du code par Codex avant le lancement (écart à la règle 4). Résultats de conception : `RESULTATS_PORTAGE_NUIT.md`. **H21 et H22 en `echec`** ; **H23 passe la règle de passage** (écart de +5,7 pb par séance, t = 3,25 ; 25 706 USD contre 21 376 pour le panier conservé et 24 486 pour SPY à 1 pb par côté) et attend sa validation unique sur 2025-2026, statut `lancee`. H24 et H25 n'ont pas de protocole.

**Décision de DavidTom du 09/11/2026 :** l'usage unique de 2025-2026 pour ces hypothèses, les coûts mesurés à la place des 5 points de base forfaitaires et le choix d'actions individuelles sont acceptés sans attendre l'avis du professeur. C'est un écart à la règle du tableau des périodes ci-dessus, à signaler dans l'article.

### H14 en détail

Pour un détenteur d'une action liquide, après une dépêche de résultats sous l'estimation, l'écart moyen avec le marché était de -1,87 % 5 minutes après la dépêche et de -3,02 % à la clôture suivante (H10, 3 773 / 686 événements liquides). Vendre à 5 minutes puis racheter à cette clôture aurait donc évité environ 1,1 point en moyenne, avant frais. Réserves : ce sont des moyennes rétrospectives ; beaucoup de cas rebondissent ; l'écart entre prix d'achat et de vente en heures étendues est mal connu ; le placebo de la veille de H10 n'était pas nul. L'idée vient de résultats déjà vus : seules des données jamais regardées peuvent la confirmer.

## Point du 02/12/2026

Les deux expériences à la minute annoncées au professeur sont terminées. **H15 est `nulle`** en validation (perte économique, p bilatérale de 0,079). **H16 est en `echec`** dès la conception. L'étude descriptive demandée par Marc découpe des trajectoires existantes et ne crée aucune règle de négociation. [Résultats minute](RESULTATS_CHOCS_INDICES.md) · [Marchés en baisse](MARCHES_EN_BAISSE.md)

Les huit autres hypothèses ont maintenant des résultats chiffrés. Le registre compte **25 hypothèses, dont 19 en échec, 2 non concluantes et 4 encore ouvertes**. La validation de H14 et H20 sur 2025–octobre 2026 a été demandée par l’équipe le 2 décembre. [Rapport des huit hypothèses](RESULTATS_HYPOTHESES_RESTANTES.md) · [Registre CSV](registre_hypotheses.csv)

| Hypothèse | État au 2 décembre |
|---|---|
| H14 et H20, mauvaises nouvelles | Calculs de développement multi-émetteurs et rejeu de cinq annonces Tesla terminés. La confirmation large dépend d’une archive comparable. Pour H20 s’ajoute la preuve d’emprunt à l’ouverture. |
| H17, modèle hybride | Devant le panier sur 2023–2024, derrière sur le rejeu partiel de 2025–octobre 2026. Couverture des nouvelles limitée. |
| H18 et H19, transformeur et motifs à la minute | Échecs au critère économique, études closes. |
| H23, persistance du rendement de nuit | Validation terminée. Le portefeuille dépasse son panier conservé, le test des quintiles donne p = 0,080. Verdict `nulle`. |
| H24 et H25, classement des nuits et attention sociale | H24 passe en observation prospective. H25 échoue à améliorer H24 et son étude est close. |

La lecture par IA des communiqués complets figure dans une note de projet. Elle appelle encore une cible et un protocole avant son inscription comme nouvelle hypothèse. [Piste des communiqués](PISTE_IA_COMMUNIQUES_RESULTATS.md)

## Point du 03/12/2026

H26, lecture des communiqués de résultats, est classée `nulle`. Le communiqué améliore le Brier du titre sur 13 304 annonces de 2023–2024. Son gain face à la fréquence historique de baisse est de 0,000191, avec p de Holm = 0,4239. Le registre comprend **26 hypothèses mesurées, dont 19 échecs, 3 non concluantes et 4 ouvertes** (H14, H17, H20 et H24). [Étude H26](RESULTATS_IA_COMMUNIQUES.md) · [Registre CSV](registre_hypotheses.csv)

La première nuit prospective de H24, du 2 au 3 décembre, porte les 10 000 USD simulés à 9 925,28 USD, contre 10 229,98 USD pour H23, après 1 point de base par côté. H24 utilise dix paires d'enchères observées. Pour le témoin, huit paires sont des enchères et deux utilisent les cours quotidiens de remplacement (COHR et NET). La sélection du 3 décembre était déjà horodatée à 15 h 31 UTC avant la limite de 20 h 45 UTC. Le suivi est prévu jusqu'à l'ouverture du 29 janvier 2027. [Journal prospectif](remaining/H24/prospective/daily.csv) · [Cours par titre](remaining/H24/prospective/2026-12-02-outcome.csv)

## Point du 04/12/2026

Trois adaptations de publications de 2024–2026 ont été calculées après gel des règles et relecture par trois agents. Sur la fenêtre principale d’avril 2023 à décembre 2024, pour 10 000 USD initiaux, le calendrier conditionnel H27 termine à 14 673 USD et la sélection comptable H29 à 14 744 USD, derrière SPY à 14 764 USD. Tous deux sont classés en échec. La sélection par réseau H28 atteint 18 098 USD, contre 16 020 USD en conservant ses 50 titres de départ. Le test conjoint corrigé donne p = 0,6075 et le panier conservé la devance sur sept ans. H28 est classée non concluante. Le registre compte **29 hypothèses mesurées, dont 21 échecs, 4 non concluantes et 4 ouvertes**. [Rapport et publications](RESULTATS_METHODES_RECENTES.md) · [Protocole](PROTOCOLE_METHODES_RECENTES.md) · [Registre CSV](registre_hypotheses.csv)

Claude Opus 5.5 a reproduit indépendamment les trois verdicts. Il relève un biais de sélection lié aux changements de symbole et montre que le départage des ex æquo modifie sensiblement les titres choisis par H28. [Revue indépendante et réponse aux constats](REVUE_OPUS_H27_H29.md)

## Point du 21/12/2026

Les quatorze nouvelles hypothèses H32 à H45 portent le registre à **43 hypothèses, dont 26 échecs, 11 résultats non concluants, 2 réussites historiques et 4 études ouvertes**. H30 et H31 restent disponibles pour le projet SPY. Les répertoires de validation réservés sont restés fermés.

Les deux réussites H42 et H43 concernent la même règle dans deux groupes de pays. Les paniers académiques de gagnants récents, d’entreprises rentables et de titres bon marché devancent les marchés locaux et les paniers neutres. Les deux portefeuilles internationaux finissent derrière le S&P 500 sur leurs périodes respectives. La sélection des actions du fournisseur peut dépendre de la disponibilité des prix futurs. La transposition H44 aux ordres américains de 2018–2024 échoue et le rééquilibrage mensuel ne démontre aucun gain fiable.

[Synthèse](COMPARAISON_PASSIVE.md) · [PDF](SYNTHESE_PASSIVE.pdf) · [Comparateur hors ligne](../../web/comparaison_passive.html) · [Quatorze valeurs p](sensibilite_quatorze.csv) · [Registre CSV](registre_hypotheses.csv)

## H46 · Contrôle de la liste de départ de H03

Le 21 décembre 2026, H46 porte le registre à **44 hypothèses**, dont 26 échecs, 12 résultats non concluants, 2 réussites historiques et 4 études ouvertes. Sur 20 000 listes de sept titres tirées parmi les 50 sociétés liquides de décembre 2017, 57,6 % des rotations dépassent les sept titres conservés et le S&P 500. La proportion tombe à 20,8 % dans le groupe de 500 titres. Le contrôle utilise une période de développement déjà observée.

[Protocole](rotation_univers/PROTOCOLE.md) · [Résultats et correction de BeiGene](rotation_univers/RESULTATS.md) · [Toutes les courbes](../../web/toutes_hypotheses.html)

## H47 à H50 · Partir de documents réellement publiés

Le 21 décembre 2026, le registre compte **48 hypothèses**, dont 28 échecs, 14 résultats non concluants, 2 réussites historiques et 4 études ouvertes. La sélection mensuelle H47 sur les sept premières lignes publiées de SPY dépasse le S&P 500 sur 1997–2024 et 2018–2024. Elle échoue sur 1997–2017, la contre-épreuve fixée à l'avance, tout comme H48. Les secteurs H49 et les vingt actions H50 dépassent l'indice avant 2018 avec une incertitude trop grande puis perdent sur 2018–2024.

[Résultats et sources](rotation_publique/RESULTATS.md) · [Règles avant calcul](rotation_publique/PROTOCOLE.md) · [Rejouer les décisions](../../web/toutes_hypotheses.html?vue=public#publications)

## H51 · Ordres préparés la veille

Le 21 décembre 2026, le registre compte **49 hypothèses**, dont 28 échecs, 15 résultats non concluants, 2 réussites historiques et 4 études ouvertes. Sur 2018–2024 les mêmes 84 cibles que H47 laissent 41 172 USD après frais en actions entières, contre 24 770 pour le S&P 500 TR. Les 20 000 témoins aléatoires et la vérification des ordres n’apportent pas d’années indépendantes supplémentaires.

[Protocole H51](retail/PROTOCOLE.md) · [Résultats et mise en situation](retail/RESULTATS.md)

## H52 à H54 · Test antérieur à 1997

Le 21 décembre 2026, le registre compte **52 hypothèses**, dont 29 échecs, 16 résultats non concluants, 3 réussites historiques et 4 études ouvertes. H53, sélection trimestrielle de vingt membres du S&P 500, réussit le test historique annoncé sur 1972–1996 face au S&P 500 dividendes compris et au marché de French. L’inférence reste sensible à la taille des blocs et au nombre d’idées examinées. H52 échoue sur cette période. H54 dépasse l’indice sur les trois grandes périodes, mais sa combinaison a été conçue après observation des deux plus récentes et son test historique est non concluant.

[Protocole](early_rotation/PROTOCOLE.md) · [Résultats et limites](early_rotation/RESULTATS.md) · [Courbes sur 1972–1996](../../web/toutes_hypotheses.html?vue=public&debut=1972&fin=1996)

## H55 · Règle trimestrielle inchangée sur 53 ans

Le 21 décembre 2026, le registre compte **53 hypothèses**, dont 29 échecs, 17 résultats non concluants, 3 réussites historiques et 4 études ouvertes. Sur 1972–2024, H55 atteint 13,62 % par an contre 10,99 % pour le S&P 500, dividendes compris. L’avance sur 1997–2024 reste incertaine et le compte perd face à l’indice sur 2018–2024. Première utilisation de la [classe commune](../../src/hypotheses.py) avec contrôle des résultats archivés distinct du calcul.

[Protocole](long_rotation/PROTOCOLE.md) · [Résultats et décennies glissantes](long_rotation/RESULTATS.md) · [Catalogue](../../web/catalogue.html#H55)
