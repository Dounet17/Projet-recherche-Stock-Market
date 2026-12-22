# H51 · Quand vaut-il la peine de changer d’action ?

**Conclusion du 22 décembre 2026.** Nous testerions une seule décision apprise. Quand H51 veut vendre une action qui satisfait toujours ses critères, une régression Ridge estime ce que rapporterait le changement, frais et délai de rachat compris. Le portefeuille suit H51 dans les autres cas. Cette piste répond à la demande d’un modèle unique qu’on peut observer en hausse et en baisse.

Quatre échanges entre Codex et Claude Opus 5.6 via Claude Code, avec `--model claude-opus-5-6 --effort xhigh`. Claude a reçu les règles et des chiffres agrégés. Codex a contrôlé les archives locales. **Aucun modèle entraîné ni nouveau résultat de performance.** Cette note prépare un éventuel protocole. Elle ne modifie ni H51 ni le registre.

## L’exemple du 1er février 2018

Le compte détient Microsoft. Amazon devient première sur les 126 dernières séances. Microsoft passe encore les deux filtres. [H51 centrale](../lab_2026-11/retail/RESULTATS.md) vend Microsoft le 2 février, attend deux séances entières et achète Amazon le 7 février. Le modèle envisagé aurait une seule question à trancher le soir du 1er février.

> Après les frais et les jours passés en espèces, le passage à Amazon devrait-il rapporter davantage que la conservation de Microsoft jusqu’à la prochaine décision exécutable ?

Aucun nom d’entreprise n’entre dans le modèle. Le nom sert à identifier l’action et à retrouver les cours disponibles à la date du choix. On ne connaît pas la réponse que le modèle aurait donnée.

**Pourquoi étudier cette décision ?** Sur 2018–2024, parmi les [10 000 comptes tirés au hasard](../lab_2026-11/retail/results/controls.csv) qui conservent les mêmes mois actifs et choisissent parmi les actions passant les filtres, 6 255 dépassent l’indice et 1 980 dépassent H51. Leur nombre médian d’ordres atteint 122 contre 54 pour H51. L’univers, les filtres et la fréquence de transaction pourraient déjà expliquer une part du résultat. Ces tirages partagent une seule histoire de marché.

Le risque inverse est de conserver trop longtemps un ancien titre. Les [périodes investies sur Nvidia](../lab_2026-11/controle_2026-12-21/rotations/attribution_h51.csv) représentent 12 283,71 USD des [16 402,54 USD d’avance de H51 centrale](../lab_2026-11/retail/AVANCE.md) selon la décomposition du projet. Rater un seul mouvement important pourrait effacer beaucoup de petites économies de frais.

## Ce qui a changé pendant la discussion

| Proposition discutée | Décision collective |
|---|---|
| Imiter les choix de H51 | Une imitation parfaite reproduit H51. On veut apprendre la conséquence du changement. |
| Reclasser chaque mois les sept lignes ou apprendre quand sortir | Laisser les dates de sortie à H51. Limiter le choix au titre détenu et au nouveau premier pour maîtriser les frais. En contrepartie, le modèle ne peut découvrir un troisième titre plus intéressant. |
| Prédire la probabilité de gagner le duel | Choisir le gain relatif en logarithme. Six gains de 1 % et quatre pertes de 5 % donnent une majorité de réussites et une perte totale. La régression reste sensible aux mois extrêmes. |
| Recalculer le modèle chaque janvier ou abandonner à un seuil de 20 désaccords | Geler les coefficients avant 2018 et publier le contrôle antérieur quel que soit son résultat. Le seuil proposé n’avait pas de justification statistique. |

L’apprentissage de classements relatifs a été étudié par [Poh et ses coauteurs](https://arxiv.org/abs/2012.07149). [Novy-Marx et Velikov](https://www.nber.org/system/files/working_papers/w20721/w20721.pdf) étudient l’intérêt de distinguer les règles d’achat et de conservation pour réduire les coûts. Leurs portefeuilles diffèrent du nôtre. Leurs résultats ne permettent pas de chiffrer le gain attendu ici.

## Ce que permettent les archives

La [vérification de couverture](couverture.py) retrouve, entre 1997 et 2017, 252 décisions, 31 publications de SPY et 28 identifiants historiques. Les 1 764 couples titre-mois ont tous 200 clôtures disponibles et appartiennent à l’indice le jour du signal. Le dépôt sélectionné est antérieur au premier jour civil du mois, selon les [documents archivés](../lab_2026-11/rotation_publique/results/links.csv).

| Bloc | Horizons mensuels complets | Mois avec choix sous H47 | Comparaisons avec le premier sous H47 |
|---|---:|---:|---:|
| 1997–2006 | 119 | 97 | 331 |
| 2007–2017 | 131 | 109 | 435 |
| 1997–2017 réunis | 251 | 207 | 772 |

Un horizon se termine après la première décision du mois suivant. Le bloc réuni récupère décembre 2006. Les 1 757 séries titre-mois du bloc réuni ont tous les cours de la vente théorique à la fin de l’horizon. Les [anciens classements de H47](../lab_2026-11/rotation_publique/PROTOCOLE.md) intègrent les distributions. Ces effectifs servent à dimensionner le problème. Il faudra les recalculer avec le signal hors dividendes de H51. Les comparaisons d’un même mois partagent le même premier et le même marché.

**Préalable déterminant.** Les [unités de prix](../lab_2026-11/dated_members/PROVENANCE.md) diffèrent selon les sources. Parmi les 1 764 fenêtres, 267 mêlent plusieurs sources et 175 contiennent une division signalée. Ces sous-ensembles peuvent se recouper et une division peut concerner plusieurs fenêtres. Vérifier les raccords, les divisions et les distributions sur les cours du signal et de la cible. Reproduire le [contrôle de concordance existant](../lab_2026-11/retail/PRIX.md) sur la période commune. Une clôture disponible ne garantit ni l’unité correcte ni une enchère exécutable.

| Compte H51 central déjà observé | Décisions | Cible en espèces | Un seul choix actif | Plusieurs choix actifs | Ancien titre encore admissible face au nouveau premier |
|---|---:|---:|---:|---:|---:|
| [2018–2024](../lab_2026-11/retail/results/decisions.csv) | 84 | 7 | 5 | 72 | 20 |
| [Janvier 2025 à novembre 2026](../lab_2026-11/retail/extension_2026-12-21/results/decisions.csv) | 23 | 0 | 1 | 22 | 8 |

La dernière colonne est incluse dans l’avant-dernière. Elle utilise la position du compte central à chaque décision. Dès son premier désaccord, le modèle pourrait détenir un autre titre et rencontrer un autre nombre d’occasions.

## Spécification proposée

1. **Décider après la première clôture du mois J.** Reprendre les sept lignes publiées et le [code de sélection de H51](../../src/retail.py). Désigner d’abord la plus forte progression de prix sur 126 séances parmi les lignes éligibles. Si cette première action échoue au test de progression positive ou au test du cours au-dessus de sa moyenne sur 200 clôtures, viser les espèces, même si une autre passe.
2. **Donner au modèle un choix précis.** Si le compte est liquide ou si son action sort de la liste admissible, suivre H51. Si le premier est déjà détenu, le conserver. Dans les autres cas, estimer l’avantage du changement. Passer au premier si le résultat est positif ou nul, conserver sinon. Chaque compte consulte sa propre position.
3. **Utiliser trois informations.** Progression de prix sur 126 séances, écart type des 63 derniers rendements journaliers logarithmiques et progression sur 21 séances. Les prix du signal tiennent compte des divisions, hors dividendes. Pour chaque variable, ranger les n titres passant les filtres du plus petit au plus grand, avec rang moyen à égalité. Ramener le rang entre −0,5 et +0,5 par `(rang − 1)/(n − 1) − 0,5`. Utiliser la différence entre le premier de H51 et l’autre titre.
4. **Construire les exemples anciens.** Chaque mois actif comportant au moins deux titres admissibles, comparer le premier à chacun des autres, supposé déjà détenu. Donner à chaque comparaison le poids `1/(n − 1)`. Chaque mois pèse ainsi une unité. Cette approximation inclut des titres que le compte n’aurait peut-être jamais détenus.
5. **Estimer l’écart de croissance.** Soit F la clôture suivant la décision du mois suivant. Soit G le facteur de croissance d’une unité investie, divisions comprises, avec les dividendes détachés après l’entrée et jusqu’à F conservés à part. La vente à J+1 libère les fonds pour un achat à J+4. Les deux positions sont valorisées en F avant de nouveaux ordres.

```text
cible = ln(0,9995 / 1,0005)
      + ln(G du premier entre J+4 et F)
      − ln(G du titre conservé entre J+1 et F)
```

La cible approche les frais de 0,05 % par côté. Le simulateur calculera séparément les flux des ordres effectifs, sans ajouter la prédiction au compte. Pour l’apprentissage, les clôtures anciennes restent une approximation qui ignore les refus, les actions entières et l’effet des changements sur les mois suivants.

**Outil proposé.** [Ridge de scikit-learn](https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.Ridge.html) avec trois écarts de rang et une colonne de 1, `fit_intercept=False`, poids ci-dessus et `alpha=12`. On minimise la somme des erreurs quadratiques moyennes par mois, augmentée de 12 fois la somme des carrés des quatre coefficients. Ce choix pénalise aussi la constante. Le nombre 12 est une convention de travail proposée par Claude, sans optimisation ni preuve de supériorité. La fixer avant mesure avec le reste du protocole.

## Comment conclure

- **Chronologie.** Un essai de développement entraîné sur 1997–2006, contrôlé sur 2007–2017. Ensuite, estimer une fois la même formule sur les seuls horizons terminés fin 2017 au plus tard. Geler les coefficients. Publier séparément 2018–2024 et [janvier 2025 à novembre 2026](../lab_2026-11/retail/extension_2026-12-21/RESULTATS.md), chacun avec 10 000 USD au départ. Distinguer pour la description les mois de hausse et de baisse de l’indice, sans fournir ce classement au modèle.
- **Comparaison équitable.** Reprendre les [règles d’exécution centrales](../lab_2026-11/retail/PROTOCOLE.md), dont les enchères disponibles depuis 2018, les actions entières, la limite à 105 %, les rejets et la liquidation. Avant 2018, signaler toute simulation sur clôtures comme approximative. Contrôler que des prédictions forcées à zéro reproduisent tous les ordres de H51 et que des prédictions toujours négatives reproduisent le témoin qui conserve systématiquement le titre encore admissible les mois actifs.
- **Question du papier.** Le capital net dépasse-t-il le S&P 500 Total Return sur les mêmes dates ? Présenter aussi SPY acheté et conservé avec les contraintes du compte. Pour attribuer un avantage au modèle, vérifier en plus qu’il dépasse H51 centrale et la conservation systématique. Publier les baisses maximales, les frais, le nombre de décisions modifiées, les contributions par titre et par période et l’incertitude des écarts mensuels appariés par blocs de mois. Une victoire portée par un titre mérite une conclusion prudente.
- **Limite.** H51 a été conçue après examen de 2018–2024. Les deux périodes récentes sont déjà connues du projet. Une estimation purement chronologique laisse subsister ce biais de conception. Pour une confirmation indépendante, il faudra dater et figer modèle, code, sources et critères avant de commencer une période réellement nouvelle.

Pour reproduire les décomptes depuis la racine du dépôt avec les archives locales, exécuter `venv/bin/python -IB reports/brainstorm_h51_2026-12-22/couverture.py`.
