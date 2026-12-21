# H34 et H35 · Peut-on sélectionner des paniers d’actions qui dépassent leur marché ?

Protocole du 21 décembre 2026, écrit avant toute simulation de portefeuille. Les deux hypothèses sont au [registre](../registre_hypotheses.csv). Une règle par hypothèse, sans sélection de paramètres par performance. Toutes les mesures sont rétrospectives.

**H34** combine deux façons de choisir des actions. La première privilégie celles qui ont gagné récemment. La seconde privilégie des sociétés à la fois rentables et peu chères par rapport à leurs capitaux propres. **H35** apprend quand donner un peu plus de place à l’une des deux. La comparaison entre H35 et H34 isole la valeur de cette adaptation.

Les portefeuilles publics de chercheurs fournissent des rendements avec dividendes. Ils donnent accès à plusieurs décennies et à plusieurs régions. Ils ne donnent ni l’historique des ordres par titre, ni une garantie que l’on pouvait acheter ces paniers aux prix implicites avec un compte de 10 000 USD. **L’unité d’investissement simulée est une part de panier théorique.**

## Origine des deux règles

- [Fama et French (2012)](https://www.sciencedirect.com/science/article/pii/S0304405X12000931) étudient la poursuite des hausses et l’effet des prix bas dans plusieurs régions. [Asness, Moskowitz et Pedersen (2013)](https://doi.org/10.1111/jofi.12021) documentent la complémentarité de ces deux effets. Leurs portefeuilles comportent des ventes à découvert. Ici, tous les placements sont acheteurs.
- [Novy-Marx (2013)](https://doi.org/10.1016/j.jfineco.2013.01.003) rapproche prix bas et rentabilité brute rapportée aux actifs. Nous utilisons la rentabilité d’exploitation rapportée aux capitaux propres disponible chez [French](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/Data_Library/32_ports_me_beme_op.html), dans l’esprit de [Fama et French (2015)](https://doi.org/10.1016/j.jfineco.2014.10.010).
- [Barroso et Santa-Clara (2015)](https://doi.org/10.1016/j.jfineco.2014.11.010) et [Daniel et Moskowitz (2016)](https://kentdaniel.net/papers/published/jfe_16.pdf) relient la vulnérabilité du momentum aux fluctuations et aux rebonds après de fortes baisses. La régression, les bornes, le délai et la combinaison retenus pour H35 sont nos choix.
- Les travaux sur les frais d’exécution aboutissent à des estimations très différentes selon les acteurs et les hypothèses, notamment pour le momentum. Voir [Frazzini, Israel et Moskowitz](https://www.aqr.com/insights/research/working-paper/trading-costs-of-asset-pricing-anomalies) et [Patton et Weller (2020)](https://www.sciencedirect.com/science/article/pii/S0304405X20300453). Les coûts ci-dessous sont des hypothèses exposées à des tests de sensibilité.

## Données et calendrier

La [bibliothèque de Kenneth R. French](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html) fournit les rendements mensuels simples en USD. Seule la section pondérée par capitalisation est retenue pour chaque tableau d’actions. Les valeurs sont exprimées en pourcentage dans les fichiers et divisées par 100 dans le programme. Une case est un groupe d’actions, reconstitué par French selon ses règles. Les titres des deux familles peuvent se recouper.

| Zone | Paniers de gagnants | Valeur comptable et rentabilité | Marché et facteurs | Calendrier |
|---|---|---|---|---|
| États-Unis | [6 cases](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/Data_Library/det_6_port_form_sz_pr_12_2.html) | [32 cases](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/Data_Library/32_ports_me_beme_op.html) | [Marché américain](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/Data_Library/f-f_5_factors_2x3.html) | Données depuis juillet 1963. Évaluation de janvier 1991 à décembre 2024. |
| Pays développés hors États-Unis | [6 cases](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/Data_Library/six_portfolios_momentum_developed.html) | [32 cases](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/Data_Library/th_2_portfolios_size_btm_profitability_developed.html) | [Marché régional](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/Data_Library/f-f_5developed.html) | Données depuis décembre 1990 selon la notice, même si le CSV présente une ligne en novembre. Évaluation de janvier 1991 à décembre 2024. |
| Pays émergents, contrôle descriptif | [6 cases](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/Data_Library/six_portfolios_momentum_emerging.html) | [4 cases](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/Data_Library/four_portfolios_btm_prof_emerging.html) | [Marché régional](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/Data_Library/f-f_5emerging.html) | Données depuis juillet 1991. Évaluation de janvier 1992 à décembre 2024. |

**Deux réplications principales** sur les États-Unis et les pays développés hors États-Unis. Les deux régions ont des sociétés différentes et des chocs économiques communs. Ne pas additionner leurs mois comme s’ils étaient indépendants. Les marchés émergents fournissent un contrôle supplémentaire distinct, dont la définition des groupes diffère. Le nombre de pays et la couverture historique peuvent évoluer. Les seuils de taille des États-Unis utilisent la médiane du NYSE, ceux des autres marchés reposent sur la part de la capitalisation totale. Une petite valeur n’a donc pas la même définition dans chaque région.

Deux fenêtres récentes descriptives commencent en janvier 2017, après publication des mécanismes retenus, et janvier 2018, au début du laboratoire. Pour distinguer les périodes sans chevauchement, on publie aussi les comptes de janvier 1991 (1992 pour les émergents) à décembre 2016. Chaque fenêtre démarre sur 10 000 USD avec achat et liquidation propres. Les modèles réutilisent l’information antérieure disponible à l’époque.

**Incident d’inspection.** Le contrôle initial des en-têtes s’arrêtait à une date immédiatement suivie d’une virgule. Des espaces dans les CSV internationaux ont laissé défiler des lignes brutes des séries développées hors États-Unis, y compris des valeurs postérieures à 2024, avant troncature de l’affichage. Les deux idées et leurs fenêtres principales avaient été communiquées auparavant. Aucun compte, classement ou rendement agrégé n’a été calculé. Le script définitif s’arrête dès décembre 2024, sans importer d’observations postérieures. Aucun jeu de validation réservé du projet n’a été ouvert. Les résultats américains et internationaux restent des réplications historiques. Les archives émergentes ont été ajoutées après l’incident comme contrôle de transfert sur un autre univers.

Le [manifeste](sources.json) identifie les archives et leurs extraits par SHA-256. Le lanceur vérifie les empreintes des CSV, le calendrier, les étiquettes et l’absence de données manquantes sur les colonnes utilisées. Seul le facteur CMA des émergents présente des manques entre juillet 1991 et juin 1992. Il sert à une analyse de risque secondaire qui omet ces mois. Les fichiers French sont des séries révisées depuis les dates étudiées. Leur disponibilité exacte et la connaissance des comptes publiés à chaque date ne peuvent pas être garanties pour les constituants individuels.

## Règles des portefeuilles

**Poche des gagnants, G.** Pour le mois t, French classe les actions selon la hausse cumulée de t−12 à t−2 inclus. Le dernier mois est exclu. Nous donnons une moitié aux petites valeurs du groupe haut et l’autre aux grandes valeurs du groupe haut. Le seuil haut correspond au 70ᵉ centile du groupe de référence de French. Les cases sont recomposées mensuellement.

**Poche des sociétés rentables à prix modéré, V.** À chaque fin juin, French compare les capitaux propres de l’exercice précédent à la capitalisation du mois de décembre précédent. Un ratio élevé implique un prix faible par rapport aux capitaux propres. La rentabilité d’exploitation est le résultat après coûts d’exploitation et intérêts rapporté aux capitaux propres. Dans chacun des deux groupes de taille, retenir les quatre intersections où les deux classements sont dans leur moitié supérieure, quartiles 3 ou 4. Même poids dans chacune des huit cases. Les portefeuilles sont reconstruits annuellement. Pour les pays émergents, French livre directement le croisement des deux moitiés par pays, sans séparation de taille. Prendre l’unique intersection haute sur les deux critères. Cette variation imposée par les données limite la comparaison.

**H34.** Au début de chaque mois, allouer 50 % à G et 50 % à V.

**H35.** Une régression linéaire pénalisée, dite *ridge*, cherche à prédire quel panier fera mieux que d’habitude par rapport à l’autre. L’objectif est la différence des rendements logarithmiques bruts de G et V, chaque poche remise à ses poids de référence en début de mois, puis centrée sur la moyenne d’apprentissage. Les cinq variables de la zone à prédire sont construites avec les mois se terminant à t−3, pour laisser deux mois calendaires complets entre la dernière observation et l’investissement.

1. Somme des rendements logarithmiques du marché sur 24 mois.
2. Écart-type des six derniers rendements logarithmiques du marché.
3. Produit du deuxième signal par l’indicateur de baisse du premier.
4. Somme des écarts logarithmiques entre G et V sur douze mois.
5. Écart-type des six derniers écarts logarithmiques entre G et V.

À chaque janvier, apprendre **uniquement sur les mois américains** documentés depuis juillet 1963 jusqu’à octobre de l’année précédente inclus. Les observations sans historique complet sont exclues de l’apprentissage. Centrer et réduire chacune des cinq variables sur l’apprentissage, en utilisant l’écart-type d’échantillon. Remplacer un écart-type nul par un, puis borner les valeurs réduites à [−3, 3]. Calculer les coefficients de la régression sans constante, par minimisation de la somme des erreurs quadratiques augmentée de 120 fois la somme des carrés des coefficients. La pénalité correspond à dix ans de données mensuelles fictives indépendantes à signal nul pour des variables standardisées orthogonales. Aucun réglage à partir des résultats.

Chaque mois, appliquer le modèle de l’année aux variables locales, avec les paramètres de normalisation américains. Si une zone manque de recul, conserver 50/50. Sinon la part de G vaut 0,5 + 50 × prévision en unité décimale, bornée entre 25 % et 75 %. Une prévision de +0,50 point mensuel atteint la borne haute. V reçoit le solde. Les poids prévus sont identiques dans tous les scénarios de frais. Les rapprochements contemporains des facteurs dans l’analyse de risque ne servent jamais à prévoir.

## Témoins et frais

Deux témoins principaux par région, complétés par H34 pour juger H35.

- **Marché.** Achat-conservation de l’indice large pondéré par les capitalisations, rendement simple égal à `Mkt-RF + RF`. Le marché américain couvre davantage d’actions que le S&P 500. L’indice n’a aucune provision de coût interne.
- **Panier passif.** Au départ, moitié à parts égales dans les six cases momentum, moitié dans toutes les cases de valeur et rentabilité. Laisser ensuite les poids dériver, sans arbitrage entre cases, jusqu’à la liquidation. La composition de chaque case continue d’évoluer. Ce témoin reprend le même univers de parts théoriques, avec les mêmes frais par famille.
- **Comparaison de H35 à H34.** Le mélange fixe impose que l’apprentissage apporte quelque chose au-delà des signaux choisis.

Décrire aussi l’ensemble des cases remis à ses poids neutres mensuellement, G seule, V seule, les cases sélectionnées par H34 puis conservées sans rotation des parts, et la même conservation des poids initiaux de H35. Diagnostic de taille sur marchés développés et américains avec la part de H34 attribuée aux grandes valeurs, ramenée à 100 %. Aucun de ces diagnostics ne remplace le candidat.

Les simulations portent sur des fractions de parts, sans dette, découvert ni impôt. Les achats et les ventes externes, y compris les deux extrémités, coûtent chacun 10 points de base du montant échangé, soit 0,10 %. À chaque arbitrage, la richesse investie après frais s’obtient en retirant de la richesse initiale le coût du montant absolu acheté et vendu pour atteindre les nouveaux poids. La liquidation finale convertit tout en espèces. Les coûts récurrents sont retranchés chaque mois par un multiplicateur égal à la racine douzième de (1 − coût annuel). Ils sont fixés à 1 % par an sur chaque case momentum, 0,5 % sur chaque case comptable. Ils représentent des provisions de renouvellement interne, sans prétendre mesurer les coûts historiques de milliers d’ordres.

Calculer les scénarios sans frais, central, et avec tous les coûts doublés. Comparer aussi les candidats au coût central à leurs témoins passifs totalement gratuits, et calculer la perte supplémentaire annuelle constante qui annulerait l’avance observée. Ces hypothèses peuvent rester trop favorables aux petites valeurs et aux marchés émergents.

## Inférence et décision

Pour chaque paire et chaque mois civil, calculer la différence des logarithmes des multiplicateurs nets. La somme donne le logarithme du rapport des capitaux finaux. Rééchantillonner les écarts appariés par blocs circulaires de douze mois, avec remise, 49 999 tirages, graine 3435. Réutiliser les mêmes dates de tirage dans les deux régions. Tester unilatéralement la supériorité au moyen des tirages recentrés sous moyenne nulle, avec correction d’une unité au numérateur et dénominateur. Publier l’intervalle bilatéral à 95 % par percentiles et les sensibilités à six et vingt-quatre mois. Les écarts rééchantillonnés conservent les poids et arbitrages du trajet réalisé. Ce procédé suppose une stabilité approximative et ne reproduit ni un nouvel apprentissage ni la dérive des poids sous un autre ordre des mois.

Pour H34 prendre **la plus grande des quatre probabilités p** correspondant aux deux témoins et aux deux régions principales. Pour H35 prendre la plus grande des six, H34 incluse dans chaque région. Corriger les deux p par la procédure de Holm, puis publier séparément la correction de Holm des p brutes de l’ensemble de la campagne commune. Le seuil est de 5 % pour cette dernière correction. L’extension émergente et les fenêtres récentes restent descriptives.

- **Échec** si un des deux témoins passifs principaux rejoint ou dépasse le candidat dans l’une des deux régions à coût central sur la fenêtre principale.
- **Réussite historique** si le candidat bat tous ses témoins principaux dans les deux régions à frais centraux et doubles et que la p corrigée sur la campagne franchit le seuil. Pour H35, battre aussi H34 dans ces deux scénarios.
- **Non concluante** dans les autres cas. Même une réussite historique ne suffit pas pour conclure à une méthode achetable. Une vérification sur titres individuels ou fonds réellement cotés et une mesure prospective restent nécessaires.

Publier les capitaux, la croissance annualisée composée, les pertes maximales depuis un sommet de fin de mois, la volatilité, le ratio de Sharpe des rendements excédant le taux à un mois des États-Unis, les frais, les fréquences de victoire sur fenêtres mobiles de cinq ans avec achat et liquidation propres, et la sensibilité aux périodes 1991–2016, 2017–2024 et 2018–2024. Ces fenêtres se chevauchent et ne constituent pas des répétitions indépendantes. Estimer à titre descriptif le rendement résiduel mensuel après prise en compte du marché, puis du marché et de cinq styles (taille, valeur, rentabilité, investissement et écart gagnants moins perdants), avec erreur type de Newey–West à six retards. Le rendement résiduel dépend des facteurs choisis.

## Commandes

Depuis la racine du dépôt, après vérification du registre et audit préalable.

```bash
venv/bin/python -I reports/download_global_factors.py
venv/bin/python -I tests/test_global_factors.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 venv/bin/python -I reports/run_global_factors.py
```

Le téléchargement se fait une fois sur une destination vide. En cas de révision des données de French, le lanceur refuse une photographie différente. La commande de simulation exige le statut `protocole_fige` pour H34 et H35 et un répertoire de résultats inédit. Les tableaux de sortie et contrôles synthétiques restent consultables après clôture du registre.
