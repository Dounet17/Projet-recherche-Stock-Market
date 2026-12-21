# H51 · D’où vient l’avance sur le S&P 500 ?

Sur 2018–2024, les **10 000 USD** de la variante décalée deviennent **46 408,91 USD** après frais et distributions comprises. Son bénéfice atteint 36 408,91 USD. Celui de l’indice atteint 14 769,64 USD. L’avance est donc de **21 639,27 USD**. Deux observations rendent prudent sur sa répétition.

1. Les périodes investies sur Nvidia contribuent pour **16 454,93 USD** à l’avance finale selon la décomposition ci-dessous. C’est 44,53 % des contributions positives et 76,04 % du total après compensation des pertes.
2. **L’année 2024** contribue à elle seule pour **14 382,12 USD**, soit 66,46 % de l’avance finale. Cette mesure par année recouvre celle par titre. Les deux montants ne doivent pas être additionnés.

Cette attribution décrit les opérations effectivement simulées. Les montants ne mesurent pas ce que l’on obtiendrait en supprimant un titre. Changer les candidats modifierait les autres décisions, les quantités et les capitaux disponibles.

## Par origine de l’écart

Montants en dollars du 31 décembre 2024 selon l’évolution du S&P 500 Total Return. Le contrôle utilise les soldes archivés des sept comptes. Le [tableau complet](../controle_2026-12-21/rotations/attribution_h51.csv) donne le détail par titre et la durée de chaque exposition.

| Origine | H51 centrale | H51 décalée | SPY conservé |
|---|---:|---:|---:|
| Positions détenues, dividendes compris, par rapport à la même exposition à l’indice | +23 324,60 | +28 734,12 | −111,24 |
| Espèces pendant les intervalles sans position | −3 963,39 | −4 785,37 | −361,30 |
| Espèces restantes pendant la détention | −2 003,95 | −1 422,37 | −761,93 |
| Distributions déjà mises à part | −188,49 | −130,87 | −1 006,85 |
| Frais exprimés à l’échéance | −766,24 | −756,24 | −21,83 |
| **Écart final à l’indice** | **+16 402,54** | **+21 639,27** | **−2 263,14** |

Les sommes s’effectuent avant arrondi. Les frais payés par la variante décalée s’élèvent à 526,92 USD. La ligne de 756,24 USD inclut l’évolution de l’indice entre chaque paiement et la date finale. Les distributions sont bien comptées en produit sur l’action au détachement. Leur maintien ultérieur hors du budget d’achat a une contribution distincte.

Dans la variante décalée, Amazon (+6 454,76 USD) et Microsoft (+6 038,93 USD) arrivent après Nvidia. Les contributions négatives des titres comprennent Johnson & Johnson (−3 214,35 USD) et Tesla (−2 531,00 USD). **Tesla explique pourtant 2 165,72 USD d’écart favorable au retard par rapport à la règle centrale** dans le [rapprochement des calendriers](DECALAGE.md). La variante décalée a moins perdu que la centrale pendant cet épisode. Elle est restée en retrait de l’indice sur l’exposition correspondante.

Le témoin SPY achète 35 parts le 3 janvier 2018, garde 528,81 USD en espèces et ne réinvestit aucune des 28 distributions. L’attente avant achat, le reliquat de caisse et les distributions non réinvesties expliquent ensemble **2 130,08 USD sur 2 263,14 USD**, soit 94,12 % de son retard sur l’indice. L’écart de 111,24 USD sur les parts elles-mêmes agrège le suivi de l’indice, les cours retenus et les conventions de distribution. On ne peut pas attribuer tout le retard au fonds. Les [clôtures et les enchères](PRIX.md) ont été contrôlées séparément.

## Par année

| Année | Solde décalé | Indice | Rendement décalé | Rendement indice | Contribution à l’écart final |
|---|---:|---:|---:|---:|---:|
| 2018 | 8 804,11 | 9 561,58 | −11,96 % | −4,38 % | −1 962,25 |
| 2019 | 11 547,31 | 12 572,17 | +31,16 % | +31,49 % | −56,93 |
| 2020 | 16 308,11 | 14 885,30 | +41,23 % | +18,40 % | +4 386,78 |
| 2021 | 18 754,33 | 19 158,18 | +15,00 % | +28,71 % | −2 889,74 |
| 2022 | 17 091,69 | 15 688,47 | −8,87 % | −18,11 % | +2 737,61 |
| 2023 | 25 617,40 | 19 812,60 | +49,88 % | +26,29 % | +5 041,67 |
| 2024 | 46 408,91 | 24 769,64 | +81,16 % | +25,02 % | +14 382,12 |

Le compte décalé gagne quatre années sur sept face à l’indice et cinq face au témoin SPY. La règle centrale gagne cinq années sur sept face à l’indice. Un meilleur solde à l’arrivée reste compatible avec des années de retard. Le [tableau des sept comptes](../controle_2026-12-21/rotations/annees_h51.csv) permet de refaire le décompte sur les valeurs non arrondies.

Fin 2023, le décalé comptait déjà 5 804,80 USD d’avance. Son écart brut augmente de 15 834,46 USD sur 2024. Une partie de cette hausse correspond à la progression de l’indice sur l’avance déjà acquise. La dernière colonne retire cette composante, ce qui donne 14 382,12 USD de contribution propre à 2024.

## Le chemin traversé

- Sur 1 761 séances, la variante décalée se trouve sous l’indice **504 fois**, pour la dernière fois le 18 août 2022. Son plus fort retard relatif atteint 22,87 % de la valeur de l’indice le 11 septembre 2019. Son plus fort retard en dollars atteint 2 656,45 USD le 23 février 2022.
- Sa baisse maximale atteint **41,73 %** entre le 4 septembre 2018 et le 3 juin 2019. Le sommet du 4 septembre 2018 n’est retrouvé que le 25 août 2020. La baisse maximale du S&P 500 TR sur les sept années atteint 33,79 %.
- Au 31 décembre 2024, le décalé vaut encore **23,75 % de moins** que son sommet du 18 juin 2024. Une baisse depuis le sommet du compte et un retard sur l’indice mesurent deux risques différents.

## Comment vérifier la décomposition

Soit V le capital d’un compte et I la valeur des 10 000 USD placés sur l’indice. Les deux ont la même valeur initiale. La contribution d’un intervalle allant de la date a à la date b, exprimée en dollars du dernier jour T, vaut

```text
I(T) × [ V(b) / I(b) − V(a) / I(a) ]
```

En additionnant ces contributions à la suite, les termes intermédiaires s’annulent. Il reste exactement V(T) − I(T). Une comparaison par année et une comparaison par jour retrouvent donc le même total. Pour chaque jour, la variation du compte hors frais et distributions comprises revient à la position de la clôture précédente. On enlève le rendement de l’indice appliqué séparément à la position, aux espèces et aux distributions mises à part. On retranche les frais du jour. Chaque terme est multiplié par I(T) / I(b).

Le [programme](../../attribute_retail.py) vérifie avant calcul les empreintes des trois fichiers lus, les frais et les flux des ordres, les distributions et les positions. Il rapproche ensuite chaque écart cumulé et chaque année d’une lecture directe des deux soldes. Aucun portefeuille supplémentaire n’est simulé. Ce découpage comptable choisi après observation ne fournit aucune confirmation indépendante.

```bash
venv/bin/python -IB reports/attribute_retail.py
venv/bin/python -IB tests/test_retail_attribution.py
```
