# Une sélection d’actions peut-elle battre l’achat-conservation ?

*Études H32 à H45 du laboratoire ASI · 21 décembre 2026*

[Synthèse PDF, 4 pages](SYNTHESE_PASSIVE.pdf) · [Comparateur interactif hors ligne](../../web/comparaison_passive.html) · [Résultats en euros](change_eur/RESULTATS.md) · [Registre](registre_hypotheses.csv)

**Une règle passe deux tests historiques face aux marchés locaux. Aucun des quatorze essais ne démontre qu’on puisse durablement faire mieux qu’un placement dans le S&P 500 ou le Nasdaq-100 avec les ordres du projet.** La distinction est importante pour la question du mémoire.

La piste la plus solide consiste à répartir les actions entre **gagnants récents, entreprises rentables et entreprises bon marché**. Dans les séries académiques, elle devance deux placements passifs dans les 34 pays dont les données sont complètes sur la période de leur groupe. En commençant en 2017, elle ne garde cette double avance que dans 25 pays. Les gains viennent surtout des groupes choisis. Rétablir leurs proportions chaque mois laisse moins d’argent au terme des deux études que conserver les mêmes groupes.

## Que deviennent 10 000 USD ?

Chaque colonne repart de 10 000 USD. Comparer les lignes d’une même colonne. La première couvre 34 ans et la seconde 20 ans. Les revenus sont réinvestis, les montants sont nominaux, nets des coûts modélisés, avant impôts.

| Placement | [18 pays développés hors États-Unis, 1991–2024](country_styles/RESULTATS.md) | [16 autres pays, 2005–2024](market_transfer/RESULTATS.md) |
|---|---:|---:|
| **Sélection à trois critères** | **321 703 USD** | **62 755 USD** |
| Marchés locaux achetés et conservés | 147 864 USD | 42 488 USD |
| Panier neutre des trois classements | 177 757 USD | 43 799 USD |
| Mêmes groupes sélectionnés, sans arbitrer entre eux | 334 159 USD | 62 813 USD |
| Ensemble des pays développés, États-Unis compris | 162 538 USD | 48 763 USD |
| S&P 500 dividendes réinvestis | 351 218 USD | 71 750 USD |
| Rendement annuel composé de la sélection | 10,75 % | 9,62 % |
| Rendement annuel composé des marchés locaux | 8,24 % | 7,50 % |
| Perte maximale de la sélection depuis un sommet de fin de mois | −60,8 % | −58,1 % |
| Perte maximale des marchés locaux | −60,9 % | −58,9 % |

Le rendement annuel composé est le taux constant qui aurait donné le même capital final. La perte maximale mesure le recul entre un sommet et un creux ultérieur. **Le gain moyen n’apporte presque aucune protection lors de la crise de 2008.** Une perte de 60 % transforme 10 000 USD en 4 000 USD. Il faut ensuite gagner 150 % pour retrouver le capital initial.

Les deux cibles annoncées avant le test étaient les marchés locaux et le panier neutre. La [comparaison avec d’autres indices](passive_indices/RESULTATS.md) répond à une autre question, celle du placement qu’un investisseur aurait pu préférer. Elle a été ajoutée ensuite. Les indices externes sont sans courtage, avec des pays, des devises et des pondérations différents. Le [S&P 500 Total Return](https://finance.yahoo.com/quote/%5ESP500TR/history/) inclut les dividendes. Les [34 rendements annuels recalculés](passive_indices/annual_check.csv) concordent à l’arrondi près avec les tableaux de S&P Dow Jones Indices. [Vérification, choix de l’indice et chronologie des publications pour l’article](passive_indices/REPERES_ARTICLE.md).

## Comment reproduire la règle

Dans chaque pays, classer les actions séparément selon trois critères. Pour chacun, le fournisseur détermine les seuils séparant trois groupes égaux après avoir écarté les très petites actions. Il réintègre ces dernières en utilisant les mêmes seuils. Retenir le groupe supérieur, qui peut donc contenir plus ou moins d’un tiers des actions. Une entreprise peut figurer dans plusieurs groupes.

| Part du capital | Critère | Calcul |
|---:|---|---|
| 50 % | Performance récente | Rendement cumulé des onze mois précédant le mois le plus récent, que l’on ignore |
| 25 % | Rentabilité d’exploitation | Résultat avant intérêts, impôts et amortissements (EBITDA), diminué des intérêts, rapporté aux capitaux propres ajustés |
| 25 % | Prix faible par rapport aux comptes | Capitaux propres rapportés à la valeur boursière, en privilégiant les rapports élevés |

La [documentation du fournisseur, sections 2 et 10](https://data.jkpfactors.com/documents/Documentation.pdf) détaille les variables `ret_12_1`, `ope_be` et `be_me`. Les valeurs comptables sont retraitées. Le [code de calcul des montants](https://github.com/bkelly-lab/jkp-data/blob/5795c66cb9296da342b1910a8a972808375be196/src/jkp/data/aux_functions.py#L4781-L4801) et le [calcul du ratio](https://github.com/bkelly-lab/jkp-data/blob/5795c66cb9296da342b1910a8a972808375be196/src/jkp/data/aux_functions.py#L6172) permettent de distinguer cet indicateur du résultat d’exploitation déclaré dans les comptes SEC de H44.

1. Diviser le capital à parts égales entre pays au départ. Par exemple, pour H43, chacun des 16 pays reçoit 625 USD avant frais. Les poids des pays évoluent ensuite librement.
2. Chaque mois, rétablir les proportions 50/25/25 à l’intérieur de chaque pays. Le fournisseur renouvelle les titres des groupes et les pondère en fonction de leur valeur boursière, en plafonnant la valeur utilisée au 80ᵉ percentile des capitalisations de la Bourse de New York.
3. Prélever 0,10 % par achat et par vente, y compris à l’entrée et à la liquidation. Provisionner 1 % par an sur le groupe de performance et 0,50 % sur chacun des deux groupes comptables pour le renouvellement des titres. Les frais réels ne sont pas observés. Les parts sont fractionnables, sans emprunt ni vente à découvert.
4. Comparer avec un achat unique de chaque **marché local**, pondéré par capitalisation, et un **panier neutre** qui achète les trois tiers de chaque classement au lieu de choisir le meilleur. Le premier ne paie que l’entrée et la sortie. Le second supporte également les provisions de renouvellement.
5. Pour isoler l’utilité des arbitrages, acheter une fois les mêmes trois groupes sélectionnés, puis laisser leurs poids évoluer. Les entreprises composant ces groupes changent toujours. Cette comparaison diffère du maintien des mêmes actions individuelles jusqu’au terme.

L’idée rapproche les résultats sur le prix et la poursuite des hausses d’[Asness, Moskowitz et Pedersen](https://doi.org/10.1111/jofi.12021) et ceux sur la rentabilité de [Novy-Marx](https://doi.org/10.1016/j.jfineco.2013.01.003). L’indicateur de rentabilité et les poids retenus ici sont des choix de l’étude. La première version, [H34](global_factors/RESULTS.md), regroupait les entreprises à la fois rentables et peu chères, avec des portefeuilles de [Kenneth French](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html). Après H34 et le test sur fonds H38, H42 a séparé ces deux critères et mesuré le résultat pays par pays avec [Global Factor Data de Jensen, Kelly et Pedersen](https://jkpfactors.com/data). H43 a repris la règle inchangée sur 16 pays supplémentaires.

## Quel critère contribue le plus au gain ?

Les gagnants récents pèsent la moitié du portefeuille. Ils représentent **64,9 % et 66,8 % de l’avance annuelle moyenne avant les coûts propres aux groupes**. Ils apportent la plus grande contribution dans 31 pays sur 34. Le prix bas domine au Japon, en Chine et au Qatar. Ces parts portent sur la croissance logarithmique du pays moyen, dont les contributions s’additionnent. Elles ne donnent pas la performance que l’on aurait obtenue avec un seul critère.

Sur les 18 pays de H42, les contributions cumulées en dollars atteignent +165 501 pour les gagnants, +34 523 pour la rentabilité et +36 543 pour les prix bas. L’effet du renouvellement et des arbitrages, intérêts composés compris, retire 62 729 USD. On retrouve l’écart de 173 838 USD sur les marchés locaux. [Décomposition des gains et des frais](style_attribution/RESULTATS.md)

## Le résultat résiste-t-il à un autre point de départ ?

![Écart de croissance annuelle au marché pour chaque pays, durée intégrale et départ en 2017](style_checks/pays.png)

**La France change de signe.** Sur 1991–2024, 10 000 USD deviennent 233 825 USD avec la règle contre 125 702 USD pour le marché français. En démarrant en 2017, les soldes tombent à 15 034 et 18 539 USD. Avec ce même départ, les deux portefeuilles internationaux finissent à 18 151 et 20 106 USD, devant leurs marchés locaux mais derrière les 23 492 USD du marché développé et les 30 177 USD du S&P 500.

| Nouveaux départs sur cinq ans | 18 pays | 16 autres pays |
|---|---:|---:|
| Devant les deux références locales | 316/349 | 181/181 |
| Devant les trois groupes conservés | 174/349 | 97/181 |
| Devant le S&P 500 | 124/349 | 51/181 |
| Perte d’argent en valeur nominale | 13/349 | 3/181 |

Chaque mois possible fait l’objet d’un nouveau placement initial, frais compris. Sur dix ans, les portefeuilles internationaux dépassent leurs deux références locales pour les 289 et 121 départs disponibles. Ces périodes ont presque toutes leurs observations en commun avec la période voisine. Elles ne constituent pas des répétitions indépendantes. [Toutes les durées, pertes et dates](style_windows/RESULTATS.md) · [Départs mensuels dans le comparateur](../../web/comparaison_passive.html)

**Coûts et choix des pays.** Si l’on double les frais de la sélection et rend les deux références gratuites, les comptes internationaux gardent leur avance, mais seulement 23 pays sur 34 gagnent encore individuellement. La couverture continue a été vérifiée rétrospectivement. Elle retient 18 pays sur 22 pour H42 et 16 sur 44 pour H43. Pour H43, sélectionner les pays disponibles en 2004 introduit notamment la Russie. Même sous l’hypothèse d’une perte totale de la position russe à la première lacune, le compte finit à 58 721 USD contre 40 736 USD pour les marchés. [Contrôles des frais](style_checks/RESULTATS.md) · [Autre liste de pays](market_transfer/RESULTATS.md)

## Peut-on acheter ces portefeuilles ?

**Le principal obstacle se situe dans les données.** La [procédure publiée de JKP](https://github.com/bkelly-lab/jkp-data/blob/5795c66cb9296da342b1910a8a972808375be196/src/jkp/data/aux_functions.py#L10777-L10837) exige un rendement du mois suivant renseigné et prévoit de limiter certains rendements extrêmes. La disponibilité ultérieure d’un prix peut donc influer sur les titres retenus. Les [33 552 rapprochements de séries](style_checks/RESULTATS.md) confirment les classements et les dates chez ce fournisseur. Ils ne prouvent pas qu’un investisseur pouvait reconstituer ces paniers en temps réel. Les deux études partagent le fournisseur et vingt années.

### Les années 2018–2024 du projet

Le tableau juxtapose les expériences distinctes. Les fonds cotés sont des produits qui s’achètent comme des actions. SPY suit le S&P 500, QQQ le Nasdaq-100. Les cours d’ouverture ou de clôture, frais et traitements des dividendes varient selon l’expérience.

| Investissement initial de 10 000 USD | Règle | Achat-conservation comparable | Autre repère |
|---|---:|---:|---:|
| [H42, 18 pays, théorique](style_windows/project.csv) | 13 900 | 13 365, marchés locaux | 24 770, S&P 500 |
| [H43, 16 autres pays, théorique](style_windows/project.csv) | 16 059 | 13 752, marchés locaux | 24 770, S&P 500 |
| [H42, États-Unis seuls, théorique](style_windows/project.csv) | 19 440 | 23 123, marché américain | 24 770, S&P 500 |
| [H44, actions américaines et rapports annuels](stock_styles/RESULTATS.md) | 21 959 | 23 947, 168 actions initiales | 24 640, SPY |
| [H38, fonds cotés américains](factor_etfs/RESULTS.md) | 20 572 | 20 601, mêmes fonds | 24 438, SPY |
| [H38, fonds développés hors États-Unis](factor_etfs/RESULTS.md) | 14 358 | 14 291, mêmes fonds | 13 485, IDEV |

**H44** refait les trois classements à partir des prix et des rapports annuels 10-K déjà déposés auprès de la SEC. Sa mesure de rentabilité divise le résultat d’exploitation publié (`OperatingIncomeLoss`) par les capitaux propres (`StockholdersEquity`). Le programme sélectionne en moyenne 150 titres chaque mois. Les ordres simulés passent à l’ouverture suivante. Les actions d’un même groupe ont un poids égal. Sans fractions d’actions, le compte tombe à 13 133 USD, faute de pouvoir acheter de nombreuses petites lignes. Conserver les titres choisis au tout premier classement donne 26 714 USD, mais ce témoin perd sur le nouveau départ de 2023. [Vérification de 126 comptes et des ordres](stock_styles/VERIFICATION.md)

**H38** utilise MTUM, QUAL et VLUE aux États-Unis, IMTM, IQLT et IVLU ailleurs. Leurs critères ne reproduisent pas exactement ceux de JKP. Le gain de 67 USD sur les mêmes fonds conservés hors États-Unis reste faible. Aucun gain du rééquilibrage n’est établi aux États-Unis. Les différences de période, de pays, de pondérations, de données et de frais empêchent d’attribuer l’écart avec H42 à une seule cause.

## Quels autres résultats méritent l’attention ?

### Les dix actions en tendance, meilleur témoin exploratoire du projet

Chaque fin de mois, retenir les 50 émetteurs admissibles les plus liquides. Classer chacun par le rapport entre sa variation logarithmique quotidienne moyenne sur 125 séances et la dispersion de ses variations. Acheter les dix premiers à parts égales à l’ouverture suivante. Ce score privilégie une progression élevée au regard des fluctuations du titre.

Sur 2018–2024, ce témoin T atteint **47 663 USD**, contre 32 772 USD pour les 50 initiaux et 34 633 USD pour QQQ. H32 ajoute la régularité des hausses et la proximité du sommet annuel et atteint 38 572 USD. H33 combine le score avec la réaction aux annonces de résultats déposées auprès de la SEC et donne 36 577 USD. La complexité supplémentaire coûte de l’argent ici. Nvidia, Tesla et Zoom expliquent 65,9 % de l’avance de T sur SPY. Ce témoin avait un rôle de comparaison et n’est pas promu après observation. [Sélections, frais et contributions](liquid_fusion/RESULTATS.md)

La [contre-épreuve sur les membres historiques du S&P 500](historical_members/RESULTATS.md) utilise une [archive publique de compositions datées](https://github.com/Johnbrick123/sp500-data/releases/tag/snapshot-2026-12). Les volumes incomplets imposent un univers différent des 50 actions liquides. De 1971 à 2015, retenir les 20 % les mieux classés donne 7,88 % par an après coûts, contre 10,34 % pour l’indice. Garder les gagnants tant qu’ils restent dans les 40 % de tête donne 10,67 %, mais perd avec des frais doubles. Les distributions et sorties sans cours sont imparfaitement documentées.

### Une règle simple sur le Nasdaq-100

[H36](index_rotation/RESULTATS.md) combine la [moyenne à dix mois étudiée par Faber](https://mebfaber.com/2017/12/13/episode-86-quantitative-approach-tactical-asset-allocation/) et la [force relative des secteurs défensifs](https://cmtassociation.org/wp-content/uploads/2025/08/2014-bilello-gayed.pdf). Détenir QQQ sauf si sa valeur dividendes réinvestis est sous cette moyenne et qu’au moins deux secteurs parmi la consommation courante, la santé et les services aux collectivités le dépassent sur six mois. Dans ce cas, détenir des espèces. Décision à la fin du mois, transaction à l’ouverture suivante.

Sur 2000–2024, H36 atteint **97 409 USD contre 63 210 USD pour QQQ** et sa pire perte passe de 83,1 % à 50,5 %. Le début de période explique l’avance. La règle ne gagne que 55 des 241 comparaisons sur cinq ans. Sur un secteur technologique de substitution en 1928–1998, [H39](sector_transfer/RESULTATS.md) atteint 9,27 % par an, contre 11,31 % pour la conservation. La rotation entre le Dow Jones et le Nasdaq-100 [H37](index_rotation/RESULTATS.md) ne dépasse pas son panier passif.

### Que change l’apprentissage automatique ?

[H35](global_factors/RESULTS.md) ajuste chaque mois la place des gagnants entre 25 % et 75 % par une régression linéaire pénalisée. Le modèle apprend chaque année sur des observations américaines antérieures et s’applique aux deux régions. De 1991 à 2024, il atteint 803 675 USD aux États-Unis et 233 917 USD dans les autres marchés développés. Les poids fixes de H34 donnent 768 842 et 215 548 USD. Sur 2017–2024, le modèle termine derrière les poids fixes et les deux méthodes perdent face à leur marché régional. Le test ne démontre aucun apport fiable de l’apprentissage. Aucune conclusion sur la valeur prédictive des publications sociales ne découle de ces expériences.

### Et les trois critères aux États-Unis sur la longue durée ?

Le [témoin américain de H42](passive_indices/RESULTATS.md), en dehors des 18 pays du test, atteint 548 591 USD sur 1991–2024, contre 351 218 USD pour le S&P 500. Sur les quarante années précédentes, [H45](us_transfer/RESULTATS.md) atteint 2 674 223 USD, contre 812 833 USD pour la [série S&P de Damodaran](https://pages.stern.nyu.edu/~adamodar/New_Home_Page/datafile/histretSP.html). Le S&P 500 moderne date de 1957. Les premières observations reposent sur son prédécesseur.

Le test de H45 après correction donne p = 0,13104. Les trois mêmes groupes conservés atteignent 2 795 712 USD. Les groupes de rentabilité et de prix peuvent ne compter que huit et treize actions en 1951. Les chiffres américains théoriques sont encourageants sur longue période, mais restent fragiles dès que l’on change les années ou le mode de comparaison.

## Le budget du mémoire en euros

La [conversion des 39 comptes comparables](change_eur/RESULTATS.md) applique les cours de référence de la BCE du [2 janvier 2018](https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=oj%3AJOC_2018_001_R_0006) et du [31 décembre 2024](https://eur-lex.europa.eu/eli/C/2025/99/oj/eng). Pour 10 000 € au départ, sans frais de change ni couverture, le dollar ajoute 16,13 % au capital final par rapport à un change constant. Cela ne change aucun classement. Les calculs supposent des montants proportionnels au capital, sans reconstituer les prix intrajournaliers de change.

| Expérience de 2018 à 2024 | Règle | Passif de la même étude |
|---|---:|---:|
| Tendance seule, témoin exploratoire T | 55 352 € | 38 059 €, les 50 actions initiales |
| H32, tendance et sommet annuel | 44 794 € | 38 059 €, les 50 actions initiales |
| H33, tendance et annonces | 42 478 € | 38 059 €, les 50 actions initiales |
| H36, filtre Nasdaq-100 | 47 973 € | 40 225 €, QQQ |
| H44, trois critères et comptes annuels | 25 501 € | 27 810 €, les 168 titres initiaux, ou 28 615 €, SPY |

## Les quatorze décisions, y compris les échecs

Une valeur p faible indique qu’un avantage aussi grand serait inhabituel, sous l’hypothèse d’absence d’avantage et selon le modèle statistique utilisé. Elle ne donne pas la probabilité de gagner demain. Plusieurs références sont souvent exigées. La plus grande p des comparaisons principales prévues est alors retenue. La colonne « Holm 14 » applique après coup une même correction aux quatorze hypothèses pour tenir compte de la multiplicité des essais. Les verdicts suivent les critères fixés avant chaque lancement.

| Test et rapport | Objet | p conjointe brute | Holm 14 | Verdict |
|---|---|---:|---:|---|
| [H32](liquid_fusion/RESULTATS.md) | Tendance régulière et sommet annuel | 0,31730 | 1 | Non concluant |
| [H33](liquid_fusion/RESULTATS.md) | Tendance et réactions aux dépôts SEC | 0,37350 | 1 | Non concluant |
| [H34](global_factors/RESULTS.md) | Gagnants et sociétés rentables bon marché | 0,08972 | 0,98692 | Non concluant |
| [H35](global_factors/RESULTS.md) | Pondération apprise | 0,35878 | 1 | Non concluant |
| [H36](index_rotation/RESULTATS.md) | Nasdaq-100 et secteurs défensifs | 0,28020 | 1 | Non concluant |
| [H37](index_rotation/RESULTATS.md) | Rotation Dow Jones et Nasdaq-100 | 0,70120 | 1 | Échec |
| [H38](factor_etfs/RESULTS.md) | Rééquilibrage de trois fonds cotés | 0,94224 | 1 | Échec |
| [H39](sector_transfer/RESULTATS.md) | Filtre sectoriel en 1928–1998 | 0,79850 | 1 | Échec |
| [H40](historical_members/RESULTATS.md) | Tendance des anciens membres du S&P | 0,96712 | 1 | Échec |
| [H41](historical_members/RESULTATS.md) | Maintien prolongé des gagnants | 0,42738 | 1 | Non concluant |
| [H42](country_styles/RESULTATS.md) | Trois critères dans 18 pays | 0,00060 | 0,00780 | **Réussite historique** |
| [H43](market_transfer/RESULTATS.md) | Même règle dans 16 autres pays | 0,00002 | 0,00028 | **Réussite historique** |
| [H44](stock_styles/RESULTATS.md) | Trois critères sur les titres du projet | 0,72185 | 1 | Échec |
| [H45](us_transfer/RESULTATS.md) | Trois critères aux États-Unis en 1951–1990 | 0,00936 | 0,11232 | Non concluant |

**Sur les quatorze hypothèses, cinq échouent financièrement, sept restent non concluantes et deux passent le test historique avec une même règle.** Les [six premiers essais](comparaison_passive.csv) étaient annoncés ensemble dans le [protocole commun](PROTOCOLE_COMPARAISON_PASSIVE.md). Cinq dépassent leurs références financières et aucun ne passe Holm sur six. Les contre-épreuves suivantes ont été inscrites au fur et à mesure. Les années du laboratoire, les publications et certains résultats étaient déjà connus. Ces corrections ne rendent pas les données vierges.

### Ce que valident les deux tests positifs

- Les [protocoles H42](country_styles/PROTOCOLE.md) et [H43](market_transfer/PROTOCOLE.md) exigent de dépasser les deux passifs à coûts centraux et doubles et dans chacune des deux moitiés de période. Ils imposent aussi un nombre minimal de pays gagnants et un seuil statistique corrigé de 5 %. Les deux le franchissent.
- Pour chaque mois, le test fait la moyenne des écarts de croissance logarithmique entre les pays. Les 49 999 tirages utilisent des blocs de douze mois simultanés dans tous les pays pour conserver leurs chocs communs. L’avance annuelle moyenne sur le marché vaut **2,18 points** avec un intervalle individuel à 95 % de 1,03 à 3,43 pour H42 et **1,94 point** avec un intervalle de 1,12 à 2,71 pour H43. Ces intervalles portent sur la moyenne des pays, une grandeur différente de la croissance du compte en dollars.
- Les corrections annoncées de Bonferroni donnent **0,0066** pour H42 sur onze hypothèses et **0,00026** pour H43 sur treize. Une valeur brute de 0,00002 signifie ici qu’aucun des 49 999 tirages recentrés n’a atteint l’écart observé. C’est la plus petite valeur mesurable avec ce nombre de tirages.
- Le [contrôle sur quatorze hypothèses](sensibilite_quatorze.csv) conserve les deux réussites avec Holm ou Bonferroni. En regroupant [52 comparaisons centrales, puis 144 avec les longueurs de blocs alternatives](sensibilite_comparaisons_quatorze.csv), la p de Holm de H42 face au marché passe de 0,0252 à 0,0708. Celle de H43 reste sous 0,05. Ces corrections supplémentaires sont descriptives. Une [autre vérification par inversion de signes](style_checks/RESULTATS.md) va dans le sens d’un avantage sur les deux références locales.
- Aucune de ces p ne s’applique directement au capital cumulé en USD, à la comparaison au S&P 500 ou à la décision de rééquilibrer les trois mêmes groupes. Les résultats restent rétrospectifs.

## Périmètre et vérification

Les protocoles et moteurs sont figés dans l’historique Git local avant lancement. Chaque rapport renvoie aux sources, aux audits et aux résultats détaillés. Les statuts sont dans le [registre](registre_hypotheses.csv). Les numéros H30 et H31 ont été laissés au chantier SPY existant. Les répertoires réservés à la validation du projet n’ont pas été ouverts. Lors d’une lecture d’en-tête du fichier public de French, des espaces ont laissé s’afficher des observations brutes postérieures à 2024. [L’incident est documenté](global_factors/PROTOCOL.md). Les règles principales étaient déjà annoncées et les calculs excluent les observations postérieures à décembre 2024.

Les vérifications numériques retrouvent les soldes de [H42](country_styles/VERIFICATION.md), [H43](market_transfer/VERIFICATION.md), [H44](stock_styles/VERIFICATION.md) et [H45](us_transfer/RESULTATS.md). La cohérence des comptes ne garantit pas chaque donnée de marché. Par exemple, un dividende de SPY absent de H32–H33 réduit son solde d’environ 110 USD sans modifier le classement. Les mouvements d’ARNC et WLL restent signalés dans H44. La couverture des sociétés disparues et la disponibilité exacte des prix restent des sources d’incertitude.

Pour contrôler les résultats depuis la racine du dépôt sans relancer les stratégies, utiliser les commandes ci-dessous. Les vérifications d’empreintes des entrées nécessitent les fichiers locaux d’origine. Les vérifications de synthèse lisent les sorties conservées dans le dépôt. Le [fichier des empreintes](SHA256_PASSIVE.txt) couvre les archives des études, les tableaux complémentaires et les graphiques.

```bash
venv/bin/python src/registry.py
sha256sum --check --quiet reports/lab_2026-11/SHA256_PASSIVE.txt
venv/bin/python -I tests/test_compare_passive.py
venv/bin/python -I tests/test_style_evidence.py
venv/bin/python -I tests/test_style_windows.py
venv/bin/python -I tests/test_style_attribution.py
venv/bin/python -I tests/test_passive_eur.py
venv/bin/python -I reports/verify_passive_indices.py
for study in liquid_fusion index_rotation country_styles market_transfer stock_styles us_transfer
do
    venv/bin/python -I "reports/run_${study}.py" --verify
done
```

[Programme des corrections](../compare_passive.py) · [Générateur du comparateur](../build_passive_dashboard.py) · [Générateur du PDF avec Python, Playwright et Chromium](../export_passive_summary.py) · [Résultats et hypothèses du laboratoire](REGISTRE_HYPOTHESES.md)

Les calculs dérivés de [Global Factor Data de Jensen, Kelly et Pedersen](https://jkpfactors.com/data) sont destinés à la recherche non commerciale, licence [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/).

**Conclusion pour le mémoire.** Les données soutiennent une hypothèse de sélection de groupes d’actions face aux marchés locaux. Pour établir une supériorité réalisable, il faudrait reconstruire les titres internationaux avec des publications datées, y compris les sociétés disparues, puis comparer une règle inchangée à un fonds réellement accessible sur des dates encore inconnues. Les expériences américaines du projet ne remplissent pas cette dernière condition.
