# Pourquoi H03 et H46 occupent-elles le haut du classement ?

Le [comparateur](../../../../web/toutes_hypotheses.html) classe les comptes selon leur capital final. **H03 occupe les 35 premières places et 49 des 50 premières** à l’ouverture sur 2018–2024. C’est une conséquence du nombre d’essais et de leurs résultats sur les années de conception. Pour parcourir une fois chaque étude et lire son verdict, ouvrir le [catalogue des 53 études](../../../../web/catalogue.html).

## Ce que les filtres comptent

Relevé dans le navigateur sur janvier 2018 à décembre 2024, avec toutes les catégories de validation. Les colonnes H03 et H46 comptent les lignes issues de chaque étude.

| Vue | Études | Lignes | H03 | H46 | Compte H51 affiché |
|---|---:|---:|---:|---:|---|
| Tout afficher | 34 | 575 | 244 | 13 | Les sept comptes de H51, y compris le témoin SPY |
| Règles principales | 34 | 47 | 4 | 6 | Règle principale |
| Meilleur par hypothèse | 34 | 34 | 1 | 1 | Variante décalée, retenue après comparaison |
| [Sept actions](../../../../web/toutes_hypotheses.html?vue=rotation) | 2 | 14 | 1 | 13 | Aucun |
| [Tests datés de H47 à H55](../../../../web/toutes_hypotheses.html?vue=public) | 7 | 7 | 0 | 0 | Règle principale |

Seules 34 études sur 53 proposent un capital comparable sur ces dates. Pour les autres, la période ou l’unité diffère. Le nombre de lignes dépend aussi des variantes, des témoins, des pays et des essais exploratoires. « Règles principales » conserve plusieurs règles dans certaines études. Les cinq premières places y reviennent à H03 et H46. « Meilleur par hypothèse » choisit le maximum observé parmi les comptes affichables de chaque étude, témoins compris. L’avantage d’avoir essayé davantage de variantes demeure.

Le [résultat de H03 à 711 559 $](../../rotation_univers/RESULTATS.md) vient d’une liste rétrospective de sept actions. Le volet « Sept actions » lui consacre une section pour tester la sensibilité à cette liste avec H46. Les 60 000 tirages de H46 sont résumés à part. Ils ne constituent pas 60 000 lignes du classement.

## Enlever les deux études change-t-il la conclusion sur H51 ?

**Le rang change. Les capitaux et les choix de titres restent identiques.** En ignorant les 257 lignes de ces deux études, H51 principale passe du 148ᵉ rang sur 575 au 36ᵉ sur 318. Son avance reste de 16 402,54 $ sur le S&P 500 dividendes réinvestis. La variante décalée passe du 120ᵉ au 16ᵉ rang. Voir la [lecture de H51](../../retail/LECTURE_H51.md).

Le [diagnostic statistique](RESULTATS.md) écarte 35 soldes sans trajectoire et 12 courbes remises à 10 000 $ en cours de route. Il utilise donc 528 comptes de 33 études. Six d’entre eux incluent une exposition au passage de 2017 à 2018, comme précisé dans le [contrôle de périmètre](PERIMETRE.md). Les 244 essais H03 et les 13 comptes H46 sont tous dans les 528. En les laissant de côté ensemble, il reste 271 comptes de 31 études.

| Durée du bloc | Comptes restants sous 5 % avant correction | Après correction sur les 271 | Plus petite valeur p corrigée |
|---|---:|---:|---:|
| 6 mois | 4 | 0 | 0,50636 |
| 3 mois | 3 | 0 | 0,59572 |
| 12 mois | 7 | 0 | 0,24970 |

La conclusion du diagnostic est inchangée. À chaque tirage, le meilleur score des 271 comptes conservés sert de référence pour la correction. La sélection des années, le risque et les limites d’exécution de H51 restent à examiner séparément. Ce contrôle supplémentaire répond à la place occupée par H03 et H46 dans le graphique. Nous l’avons choisi après avoir vu les résultats. Il ne fait pas disparaître les essais réalisés et ne modifie aucun verdict.

## Reproduire le contrôle complémentaire

Les [retraits séparés](perimetre.csv) et le [calcul d’origine](../../../check_common_scope.py) sont conservés. Le retrait conjoint utilise les mêmes 49 999 tirages par durée de bloc, les mêmes observations et la même normalisation. Un second calcul à partir des soldes de la base SQLite, par addition directe des blocs, retrouve les trois minima et les effectifs du tableau. Depuis la racine du dépôt, ces commandes relisent l’export du site sans lancer de stratégie.

```bash
OPENBLAS_NUM_THREADS=1 venv/bin/python -IB - <<'PY'
import csv
import sys
import numpy as np

sys.path.insert(0, "reports")
import check_common_scope as scope

keys, gaps = scope.previous.load()
assert keys.pop() == "h51-delay-sur-base" and len(keys) == 528
with (scope.previous.OUT / "blocs.csv").open() as source:
    rows = {(r["serie"], int(r["bloc_mois"])): r for r in csv.DictReader(source)}
for size in (6, 3, 12):
    observed = [rows[key, size] for key in keys]
    keep = np.array([r["id"] not in {"H03", "H46"} for r in observed])
    assert keep.sum() == 271
    score, draws = scope.draws(gaps[:-1], size)
    np.testing.assert_array_equal(
        scope.adjusted(draws.max(axis=1), score),
        [float(r["p_maximum"]) for r in observed],
    )
    alone = np.array([float(r["p_seule"]) for r in observed])[keep]
    adjusted = scope.adjusted(draws[:, keep].max(axis=1), score[keep])
    print(size, (alone < .05).sum(), (adjusted < .05).sum(), f"{adjusted.min():.5f}")
    del draws
PY
```
