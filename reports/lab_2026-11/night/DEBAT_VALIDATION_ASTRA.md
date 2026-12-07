# Débat adverse : validation de H23

1. Je recommande une seule lecture de 2025–2026 dès que la chaîne est prête et auditée, puis un suivi prospectif séparé ; attendre janvier apporterait peu de puissance.
2. Je refuse une validation d'une stratégie négociable si un renseignement futur peut encore supprimer un achat, changer un panier ou retirer une observation du test.
3. Je préfère une extension ciblée des données nécessaires à H23, avec identités stables et admissions documentées ; une cohorte fermée fin 2024 serait une restriction explicite de l'hypothèse.
4. Je conserverais le test bilatéral et les cinq retards prévus, avec H23 seule comme famille de validation sous les conditions précisées ci-dessous.
5. Un résultat « nulle » devra être présenté comme une absence de confirmation, avec estimation et intervalle, sans ajustement ni nouvelle chance sur la même période.

Note du 11/11/2026. Lecture de `CLAUDE.md`, du protocole et de ses corrections, des résultats corrigés, de l'audit B3/I1/I2, du registre, du rapport de nettoyage et des cinq fichiers de code autorisés. Aucun dossier contenant `holdout` dans son nom n'a été parcouru ou énuméré ; aucune donnée 2025–2026 n'a été lue. Aucun rendement calculé, aucun script du projet exécuté, aucun appel d'API, aucun fichier préexistant modifié, aucun commit. Les nombres financiers ci-dessous viennent exclusivement des documents fournis ; les ordres de grandeur de puissance sont des projections théoriques à partir des chiffres publiés.

## Le risque prioritaire et la portée réelle de la preuve

**Le risque d'invalidité le plus concret est la sélection rétrospective des transactions et des observations.** Le nettoyage sait parfois ce qui arrive demain, puis cette connaissance devient une information supposée disponible avant l'ordre. L'audit I1 le démontre. Recopier cette procédure dans un dossier neuf ne la rend pas causale : « causal », ici, signifie simplement qu'une décision n'utilise que ce qui était connu à son heure. Un test très significatif sur des transactions impossibles ne valide pas une stratégie réalisable.

Il existe aussi une limite d'indépendance impossible à réparer avec un dossier neuf : **2025–2026 a déjà été ouverte pour H03**. Cela ne rend pas automatiquement tout nouveau test inutile. Cela interdit de présenter cette période comme un passé que l'équipe n'a jamais vu. Il faut dire quels résultats étaient connus quand H23, ses coûts et ses règles ont été choisis. Le registre documente l'ouverture, mais les documents lus ne permettent pas de certifier l'absence de toute influence de H03. Une correction de Holm ne restaure pas cette indépendance. Le temps réel fournit une preuve de nature différente, même s'il sera court.

Enfin, le critère statistique ne mesure pas exactement la promesse racontée au lecteur. Les +5,7 pb sont **la différence entre les deux quintiles de leur écart nuit moins jour**. Ce n'est ni le gain nocturne du portefeuille de dix titres, ni son avantage net sur le panier conservé. Un écart positif peut exister sans que le quintile du haut perde en valeur absolue pendant la journée. Il faut publier séparément nuit et jour et limiter la conclusion au contraste effectivement testé. Même le statut `reussie` du protocole ne prouverait pas, à lui seul, une supériorité statistique du portefeuille net sur son témoin, ni une explication par les particuliers ou les réseaux sociaux.

## P1 — Préparer les données : pas d'accord avec la proposition en l'état

**Le dossier séparé est nécessaire ; le recalcul global ne garantit pas « mêmes règles ».** Le code prend plusieurs décisions sur l'ensemble de la période fournie : choix du représentant des doublons selon le nombre de séances, découpage des symboles, confiance accordée au nom actuel, durée de cotation couverte par les dépôts SEC, statut de disparition, exclusion `too_short`. Ajouter deux années peut donc changer les identités et les classifications du développement, sans changer une ligne de règle. Voir `group_aliases` dans [universe_clean.py](../../../src/universe_clean.py), et les étapes 2, 4, 5 et 7 de [clean_universe.py](../../clean_universe.py).

L'affirmation « pas de SEC après 2024, donc toutes les introductions ultérieures restent inconnues » est **fausse pour le code actuel**. `classify_security` peut conclure `common` ou `adr` à partir d'un nom jugé fiable, même sans SEC. Inversement, une classification ancienne peut se dégrader si la cotation s'allonge tandis que les dépôts restent arrêtés en 2024. Exclure systématiquement toute introduction après 2024 ajoute donc une règle ; ce n'est pas la conséquence automatique des règles existantes. Une première apparition dans le fournisseur peut aussi être un renommage ou une séparation d'activité, pas une introduction en bourse.

| Voie | Intérêt | Risque et statut |
|---|---|---|
| P1 : reconstruire tout 2016–2026 | Réutilise de nombreuses fonctions existantes | Recalcule des identités avec le futur ; risque de changer le préchauffage et la population. Acceptable seulement avec contrôles de stabilité et traitement explicite des changements. |
| B : suivre les titres vivants fin 2024 | Périmètre simple, fixé avant les résultats futurs | Teste une population plus ancienne et fermée ; ne confirme pas exactement l'univers ouvert de H23. |
| C : prolongement ciblé de H23 | Conserve le référentiel du développement et ne prépare que prix, identité, type, opérations et enchères | Demande un raccord contrôlé et des preuves datées pour les nouvelles identités ; c'est ma préférence. |

**Voie C proposée.** Conserver les données de développement et leur correspondance entre sociétés et symboles. Prolonger les titres existants sans les reclasser silencieusement. Ajouter les nouvelles identités selon les mêmes catégories `common`/`adr`, avec les seules métadonnées nécessaires : historique de symbole, nature du titre et opérations. Compléter les pièces SEC utiles si elles sont nécessaires à l'identification ; H23 n'a besoin ni des bénéfices par action, ni d'un nouvel historique complet des fondamentaux, ni des news. L'ordre des sources et la règle de classement doivent être écrits avant la préparation. Une preuve retrouvée aujourd'hui doit établir la nature du titre à la date considérée ; le nom actuel d'un symbole réutilisé ne suffit pas.

Un titre réellement non identifié reste exclu selon la règle existante, avec motif publié. **L'absence de bénéfices SEC n'est pas un motif d'exclusion de H23.** Ne pas choisir d'abord le top10 puis chercher à résoudre uniquement ses identités : il faut qualifier la population candidate selon une procédure uniforme avant son classement.

La voie B est défendable comme **cohorte fermée au 31/12/2024**, si sa composition est fixée avec l'information arrêtée à cette date. Ce n'est pas un biais de survivance sur 2025–2026 si tous ses membres sont ensuite suivis, y compris ceux qui disparaissent. En revanche, sélectionner les survivants d'octobre 2026 serait un tel biais. Les filtres de prix et de liquidité continuent à évoluer ; on ne fige pas uniquement les titres déjà très liquides fin 2024. Les renommages ne doivent pas faire sortir artificiellement une société de la cohorte, ni y faire entrer une nouvelle société portant le même symbole.

L'exclusion de toutes les introductions postérieures à 2024 est donc défendable **comme restriction déclarée de la question**, avec une portée plus étroite, pas comme réplication inchangée de H23. Les nouvelles sociétés peuvent justement présenter des mouvements nocturnes particuliers ; on ne peut pas supposer leur exclusion négligeable. Une répétition sur développement d'une cohorte fermée à une date antérieure peut vérifier la faisabilité ; son rendement ne doit pas servir à choisir entre B et C.

Deux autres exigences sont indispensables :

- **Raccord des prix ajustés.** Le nettoyage remet les prix ajustés à l'échelle de la fin de chaque titre. Deux fichiers préparés séparément peuvent donc avoir des échelles différentes. La nuit du passage de 2024 à 2025 doit utiliser des unités cohérentes, avec dividendes et fractionnements correctement attribués. Figer une règle de raccord comptable, sans chercher celle qui rend les résultats les plus plausibles.
- **Disparitions.** Les trois scénarios existants sont des hypothèses de calcul, pas des bornes garanties : le scénario pessimiste `unknown` à −30 % ne couvre pas une perte réelle de −100 %. Sans les dépôts postérieurs à 2024, des faillites peuvent devenir `unknown`. Les trois scénarios ne règlent pas non plus la date à laquelle l'argent devient disponible. Le moteur consulte le dernier prix de toute la série puis crédite une sortie dès la séance suivante ; les modalités et dates de règlement doivent être justifiées ou déclarées comme approximation. Une suspension près de la fin de fenêtre ne devient pas une disparition simplement parce que le fichier s'arrête.

Si les sources indispensables ne peuvent pas être obtenues selon les règles prévues, le protocole initial indique déjà la conséquence : validation en temps réel seulement. B resterait possible avec un amendement explicite et une conclusion limitée à cette cohorte ; ce ne serait pas un moyen de déclarer l'ancienne H23 validée à l'identique.

## P2 — Enchères et cache : d'accord sous condition

Un cache distinct avec manifeste corrige B3. Il doit aussi identifier les requêtes et les réponses : dates, symboles, paramètres dont `asof=-`, version du traitement, lots reçus, échecs, pagination achevée et empreintes. La simple existence d'un fichier ne doit jamais signifier « téléchargement terminé ».

La liste des symboles ne peut pas être limitée aux 1 723 titres du cache de conception ni aux survivants d'aujourd'hui. Elle doit couvrir l'univers retenu, ses changements de symbole et le préchauffage nécessaire. Un prix proche de la barre n'est pas une preuve suffisante que deux symboles désignent la même société ; les identités ambiguës doivent suivre une règle figée, pas un choix guidé par le rendement.

Il faut distinguer **enchère réellement absente**, **réponse incomplète du fournisseur** et **rattachement ambigu**. Le repli sur les barres existe dans le protocole, mais il ne doit pas masquer une panne de collecte. Rapporter séparément ces causes et la couverture des deux quintiles, du top10 et du témoin. Une nuit utilise la clôture de la veille et l'ouverture du jour : un taux calculé avec les deux prix du même jour serait faux.

Les conditions d'arrêt pour données incomplètes doivent être fixées avant la préparation. Le résultat « données insuffisantes » est possible ; il ne faut pas obliger le programme à produire un verdict financier sur une collecte défectueuse. L'analyse primaire garde ensuite le repli convenu ; changer ce repli après observation de la performance serait une autre stratégie de mesure.

## P3 — Lanceur distinct, famille et fenêtre : d'accord sous condition

**H23 seule est une famille de validation défendable** si elle est effectivement la seule hypothèse sélectionnée par la règle de passage sur le développement, avant l'accès à ses résultats de validation. Une famille désigne les tests qui offrent plusieurs occasions de déclarer une découverte. Avec un seul test primaire, Holm laisse la p brute inchangée. Il n'est pas nécessaire de faire comme si les hypothèses écartées sur développement avaient aussi été testées sur une validation indépendante.

Les conditions sont strictes : H21/H22 ne sont pas ressuscitées, aucune variante de H23 ne peut fournir un second verdict, aucun choix entre fenêtres, univers ou méthodes n'est fait sur 2025–2026. La réduction de trois tests à un doit être explicitement datée dans l'amendement, et non présentée comme un calcul resté identique. La sélection en développement et l'ouverture antérieure pour H03 doivent toutes deux être rappelées. Une p brute de H23 ne contrôle pas l'ensemble des découvertes revendiquées par le projet si d'autres hypothèses utilisent encore cette période.

Je garderais **un contraste primaire, une p bilatérale à 5 %, Newey–West à cinq retards**, comme annoncé. Cette méthode ajuste l'incertitude pour la dépendance entre séances proches ; elle ne transforme pas tous les titres d'un même jour en observations indépendantes. Les variantes de coûts, sorties, prix et populations restent descriptives, avec sorties imposées d'avance. Pas de sélection du meilleur résultat secondaire.

**Attention au signe.** Le tableau du protocole dit « p < 0,05 » sans préciser le signe. Une p bilatérale faible peut correspondre à un effet inversé. Le lanceur doit exiger une moyenne positive pour confirmer H23 ; un effet nettement négatif est une contradiction, même si le top10 bat son témoin. Cette clarification doit être écrite avant lancement, ainsi que les égalités, p manquantes et données insuffisantes. On conserve les trois statuts pour les cas ordinaires ; on ne classe pas silencieusement une inversion significative comme `reussie` ou comme simple résultat indécis.

**« Préchauffage fin 2024 » est trop vague.** Dans le code, la première nuit datée du 02/01/2025 vient de l'achat à la clôture du 31/12/2024, donc du panier de décembre, formé fin novembre. Le panier de janvier, formé le 31 décembre, est acheté pour la première fois à la clôture du 2 janvier. Il faut donc déjà assez d'historique avant la formation du panier de décembre : vingt nuits demandent aussi une clôture antérieure à leur première ouverture.

Le panier conservé hérite en outre de poids qui ont dérivé, de liquidités et éventuellement de positions bloquées. Un mois de données ne reconstitue pas nécessairement cet état. **Pour respecter I2, je recommande de rejouer le moteur corrigé depuis son origine sur le développement, puis d'enregistrer l'état exact à la frontière** : paniers, positions, unités, liquidités et instant de référence de la richesse. La fenêtre mesure ensuite les rendements datés du 02/01/2025 au 30/10/2026, avec la convention publiée, sans nouvelle entrée ni liquidation propre à la fenêtre.

Le dernier achat normal nocturne mesuré est ainsi celui du 29 octobre pour la vente du 30 octobre ; le témoin conservé est valorisé à la clôture du 30. Les positions encore bloquées doivent avoir une règle de valorisation écrite. Ne pas importer des prix postérieurs pour les vendre en faisant croire que leur produit était disponible au 30 octobre. Créer un compte neuf serait une autre convention, possible avant gel, mais pas celle précisée après l'audit.

## P4 — Répétition générale : d'accord sous condition

La pseudo-validation 2023–2024 est un **test de transport du programme**, pas une nouvelle preuve de H23. Elle doit reproduire, sur les mêmes entrées et avec le même état initial, les paniers, observations quotidiennes, transactions, disponibilités, statistiques et capitaux du moteur corrigé. Un seul capital final identique ne suffit pas : des erreurs peuvent se compenser.

Deux lanceurs qui utilisent les mêmes fonctions peuvent partager le même défaut. Il faut donc également des cas inventés dont on connaît la réponse : changement de mois et d'année, renommage, échelle d'ajustement différente, disparition, suspension en fin de fenêtre, vente différée, ordre déjà envoyé quand un cours devient suspect. Tester les trois verdicts, une inversion significative et des données insuffisantes.

L'invariance au futur doit commencer **avant le nettoyage** : ajouter ou modifier des observations futures ne doit changer aucun panier ni ordre passé. Les modifications admissibles de présentation, telles qu'un renommage technique d'identifiant ou une remise à l'échelle constante des prix ajustés, doivent être distinguées d'un changement économique de décision. Tester aussi le moment réel de disponibilité de chaque filtre, pas seulement la date civile.

On peut corriger des erreurs révélées par cette répétition et publier l'avant/après de développement. Si une correction méthodologique change les résultats, on la documente ; on ne revient pas à l'ancienne règle parce qu'elle était plus favorable. **La comparaison à la conception ne doit jamais servir à choisir B, C, une fenêtre, un coût ou un traitement des suspects.**

## P5 — Cours suspects : pas d'accord

Publier le nombre d'achats écartés ne répare pas une décision impossible. Le top10 peut avoir zéro achat écarté alors que les scores, le classement ou les observations des quintiles ont changé. Or le verdict statistique vient des quintiles. Les absences de prix y changent aussi le dénominateur : `group_mean` calcule la moyenne sur les observations restantes. Écarter les suspensions ou les mouvements douteux peut donc sélectionner les résultats utilisés par le test.

Même supprimer `shift(-1)` ne suffit pas à rendre tous les ordres possibles. Le cours de clôture du jour n'est pas connu avant l'envoi d'un ordre à cette clôture ; un filtre calculé avec la clôture du jour n'était pas disponible à son ouverture. Le contrôle doit porter sur **l'heure à laquelle le fait pouvait être connu**. Le garde-fou ouverture/clôture et les corrections utilisant l'ensemble d'une séance doivent aussi être distingués d'une information utilisable avant l'ordre.

Mon alternative est de figer avant validation deux rôles séparés :

1. **Décision.** Le panier et les instructions d'ordre n'utilisent que des informations disponibles avant leur échéance. Un diagnostic apparu ensuite ne peut annuler rétroactivement un ordre qui aurait pu être exécuté. Les flags rétrospectifs conservent une date de découverte et ne remontent pas le temps.
2. **Mesure.** Une erreur de prix vérifiable peut être corrigée selon une règle indépendante du gain ou de la perte. Un prix indéterminé doit être signalé avec la politique de données manquantes et les sensibilités prévues. Annuler les gains suspects tout en gardant les pertes est une convention prudente de calcul ; ce n'est pas un prix réellement exécuté ni une garantie que le test comparatif est sans biais.

**La version causale doit être décidée maintenant**, et ses conséquences contrôlées sur développement avant ouverture. Si elle change une règle publiée, il faut la nommer comme amendement méthodologique, pas prétendre qu'aucune règle ne change. Une reproduction de l'ancienne version peut rester descriptive, annoncée d'avance et publiée systématiquement, sans droit de sauver le verdict principal. Une variante produite seulement si un compteur dépasse zéro répond mal au problème et laisse de côté les effets indirects.

Si l'équipe refuse de corriger ce point pour préserver une identité littérale avec la conception, le résultat devra être présenté comme la répétition d'une association sur des données nettoyées rétrospectivement. Il ne pourra pas valider la faisabilité d'une stratégie de trading. La conservation d'une erreur connue n'est pas une exigence scientifique de fidélité au protocole.

## P6 — Puissance et calendrier : d'accord sous condition

La puissance est la probabilité que le test détecte un effet lorsqu'il existe. La projection fournie est plausible : l'incertitude de 1,76 pb sur 2 244 séances devient environ 3,9 pb sur 458 séances si la variabilité et les dépendances restent comparables. Un effet de 5,7 pb représente alors seulement environ 1,46 fois cette incertitude ; le test bilatéral à 5 % le détecterait dans environ 31 % des répétitions.

Il faut cependant présenter cette projection comme **optimiste et conditionnelle**. H23 a été retenue parce que son résultat de développement était favorable : son effet estimé peut être surestimé par cette sélection. Un changement de période, de population ou de traitement des données peut aussi modifier sa variabilité. Et les 31 % concernent uniquement le test d'existence, pas la probabilité du verdict complet, qui exige en plus de battre le panier conservé.

**Attendre fin janvier ne résout pas le problème.** Même en ajoutant les 55 séances annoncées initialement, soit environ 513 au total, la puissance bilatérale passerait seulement d'environ 31 % à 34 %, à hypothèses inchangées. Décembre et janvier seuls apporteraient moins que ces 55 séances. Atteindre environ 80 % demanderait, dans la même approximation, de l'ordre de 1 700 séances au total, soit plusieurs années. Ce n'est pas une promesse de stabilité de l'effet sur cette durée.

Il existe des procédures déclarables d'avance, mais aucune augmentation de puissance n'est gratuite :

- **Un seul test final sur une fenêtre prolongée.** On peut annoncer aujourd'hui la date finale, les dates incluses, le test et l'interdiction de verdict intermédiaire. Cela augmente modestement l'information sans offrir plusieurs occasions de conclure. C'est un amendement du calendrier prévu. Le bloc déjà connu de H03 reste déjà connu ; l'attente n'efface pas cette limite.
- **Un test unilatéral positif.** Tester seulement un effet dans le sens annoncé ferait monter la puissance vers 43 % sur 458 séances, selon la même approximation. C'est défendable pour une question directionnelle fixée avant observation, mais le protocole a explicitement choisi une p bilatérale. Ce serait donc un changement annoncé du test et de ce qu'il autorise à conclure, pas une simple optimisation technique. Je ne le recommande pas ici pour préserver la règle déjà engagée. Il ne faudrait jamais choisir entre p bilatérale et unilatérale après leur lecture.

Si l'équipe veut malgré tout fusionner les périodes, elle doit choisir une seule analyse primaire maintenant. Elle devra préciser le sort du mois de novembre, le passage entre observation historique et publication prospective, et les règles de covariance entre blocs. Coller deux blocs éloignés et traiter leur frontière comme deux séances consécutives fausserait l'interprétation des cinq retards. Les paniers du suivi nécessitent eux-mêmes des prix récents ; un aveuglement complet de tous les membres de l'équipe est donc difficile. Cela rend la séparation des rôles et l'absence de décisions adaptatives particulièrement importantes.

**Ma décision serait de lire 2025–2026 dès que les problèmes de données et de causalité sont résolus, et de garder le temps réel séparé.** Le bénéfice pratique est de disposer du résultat à temps pour l'article, tout en conservant une courte observation réellement annoncée à l'avance. Si le résultat de janvier ne devient qu'un complément descriptif, il ne fournit pas une deuxième occasion de déclarer H23 confirmée. Toute extension future du suivi doit avoir une date choisie indépendamment des résultats, jamais « jusqu'à obtenir p < 0,05 ».

La faible puissance n'oblige pas à consommer la période aujourd'hui avec une chaîne incomplète. Elle oblige surtout à accepter qu'une étude de master puisse finir sans réponse statistique tranchée. Aucun seuil de frais, aucune moyenne choisie après coup, aucune addition des années de conception ne peut régler honnêtement cette contrainte.

## P7 — Temps réel : d'accord sous condition

Publier les paniers avant leur première utilisation et les juger aux enchères officielles est cohérent avec la limite du simulateur Paper. Il faut toutefois parler de **suivi prospectif simulé aux prix d'enchère**, pas d'exécution réelle mesurée.

Pour suivre aussi le test d'existence, publier les quintiles haut et bas, pas seulement les dix titres. Archiver le code, les entrées disponibles à la formation, les paniers, l'heure de publication et les consignes d'exécution. Une règle quotidienne qui peut suspendre un achat doit également être figée et journalisée avant l'ordre. Un simple fichier de paniers mensuels ne prouve pas la causalité de ces décisions quotidiennes. Une trace externe horodatée complète utilement le commit local.

Le suivi peut commencer au premier mois entier techniquement prêt, par exemple décembre. Il faut annoncer ce décalage par rapport à « du gel au 29/01/2027 » et ne pas reconstruire novembre après coup en l'appelant prospectif. Fixer également la dernière nuit mesurée, les positions bloquées et la convention de valorisation finale.

Les enchères officielles mesurent un prix ; elles ne mesurent pas les frais réellement subis, l'acceptation des ordres, le règlement des ventes ou la possibilité d'acheter les fractions d'action prévues par le modèle. Le compte théorique central peut rester conforme au protocole, fractions comprises, à condition d'être nommé ainsi. Un journal de faisabilité en actions entières est utile, mais secondaire et sans pouvoir de remplacer le résultat principal. La marge de 1,55 pb par côté reste un seuil de simulation contre un témoin facturé 1 pb, pas une preuve de rentabilité accessible à ce compte.

## La procédure que je proposerais

1. **Déclarer ce qui était déjà connu.** Consigner les résultats de H03 accessibles à l'équipe, les sources qui ont inspiré H23 et les écarts déjà autorisés. Ne pas redemander l'autorisation d'utiliser 2025–2026 qui figure déjà dans les documents ; faire trancher les nouveaux choix méthodologiques.
2. **Choisir une seule question et une seule population.** Retenir C si les métadonnées nécessaires peuvent être réunies ; sinon décider explicitement entre une cohorte B avec conclusion restreinte et le seul suivi prospectif. Aucune comparaison des rendements des voies concurrentes pour décider.
3. **Figer un premier complément avant la préparation de validation.** Il doit contenir les sources et leur priorité, les admissions, le raccord d'identité et d'ajustement, les dates de disponibilité des flags, les sorties, les cas incomplets, le périmètre du cache, les conditions d'arrêt et la séparation entre décisions et mesure. Figer aussi le calendrier de lecture et la liste des sorties autorisées.
4. **Préparer le lanceur hors validation.** Réutiliser les fonctions utiles ; séparer les entrées et sorties des fichiers de développement. H23 seule ne doit pas appeler la chaîne de news de H22 ni la chaîne des bénéfices par action. Un défaut de collecte ou de métadonnées doit être visible, pas remplacé silencieusement par une valeur favorable.
5. **Corriger la causalité, tester et faire relire.** Utiliser développement et données inventées. Faire la répétition 2023–2024, les tests de frontière et d'invariance depuis les données brutes. Publier les différences imposées par les corrections, sans chercher à retrouver un seuil de réussite.
6. **Préparer les fichiers de validation sous règles gelées.** Cette étape est à réaliser ultérieurement par l'équipe autorisée ; elle n'a pas été faite pour cette note. Limiter les sorties de contrôle aux schémas, dates, couverture, identités ambiguës et erreurs de collecte. Éviter d'afficher cours, scores, classements et trajectoires qui révèlent la performance de la période. Une préparation informatique peut calculer des champs indispensables sans les rendre consultables ni permettre de réglage.
7. **Figer l'état initial et les empreintes finales.** Reconstituer l'état de frontière depuis le développement corrigé ; vérifier le calendrier, avec 458 séances attendues et une règle explicite pour les observations manquantes. Enregistrer les empreintes des entrées finales, du code, de la configuration et du rapport vierge. Le manifeste indique aussi les données techniques de préchauffage qui ne participent pas aux statistiques de validation.
8. **Verrouiller le verdict avant toute première lecture.** Un contraste, une population, une fenêtre, un coût central, une convention de richesse, une famille, une direction attendue, une méthode d'incertitude et une liste de sensibilités. Prévoir le cas d'effet inversé et le cas non évaluable. Une seconde relecture vérifie ces éléments concrets ; elle n'ajoute pas de nouvelles branches d'analyse.
9. **Exécuter une fois, publier tout le rapport prévu.** Le rapport comprend estimation, intervalle de confiance à 95 %, effectif réellement utilisé, p, capitaux, coûts et sensibilités, couverture des enchères et observations exclues. Les deux moitiés et les années peuvent décrire le résultat ; elles ne proposent pas de verdicts alternatifs. Une erreur découverte ensuite impose une correction datée avec avant/après, pas un redémarrage prétendument vierge.
10. **Poursuivre le suivi prospectif sans adaptation.** Publier paniers et règles à temps, terminer à la date annoncée, présenter séparément ce qui a été réellement enregistré avant les événements. Préparer dès maintenant une conclusion d'article compatible avec chacun des résultats, y compris une validation indécise.

Le premier gel porte donc sur la méthode avant la préparation ; le second constate les empreintes des artefacts obtenus. Le second ne doit pas être l'occasion de choisir une méthode en regardant les résultats que le premier gel devait protéger. Les tableaux de qualité eux-mêmes ne doivent pas devenir un prétexte pour modifier les seuils d'admissibilité de H23.

## Ce qu'il ne faut surtout pas faire

- Rebaptiser le passé « intact » parce que H23 n'y a pas encore été calculée.
- Comparer A, B, C, plusieurs nettoyages ou plusieurs initialisations sur 2025–2026, puis retenir la meilleure.
- Supprimer rétrospectivement un ordre ou une perte sous le nom de « nettoyage prudent ».
- Faire dépendre l'univers de la survie à fin 2026, ou utiliser la liste des symboles du développement comme univers futur exhaustif.
- Lire octobre maintenant puis prolonger jusqu'à janvier seulement si la p est décevante ; tester les deux fenêtres et retenir celle qui réussit.
- Réduire les frais, modifier les cinq retards, passer au test unilatéral ou compter les actions comme indépendantes après lecture de la p.
- Sauver un résultat nul par une sous-période, les actions ordinaires seules, une hypothèse de sortie ou les prix des barres.
- Ajouter la conception à la validation pour obtenir de la significativité, ou présenter les trois scénarios de sortie comme une garantie couvrant le vrai résultat.

## Présenter honnêtement une validation « nulle »

Le mot `nulle` est un statut du registre. Il ne veut pas dire « effet égal à zéro ». Selon le protocole, il désigne normalement un capital nocturne supérieur au panier conservé sans confirmation statistique du contraste primaire. Si le capital ne dépasse pas le témoin, le statut prévu est `echec`, même avec une faible puissance. Dans les deux cas, distinguer le verdict de l'étude de ce qu'on peut affirmer sur l'existence d'un petit effet.

Texte possible, à compléter uniquement avec les sorties gelées :

> Sur la période 2025–2026, le contraste entre quintiles vaut [x] points de base par séance, avec un intervalle de confiance à 95 % de [borne basse ; borne haute] et une p de [p]. Le test fixé à l'avance ne confirme pas H23. Le portefeuille nocturne termine à [capital] contre [capital du panier conservé] sous l'hypothèse de 1 point de base de coût par côté ; cette différence de capitaux ne suffit pas à établir une supériorité reproductible. Le statut est « nulle » selon notre protocole.

> L'étude avait une faible puissance prévue : environ un tiers sous l'effet estimé en conception, à variabilité inchangée. Ce manque de précision limite la conclusion, sans constituer un argument en faveur de H23. La période avait déjà été consultée pour une autre étude ; elle n'est donc pas une validation entièrement vierge à l'échelle du projet. Le suivi prospectif, présenté séparément, porte sur [dates et nombre d'observations].

Puis interpréter **l'intervalle réellement obtenu** : contient-il zéro, une perte et un effet de taille comparable à la conception ? Écarte-t-il au contraire cet effet malgré une p non significative ? Un intervalle large dit « réponse imprécise » ; un intervalle suffisamment étroit peut limiter les effets encore plausibles. Pour affirmer qu'un effet économiquement utile est absent, il faudrait un seuil pertinent défini à l'avance et une analyse conçue pour l'exclure. Les 4 pb du protocole portent sur une autre mesure ; ils ne peuvent pas être transférés automatiquement au contraste haut moins bas.

L'article peut réussir scientifiquement avec ce résultat : il documente la différence entre une observation de conception, sa réplication limitée et une stratégie réellement négociable. Il ne doit conclure ni « l'effet est prouvé mais manque seulement de puissance », ni « les marchés sont imprévisibles ».

## Questions à trancher avec l'utilisateur avant le complément final

1. **Quelle affirmation veut-on pouvoir défendre ?** Une association nuit/jour sur données nettoyées, ou une stratégie dont chaque décision était possible à son heure ? Je recommande de rendre les décisions causales et de distinguer ensuite association et rentabilité.
2. **Quelle population accepte-t-on ?** Univers ouvert avec métadonnées minimales complétées, ou cohorte fin 2024 explicitement plus étroite ? Je recommande C ; si sa préparation est hors budget, B exige un changement de portée assumé.
3. **Quel usage exact de 2025–2026 a déjà influencé l'équipe ?** L'autorisation existe ; la question restante est la traçabilité de l'information déjà connue, nécessaire pour qualifier honnêtement la preuve.
4. **Confirme-t-on la convention de période d'I2 ?** Je recommande de transporter l'état existant et ses poids, plutôt que d'introduire discrètement un compte neuf.
5. **Accepte-t-on de corriger les décisions non causales avant validation ?** Cela doit inclure les quintiles et les horaires, pas seulement le compteur des achats top10 ; l'ancienne version, si conservée, reste descriptive.
6. **Quel calendrier et quel test unique retient-on ?** Je recommande lecture dès que la chaîne est prête, test bilatéral conservé, puis suivi prospectif séparé. Une fusion ou un test unilatéral exigerait un amendement décidé maintenant, sans verdict concurrent.
7. **Comment nommer les cas limites ?** Clarifier avant lancement l'effet inversé, les données insuffisantes et la non-robustesse aux sorties ; ne pas laisser le code inventer ces décisions après résultats.
8. **Quel engagement prospectif est réalisable ?** Qui publie les quintiles et le top10, à quelle heure, avec quelle preuve d'antériorité, à partir de quel mois ? Je recommande un engagement simple et vérifiable, sans présenter les prix officiels comme des coûts d'exécution mesurés.

## Résumé final

1. Le défaut prioritaire est la décision rétrospective via le nettoyage ; publier un compteur ne le corrige pas.
2. L'ouverture antérieure pour H03 limite l'indépendance revendicable de 2025–2026.
3. P1 peut changer les identités et les types du passé ; l'absence de SEC ne rend pas automatiquement les nouveautés inconnues.
4. Je préfère une extension ciblée avec identités stables ; B est une cohorte défendable, mais une question plus étroite.
5. H23 seule peut justifier une p brute ; conserver le test bilatéral et exiger le signe attendu.
6. Le début de janvier hérite du panier de décembre et de l'état des comptes ; un vague préchauffage ne suffit pas.
7. Ajouter environ 55 séances porterait la puissance de 31 % à seulement 34 % sous les hypothèses publiées.
8. Je recommande lecture après audit, puis suivi prospectif séparé, sans seconde chance de confirmation en janvier.
9. Les règles, les conditions d'arrêt et les sorties doivent être figées avant préparation, puis les empreintes avant lecture.
10. « Nulle » signifie absence de confirmation dans ce protocole ; publier l'intervalle et résister à toute analyse de sauvetage.

## Second tour

Les décisions acceptées au second tour restent acquises. **Je modifierais surtout A3 et B3 : l'écrêtage rétrospectif peut contaminer les montants des ordres, et « actif aujourd'hui » sélectionne les survivants.** Lecture de code seulement ; aucune donnée de validation ni aucun rendement consulté ou calculé. Le texte précédent est conservé intégralement.

**A1 — Sous condition.** Le masque du jour même est compatible avec une formation **après réception des données de clôture**, pour un premier ordre le lendemain soir. Le retournement n'est connu qu'après réception des données de la séance suivante, pas dès son ouverture. À chaque formation, reconstruire le signal avec les seuls diagnostics alors disponibles ; ne jamais réécrire un panier déjà formé.

Mais les trois autres flags ne sont pas automatiquement causaux : l'écart brut/ajusté utilise, dans `clean_universe.py`, des opérations situées jusqu'à sept jours après la séance. Une opération future peut avoir été annoncée auparavant, mais sa date d'effet ne prouve pas sa date de disponibilité. Les facteurs ajustés peuvent aussi être révisés. Il faut dater les informations utilisées, et tester le signal depuis les données brutes tronquées, neutralisation comprise. Sans historique des versions du fournisseur, annoncer cette limite de reconstruction. Un flag est une alerte ; son caractère artificiel ne découle pas de sa seule amplitude.

**A2 — Sous condition.** D'accord pour des instructions sans filtre tiré de la clôture encore inconnue. Les quantités et leur financement doivent aussi être déterminables avant l'échéance d'envoi, avec l'argent disponible ; une vente différée ne finance pas un achat anticipé. Les prix d'exécution doivent venir d'une couche distincte des matrices déjà masquées du signal.

Un cours présent dans une barre ne prouve pas une exécution à l'enchère. Distinguer enchère absente, donnée manquante chez le fournisseur et prix erroné. Une vente non exécutée laisse la position et son argent immobilisés selon la règle figée ; elle ne devient pas une vente à zéro rendement. Le repli sur une barre reste une approximation déclarée, pas une exécution constatée.

**A3 — Pas d'accord comme mesure primaire.** Plafonner les gains ne corrige pas les prix : une clôture d'achat artificiellement élevée crée une fausse perte que la règle conserve intégralement. Une alerte déclenchée après la vente à l'ouverture peut aussi supprimer un gain réalisé avant l'événement suspect. Il faut examiner les prix et droits effectivement concernés par la détention, pas seulement les dates civiles touchées.

Autre problème : si le capital ainsi corrigé sert à dimensionner les achats suivants, une information tardive change rétroactivement leurs montants. A3 agit alors sur les décisions malgré son étiquette « mesure seulement ». Même séparé des ordres, cet écrêtage n'est pas nécessairement prudent pour une **comparaison** : il peut pénaliser différemment nuit, jour, quintiles et panier conservé.

**Alternative :** prix d'enchère vérifiés et opérations correctement attribuées pour la mesure primaire ; mouvements extrêmes véritables conservés. Pour une clôture d'achat erronée, rechercher selon une procédure figée le vrai prix de la même enchère et de la même action, sans changer l'ordre prévu. Une ancienne action annulée et une action nouvelle ne sont pas une seule position. Si le prix reste indéterminé, le résultat de la transaction est indéterminé : ni achat gratuit, ni fausse perte certifiée, ni annulation fictive de l'ordre. Appliquer le traitement préenregistré des données insuffisantes. A3 peut rester une sensibilité descriptive, calculée sur des transactions figées et sans réinjecter son capital corrigé dans leur dimensionnement.

**A4 — Sous condition : (i) préférable à (ii), mais à modifier.** L'exclusion de toutes les séances flaguées sélectionne elle aussi les résultats : les flags dépendent précisément des mouvements étudiés. Déclarer cette exclusion ne la rend pas neutre. Ma mesure primaire conserverait les mouvements vérifiés et les prix corrigés selon une procédure commune ; seuls les prix non résolus resteraient manquants. Former les quintiles avant ce traitement, sans remplacer un titre exclu par un autre.

Calculer nuit moins jour sur les **mêmes couples titre-séance vérifiables**, puis comparer les quintiles ; publier les exclusions et les dénominateurs de chaque groupe. La conclusion demeure conditionnelle aux observations vérifiables si les absences sont sélectives. Une sensibilité avec les valeurs brutes du fournisseur peut être publiée, mais ne doit pas s'appeler « prix réels » lorsque leur validité est justement inconnue. (ii) écrête différemment les deux jambes et ne fournit pas une borne prudente du contraste.

**A5 — D'accord.** Publier l'avant/après, appliquer à la version corrigée la règle de passage déjà fixée, puis geler avant validation. Si elle ne passe plus, l'ancienne version ne justifie pas de consommer la validation pour la sauver. Les vérifications doivent porter sur les paniers, observations des quintiles, ordres, quantités et liquidités, pas seulement le capital final.

**B1 — Sous condition.** Le téléchargement neuf règle l'échelle du rapport entre décembre et janvier **dans ce nouveau fichier**. Il ne raccorde pas automatiquement les quantités et prix d'entrée ajustés des positions héritées du moteur de développement. Figer la conversion d'unités à la frontière, contrôler le recouvrement de 2024 et expliquer les révisions du fournisseur sans remplacer silencieusement le passé gelé. Une remise à l'échelle constante ne suffit que si les identités et les rapports de prix concordent.

Le 1er novembre n'est pas une garantie de préchauffage identique : la première nuit de novembre exige la clôture précédente. Le panier de décembre et l'état initial doivent rester ceux du rejeu prévu. Le manifeste doit aussi fixer paramètres et inventaire historique des symboles : télécharger seulement la liste actuelle oublierait des titres disparus pendant la validation.

**B2 — Sous condition.** Garder les identifiants convient si la continuité économique est prouvée, avec changements de symbole datés. Un changement de nom ne suffit pas à prouver qu'on détient toujours la même action ; annulation, nouvelle émission ou transformation de titre demandent un traitement explicite. Transporter aussi les positions encore bloquées à la frontière, même sans cotation récente : « encore coté fin 2024 » ne doit pas les faire disparaître du compte. Ne pas reclasser rétroactivement le développement avec les opérations ultérieures.

**B3 — Pas d'accord.** « Actif aujourd'hui » est un filtre de survie : une société introduite en 2025 puis disparue en 2026 serait exclue même pendant ses mois où elle était négociable. La condition « aucun autre titre sur la période » peut aussi exclure une ancienne société à cause d'une réutilisation ultérieure de son symbole. Même catégories de sortie ne signifie donc pas même population ni mêmes informations disponibles.

La vraie voie C exige des preuves d'identité et de type valables à l'admission, recherchées uniformément pour actifs **et inactifs**, avec découpage des réutilisations. Un nom actuel ne les remplace pas. **Avec les seules sources proposées en B3, je préfère la cohorte fermée fin 2024**, annoncée comme une restriction, suivie jusqu'au bout avec ses disparitions et sans filtre de survie ultérieur. Je conserve ma préférence pour C si les métadonnées historiques minimales sont obtenues ; je refuse cette imitation de C qui ajoute surtout les nouveaux survivants.

**B4 — Sous condition.** Les opérations connues peuvent expliquer les sorties, mais leur date d'effet ne donne pas automatiquement la date de paiement. Le code qui détecte la dernière cotation sur toute la série puis crédite une sortie dès la séance suivante doit être remplacé par une chronologie explicite de l'événement et de l'argent disponible. L'absence de SEC peut transformer une faillite en `unknown` à zéro au centre ; les trois scénarios ne couvrent pas nécessairement la vraie perte.

Pour une suspension finale, conserver la position sans libérer son argent. Le dernier cours est une valeur comptable devenue ancienne, pas une somme liquidable garantie ; signaler son ancienneté et appliquer la sensibilité de valorisation fixée d'avance. Ne pas déduire une disparition de la seule fin du fichier. Les cas non résolus suivent la règle de données insuffisantes, sans nouvelle hypothèse choisie après rendement.

**B5 — D'accord.** Ces contrôles réduisent le risque d'adaptation aux résultats. Leur format, les critères d'arrêt et les réponses aux anomalies doivent être gelés avant préparation ; une couverture décevante ne doit pas conduire à modifier la population ou les seuils. L'absence de tableaux de rendement ne corrige toutefois ni les filtres de survie de B3, ni les informations futures de A1/A3/B4.

**Dispositif retenu.** Un historique des informations disponibles alimente les signaux ; un compte distinct conserve les ordres et les flux effectivement simulables ; une procédure uniforme vérifie leurs prix sans modifier les décisions passées. Le test primaire utilise les prix vérifiés sans écrêtage des gains, avec une politique fixe pour les observations indéterminées. La population est soit une vraie C documentée pour actifs et disparus, soit la cohorte fermée choisie avant toute lecture. Le principal risque de B1–B5 est la sélection des survivants par B3 ; les raccords de compte et dates de sortie sont les deux autres points à auditer avant lancement.

### Résumé du second tour

1. A1 convient après clôture, à condition de dater aussi opérations et corrections ; « même jour » ne suffit pas.
2. A2 doit figer les montants avant l'ordre et distinguer absence d'enchère, de donnée et d'exécution.
3. A3 ne répare pas un prix faux et peut modifier rétroactivement les montants investis.
4. Pour A4, préférer les prix vérifiés sans écrêtage ; exclure seulement les cas non résolus et en limiter la conclusion.
5. A5 : publier les corrections et réappliquer la règle de passage sans possibilité de sauvetage.
6. B1 ne règle pas seul le raccord des positions héritées ; B4 doit dater la disponibilité des fonds.
7. B3 introduit un biais de survie : faute de vraies métadonnées historiques, préférer la cohorte fermée fin 2024.
8. B5 est utile, mais aucun aveuglement des sorties ne remplace une préparation causale des données.

## Troisième tour : dividendes exceptionnels

**Recommandation.** Aucune des quatre options ne suffit à valider un rendement économique. Je recommande des prix bruts et des opérations documentées, avec traitement séparé des quantités d'actions et des distributions. Le score principal peut alors reprendre le rendement économique des vingt nuits, conformément à la question initiale. À défaut, O1 peut subsister comme indicateur sur série ajustée, mais la mesure du portefeuille doit quand même être corrigée. O3/O4 ne réparent pas cette comptabilité.

**Constat local du 13/11/2026.** Dans `corporate_actions_dev.parquet`, le contrôle limité aux lignes dont toutes les dates renseignées sont dans 2016–2024 retrouve **12 132 opérations, aucune de type `cash_dividends`**, contre 241 `stock_dividends`, 732 `forward_splits` et 3 833 `reverse_splits`. Les deux autres lignes du fichier sont restées hors lecture par ce filtre. Ce contrôle ne mesure ni la fréquence des dividendes dans le marché, ni la complétude des fractionnements ; il montre que ce fichier n'est pas un registre vérifié des distributions en espèces. Aucun rendement de stratégie calculé ; aucune donnée de validation consultée.

**O1 — Sous condition pour le score ; pas d'accord pour la mesure économique.** Un indicateur sur prix ajustés peut servir à classer des titres, même s'il ne mesure pas leur gain économique exact. Il faut le nommer ainsi et établir sa disponibilité à la formation. En revanche, conserver une erreur connue dans le capital ne devient pas acceptable parce qu'elle est publiée. Le remplacement KDP/EDU est un constat local de l'audit, pas une borne de l'erreur sur tous les quintiles, toutes les opérations et la période future. La convention du fournisseur est ici inadaptée au calcul du gain sur le capital engagé ; cela ne prouve pas un prix d'enchère faux.

**O2 — Pas d'accord comme règle par défaut.** « Fractionnement non documenté » ne signifie pas « dividende ». Il peut aussi s'agir d'une distribution d'actions, d'une séparation d'activité, d'une fusion ou d'une révision du fournisseur. Un fractionnement modifie les quantités, sans créer la distribution en espèces que cette formule inventerait. Une opération peut combiner plusieurs composantes.

La formule de dividende implicite n'est utilisable qu'après identification d'une distribution pure en espèces et vérification de la convention du facteur ; elle sert alors surtout de contrôle du montant documenté. Attention aussi au prix de référence : le fournisseur peut calculer son facteur avec la clôture de la **barre**, tandis que le rendement du compte part du prix de l'**enchère**. Employer ce dernier pour déduire D peut déjà donner un montant inexact. L'absence de preuve sur l'opération doit produire un cas indéterminé, pas automatiquement un dividende.

**O3 — Défendable comme nouveau score, sous condition.** Un plafond fixé avant validation peut limiter l'influence d'une observation si ses entrées sont disponibles à la formation. Il ne garantit pas qu'une seule nuit ne change jamais le classement, notamment entre scores voisins. Il faut figer la borne, son éventuelle symétrie et son application avant le cumul. Choisir une borne pour faire sortir KDP, ou essayer plusieurs plafonds puis retenir le meilleur rendement de développement, ajoute des variantes. Je ne recommande pas cette complication pour résoudre une erreur comptable identifiable.

**O4 — Sous condition stricte, et seulement pour le score.** Une règle d'exclusion peut être causale si le changement du facteur est effectivement connu avant la formation et si X, la définition du changement et le minimum d'observations restantes sont fixés d'avance. Elle change la question en « nuits hors grandes opérations » et ne démontre pas que les nuits retirées sont fausses. Elle peut exclure des fractionnements parfaitement traitables. Avec le seul historique ajusté téléchargé aujourd'hui, la disponibilité passée du diagnostic n'est pas établie. Un filtre fondé sur une opération documentée à temps serait plus justifiable qu'un seuil appliqué à un facteur révisé sans historique de versions.

**Le facteur du jour n'est pas nécessairement connu à cette clôture.** La date de la barre n'est pas la date de publication de son ajustement. `night_data.py` lit `adj_close / close` depuis le fichier actuel, sans historique de versions ni preuve d'heure de disponibilité. Un simple décalage d'une séance ne répare pas une révision arrivée beaucoup plus tard. Pour H23, il faut établir ce qui était connu à la **formation mensuelle**, pas nécessairement dès la séance du détachement.

Il faut toutefois éviter l'excès inverse : une opération future qui multiplie les deux facteurs historiques par la même constante ne change pas leur rapport. Un réajustement rétrospectif n'implique donc pas automatiquement une fuite dans le score. Le risque porte sur les rapports effectivement révisés, les identités et les opérations manquantes. Des versions archivées, ou une reconstruction à partir d'annonces datées disponibles avant formation, permettent de le contrôler ; une troncature du fichier déjà révisé ne le démontre pas.

**Score et mesure : informations différentes, définition économique cohérente.** Le score ne peut utiliser que les faits disponibles avant la décision. La mesure peut reconstituer ensuite ce qui a effectivement été acquis, sans changer les décisions passées. Pour une distribution pure en espèces, sans autre opération simultanée, le rendement économique de la nuit est bien `(P1 + D) / P0 − 1`, à condition que le détenteur ait droit à D. Le compte doit enregistrer ce droit comme une somme à recevoir, puis comme liquidités seulement quand elle devient disponible. Vendre l'action le matin ne rend pas automatiquement le dividende réinvestissable le soir.

Pour KDP, les annonces retrouvées avant la formation rendent une reconstruction documentée possible ; elles ne remplacent pas la vérification des droits, du détachement et du paiement, particulièrement dans cette fusion. Il faut aussi traiter les fractionnements par changement de quantité et les distributions en titres par les actifs reçus. Cette comptabilité doit être commune au portefeuille nocturne, au panier conservé et à la mesure économique des quintiles. Une correction du seul score laisserait une autre erreur dans le verdict.

**Un seul chemin avant validation.** Figer une règle générale de recherche et de résolution des opérations, appliquée uniformément aux candidats ; vérifier sa couverture et sa cohérence sur le développement, sans rechercher un meilleur résultat. Les événements non résolus suivent une politique fixée d'avance, avec refus d'une conclusion économique si les données nécessaires manquent. Publier l'avant/après de la correction et réappliquer la règle de passage. Garder les autres conventions descriptives : ni O2, ni un plafond, ni un seuil X ne doit offrir une seconde chance de réussite. Il vaut mieux une conclusion limitée qu'un dividende inventé à partir d'une archive incomplète.

### Résumé du troisième tour

1. Corriger la comptabilité économique avec prix bruts, quantités et distributions documentées.
2. O1 peut définir un indicateur ; il ne justifie pas un capital calculé avec une erreur connue.
3. O2 invente des dividendes si les fractionnements ou autres opérations sont mal couverts.
4. O3/O4 changent le score, ajoutent des choix et ne réparent pas la mesure.
5. Un facteur daté du jour n'est pas une preuve de disponibilité ; les facteurs futurs communs peuvent néanmoins s'annuler.
6. Figer une seule correction générale avant validation et séparer dividende acquis de liquidités disponibles.
