# H44 · Contrôle indépendant des archives

21 décembre 2026. **Le verdict d’échec est reproduit.** Sur 10 000 USD au départ, H44 termine à 21 958,66 USD, derrière SPY de 2 681,68 USD et le panier initial de 1 988,32 USD. Les chiffres ci-dessous correspondent au lancement unique suivant le gel `19270d5`. Aucun essai supplémentaire.

| Portefeuille | Départ 2018 | Départ 2023 |
|---|---:|---:|
| H44 | 21 958,66 | 13 532,78 |
| SPY | 24 640,34 | 15 762,56 |
| Toutes les actions initiales conservées | 23 946,98 | 13 458,15 |
| Gagnants initiaux conservés | 31 799,08 | 11 262,86 |
| Trois styles initiaux conservés | 26 713,62 | 12 037,39 |
| Toutes les actions rééquilibrées mensuellement | 21 532,07 | 13 592,94 |
| QQQ | 34 633,43 | 19 464,36 |

Les deux périodes se terminent à l’ouverture du 31 décembre 2024. Les quatre dernières lignes sont des diagnostics prévus au [protocole](PROTOCOLE.md).

## Ce qui a été reproduit

Le [programme indépendant](../../verify_stock_styles.py) lit les [sorties archivées](results/manifest.json) et le seul calendrier du projet. Il contrôle leurs empreintes et celles des 16 fichiers de code, tests et protocole. Il n’importe aucune fonction du moteur.

- Les 15 799 observations de 84 classements renvoient à 2 151 dépôts distincts. Parmi les 9 361 rapports annuels archivés, la recherche du dernier 10-K strictement antérieur retrouve chaque dépôt utilisé. Les dates, seuils, données comptables, capitalisations et ratios concordent. Les trois tris, leur départage et l’addition des poids reproduisent toutes les cibles à partir des variables publiées.
- Les 142 443 intervalles des 126 comptes sont alignés sur le calendrier. Le cumul des rendements retrouve les valeurs quotidiennes et les soldes finaux à moins de 3 × 10⁻¹⁰ USD près au terme. Les 63 lignes annuelles, frais, rotations, pertes maximales, mesures de risque et intervalles de l’alpha concordent aussi.
- Les 82 769 lignes d’ordres couvrent 28 comptes, avec fractions et avec cibles entières. Le vérificateur suit les espèces entre ordres et résout le budget après frais par dichotomie. Les positions antérieures sont celles du journal. Pour chaque titre disparu sans vente, le règlement est déduit des achats nets et de sa contribution brute centrale. Ce montant par dollar détenu sert aussi aux cibles entières. Les 28 soldes sont retrouvés à moins de 5 × 10⁻⁸ USD près. Pour les sept autres scénarios, le contrôle repose sur les rendements journaliers.
- Les 18 [comparaisons statistiques](results/comparisons.csv) sont reproduites à partir des valeurs de fin de mois. Les 19 999 tirages par blocs de trois mois donnent 14 385 dépassements face à SPY et 14 436 face au panier initial. Après correction d’une unité, les probabilités unilatérales valent 0,71930 et 0,72185. Le maximum corrigé pour treize hypothèses est plafonné à 1.

## Limites du contrôle

Le compte central H44 de 2018 compte six achats impossibles et six opérations au prix de la barre pour un total de 225,63 USD. Les ordres sur les titres ciblés concordent avec 5 points de base. Pour les ventes de titres hors classement, la tranche de liquidité est déduite des frais archivés et confrontée au barème. Les volumes, prix sources, rendements passés servant au classement et règlements de disparition n’ont pas été reconstruits à partir des marchés.

Sur l’ensemble de la période, 470 observations portent un symbole différent de celui de l’identifiant de série. AZPN, MRVL, OVV et SW renvoient chacun à deux identifiants SEC au fil des années. Le CIK 4281 passe d’ARNC à HWM. Aucune duplication d’émetteur ne subsiste à une même décision. Les quatre [corrections de distribution](results/corrections.csv) suivent la formule prévue. Les [sauts signalés sur ARNC et WLL](results/exceptions.csv) restent dans les séries vérifiées. La cohérence comptable ne garantit ni l’identité économique des titres au fil des restructurations ni la justesse des prix bruts.

```bash
venv/bin/python -I reports/verify_stock_styles.py
```
