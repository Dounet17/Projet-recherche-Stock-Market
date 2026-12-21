# Quand la protection du Nasdaq paie-t-elle ?

**H36 finit devant QQQ sur 25 ans et sur les deux sous-périodes, mais perd sur 186 des 241 fenêtres de cinq ans.** L'écart de capital ne suffit pas à valider la règle. H37, la rotation entre les deux indices, échoue.

## Comment appliquer H36

À la fin de chaque mois, comparer le niveau de QQQ, dividendes réinvestis, à la moyenne de ses dix dernières fins de mois. S'il est inférieur, vérifier si au moins deux des trois secteurs de la consommation courante, de la santé et des services aux collectivités ont gagné davantage ou perdu moins que QQQ au cours des six derniers mois. Si les deux conditions sont réunies, garder des espèces. Sinon, détenir QQQ. Tout changement a lieu à l'ouverture suivante. Les espèces ne rapportent rien dans le scénario central. Un achat ou une vente coûte 0,05 % du montant, y compris au début et à la fin.

Les secteurs sont des **indicateurs**. Le portefeuille ne les achète jamais. La règle a effectué 42 changements de position, hors première entrée et liquidation, et a été exposée au Nasdaq-100 pendant 75,7 % des intervalles entre deux ouvertures. [Historique des ordres](results/H36_orders.csv) · [Données, références et protocole](PROTOCOLE.md)

Pour H37, détenir le plus performant sur six mois entre QQQ et DIA, le fonds qui suit le Dow Jones. Garder des espèces si les deux sont sous leur moyenne de dix mois.

## Gains et risques

10 000 USD au départ, dividendes compris, sans impôt ni change. La croissance est le taux annuel constant qui produit le capital final. La perte maximale est la plus grande chute depuis un sommet du compte. Le ratio de Sharpe mesure le rendement moyen au-delà du taux sans risque par unité de fluctuation. Un ratio plus élevé est préférable.

| Du 3 janvier 2000 au 31 décembre 2024 | Capital net | Croissance par an | Perte maximale | Sharpe |
|---|---:|---:|---:|---:|
| H36 · Tendance et secteurs | 97 409 | 9,54 % | −50,5 % | 0,48 |
| QQQ conservé | 63 210 | 7,66 % | −83,1 % | 0,34 |
| QQQ avec la moyenne seule | 89 556 | 9,17 % | −43,0 % | 0,48 |
| DIA conservé | 63 346 | 7,67 % | −51,8 % | 0,40 |
| Moitié QQQ et moitié DIA au départ | 63 278 | 7,66 % | −60,4 % | 0,38 |
| H37 · Rotation avec sortie | 46 772 | 6,37 % | −53,4 % | 0,33 |
| Rotation sans sortie | 91 521 | 9,26 % | −59,8 % | 0,43 |

H36 améliore le Sharpe face à QQQ et présente un alpha estimé à +4,64 % par an, la partie du rendement excédentaire qui reste après ajustement pour l'exposition à QQQ. Elle fait presque jeu égal avec la moyenne seule en Sharpe et subit une chute plus profonde. H37 perd contre ses trois témoins passifs malgré un alpha estimé à +1,27 % face au panier. Son filtre de sortie pénalise fortement la rotation. La rotation sans sortie était un diagnostic, elle n'est pas promue après coup.

| Nouveaux départs avec 10 000 USD | H36 | QQQ | H37 | DIA | Panier initial | SPY |
|---|---:|---:|---:|---:|---:|---:|
| 2000–2015 | 18 183 | 12 881 | 17 617 | 21 592 | 17 237 | — |
| 2016–2024 | 55 191 | 50 553 | 27 351 | 30 028 | 40 291 | 34 274 |
| 2018–2024 | 41 309 | 34 637 | 20 642 | 19 710 | 27 174 | 24 641 |

Sur 2018–2024 H36 n'est restée en espèces que du 1ᵉʳ novembre 2018 au retour du 1ᵉʳ mars 2019, puis du 1ᵉʳ février 2022 au retour du 1ᵉʳ février 2023. Deux épisodes constituent une base fragile. Les différences de quelques dollars pour QQQ et d'environ 110 USD pour SPY avec l'étude des actions individuelles viennent notamment de distributions incomplètes ou arrondies. Les comparaisons utilisent toujours les comptes de la même étude.

## Ce qui résiste, ce qui échoue

- À frais doubles, H36 atteint 95 290 USD contre 63 147. À 0,25 % par côté, 89 203 contre 62 957. En décalant d'une séance, 99 038 contre 66 087. Avec les ouvertures et distributions Yahoo seules, 97 407 contre 63 231. Avec des espèces rémunérées au taux théorique de French, 112 023 contre 63 210.
- L'écart annuel de croissance logarithmique face à QQQ est de +1,73 point. L'intervalle de confiance individuel à 95 % va de −3,95 à +9,18 points. La p unilatérale est de 0,2802 et celle contre la tendance seule de 0,4191. La plus défavorable des trois p principales de H37 est de 0,7012. Les deux règles restent loin du seuil de 5 % avant même correction.
- Le [recalcul indépendant](VERIFICATION.md) montre qu'après 2002, chaque dollar de H36 devient 15,55 USD contre 24,79 pour QQQ jusqu'à fin 2024. Le rapport médian des capitaux sur cinq ans vaut 0,847. Les fenêtres sont très dépendantes les unes des autres.
- Appliquer le même filtre à DIA entre 2000 et 2024 produit 36 028 USD contre 63 346 en le conservant. Sur SPY de 2018 à 2024, il produit 16 426 USD contre 24 641. Le [transfert avant 1999](../sector_transfer/RESULTATS.md) échoue également sur son substitut technologique.

**Verdict** — H36 non concluante, H37 en échec. La règle sectorielle apporte un exemple de réduction de pertes dans la bulle Internet. Elle n'a pas démontré sa capacité à battre durablement la gestion passive. Les ouvertures antérieures à 2016 restent des approximations. Les fractions, les réinvestissements immédiats et les coûts historiques sont des hypothèses.

[Mesures sur tous les comptes](results/metrics.csv) · [Tests appariés](results/paired.csv) · [Fenêtres de cinq ans](results/five_years.csv) · [Audit préalable](AUDIT.md) · [Sources](sources.json)
