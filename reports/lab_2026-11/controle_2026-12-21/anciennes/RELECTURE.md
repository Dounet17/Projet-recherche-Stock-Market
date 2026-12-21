# Relecture indépendante de H01 à H29

21 décembre 2026. **Les 419 comptes et les 19 mesures du catalogue concordent avec les pièces publiées**, dans la précision de l’affichage. Des erreurs de calendrier, des conventions de prix rétrospectives et des biais de sélection limitent l’interprétation. Les archives et les verdicts restent inchangés.

- **H03**, la rotation à 711 558,84 USD, repose sur sept entreprises sélectionnées après coup. La valeur p corrigée des 244 essais atteint 0,147 avant même de tenir compte de cette sélection.
- **H11** reproduit son solde de 15 013,16 USD avec une erreur de calendrier qui écarte 51 signaux d’achat en janvier 2018. L’effet sur le solde reste inconnu.
- **H23** termine devant son panier conservé avec un point de base par côté et derrière ce même témoin avec deux points sur les ordres de nuit. Le test statistique favorable porte sur l’écart entre groupes de titres. La comparaison directe du compte et de son panier donne p = 0,8323.

## Ce qui a été vérifié

Le contrôle associe chaque ligne à son étude, sa source, son nom ou sa fenêtre. Il rapproche 378 trajectoires et 41 soldes isolés. Les 27 771 points mensuels comprennent les bases de départ. Le contrôle porte aussi sur 2 289 lignes annuelles, les dates de réalisation et les comparaisons de même période avec le S&P 500 à dividendes réinvestis. L’écart d’arrondi maximal sur un solde est de 0,005 USD. Les fichiers d’origine ont des précisions différentes.

| Niveau de preuve | Portée |
|---|---|
| Journal ou observations | 399 comptes, y compris les témoins. D’après les ordres ou leurs consignes, les prix, les annonces ou les prévisions disponibles. Les études sans compte sont relues à partir de leurs observations. |
| Série | 20 comptes de H03. Les prédictions n’ont pas été archivées. Le rendement net permet d’identifier la position de chaque jour et de retrouver frais et capital. L’origine de la prédiction reste invérifiable avec ces pièces. |

Les [29 fiches](fiches.csv) retiennent le niveau du résultat étudié. H03 indique explicitement les 20 exceptions. Les [419 lignes de compte](comptes.csv) distinguent les deux niveaux.

Une relecture du même historique ne fournit aucune observation indépendante de l’étude initiale. Les comptes ont des références propres. Sur 2018–2024, le S&P 500 du catalogue donne 24 769,64 USD, le témoin SPY à l’ouverture de H03 donne 24 530,21 USD et celui de l’univers étendu donne 24 531,09 USD. Les sources de prix, horaires, frais et conventions de réinvestissement diffèrent. Comparer les règles à leur propre témoin évite de confondre ces écarts avec un gain de sélection.

## Signaux intrajournaliers et recherche de variantes

**H01.** Pour 18 000 intervalles de quinze minutes de 2022 à 2024, les cours d’entrée et de sortie, les seuils, les jours de test et les achats contigus sont retrouvés, y compris les frais aux quatre tarifs publiés. Les 2 894 messages notés sont datés par leur identifiant. Les variations des log-cotes des douze ajustements se retrouvent à moins de 5 × 10⁻¹⁵. Les constantes manquent. Avec 5 points de base par côté, les prix seuls donnent 1 755,22 USD, Jev 1 810,44 et FinBERT 1 656,05. Le témoin sans nuit donne 2 051,92 USD et la conservation continue 10 539,93 USD.

**H02.** Les fenêtres de 128 minutes s’arrêtent une minute avant l’ordre. Le contrôle retrouve les valeurs utilisées pour 968 barres manquantes de TSLA et 834 de QQQ. Les quatorze séries de prévisions, les deux seuils et les coûts donnent les mêmes opérations. La précision varie de 48,42 à 50,31 %. L’essai distinct KiT n’a que 36 observations, dont 24 réponses exactes contre 21 pour une réponse toujours positive. L’historique vu pendant le préentraînement des modèles reste incertain.

**H03.** Les [244 essais](comptes_h03.csv) incluent 140 règles simples, 15 rotations, 24 variantes de sensibilité, 45 comptes sociaux et les 20 trajectoires de modèles à positions déduites. Les 175 lignes du rapport de prix concordent aussi à frais doubles et avec placement de l’encaisse en BIL. Les 1 000 tirages bruts des registres, puis les 4 000 tirages de la correction séquentielle de Romano et Wolf, sont repris par fréquences de séances. Les corrections sur 199 et sur 244 essais concordent, tant pour l’écart de croissance que pour l’alpha avec bêta réestimé à chaque tirage.

La rotation concentrée sur une seule action reproduit les 85 décisions, dont le signal du 1er décembre 2017 exécuté le 2 janvier 2018. Le solde atteint 711 558,84 USD après 5 491,61 USD de commissions cumulées. La valeur p de l’écart de croissance passe de 0,005 dans le registre à 0,147 après correction sur 244 essais. Celle de l’alpha passe de 0,003 à 0,17825. La liste des sept entreprises gagnantes a été constituée avec le recul. Même la correction de famille ne mesure pas ce biais.

Les moyennes FinBERT et Jev sur cinq séances, les 28 432 titres de presse rapprochés par empreinte et les 28 dates d’annonces Tesla concordent. Les 12 dépêches également retenues dans l’échantillon principal de H10 ont le même sens de surprise. Parmi les 12 autres rapprochements, la dépêche du 2 mai 2018 indique −3,35 contre −3,27, sur une base comptable non précisée, tandis que H03 classe la surprise positive. Le classement thématique des autres messages est repris de l’archive.

## Portefeuilles sur actions

Les [comptes de développement](comptes_developpement.csv) sont recomposés avec la cotation en vigueur, les coûts déterminés par la liquidité antérieure, les retraits, les ordres bloqués et la liquidation. Les rapports d’origine affectent parfois le mouvement entre deux ouvertures à la première. Le catalogue le date à la seconde, lorsqu’il est réalisé. Ainsi H04 donne +2,74 % en 2023 selon le premier découpage et +8,28 % selon le second. Le solde final est identique. Les deux séries annuelles figurent dans les [contrôles](controles.csv). H12 en 2024 vaut exactement +16,745027 % selon le premier découpage, soit +16,7 % à une décimale, là où le rapport indique +16,8 %.

**H04 et H05.** Les 85 listes et les coûts redonnent 18 160,29 USD pour le momentum, 14 371,54 pour le faible ratio cours sur bénéfice et 19 981,93 pour le panier liquide. Le nettoyage masque 70 retournements à l’aide du cours suivant. Quatre surviennent sur une date de décision. Leur liquidité médiane connue la veille reste inférieure à 179 000 USD, sous le seuil d’un million. Pour H05, aucune ligne datée avant la fin de période n’entre dans les 1 000 valeurs les plus liquides aux dates examinées. On recense 176 cas de fenêtres historiques interrompues par une publication tardive. Aucun portefeuille de remplacement n’a été construit.

**H06 et H07.** Sur 701 210 observations de référence, 30 884 sont écartées. Il reste 670 326 comparaisons par règle, titre, départ et horizon, soit 197 de moins que les 670 523 annoncées. Sur les 2 908 comptes de la cohorte initiale, la moyenne mobile donne 12 486,74 USD, Bollinger 9 660,25 et RSI 9 684,71, contre 16 489,60 pour la conservation. Le calcul de rotation oublie certaines ventes normales précédant une disparition ultérieure du titre. Respectivement 213, 616 et 693 ventes, soit 0,778, 2,942 et 3,328 points de rotation annuelle, sont omises. Les commissions sont prélevées dans les soldes. Les cohortes se chevauchent.

La constitution des cohortes de H06 et H07 exige une ouverture disponible. Sur les 84 départs, 162 titres admissibles la veille sont écartés. Le fichier ne fournit aucune ligne dans 149 cas. Cinq autres ne présentent aucun échange. Les huit restants sont filtrés à l’aide de prix de la journée, dont six ont 180 clôtures sur les 200 séances antérieures. Aucun de ces huit cas ne concerne le départ de janvier 2018.

**H08.** Les scores archivés donnent 84 listes de 50 actions et 83 mois complets de diagnostic. La corrélation moyenne des rangs atteint 0,034129, alors que les 50 premières perdent 0,2637 point par mois par rapport à la moyenne, avant frais. Les 2 192,38 USD de commissions et 16 retraits en position conduisent à 9 670,39 USD. Les ajustements annuels du modèle ne sont pas répétés.

**H12 et H13.** Les 28 dates trimestrielles donnent respectivement 17 578 et 17 576 couples date-titre admissibles et 2 800 lignes retenues par règle. Les soldes de 16 960,79 et 16 804,92 USD restent inférieurs aux paniers admissibles de 19 249,01 et 19 247,51 USD. Le contrôle retrouve les coefficients de fractionnement, publications, rangs, 4 000 tirages et corrections de Holm. H13 emploie une étiquette sectorielle actuelle pour les années antérieures.

### Durée de cotation connue après coup

Le filtre `too_short` s’appuie sur le nombre total de séances négociées jusqu’à fin 2024. Le seuil de vingt séances peut donc être franchi dans le futur alors que la liquidité courante peut être mesurée dès dix observations. Les [cas repérés](admissibilite.csv) recensent des décisions originelles, sans calcul de listes de remplacement. L’âge porte sur l’identifiant du fichier, qui peut commencer plus tard que la cotation de l’entreprise.

- Les portefeuilles actifs de H04, H05, H12 et H13 ne retiennent aucune ligne avant la vingtième séance. Le témoin liquide de H04 en compte 43. H08 en compte 662 sur 258 434 lignes notées et deux sur 4 200 lignes retenues. Pour H11, 38 lignes de réallocation concernent huit identifiants.
- H22 n’en compte aucune dans les listes de 2018–2024. H23 en compte six. H24 et H25 en comptent chacun huit sur 7 530 lignes.
- Parmi les 67 actions ou certificats exclus du fichier sur ce critère, cinq satisfont au filtre courant d’un million de dollars sur 24 couples date-titre depuis 2018. Seul EXCVV, le 1er février 2022, apparaît un premier jour du mois, dernier jour coté de cet identifiant. Au seuil de 100 millions des études de nuit, 32 couples satisfont au filtre courant en janvier 2016, aucun depuis 2018. Le risque porte donc aussi sur l’échantillon utilisé pour la formation des modèles.

## Annonces et avis d’analystes

**H09.** La table des 206 569 publications de 5 784 sociétés couvre avril 2009 à décembre 2024. Parmi elles, 97 015 précèdent 2018. Les tests de 2018–2024 ont cinq conventions de datation, 40 écarts et deux familles de tests. Dans la version avec heure du formulaire 8-K et bénéfice déjà disponible, 57 620 événements donnent 9 613 observations exploitables. Aucun score n’emploie alors de dépôt du jour de l’entrée ou ultérieur. Dans la version rétrospective avec heure, 43 127 scores le font. Deux périodes de CTRN se terminent après la date de dépôt de leur bénéfice dans la version « après dépôt ». Leurs étiquettes temporelles restent douteuses.

**H10.** Les 43 007 événements sont confrontés aux barres d’une minute sur les six fenêtres publiées. Après 12 017 achats sur 1 211 séances et les frais d’entrée et de sortie, il reste 43,18 USD, contre 3 338,36 USD pour SPY acheté et vendu ces mêmes jours et 24 372,03 pour SPY conservé jusqu’à la clôture finale. La différence bonnes moins mauvaises surprises de +0,5218 point, avec p corrigée de 0,002193, compare deux groupes. L’achat des bonnes ressort à −0,3056 point net face à SPY brut. Le placebo de la veille donne déjà +0,1240 point. Pour 396 achats, le dépôt de vérification est postérieur à l’entrée. La dépêche était publique, sa confirmation par le dépôt intervient plus tard.

**H11.** À partir de 307 899 titres de presse, les règles de lecture et les horaires reproduisent les notes et les 17 653 signaux du portefeuille. Sur 1 758 réallocations, les commissions s’élèvent à 3 598,35 USD. Le compte termine à 15 013,16 USD. Le placebo antérieur de +0,5083 point dépasse l’écart de +0,3105 point à vingt séances.

**Erreur de calendrier H11.** Chercher une publication antérieure à 2018 dans un calendrier qui commence le 2 janvier 2018 renvoie la première séance. Des publications anciennes y sont donc rattachées. La comparaison des seuls filtres de dates avec le calendrier prolongé retrouve 140 notes admissibles exclues à tort de A1, dont 76 positives également exclues de A2. Les 2, 3 et 4 janvier comptent respectivement 51, 48 et 41 notes, toutes avec une mesure à vingt séances. Le portefeuille A3 écarte 31 relèvements le 3 janvier et 20 le 4, à cause de dépôts du 12 octobre au 20 décembre 2017. Les populations se recoupent. Le [détail par émetteur](effet_bord_h11.csv) sépare les dates d’entrée et de décision. Aucun solde ni test n’a été recalculé avec une autre sélection.

**Utilisation de la clôture pour valider l’ouverture.** Pour H11, le 24 mars 2020, MFA cote 2,92 USD à l’ouverture puis 0,60 à la clôture. Ce rapport supérieur à trois fait geler une position de 15,59 USD à l’ouverture. Dans le témoin liquide de H04, l’achat de BHVN du 4 octobre 2022 est bloqué par l’alerte sur le cours de clôture de 8,30 USD après une ouverture à 7,30 et une clôture antérieure à 151,80. Les deux règles de filtrage emploient une information postérieure à l’ouverture. Le montant immobilisé ne mesure pas un manque à gagner.

Le [relevé de 933 incidents](incidents_execution.csv) détaille les comptes concernés, en comptant une seule fois les témoins communs à H17 et H18. Il dénombre 877 retraits à la dernière clôture, 38 au premier matin sans cotation, 11 liquidations au dernier prix connu et sept ordres empêchés ou positions figées. Pour ces sept cas, le montant après exécution est laissé vide. Les autres montants indiquent les flux à la date de chaque imputation. Plusieurs comptes peuvent détenir le même titre au même moment. Ces flux ne s’additionnent donc pas pour mesurer une perte finale.

Sur quatre des sept blocages, le compte possède déjà la ligne. Le [moteur historique](../../../../src/lab.py), lignes 195 à 202 et 221 à 230, conserve son poids puis réduit le capital entier des commissions. La quantité comptable baisse donc légèrement, malgré l’absence de cours d’exécution. La part des frais du compte imputée ainsi à chaque position s’élève à 0,00297 USD pour LK dans le témoin liquide de H04, 0,00255 pour MFA et 0,00944 pour BIIB dans H11, 0,00188 pour VZIO dans le témoin mensuel de H17 et H18. Ces montants figurent déjà dans les frais du compte.

**H14 et H20.** Les 686 mauvaises surprises sont identiques dans les deux études. Leurs horaires donnent 445 opérations dans H14, 685 dans H20. Le dépôt de vérification est postérieur à respectivement 148 et 31 entrées, dont quatre et sept après la fin de la barre de sortie. L’écart moyen de H14 atteint +0,7321 point avec p corrigée de 0,0601. La vente suppose de posséder déjà les titres. H20 donne +0,1107 point avec p corrigée de 0,5753. L’emprunt des actions n’est pas confirmé et son coût est absent.

## Chocs et apprentissage

**H15 et H16.** Le contrôle retrouve 9 987 opérations avec les versions symétriques, les seuils choisis sur 2018–2021, les barèmes et les barres d’exécution. Dans la grille de conception, deux occurrences de H15 et une de H16 sont omises faute de cotation de sortie, information indisponible à l’entrée. H16 s’arrête après 129 achats à −0,724 point de base par achat. H15 passe à 37 achats sur 17 séances en 2022–2024, sans ces exclusions. Les trois poches donnent 9 765,65 USD, avec p de 0,07903. Les 1 000 tirages témoins et les comptes de SPY, QQQ et des espèces concordent.

**H17 et H18.** Les 273 212 exemples comprennent 203 019 lignes d’apprentissage et 70 193 scores par étude. Les dix variables de H17 et les douze blocs de cinq séances de H18 sont recomposés. Les 200 arbres de H17 donnent exactement les scores archivés. Pour H18, le calcul indépendant des six couches à partir des 10 654 465 paramètres donne un écart maximal inférieur à 10⁻⁶. Les 24 listes de 50 titres concordent pour chaque modèle. H17 termine à 14 266,47 USD, H18 à 11 941,59, le panier initial à 13 016,74 et SPY à 15 813,55. La liquidation théorique au dernier cours connu porte sur 18,46 USD du panier initial et 22,37 USD du panier renouvelé.

**Dates des avis H17.** Des avis contradictoires sont regroupés pour une même ouverture. La contradiction peut survenir après la clôture utilisée pour constituer les variables. Vingt exemples sont touchés, dont dix en test. Sur ces dix, huit moyennes brutes sont concernées, aucun titre touché ne figure parmi les achats du mois. La modification des rangs d’autres titres et celle de l’apprentissage restent possibles. Le [détail des notes](anomalies_notes_h17.csv) distingue les deux périodes. Des bénéfices datés avant leur fin de trimestre entrent aussi dans 43 exemples d’apprentissage et six exemples de test.

**H19.** Les paramètres du réseau relus donnent les mêmes décisions sur 50 308 fenêtres, avec une erreur maximale de probabilité de 9,12 × 10⁻⁷. La précision de 54,97 % reste en dessous des 57,64 % obtenus en choisissant toujours la classe majoritaire. Les 15 013 achats perdent 2,5187 points de base en moyenne et ramènent le compte à 2 870,34 USD. Parmi les fenêtres écartées, 23 ont un prix d’entrée et aucun prix futur de sortie. Les 1 000 tirages de référence concordent.

## Nuits, paniers et enchères

**Origine de H21 à H23.** Les huit trajectoires sont ramenées à 10 000 USD le 29 décembre 2017. H22a, attention et actualités, reste en espèces jusqu’à sa première liste de février 2018. Les six autres sont exposées dès la nuit du 29 décembre au 2 janvier. Les trois paniers conservés de H21, H22b et H23 reprennent les positions détenues à la clôture du 29 décembre. Les trois séries de nuit repartent du solde disponible avant les achats du soir, dont les frais entrent dans le premier rendement. Ces deux conventions diffèrent d’un premier achat en janvier.

**H21.** Les 1 761 ventes matinales de TSLA mènent à 77 328,02 USD contre 194 527,94 en conservation. Les frais de nuit cumulés atteignent 11 979,34 USD. Le test séparé de 2016–2024 porte sur 2 263 écarts de rendement entre nuit et jour.

**H22.** Le classement d’attention H22a donne 17 047,19 USD contre 8 633,22 pour le panier conservé. La volatilité H22b donne 7 216,85 contre 2 664,62. Les faibles soldes des paniers témoins et l’incertitude des écarts quotidiens limitent la conclusion. Les valeurs p des écarts de rendement de nuit face au panier sont 0,9371 et 0,8812.

**H23.** Pour la persistance des nuits, les 17 510 achats, les 67 détachements touchant un lot et les dix retraits sont retrouvés. Le compte donne 26 126,08 USD contre 21 575,20 pour le panier conservé. La sensibilité publiée à deux points de base par côté donne 18 408,94 USD. La valeur p corrigée de 0,003499 mesure la différence de comportement des quintiles. La comparaison quotidienne de la règle de dix titres et de son panier sur 2018–2024 donne p = 0,8323. Ces deux calculs répondent à des questions différentes.

**H24 et H25.** Les comptes partent en espèces avant l’achat du 31 décembre 2021. Le redémarrage du témoin H23 concorde avec sa série continue renormalisée. Le contrôle retrouve l’effectif d’apprentissage de 790 370 observations et la moyenne initiale des rangs. Les cent arbres gelés de chaque modèle permettent de recalculer les 469 666 scores de test et les dix premiers titres de chacune des 753 nuits. Les 15 060 scores publiés concordent exactement dans l’unité de prix d’origine. Pour H24, 11 220,62 USD contre 9 660,77 pour H23, p = 0,6403. Pour H25, 8 687,63 contre 11 220,62 pour H24, p = 0,1774.

La convention de disparition impute une perte intégrale sur des banques défaillantes. Le matin du 1er mai 2023, H24 enregistre ainsi la perte des 723,46 USD investis dans FRCB à la clôture précédente. H25 perd 604,21 USD sur SBNY le 13 mars 2023 et 603,56 USD sur FRCB le 1er mai. Les montants indiquent les mises nettes aux dates de sortie. Le règlement futur réel de ces créances reste hors du calcul.

Le calcul des facteurs d’ajustement en partant du début du fichier et celui de l’archive, ancré à sa fin, diffèrent d’un arrondi. Sur 29 observations, le rendement de la dernière nuit passe d’un côté à l’autre du seuil zéro. Le rendement de KSS au 6 juin 2023 vaut zéro dans l’archive et +2,22 × 10⁻¹⁶ dans l’autre unité. Cette différence numérique suffit à modifier le rang de KSS à la frontière des dix premiers dans H25 le 7 juin. La relecture des comptes conserve les dix noms publiés.

### Quand la clôture intervient dans le prix du matin

Les listes sont formées sur les informations des journées antérieures. Le code de rattachement des enchères utilise la proximité entre clôture de l’enchère et clôture de la barre pour accepter aussi l’ouverture de ce jour. Cette information est postérieure à la vente matinale. Le contrôle ci-dessous mesure l’effet comptable direct de cette imputation, à consignes et quantités reconstituées inchangées. Un rejet peut laisser le prix inchangé. Le calcul se limite au cas où le symbole de la veille permet un rapprochement cohérent.

Le nombre des ventes du matin est égal aux achats effectivement exécutés diminués des retraits. Les achats non exécutés le soir sont déjà exclus. Un rejet de l’enchère du matin entraîne un repli sur la barre journalière, sans annuler la vente.

| Série | Achats exécutés | Retraits | Rejets sur ventes du matin | Identité cohérente | Différence directe en USD, commission comprise |
|---|---:|---:|---:|---:|---:|
| H21 | 1 761 | 0 | 1 / 1 761 | 1 | −61,78704 |
| H22a | 17 344 | 5 | 2 / 17 339 | 2 | −3,50141 |
| H22b | 17 348 | 20 | 5 / 17 328 | 5 | −12,87731 |
| H23 | 17 510 | 10 | 45 / 17 500 | 2 | 0 sur ces deux cas |
| H24 | 7 528 | 1 | 9 / 7 527 | 0 | Indéterminée |
| H25 | 7 527 | 2 | 10 / 7 525 | 0 | Indéterminée |

La différence est le produit de la vente à l’ouverture retenue dans la barre diminué de celui à l’enchère brute du même symbole, net de la même commission. Pour H22b, la somme des valeurs absolues atteint 21,10418 USD. Pour H21, l’écart de TSLA est daté du 18 décembre 2020. Aucune différence n’est capitalisée ni extrapolée au solde final.

Les 43 autres rejets de H23, les neuf de H24 et les dix de H25 portent sur le symbole B, incompatible avec le prix de la série. Les écarts absolus entre barre et enchère vont respectivement de 69,69 à 83,94 %, de 49,07 à 64,84 % et de 41,62 à 64,84 %. Les médianes sont 77,23 %, 53,67 % et 55,20 %. Assimiler ces homonymes donnerait des différences en dollars dépourvues de sens. Les sept rapprochements concurrents ABC et COR de H23 retiennent ABC, cohérent avec la veille. Le [journal des 79 rapprochements](anomalies_nuit.csv) distingue rejet et concurrence.

## Communiqués et portefeuilles inspirés de publications

**H26.** Les 48 594 couples annonce-document sont datés au plus tard des deux horodatages. Après quinze minutes de délai et les filtres de disponibilité, on retrouve 20 800 observations d’apprentissage, 6 265 de calibration et 13 304 de test. Les deux sorties imputées sont CPSI et PRMW. Le contrôle reprend les comptages de termes du document et la tonalité déjà extraits, puis reconstitue les mots des titres, les fréquences inverses, les médianes et les échelles sur le seul apprentissage. Les trois régressions et les calibrages gelés redonnent les probabilités à moins de 1,5 × 10⁻⁹. Le calibrage du modèle avec titres a une pente légèrement négative. L’avantage du document sur cette branche appelle donc de la prudence.

Le score de Brier, pour lequel une valeur faible est préférable, atteint 0,249717 pour le document et 0,249908 pour la fréquence historique, p corrigée de 0,4239. Les écarts face aux chiffres seuls et aux titres donnent respectivement 0,0488 et 0,0003 après Holm. Les 9 999 tirages par blocs de deux mois concordent. La cible est la probabilité d’une baisse à cinq séances. Il n’existe aucun rendement de compte à déduire de ces scores.

**H27 à H29.** Le [journal des portefeuilles](comptes_litterature.csv) reprend 120 comptes avec leurs témoins et les sensibilités publiées. Les 21 mois principaux, d’avril 2023 à décembre 2024, comprennent 439 intervalles. La fenêtre de sept ans en comprend 1 760. Les valeurs p reprennent les tirages par blocs de trois mois sur la fenêtre principale et la correction de famille. La courte durée et l’étude antérieure des mêmes marchés limitent leur portée.

- **H27** retrouve 129 décisions sur SPY et IEF, dont celle du 31 décembre 2024 sans exécution dans la fenêtre. La période principale compte 36 ordres de répartition et 434,05 USD de frais. Le solde est de 14 673,12 USD contre 14 764,30 pour SPY, p corrigée de 0,9708. Sur 36 achats ou ventes d’IEF, liquidation comprise, l’ouverture de la barre journalière diffère de l’enchère dans 15 cas, de 2,08 points de base au maximum.
- **H28** retrouve 85 listes de 50 émetteurs, les réseaux sur 126 clôtures et les dix titres retenus. Le solde principal de 18 098,18 USD en fractions devient 16 186,15 USD dans le compte publié en actions entières, p corrigée de 0,6075 sur le test principal. Les 1 522 écritures des six comptes en titres entiers et la variante Berkshire de classe B concordent. La seule contribution brute de PLTR représente 1 754,78 USD sur 8 266,47 USD avant frais. Les quantités entières calculées au prix d’ouverture supposent que ce prix soit observable avant l’ordre.
- **H29** retrouve les 367 dates hebdomadaires, 15 384 associations aux dépôts et 1 542 lignes retenues. Sur 21 mois, 14 743,53 USD contre 14 764,30 pour SPY, p corrigée de 0,9708. Sur sept ans, la trajectoire à 21 354,08084 USD omet la branche HWM issue d’ARNC. La correction archivée ajoute 1 812,10453 USD et donne 23 166,19 USD après arrondi du total. Seul le solde de cette correction est publié. Dans le panier de départ, le produit imputé de WLL à 51,01 USD est remplacé par 1,47 USD, 0,83 ou zéro selon les trois hypothèses d’origine.

## Reproduction du contrôle

Depuis la racine du dépôt, avec les archives locales et le catalogue construits, lancer le [vérificateur](../../../audit_early_studies.py) ou les [tests sur données fictives](../../../../tests/test_audit_early_studies.py).

```bash
venv/bin/python -IB tests/test_audit_early_studies.py
venv/bin/python -IB reports/audit_early_studies.py
```

Le mode par défaut ne modifie aucun fichier. L’option `--exporter` remplace uniquement les CSV de ce dossier. Le catalogue SQLite est ouvert en lecture seule. La sélection des lignes repose sur les identifiants d’étude, les noms et les dates. Le [manifeste](sources.csv) comprend 5 037 entrées archivées, avec empreinte de l’extrait pour les fichiers soumis à une projection bornée. Les [mesures](mesures.csv) comprennent les statistiques qui n’ont pas de trajectoire de capital.

Les 29 tests sur données fictives couvrent notamment les dates aux bornes de H11 et H25, les ordres empêchés, les sorties à décote et les frais. Ils vérifient aussi que la relecture rejette un nom de compte ambigu, une année partielle présentée comme complète et une erreur d’un centime sur un mois intermédiaire malgré un solde final correct.

La relecture n’appelle aucun moteur de rendement et n’ajuste aucun modèle. Elle sollicite le seul chargeur verrouillé de H03, après vérification de son empreinte et ajout temporaire d’un prédicat Arrow du 4 janvier 2016 au 31 décembre 2024 avant lecture. Les heures de messages nécessaires à H25 sont lues seules entre les clôtures du 29 décembre 2021, exclue, et du 27 décembre 2024, incluse. Les avis d’opérations sur titres sont filtrés avant conversion en table. Le dossier de H15 appelé « validation » contient ici l’épreuve interne de 2022–2024. Les périodes réservées restent fermées.
