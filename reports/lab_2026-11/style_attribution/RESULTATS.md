# Quels critères ont porté le gain ?

**Les gagnants récents représentent environ les deux tiers de l’avance annuelle moyenne avant les coûts propres aux groupes.** Sur les périodes complètes, ils contribuent positivement dans les 34 pays étudiés et arrivent en tête dans 31. Au Japon, en Chine et au Qatar, les actions bon marché apportent davantage. La rentabilité contribue positivement dans 29 pays et les prix bas dans 32.

Les poids initiaux influencent ce constat. Les gagnants reçoivent 50 % du capital contre 25 % pour chacun des deux autres critères. Une même société peut figurer dans plusieurs groupes. Ce calcul décompose les résultats existants de [H42](../country_styles/RESULTATS.md) et [H43](../market_transfer/RESULTATS.md). Il ne mesure pas ce que rapporterait un placement sur un seul critère.

## Décomposition de l’écart moyen aux marchés locaux

Les valeurs ci-dessous sont en **points de croissance logarithmique par an**, avec le même poids pour chaque pays. Cette unité permet d’additionner les contributions de mois successifs et de retrouver l’écart utilisé dans les tests statistiques. Les chiffres sont arrondis séparément.

| Source de l’écart | 18 pays, 1991–2024 | 16 autres pays, 2005–2024 | 18 pays, 2017–2024 | 16 autres pays, 2017–2024 |
|---|---:|---:|---:|---:|
| Gagnants récents | +1,914 | +1,810 | +1,203 | +2,317 |
| Rentabilité | +0,445 | +0,264 | +0,040 | +0,095 |
| Prix bas | +0,589 | +0,634 | +0,274 | +0,502 |
| Renouvellement interne des titres | −0,754 | −0,754 | −0,754 | −0,754 |
| Frais de rééquilibrage entre les groupes | −0,016 | −0,017 | −0,014 | −0,016 |
| **Écart net annuel** | **+2,179** | **+1,936** | **+0,749** | **+2,143** |

La part des gagnants dans la somme des trois contributions avant coûts spécifiques atteint **64,9 % et 66,8 %** sur les périodes complètes. Sur les années 2017–2024, elle approche 80 % dans les deux groupes de pays. L’avantage des entreprises rentables est alors presque nul en moyenne. La provision de renouvellement, commune aux portefeuilles de styles, coûte beaucoup plus que les échanges mensuels entre les trois groupes. Elle repose sur des frais supposés.

## Décomposition en dollars pour un capital initial de 10 000 USD

La comptabilité en dollars fait évoluer chaque contribution passée au rythme du marché du pays concerné. Elle tient compte des intérêts composés et du poids croissant des pays qui ont le plus progressé. Elle retrouve la différence de liquidations de chaque compte. Les effets des frais comprennent la performance ultérieure perdue sur les sommes prélevées.

| Compte | Gagnants | Rentabilité | Prix bas | Renouvellement | Arbitrages | Avance nette |
|---|---:|---:|---:|---:|---:|---:|
| 18 pays, 1991–2024 | +165 501 | +34 523 | +36 543 | −61 459 | −1 270 | **+173 838** |
| 16 autres pays, 2005–2024 | +19 359 | +2 881 | +5 894 | −7 697 | −170 | **+20 266** |
| 18 pays, 2017–2024 | +1 634 | +30 | +384 | −1 067 | −20 | **+961** |
| 16 autres pays, 2017–2024 | +3 542 | +181 | +686 | −1 092 | −24 | **+3 294** |
| États-Unis seuls, 2018–2024 | −490 | −662 | −1 395 | −1 116 | −20 | **−3 683** |

Le dernier compte est le témoin théorique américain de H42 remis à zéro début 2018. **Les trois groupes ont contribué au retard sur le marché américain**, celui des prix bas en premier. Cette ligne ne correspond pas au compte [H44 sur titres individuels](../stock_styles/RESULTATS.md), dont les informations comptables et les poids diffèrent.

## Que reste-t-il en comparant des titres issus du même classement ?

Chaque groupe supérieur peut devancer son marché grâce aux titres bien classés et aussi parce que le fournisseur couvre ou pondère les titres différemment du marché. On partage donc chaque écart mensuel en deux. Le premier terme compare le groupe supérieur à la moyenne des trois groupes du même classement. Le second compare cette moyenne au marché.

- Dans les 18 pays, le premier terme représente **+2,525 points annuels** et le second **+0,424**, avant provision interne et coûts de rééquilibrage.
- Dans les 16 autres pays, les deux termes atteignent **+2,204 points** et **+0,503**.
- Aux États-Unis sur 2018–2024, les groupes supérieurs contribuent pour **+1,613 point** par rapport à la moyenne de leur classement. La construction de ces classements contribue pour **−3,325 points** par rapport au marché américain. Après frais, le solde de l’écart est de **−2,479 points**.

Ces constats n’isolent pas un effet causal de la taille des actions ou des dates de publication. La moyenne arithmétique mensuelle des trois groupes sert seulement à décomposer les gains de chaque mois. Elle diffère du panier neutre acheté une fois et conservé, qui laisse les poids évoluer.

[Méthode et identités comptables](METHODE.md) · [Résumés](summary.csv) · [Détail par pays](detail.csv) · [Calcul](../../attribute_passive_styles.py) · [Tests](../../../tests/test_style_attribution.py)

Depuis la racine avec les fichiers locaux d’origine, `venv/bin/python -I reports/attribute_passive_styles.py`. Le programme vérifie les valeurs de fin de mois, les liquidations et les écarts moyens publiés avant d’écrire les tableaux. Source des paniers, [Jensen, Kelly et Pedersen](https://jkpfactors.com/data). Calculs dérivés pour la recherche sous [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/).
