# H45 · Après quarante ans, les mêmes groupes conservés font mieux

**Résultat non concluant au seuil fixé.** Aux États-Unis, 10 000 USD engagés au début de 1951 donnent **2 674 223 USD** fin 1990 avec H45, contre **812 833 USD** pour l’historique S&P, dividendes compris. L’avance sur les trois passifs résiste aux frais doubles et aux trois périodes de contrôle. La valeur p corrigée atteint toutefois **0,13104**, au-dessus du seuil de 0,05.

Le résultat le plus utile pour comprendre la méthode vient des trois mêmes groupes d’actions conservés sans arbitrage entre eux. Ils atteignent **2 795 712 USD**, soit 121 489 USD de plus que H45 en quarante ans. Ils terminent aussi devant H45 dans chacune des quatre vérifications économiques. Leur comparaison était descriptive et ne permet pas de les déclarer validés.

## Que mesure l’expérience ?

H45 applique la [règle de H42](../country_styles/PROTOCOLE.md) aux quarante années antérieures. Chaque mois, elle remet 50 % du capital sur les gagnants récents, 25 % sur les entreprises les plus rentables et 25 % sur celles qui présentent le plus de valeur comptable par dollar de cours. Pour chaque critère, elle retient le tiers supérieur du classement américain de [Jensen, Kelly et Pedersen](https://jkpfactors.com/data). Chaque groupe d’actions est reconstitué par le fournisseur. Les mêmes groupes conservés laissent leurs poids évoluer librement entre eux.

Le **marché JKP** pondère les actions américaines selon leur valeur boursière. Le **panier neutre** répartit les mêmes poids de départ 50/25/25 entre les trois critères et achète les trois tiers de chaque classement à parts égales. Il garde ces parts jusqu’au terme. Le troisième passif suit la [série S&P de Damodaran](https://pages.stern.nyu.edu/~adamodar/New_Home_Page/datafile/histretSP.html) sans frais. Les deux premières références et les deux placements de styles supportent les frais indiqués au [protocole](PROTOCOLE.md).

Les [définitions de H42](../country_styles/RESULTATS.md) précisent comment le fournisseur mesure la rentabilité et réintègre les microcapitalisations après fixation des seuils. Les groupes peuvent contenir des nombres différents de titres.

## Capitaux après liquidation

Chaque ligne part de 10 000 USD. Les frais centraux s’élèvent à 0,10 % de chaque achat ou vente de parts JKP. Le renouvellement des titres à l’intérieur des groupes coûte par hypothèse 1 % par an sur les gagnants et 0,50 % sur les deux critères comptables. Le marché JKP paie uniquement les frais d’entrée et de sortie.

| Période et frais | H45 | Marché JKP | Panier neutre | S&P | Groupes conservés |
|---|---:|---:|---:|---:|---:|
| 1951–1990, centraux | 2 674 223 | 771 005 | 1 228 041 | 812 833 | 2 795 712 |
| 1951–1990, doubles | 1 961 768 | 769 464 | 888 424 | 812 833 | 1 994 889 |
| 1951–1970, centraux | 162 630 | 94 452 | 98 987 | 98 725 | 164 935 |
| 1971–1990, centraux | 164 110 | 81 466 | 95 921 | 82 333 | 164 338 |
| 1958–1990, centraux | 974 340 | 304 744 | 476 278 | 289 326 | 1 005 569 |

La croissance annuelle composée sur les quarante ans aux frais centraux vaut 15,0 % pour H45, 11,5 % pour le marché JKP, 12,8 % pour le panier neutre, 11,6 % pour le S&P et 15,1 % pour les groupes conservés. Une petite différence de croissance annuelle entre les deux placements de styles s’accumule pendant quatre décennies. Sur le seul compte ouvert en 1971, l’écart final entre eux se limite à 228 USD.

Le [S&P 500 moderne date du 4 mars 1957](https://www.spglobal.com/en/research-insights/market-insights/celebrating-64-years-of-the-sp-500). La série antérieure renvoie à un [indice précurseur de 90 sociétés](https://www.spglobal.com/spdji/en/landing/investment-themes/the-500/). Le compte de 1958 élimine les années antérieures et l’année de transition. Les résultats restent nominaux en dollars, avant impôt et sans conversion en euros.

## Pourquoi le test reste non concluant

Le test porte sur les différences de croissance logarithmique annuelle. Le tableau donne les écarts en points et les intervalles individuels à 95 % obtenus avec les blocs de deux ans prévus. Les trois dernières colonnes donnent les valeurs p unilatérales individuelles avant correction.

| H45 face au témoin | Écart annuel | Intervalle à 95 % | p à un an | p à deux ans | p à quatre ans |
|---|---:|---:|---:|---:|---:|
| Marché JKP | +3,109 | +1,533 à +4,781 | 0,00002 | 0,00020 | 0,00134 |
| Panier neutre | +1,946 | +1,522 à +2,383 | 0,00002 | 0,00002 | 0,00002 |
| S&P | +2,977 | +0,696 à +5,423 | 0,00236 | **0,00936** | 0,02274 |

Pour dépasser les trois témoins simultanément, la [décision](results/decision.csv) retient la plus grande p à deux ans. Face au S&P, 467 des 49 999 tirages recentrés atteignent ou dépassent l’écart observé. La p conjointe vaut donc 468/50 000, soit 0,00936. La correction de Bonferroni pour H32 à H45 multiplie cette valeur par quatorze. Le résultat de 0,13104 explique le classement `nulle` malgré les intervalles individuels positifs.

Les [sensibilités](results/tests.csv) montrent que la longueur des blocs compte. Avec la même correction, les blocs d’un an donnent 0,03304 et ceux de quatre ans 0,31836. Ces valeurs ne changent pas la décision enregistrée. Les 40 années représentent seulement vingt blocs de deux ans par tirage et les sous-périodes se recoupent avec le compte principal.

## Limites et vérification

Les données sont rétrospectives. En 1951, les groupes supérieurs de rentabilité et de valeur descendent respectivement à huit et treize titres. Le [filtre publié par JKP](https://github.com/bkelly-lab/jkp-data/blob/5795c66cb9296da342b1910a8a972808375be196/src/jkp/data/aux_functions.py#L10777-L10837) dépend de la présence d’un rendement le mois suivant et prévoit un écrêtage des rendements extrêmes de Compustat. Les seuils de pondération diffèrent de ceux du marché. Les coûts supposés et l’usage de parts fractionnaires ne garantissent pas la possibilité d’exécuter ces placements à l’époque.

Après [revue indépendante](AUDIT.md) et dix tests fictifs, le code et le protocole ont été figés au commit `70039c6`. Le [journal](results/launch.json) retrace l’unique lancement. Le [contrôle indépendant](../../verify_us_transfer.py) a vérifié les [17 empreintes](results/sha256.json), les 2 145 soldes publiés à moins de 0,000001 USD près et les neuf résultats statistiques. Il emploie la comptabilité décimale du [vérificateur H42](../../verify_country_styles.py) et recalcule les tirages par sommes de blocs. Aucune séance postérieure à 1990 n’entre dans les comptes.

[Sources](sources.json) · [Soldes mensuels JKP](results/monthly.csv) · [Soldes annuels des cinq comptes](results/annual.csv) · [Soldes finaux](results/capital.csv) · [Lanceur](../../run_us_transfer.py)
