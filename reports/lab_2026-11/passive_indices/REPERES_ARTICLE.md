# Choix du placement passif et des styles · repères pour l’article

*Vérifications du 21 décembre 2026 à partir des résultats de H42 à H45 et des publications originales.*

## Les 351 218 USD du S&P 500 sont confirmés

Le [tableau de synthèse](summary.csv) donne 351 217,8043 USD pour H42, ligne `full, SP500TR`, et 71 750,2707 USD pour H43. Ces montants viennent des clôtures de décembre de l’[indice de rendement total](https://finance.yahoo.com/quote/%5ESP500TR/history/). La version de l’indice réinvestit les dividendes, avant impôts et sans frais de courtage.

| Compte de 10 000 USD | Calcul avec les niveaux de l’indice | Avec les rendements annuels publiés arrondis | Écart |
|---|---:|---:|---:|
| Janvier 1991 à décembre 2024 | 351 217,80 USD | 351 172,42 USD | 45,39 USD |
| Janvier 2005 à décembre 2024 | 71 750,27 USD | 71 742,29 USD | 7,98 USD |

Les montants et les différences sont arrondis séparément. Pour la première ligne, 10 000 × 12 911,82 ÷ 367,63 donne environ 351 218 USD. Pour la seconde, le niveau de décembre 2004 est 1 799,55. Les [34 taux annuels calculés à partir des courbes](annual_check.csv) coïncident, une fois arrondis au centième de point de pourcentage, avec les deux sources suivantes.

- Pour 1991–2019, [S&P Dow Jones Indices, *S&P 500 Low Volatility Index: Five Decades of History*, tableau 7, pages 7 et 8](https://www.spglobal.com/spdji/en/documents/research/research-sp-500-low-volatility-index-five-decades-of-history.pdf#page=7). Lire la colonne S&P 500, distincte de l’indice de faible volatilité.
- Pour 2020–2024, [S&P Dow Jones Indices, tableau annuel de rendement total des indices de styles, page 2](https://www.spglobal.com/spdji/en/documents/performance-reports/dashboard-sp-500-factor-2026-08.pdf#page=2). Seules les cinq années concernées sont retenues. Les [bulletins de décembre 2023](https://www.spglobal.com/spdji/en/documents/performance-reports/dashboard-us-2023-12.pdf) et de [décembre 2024](https://www.spglobal.com/spdji/en/documents/performance-reports/dashboard-us-2024-12.pdf) confirment les deux dernières années.

La différence entre colonnes résulte de la capitalisation de rendements déjà arrondis. Le [programme de contrôle](../../verify_passive_indices.py) compare les 34 taux des courbes à deux empreintes calculées séparément à partir des colonnes officielles. Il vérifie également les années communes aux deux comptes et les soldes de 2017–2024. Depuis la racine, `venv/bin/python -I reports/verify_passive_indices.py`. Aucun téléchargement ni historique du fonds SPY n’est nécessaire.

## Trois questions à distinguer

**Est-ce que les trois critères améliorent les résultats à pays identiques ?** Dans [H42](../country_styles/RESULTATS.md), ils donnent 321 703 USD contre 147 864 USD pour les marchés locaux et 177 757 USD pour le panier neutre. Ils gagnent également sur ces deux références dans [H43](../market_transfer/RESULTATS.md). La pondération plafonnée des actions, les exigences comptables et la couverture diffèrent du marché. Le panier neutre réduit certaines de ces différences.

**La règle fait-elle mieux que conserver les groupes qu’elle a choisis ?** Laisser dériver les poids des trois groupes donne 334 159 USD dans H42. Ce diagnostic demeure une gestion de titres à l’intérieur des groupes. Dans H42, 98,6 % de son avance sur le compte rééquilibré vient du Danemark. Les écarts médians à cinq ans sont inférieurs à 0,03 % du capital final dans les deux études. [Analyse des départs](../style_windows/RESULTATS.md)

**Un investisseur pouvait-il choisir un placement plus rémunérateur ?** Le S&P 500, référence américaine extérieure au test géographique, finit devant les deux portefeuilles internationaux. Le marché des pays développés de French incluant les États-Unis finit derrière eux sur les périodes complètes, devant eux sur 2017–2024. Sur les seules actions américaines en 1991–2024, les trois critères atteignent 548 591 USD contre 346 785 USD pour le marché national de JKP. Le test statistique des 18 pays ne s’applique pas à ce témoin américain. [Soldes par pays](../country_styles/results/capital.csv) · [Autres indices](RESULTATS.md)

Il faut distinguer le choix rétrospectif d’un pays très performant du biais de survie. Le premier tient au choix de la référence après observation. Le second tient ici à l’exclusion de marchés dont les séries comportent des trous ou s’arrêtent. Choisir les marchés locaux réduit les différences de géographie sans supprimer le biais de couverture de la stratégie. Sélectionner les pays à partir de la seule année 2004 et conserver la Russie jusqu’à sa lacune constitue une [vérification distincte](../market_transfer/RESULTATS.md). L’évaluation prospective réduit les choix guidés par les résultats futurs à condition de figer aussi les témoins, les dates et le sort des titres disparus.

## Repères historiques vérifiés

- Du début de 2000 à fin 2009, le S&P 500 dividendes compris perd **9,10 % au total**. Le rapport des niveaux 1 837,50 et 2 021,40 donne −9,0977 %. [S&P Global, *Why Should You Diversify?*, passage sur la décennie 2000–2009](https://www.spglobal.com/en/research-insights/market-insights/why-should-you-diversify) donne −9,1 %.
- Le 22 février 2024, le Nikkei 225 clôture à 39 098,68, au-dessus du record de 38 915,87 du 29 décembre 1989. [Nikkei, bilan de février 2024](https://indexes.nikkei.co.jp/atoz/2024/03/202402.html). Ce repère concerne l’indice de prix en yens. Il ne date pas la récupération du capital d’un investisseur qui a réinvesti ses dividendes.
- [Jorion, P. et Goetzmann, W. N. (1999), *Global Stock Markets in the Twentieth Century*, Journal of Finance, 54(3), 953–980](https://doi.org/10.1111/0022-1082.00133) étudient 39 marchés. Sur 1921–1996, le gain réel en capital des États-Unis atteint 4,3 % par an, contre une médiane de 0,8 % pour les autres pays. Les indices d’appréciation du capital employés excluent les dividendes. L’étude motive la prudence face à la sélection des marchés ayant survécu.

## Chronologie des styles et biais de publication

| Publication | Portée pour cette étude |
|---|---|
| [Rosenberg, B., Reid, K. et Lanstein, R. (1985), *Persuasive evidence of market inefficiency*, Journal of Portfolio Management, 11(3), 9–16](https://doi.org/10.3905/jpm.1985.409007) | Des travaux sur le rapport entre valeur comptable et prix existaient déjà avant 1991. |
| [Fama, E. F. et French, K. R. (1992), *The Cross-Section of Expected Stock Returns*, Journal of Finance, 47(2), 427–465](https://doi.org/10.1111/j.1540-6261.1992.tb04398.x) | Référence majeure sur la taille et la valeur comptable rapportée au cours. Il serait inexact de dater la découverte du critère de 1992. |
| [Jegadeesh, N. et Titman, S. (1993), *Returns to Buying Winners and Selling Losers: Implications for Stock Market Efficiency*, Journal of Finance, 48(1), 65–91](https://doi.org/10.1111/j.1540-6261.1993.tb04702.x) | Étude de la poursuite des performances relatives, avec achat des gagnants et vente des perdants. H42 se limite aux achats. |
| [Fama, E. F. et French, K. R. (2006), *Profitability, investment and average returns*, Journal of Financial Economics, 82(3), 491–518](https://doi.org/10.1016/j.jfineco.2005.09.009) | La rentabilité attendue et les rendements faisaient l’objet de travaux avant 2013. |
| [Novy-Marx, R. (2013), *The other side of value: The gross profitability premium*, Journal of Financial Economics, 108(1), 1–28](https://doi.org/10.1016/j.jfineco.2013.01.003) | La rentabilité brute est rapportée aux actifs. H42 utilise la rentabilité d’exploitation rapportée aux capitaux propres. |
| [Asness, C. S., Moskowitz, T. J. et Pedersen, L. H. (2013), *Value and Momentum Everywhere*, Journal of Finance, 68(3), 929–985](https://doi.org/10.1111/jofi.12021) | Comparaison internationale du prix relatif et de la performance passée. Cette combinaison motive l’étude mais ne prescrit pas la répartition 50/25/25. |
| [Fama, E. F. et French, K. R. (2015), *A five-factor asset pricing model*, Journal of Financial Economics, 116(1), 1–22](https://doi.org/10.1016/j.jfineco.2014.10.010) | Le facteur de rentabilité d’exploitation est plus proche du classement retenu. Les portefeuilles du modèle diffèrent de H42. |
| [McLean, R. D. et Pontiff, J. (2016), *Does Academic Research Destroy Stock Return Predictability?*, Journal of Finance, 71(1), 5–32](https://doi.org/10.1111/jofi.12365) | Pour 97 variables prédictives, les rendements des portefeuilles étudiés sont en moyenne inférieurs de **26 %** hors échantillon avant publication et de **58 %** après publication, dans les deux cas par rapport à l’échantillon initial. Ces diminutions ne s’additionnent pas. |

La chronologie montre que la combinaison choisie en 2026 a bénéficié d’une connaissance rétrospective des publications. On ne peut pas prétendre avoir choisi la règle en 1991. Les chiffres de McLean et Pontiff concernent des portefeuilles d’écarts entre actions bien et mal classées. Les appliquer comme décote aux gains de H42 serait injustifié. Le ralentissement de H42 sur 2017–2024 est descriptif et ne prouve aucun effet causal de la publication.
