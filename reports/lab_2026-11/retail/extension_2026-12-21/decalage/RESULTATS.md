# H51 décalée perd 9,91 % de janvier 2025 à novembre 2026

**Les 10 000 $ de départ deviennent 9 008,99 $.** Le compte décalé perd 991,01 $, pendant que la règle principale gagne 1 118,83 $. Le S&P 500 dividendes réinvestis gagne 2 779,40 $. L’avantage observé pour le décalage sur 2018–2024 s’inverse.

[Comparaison interactive](comparaison.html) · [Fiche PDF](comparaison.pdf) · [Protocole complémentaire](PROTOCOLE.md) · [Ordres](results/orders.csv) · [Audit](audit.json)

## Même portefeuille cible, exécution une séance plus tard

La variante vérifiée est exactement celle du [lanceur initial](../../../../run_retail.py) avec `Costs(delay=1)`. Le contrôle du passé reproduit les [46 408,91 $ de capital final](../../DECALAGE.md), les 84 choix, les 54 ordres et les 1 762 soldes de 2018–2024. Le bénéfice de cette période était de 36 408,91 $. Chaque nouvelle fenêtre repart séparément de 10 000 $.

Le compte décalé reprend les [23 signaux de H51](../results/decisions.csv). Lors d’un changement, le premier ordre arrive à la deuxième clôture après le signal. La limite et le nombre d’actions sont calculés la veille de cet ordre. Après une vente, les deux versions laissent passer deux séances avant de préparer un achat pour la clôture suivante. La liquidation finale reste fixée au 30 novembre 2026.

| 479 séances dès le 2 janvier 2025 | Capital au 30 novembre 2026 | Gain ou perte | Rendement cumulé | Baisse maximale |
|---|---:|---:|---:|---:|
| **H51 décalée** | **9 008,99 $** | **−991,01 $** | **−9,91 %** | **−30,59 %** |
| H51 principale | 11 118,83 $ | +1 118,83 $ | +11,19 % | −24,21 % |
| SPY acheté et conservé | 12 450,84 $ | +2 450,84 $ | +24,51 % | −17,77 % |
| S&P 500 Total Return | 12 779,40 $ | +2 779,40 $ | +27,79 % | −18,75 % |

Le retard du compte décalé atteint **3 770,41 $ face à l’indice**, 3 441,85 $ face à SPY et **2 109,84 $ face à H51 principale**. Les trois comptes négociés incluent les commissions et la liquidation. L’indice réinvestit ses dividendes. Les deux comptes H51 et SPY les conservent hors du budget d’achat. Les [bornes de l’indice et ses sources](../VERIFICATION.md) sont celles de la première mesure.

Le [compte décalé](results/accounts.csv) a passé 18 ordres, tous exécutés. La variation de prix des actions donne −949,45 $, les dividendes +36,26 $ et les frais −77,82 $. Le maximum de perte entre un sommet et un creux va de 11 592,32 $ le 14 février 2025 à 8 045,65 $ le 30 mars 2026. Fin 2025, le compte valait 9 067,19 $ (−9,33 %). Il perd encore 0,64 % de janvier à novembre 2026. Il dépasse l’indice [10 mois sur 23](results/monthly.csv).

## Pourquoi une séance change le résultat

Le premier aller-retour sur Meta explique **1 168 $**, soit **55,36 %** du retard final sur la règle principale. Les deux comptes ont acheté 15 actions et acquis le même dividende de 7,88 $.

| Meta, première position | H51 principale | H51 décalée | Effet du retard |
|---|---:|---:|---:|
| Achat | 3 janvier à 604,63 $ | 6 janvier à 630,20 $ | −383,55 $ |
| Vente | 2 avril à 583,93 $ | 3 avril à 531,62 $ | −784,65 $ |
| Commissions | 8,92 $ | 8,72 $ | +0,20 $ |
| **Résultat net** | **−311,54 $** | **−1 479,54 $** | **−1 168,00 $** |

Les prix viennent des enchères. On retrouve notamment la [clôture du 3 avril 2025](https://finance.yahoo.com/quote/META/history/?period1=1337347800&period2=1790726400) dans la seconde source. Une fois le premier écart créé, le budget disponible diffère aussi. Le décalé achète ensuite 16 actions Berkshire Hathaway et le compte principal en achète 18. Les écarts suivants combinent le calendrier et les quantités financées.

Sur les [neuf positions réalisées](positions.csv), sept ont un résultat net inférieur dans la version décalée. Les deux dernières, Amazon et Microsoft, lui sont favorables de 187,99 $ et 64,16 $ respectivement. La somme des neuf écarts correspond exactement au retard de 2 109,84 $.

## Novembre 2026 selon le capital de départ

- **Compte continu.** Le 30 octobre, la variante décalée détient 17 actions Microsoft achetées le 9 septembre. Elle garde sa position et passe de 9 586,55 $ à 9 008,99 $ en novembre, soit −6,02 %.
- **Départ isolé avec 10 000 $ en espèces.** Le 2 novembre, les deux règles choisissent Microsoft. La principale achète le 3 novembre à 520,99 $. Le décalé prépare ce soir-là un achat de 18 actions à une limite de 547,03 $, soit 105 % du dernier cours arrondi au centime inférieur. Le [4 novembre, Microsoft clôture à 555,80 $](https://www.globalbankingandfinance.com/microsoft-msft-rises-2026-11-04/). Le prix dépasse de 8,77 $ la limite. L’ordre ne passe pas et la règle ne retente aucun achat avant le mois suivant.

| Novembre seul, départ au 30 octobre | H51 décalée | H51 principale | SPY | S&P 500 TR |
|---|---:|---:|---:|---:|
| Capital final | **10 000,00 $** | 9 400,34 $ | 9 733,91 $ | 9 699,84 $ |
| Rendement | **0,00 %** | −6,00 % | −2,66 % | −3,00 % |

Le compte isolé dépasse l’indice de 300,16 $ en restant intégralement en espèces. Ce mois est inclus dans la fenêtre longue et n’apporte qu’un seul signal.

## Portée et contrôle

L’essai de cette variante répond à une demande faite après connaissance du [résultat principal](../RESULTATS.md). La variante existait déjà. Aucune durée de décalage n’a été optimisée. Les mois recoupent les autres travaux du projet, comme l’indique le [contrôle des dates](../dates.json). Ce résultat est descriptif. L’avance de 5 236,73 $ obtenue par le décalage en 2018–2024 ne se répète pas ici. L’inversion ne démontre pas non plus qu’un décalage soit systématiquement défavorable.

Les [empreintes de la mesure](results/manifest.json) rattachent les résultats aux programmes et aux pièces antérieures. Le [contrôle séparé](../../../../audit_h51_delay.py) vérifie les cours de clôture des 19 tentatives auprès d’une deuxième source, les 18 exécutions, la limite de l’ordre refusé et les 501 soldes quotidiens des deux fenêtres au centime. Les fichiers d’origine restent intacts.

Depuis la racine du dépôt, la première commande contrôle les dates, les résultats des neuf positions et les quatre courbes avec les seuls fichiers publiés. Les deux autres vérifient les empreintes et les pièces de marché locales, sans relancer la simulation.

```bash
python3 -IB tests/test_h51_delay_archive.py
venv/bin/python -IB reports/extend_h51_delay.py
venv/bin/python -IB reports/audit_h51_delay.py
```
