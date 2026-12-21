# Le classement simple et le coût des changements de titres

Le témoin le plus performant sur les 50 actions liquides de [2018–2024](../liquid_fusion/RESULTATS.md) ne se généralise pas tel quel à un univers plus vaste sur 1971–2015. **Le classement strict H40 reste derrière les deux indices. En gardant plus longtemps les actions, H41 dépasse les indices mais reste derrière le panier mensuel diversifié.**

L'archive donne des cours ajustés et des dates d'appartenance historiques au S&P 500. Elle inclut des entreprises aujourd'hui disparues. Les volumes manquants empêchent de reproduire la sélection des 50 valeurs les plus liquides. On teste ici la généralisation du critère de classement à tous les membres admissibles. Les 10 000 USD de départ, fractions de titres, transferts instantanés et frais sont des hypothèses de calcul. L'achat effectif d'une centaine d'actions avec ce budget dans les années 1970 n'est pas établi.

## Comparaison nette

Au début, 465 titres ont l'historique exigé et 93 sont retenus. La veille de la dernière clôture de chaque mois, le score divise la moyenne des 125 variations logarithmiques quotidiennes par leur écart-type. H40 prend les 20 % les mieux classés. H41 conserve en priorité les positions du mois précédent encore dans les 40 % de tête et remplit les places restantes avec les mieux classés. Les deux reviennent à parts égales à la dernière clôture. Coûts supposés de 0,50 % par achat et par vente jusqu'en 2000, puis 0,10 %. Les indices sont sans frais et incluent les dividendes.

| Placement | 1971–2015 | Par an | 1971–1992 | 1993–2015 |
|---|---:|---:|---:|---:|
| H40 · Classement strict | 304 217 | 7,88 % | 49 212 | 61 388 |
| H41 · Conservation élargie | 958 439 | 10,67 % | 107 623 | 87 429 |
| S&P 500, série annuelle de Damodaran | 838 048 | 10,34 % | 115 254 | 72 713 |
| Marché américain de French | 878 445 | 10,46 % | 117 430 | 74 806 |
| Tous les admissibles rééquilibrés chaque mois | 1 708 634 | 12,10 % | 165 284 | 102 374 |
| Titres initiaux conservés, puis espèces à chaque retrait de l'indice | 447 228 | 8,81 % | 82 860 | 53 603 |

Chaque fenêtre repart de 10 000 USD. Le panier initial a environ 25 % d'espèces en moyenne sur le compte complet. Il est donc particulièrement pénalisé. La composition de l'indice évolue, et le portefeuille mensuel est un contrôle qui effectue lui aussi des transactions. Son résultat, observé après calcul, ne vaut pas validation d'une nouvelle règle.

## Ce que les opérations coûtent

| Hypothèse sur 1971–2015 | H40 | H41 | Tous les admissibles chaque mois |
|---|---:|---:|---:|
| Sans frais de transaction | 1 241 275 | 1 974 153 | 1 969 913 |
| Frais centraux | 304 217 | 958 439 | 1 708 634 |
| Frais doubles | 74 355 | 464 942 | 1 482 041 |
| Aucune décote si retrait sans cours | 376 595 | 1 187 807 | 1 870 094 |
| Perte totale de chaque ligne retirée sans cours | 43 788 | 136 655 | 756 484 |

Les achats et ventes cumulés représentent environ 8,53 fois l'actif par an pour H40, 4,43 pour H41 et 0,86 pour le panier mensuel. Le coût freine aussi la croissance ultérieure du capital. La règle H41 perd 55,8 % depuis son plus haut, contre 54,6 % pour le marché américain. Son ratio de Sharpe (rendement excédentaire par unité de risque) est de 0,41 contre 0,40 pour le marché. L'alpha annualisé estimé face au marché est de +0,66 point pour H41 et de −1,84 point pour H40.

Le cas central applique une décote de 10 % à 202 sorties sans cours pour H40 et 203 pour H41. Une absence de prix ne signifie pas nécessairement une faillite. Il peut aussi s'agir d'un rachat. Le montant et la rapidité de règlement restent des limites importantes de cette archive. Les calculs auxiliaires gardent toutes les autres conventions centrales inchangées.

## Fiabilité de l’archive

La [reconstitution indépendante](VERIFICATION.md) retrouve les décisions, les soldes mensuels et les cinq tests. Elle identifie aussi des distributions qui manquent probablement dans les cours ajustés. Pour Alberto-Culver en 2006, réintégrer à titre indicatif le dividende spécial de 25 USD et la part Sally Beauty ajouterait environ 0,67 point de performance aux deux règles le jour concerné. Le panier diversifié est lui aussi pénalisé par plusieurs distributions. Ces cas semblent insuffisants pour renverser les conclusions après frais. Le faible écart entre H41 et le panier mensuel avant frais est plus fragile. Les soldes publiés restent ceux du calcul initial.

## Verdict

- **H40 en échec.** p conjointe 0,96712. L'avantage hors frais sur les indices disparaît au coût central.
- **H41 non concluante.** Elle dépasse nettement H40 sur ces données (écart logarithmique annuel +2,55 points, intervalle individuel à 95 % de +1,52 à +3,53, p = 0,00002). Face au S&P 500, l'écart logarithmique n'est que de +0,30 point, intervalle de −2,27 à +3,13. Face au marché américain de French, +0,19 point, intervalle de −2,22 à +2,86. La p conjointe de H41 atteint 0,42738 et celle de Holm sur les deux hypothèses 0,85476. Elle échoue aussi sur la première moitié, à frais doubles et face au panier mensuel.

[Protocole, sources et hypothèses](PROTOCOLE.md) · [Audit](AUDIT.md) · [Comptes](results/metrics.csv) · [Comparaisons](results/paired.csv) · [Années](results/annual.csv) · [Retraits](results/exits.csv)
