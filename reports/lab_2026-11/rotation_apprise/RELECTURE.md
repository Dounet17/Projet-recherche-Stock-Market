# H56 · Relecture des fichiers publiés

Le 22 décembre 2026. Vérification technique réalisée par Codex après l'unique mesure, sans réentraînement et sans modification des choix. La procédure compare deux calculs sur les mêmes archives. Elle ne constitue pas une confirmation indépendante des résultats financiers.

| Contrôle | Constat |
|---|---|
| Chronologie de la mesure | Inscription et [protocole](PROTOCOLE.md) en `6d9d0a13111b`, code et [empreintes](sources.json) figés en `b926e1a8d14d`, coefficients et résultats archivés en `c48b00a5b592`. La chronologie locale n'est pas un horodatage externe. |
| Univers et variables | Le [vérificateur](../../verify_h56.py) reconstitue 359 listes mensuelles, les deux filtres et les rangs utiles. Il recalcule la volatilité sur les rapports quotidiens et les rangs par comptage, sans utiliser la fonction de classement de H56. Les 719 comparaisons d'apprentissage et 97 possibilités d'arbitrage dans les trois simulations concordent. Les 97 dépendent de la position effectivement détenue par le modèle, qui peut différer de celle de H51. |
| Divisions et distributions | La croissance des deux termes de chaque comparaison est reconstruite par les rapports de clôtures ajustées. Les distributions sont soustraites de l'évolution des parts et enregistrées à part. Écart maximal absolu de 1,0 × 10⁻¹⁵ sur les 1 438 facteurs. Les deux vérifications partagent les mêmes données élémentaires. |
| Modèle | Les équations de la régression pénalisée sont satisfaites à 10⁻¹² près. Chaque mois pèse une unité. Dernières étiquettes le 4 décembre 2006 et le 4 décembre 2017. Les 84 puis 23 décisions utilisent les mêmes coefficients figés. |
| Transactions et comparaison | Le [contrôle des comptes](../../analyse_h56.py) vérifie positions aux dates de choix, limites, budget, frais, flux, distributions, soldes et baisses maximales. Les douze journaux et les indices concordent avec les fins de mois. Les deux trajectoires identiques repérées dans les résultats le sont aussi jour par jour et ordre par ordre. |
| Incertitude et attribution | Intervalles descriptifs avec 20 000 tirages de blocs circulaires de six mois, identiques entre témoins par fenêtre. Les contributions par action, liquidités, distributions et commissions se réconcilient avec l'écart de capital final devant l'indice à 10⁻⁸ USD près. Voir la méthode d'[attribution de H51](../retail/AVANCE.md). |

## Reproduire les vérifications

Les commandes suivantes se lancent depuis la racine avec les archives locales. La lecture des rapports ne requiert aucun accès aux cours réservés, aucune clé et aucun ordre réel.

```bash
venv/bin/python -IB tests/test_registry.py
venv/bin/python -IB tests/test_hold_switch.py
venv/bin/python -IB tests/test_retail.py
venv/bin/python -IB tests/test_retail_independent.py
venv/bin/python -IB reports/run_h56.py
venv/bin/python -IB reports/verify_h56.py
venv/bin/python -IB reports/analyse_h56.py
```

La [synthèse en une page](H56.pdf) se reconstruit avec `python3 -B reports/build_h56_brief.py` et Playwright pour Chromium. Le script contrôle les empreintes des soldes et des courbes avant d’imprimer.

Le [collecteur de prix historiques](../../prepare_h56.py) ne sert qu'à constituer l'extrait local s'il manque. Il télécharge la version épinglée de l'archive pour ne garder que les cours PRC nécessaires à la période de contrôle, le tableau des scissions et les distributions de SPY. Les données de H47, H51 et de son extension sont des dépendances antérieures. Le [contrôle préalable](AUDIT.md) conserve les hypothèses relatives aux enchères absentes, aux dividendes et à l'identification des actions. Les distributions en titres monétisées à la première clôture sont une approximation particulièrement importante en 2014.

Les commandes historiques `--seal` et `--run` n'ont été utilisées qu'une fois pour H56. Le [manifeste](results/manifest.json) permet de contrôler les résultats sans refaire le test. Tous les montants de [daily.csv.gz](results/daily.csv.gz) et [orders.csv](results/orders.csv) suivent les unités de [H51](../../../src/retail.py). Les colonnes de soldes, frais agrégés et indices de [accounts.csv](results/accounts.csv) et [monthly.csv](results/monthly.csv) sont en dollars.
