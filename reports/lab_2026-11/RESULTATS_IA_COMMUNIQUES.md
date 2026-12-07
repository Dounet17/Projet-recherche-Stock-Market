# H26 · Peut-on prévoir une baisse après les résultats d'une entreprise ?

**3 décembre 2026.** Sur 13 304 annonces publiées en 2023–2024 par 2 529 émetteurs, lire les pièces SEC améliore la prévision obtenue avec le titre de la dépêche et les chiffres qu'il contient. Une prévision fixe, qui attribue à chaque annonce la fréquence historique de baisse de 48,90 %, fait presque aussi bien. Le gain face à ce témoin est incertain. H26 est classée **non concluante** selon le seuil fixé avant les calculs. [Protocole](PROTOCOLE_IA_COMMUNIQUES.md) · [Comparaisons appariées](earnings_documents/comparisons.csv)

## Ce que le modèle pouvait savoir

Pour chaque annonce, nous avons attendu que la dépêche et le dépôt SEC soient tous deux disponibles. Nous avons pris la première ouverture régulière survenant au moins 15 minutes plus tard, puis mesuré si l'action avait baissé entre cette ouverture et celle située cinq séances après. Une annonce du vendredi soir peut ainsi faire entrer l'action le lundi matin. Le mouvement de cours survenu avant cette ouverture est déjà passé.

Les modèles ont appris sur **20 800 annonces de 2018–2021**. Les **6 265 annonces de 2022** ont servi à ajuster le niveau des probabilités. Les paramètres ont ensuite été appliqués tels quels à 2023–2024. Chaque période se termine après la dernière réponse qui lui appartient. L'expérience avait le statut de développement rétrospectif, la période ayant déjà servi à d'autres travaux du projet. [Effectifs et dates](earnings_documents/summary.json)

Le premier modèle apprend des bénéfices par action, des ventes, des écarts aux estimations citées et de leur base comptable. Le deuxième lit aussi les mots et le ton du titre. Le troisième conserve ces informations et lit tous les mots des pièces SEC archivées. FinBERT évalue en outre le ton d'un passage localisable, en priorité sur les perspectives données par la direction. Les probabilités de baisse sont apprises à partir des cours ultérieurs des anciennes annonces. L'emplacement du passage et l'identifiant du dépôt figurent dans chaque prévision. [Audit des sources](AUDIT_IA_COMMUNIQUES.md) · [Prévisions individuelles](earnings_documents/predictions.csv.gz)

## Résultat sur les mêmes 13 304 annonces

Le score de Brier mesure l'erreur des probabilités. Une valeur plus petite indique une meilleure prévision. Le taux de direction correcte utilise un seuil de 50 %. L'AUC mesure la capacité de classement. Un classement aléatoire obtient en moyenne 0,50.

| Informations disponibles | Brier ↓ | Probabilité moyenne de baisse | Directions correctes | AUC |
|---|---:|---:|---:|---:|
| Fréquence historique de baisse | 0,249908 | 48,90 % | 50,97 % | 0,500 |
| Chiffres de la dépêche | 0,250164 | 47,12 % | 51,32 % | 0,519 |
| Titre de la dépêche, chiffres inclus | 0,250606 | 46,56 % | 50,97 % | 0,479 |
| Communiqué SEC, titre et chiffres | **0,249717** | 46,84 % | 51,17 % | 0,533 |

Il y a eu **6 523 baisses, soit 49,03 %** des annonces. Le communiqué a donné 26 directions correctes de plus que le témoin fixe. Ses probabilités sont restées entre 40,94 % et 53,28 %. Sur les 388 annonces pour lesquelles il prévoyait au moins 50 % de risque, il annonçait en moyenne 50,55 % et il y a eu 53,35 % de baisses. Sur les 12 916 autres, il annonçait 46,73 % pour 48,90 % observées. [Métriques](earnings_documents/metrics.csv) · [Calibration](earnings_documents/calibration.csv)

| Témoin comparé au communiqué | Gain de Brier du communiqué | Intervalle à 95 % | p unilatérale après Holm |
|---|---:|---:|---:|
| Fréquence historique | +0,000191 | −0,001553 à +0,002076 | 0,4239 |
| Chiffres | +0,000447 | −0,000011 à +0,000892 | 0,0488 |
| Titre et chiffres | +0,000889 | +0,000338 à +0,001410 | 0,0003 |

Les intervalles sont bilatéraux. Les trois tests de supériorité sont unilatéraux et corrigés ensemble. Les 9 999 tirages portent sur des blocs de deux mois, pour que les annonces contemporaines et les fenêtres de cinq séances qui se recouvrent restent groupées. Il fallait franchir le seuil sur **les trois témoins**. L'écart avec la fréquence historique est compatible aussi bien avec un léger gain qu'avec une légère dégradation. [Résultats détaillés des tests](earnings_documents/comparisons.csv)

![À gauche, le gain du communiqué face à la fréquence historique a un intervalle qui traverse zéro. À droite, la probabilité prévue reste voisine de 47 % malgré les écarts de fréquence observés entre régimes.](earnings_documents/comparaison_h26.png)

## Ce qui se passe quand le marché baisse

| Situation | Annonces | Baisse de l'action observée | Baisse prévue par le communiqué | Brier communiqué | Brier fréquence historique |
|---|---:|---:|---:|---:|---:|
| SPY sous sa moyenne des 200 clôtures dès l'entrée | 495 | 27,47 % | 45,94 % | 0,231144 | 0,245161 |
| SPY au-dessus ou au niveau de cette moyenne | 12 809 | 49,86 % | 46,87 % | 0,250434 | 0,250091 |
| SPY baisse ensuite sur les cinq séances | 4 765 | **61,24 %** | **46,71 %** | 0,257803 | 0,252596 |
| SPY monte ou reste stable sur les cinq séances | 8 539 | 42,22 % | 46,91 % | 0,245204 | 0,248408 |

La faiblesse déjà observable à l'entrée ne concernait que **16 dates d'entrée distinctes** sur 452. Les fenêtres correspondantes ont ensuite connu un rebond moyen de SPY de 3,70 %, pondéré par le nombre d'annonces. Lorsque SPY a effectivement perdu sur les cinq séances, les actions annonçant leurs résultats ont perdu en moyenne 2,08 %, contre 1,48 % pour SPY. Le modèle a alors sous-estimé la fréquence des baisses d'environ **14,5 points**. Ce dernier regroupement exige de connaître les cinq séances suivantes. [Détail des régimes](earnings_documents/metrics.csv) · [Étude de Marc sur les portefeuilles](MARCHES_EN_BAISSE.md)

## Couverture et portée

- Sur 68 728 dépêches admissibles, le rapprochement avec les pièces SEC datées fournit 48 594 paires distinctes. Le filtre de liquidité de la veille en écarte 8 218. Cinq fenêtres chevauchent les bornes temporelles et il manque le cours d'entrée de deux actions. Il reste 40 369 annonces sur les trois périodes, dont 6 547 évaluées en 2023 et 6 757 en 2024. [Couverture annuelle](earnings_documents/coverage.csv)
- Parmi les 13 304 annonces évaluées, 405 concernent 140 titres disparus à fin 2024. Deux sorties de cote interviennent pendant les cinq séances. Les trois scénarios de valeur à la sortie donnent le même sens de variation pour ces deux observations. Sur l'ensemble de la période évaluée, l'action a sous-performé SPY dans 53,54 % des annonces. [Sensibilité des sorties](earnings_documents/exit_sensitivity.csv)
- Tesla fournit sept annonces évaluables sur ces deux années, dont trois suivies d'une baisse. Ce petit effectif limite l'interprétation propre à Tesla et l'étude porte sur les publications des entreprises. La réaction aux posts de Musk a fait l'objet d'une expérience distincte. [Résultats Musk et Tesla](../Backtest_Musk_Tesla_2026-10-25.md)
- Les pièces ont été collectées lors d'une étude antérieure et leur couverture varie selon l'émetteur et l'année. Les chiffres d'estimation proviennent de la dépêche. Le texte disponible représente les pièces EX-99 admissibles, parfois avec plusieurs tableaux ou des diapositives. L'aplatissement du HTML et le choix d'un seul passage pour le ton limitent la lecture sémantique. Les cours d'ouverture quotidiens sont des marques de marché. Cette étude ne calcule aucun capital de portefeuille.

Le calcul a utilisé le GPU local pour FinBERT et le CPU pour les trois classifieurs. **Le coût sur Modal est de 0 €.** Après l'apprentissage, une collision de noms entre le titre source et la colonne de probabilité a interrompu l'export avant le calcul des scores. La reprise a utilisé les mêmes poids sauvegardés. La lecture des résultats a eu lieu une fois. La relecture de code a été effectuée par l'auteur et les tests automatisés couvrent les fuites temporelles identifiées. Un contrôle direct a retrouvé les deux dates de bourse des 13 304 prévisions, les rendements de 80 annonces tirées avec la graine 2603 et leurs 80 témoins SPY dans les barres sources. Une seconde relecture indépendante reste à documenter. [Journal d'audit](AUDIT_IA_COMMUNIQUES.md)

## Vérification

Depuis la racine du dépôt, ces commandes recalculent les scores à partir des prévisions figées, reproduisent la figure et exécutent les contrôles synthétiques.

```bash
venv/bin/python reports/run_earnings_documents.py --verify
venv/bin/python reports/plot_earnings_documents.py
venv/bin/python -m unittest discover -s tests -p test_earnings_documents.py
```

Le gel scientifique est dans `f8e1f92`, le code d'apprentissage dans `46efda0` et la reprise de l'export dans `78a1731`. À ce dernier commit et avec les mêmes sources, la préparation complète utilise `reports/prepare_earnings_documents.py`, puis `reports/score_earnings_passages.py` dans l'environnement PyTorch local et enfin `reports/run_earnings_documents.py`. Les fichiers de données et les prévisions possèdent chacun une empreinte SHA-256. [Empreintes des données](earnings_documents/inputs_sha256.json) · [Empreintes des résultats et des modèles](earnings_documents/summary.json)
