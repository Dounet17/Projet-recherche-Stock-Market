# Une personne aurait-elle pu choisir les titres à l’époque ?

**Oui pour la liste de départ. Le résultat dépend fortement des années choisies.** Avec 10 000 $ et les seules grandes lignes déjà publiées de SPY, H47 finit à **63 168 $** en 2018–2024. L’indice américain dividendes réinvestis finit à **24 770 $**. La même règle commence par perdre face à l’indice sur les 21 ans antérieurs, la comparaison retenue [avant le calcul](PROTOCOLE.md). La pire baisse du compte atteint 78 %. Il serait trompeur de déduire du seul montant final que la stratégie offre un avantage reproductible.

[Rejouer les décisions](../../../web/toutes_hypotheses.html?vue=public#publications) · [Comparer les courbes depuis 1997](../../../web/toutes_hypotheses.html?vue=public&debut=1997) · [Registre complet](../registre_hypotheses.csv)

## Exemple du 2 janvier 2018

1. La personne consulte le [portefeuille de SPY au 30 septembre 2017, déposé auprès de la SEC le 29 novembre](https://www.sec.gov/Archives/edgar/data/884394/000119312517355427/d418234dn30d.htm). La règle ne permet d’utiliser que les dépôts antérieurs au 1er janvier. Les sept premières lignes sont alors Apple, Microsoft, Facebook, Amazon, Berkshire Hathaway B, Johnson & Johnson et Exxon Mobil. Tesla et Nvidia ne font pas partie de cette sélection.
2. Après la clôture du 2 janvier, la progression de Microsoft sur les 126 intervalles précédents atteint **27,39 %** contre 24,68 % pour Amazon et 22,23 % pour Facebook, dividendes compris. Microsoft dépasse aussi sa moyenne des 200 dernières clôtures.
3. Le compte achète Microsoft à la clôture du **3 janvier**. Il garde cette position jusqu’au prochain changement mensuel ou à une éventuelle sortie de l’indice. Si le premier titre au classement ne passe pas les deux seuils, le compte garde son argent en espèces.

Le document utilisé reste le même jusqu’à la publication d’un état plus récent, sous une limite d’ancienneté. Les [45 états retrouvés](../dated_spy/README.md) sont publiés **52 à 97 jours** après la date des positions, 60 jours en médiane. Les deux dates ont été conservées. Le [journal des titres](results/links.csv) distingue les changements de nom et les classes d’actions. Les actions disparues après la sélection restent dans l’étude.

## Comparaisons à dates et capital identiques

Chaque colonne repart de 10 000 USD, sans apport. Les montants comprennent les frais du compte et sa liquidation finale, hors fiscalité, revenus réinvestis. L’indice S&P 500 Total Return ne paie aucuns frais. Les deux parties ne se multiplient pas exactement pour retrouver le compte continu, car le compte redémarré vend puis reste en espèces jusqu’à sa première transaction.

| Méthode | 1997–2017 | 2018–2024 | 1997–2024 | Rendement annuel composé sur 28 ans | Pire baisse quotidienne depuis un sommet sur 28 ans |
|---|---:|---:|---:|---:|---:|
| S&P 500 TR | 53 525 $ | 24 770 $ | 132 578 $ | 9,67 % | −55,25 % |
| H47 · Une action sur sept | 35 851 $ | 63 168 $ | 228 839 $ | 11,83 % | −78,10 % |
| H48 · Trois lignes sur dix au plus | 31 212 $ | 45 052 $ | 141 972 $ | 9,94 % | −58,93 % |
| H50 · Vingt actions sur tendance propre | 78 686 $ | 21 626 $ | 171 635 $ | 10,69 % | −57,69 % |

Les [neuf fonds sectoriels de 1998](https://www.sec.gov/files/divisions/investment/noaction/1999/selectsectorspdr050699.pdf) exigent un démarrage plus tardif pour H49. Comparer les montants de sa première et de sa troisième colonne **uniquement** au témoin ci-dessous.

| Méthode | 2000–2017 | 2018–2024 | 2000–2024 | Rendement annuel sur 25 ans | Pire baisse sur 25 ans |
|---|---:|---:|---:|---:|---:|
| S&P 500 TR | 25 788 $ | 24 770 $ | 63 876 $ | 7,70 % | −55,25 % |
| H49 · Trois secteurs sur neuf | 27 579 $ | 22 685 $ | 63 576 $ | 7,68 % | −30,21 % |

H49 transpose aux ETF le phénomène de [tendance sectorielle de Moskowitz et Grinblatt](https://doi.org/10.1111/0022-1082.00146). H50 adapte le [momentum résiduel de Blitz, Huij et Martens](https://pure.eur.nl/ws/files/46882404/ResidualMomentum-2011.pdf). Tous les trimestres, elle évalue les membres historiques de l’indice en retranchant une estimation de la variation liée au marché, puis conserve les titres encore bien classés. Ces adaptations diffèrent des portefeuilles des articles.

## Quelle part du résultat de H47 tient à la rotation ?

Sur 2018–2024, acheter les sept lignes de départ et les garder donne 33 566 $. Répartir chaque mois à parts égales sur les sept dernières lignes publiées donne 40 527 $. La rotation donne 63 168 $. Elle dépasse aussi les deux témoins sur 1997–2024, où ils finissent à 80 852 $ et 125 818 $. Sur 1997–2017 le panier initial à 55 100 $ la devance. La liste publique donne donc déjà une partie du bénéfice récent.

- H47 bat l’indice **6 années sur 7** en 2018–2024 et **17 sur 28** sur toute la période. La pire baisse récente est de 43,54 % contre 33,79 % pour l’indice. La grande perte de 78,10 % va du 27 mars 2000 au 22 mars 2004. Un compte à 100 au sommet vaut alors environ 22.
- En recommençant tous les mois de janvier pour cinq ans, H47 bat l’indice **15 fois sur 24**, H48 14 sur 24, H49 9 sur 21, H50 11 sur 24. Ces [fenêtres glissantes](results/five_years.csv) se recoupent.
- Nvidia apporte **27 877 $** sur les 53 168 $ de gain net de H47 en 2018–2024. Tesla coûte 6 233 $. Les [contributions comptables](contribution.csv) dépendent aussi du capital accumulé avant chaque achat.
- Une [nouvelle simulation sans un candidat](results/without.csv) modifie tous les arbitrages suivants. En 2018–2024, H47 atteint 34 502 $ sans Nvidia, 71 517 $ sans Tesla et 43 134 $ sans les deux. Chacune des douze exclusions individuelles maintient l’avance. Sur 1997–2024, enlever Apple donne 110 433 $ et enlever Nvidia 124 992 $, deux montants inférieurs à l’indice. Retirer ensemble Tesla et Nvidia donne 156 264 $. Ces diagnostics ne constituent pas une règle d’achat.

### Coûts et possibilité d’exécution

| H47 | Règle de base | Frais doubles | Une séance de retard | Ventes puis achats séparés | Dépôts lus un mois plus tard |
|---|---:|---:|---:|---:|---:|
| 1997–2017 | 35 851 $ | 29 148 $ | 33 734 $ | 28 026 $ | 38 412 $ |
| 2018–2024 | 63 168 $ | 61 485 $ | 62 975 $ | 61 650 $ | 57 764 $ |
| 1997–2024 | 228 839 $ | 181 277 $ | 216 558 $ | 176 124 $ | 224 208 $ |

Les comptes H47 à H50 de base supposent des fractions d’actions, des revenus immédiatement réinvestis et la possibilité de remployer les ventes à la même clôture. Coût dans chaque sens de 0,25 % jusqu’en 2000, de 0,10 % en 2001–2010 et de 0,05 % ensuite. Les espèces ne rapportent rien. Hors impôts et change. Ce sont des simulations.

Les coûts doubles laissent H48 à 117 372 $ sur 28 ans, derrière l’indice. H50 finit à peine devant l’ensemble de ses titres admissibles rééquipondérés chaque trimestre à 168 561 $. Elle connaît 28 sorties forcées. Pour les retraits sans cours, sa décote centrale est de 10 %. Porter la décote à 100 % ramène le compte à 59 278 $. Une décote nulle donne 192 491 $. Le montant exact dépend du traitement des titres retirés. Voir les [comptes détaillés](results/accounts.csv) et les [limites des cours et des identifiants historiques](../dated_members/PROVENANCE.md).

## Verdict annoncé avant les essais

La contre-épreuve commence en 1997, ou en 2000 pour H49. Les années 2018–2024 ont inspiré le choix des règles. Les années antérieures ont déjà servi à d’autres recherches. Aucune période n’est une observation prospective.

| Règle | Première partie jusqu’à 2006, compte / indice | 2007–2017, compte / indice | Écart annuel logarithmique moyen avant 2018, intervalle à 95 % en points | p unilatérale | Verdict |
|---|---:|---:|---:|---:|---|
| H47 | 12 653 / 22 447 | 28 324 / 23 845 | −1,91 [−10,73 à +6,57] | 0,67130 | Échec |
| H48 | 11 360 / 22 447 | 27 953 / 23 845 | −2,57 [−7,65 à +2,82] | 0,83422 | Échec |
| H49 | 14 681 / 10 815 | 19 165 / 23 845 | +0,37 [−4,45 à +5,40] | 0,43754 | Non concluant |
| H50 | 41 649 / 22 447 | 18 388 / 23 845 | +1,83 [−3,31 à +7,55] | 0,25302 | Non concluant |

Les [49 999 rééchantillonnages par blocs](results/inference.csv) portent sur les écarts mensuels de croissance logarithmique. Avec des blocs de douze mois, les quatre valeurs p corrigées par Holm valent 1. Le résultat demeure non significatif avec des blocs de trois ou vingt-quatre mois. En appliquant à titre indicatif une correction de Bonferroni pour les 48 inscriptions, toutes les valeurs corrigées valent aussi 1. Le choix de la famille de méthodes, l’usage répété des périodes et le risque du portefeuille restent des limites.

**Conclusion pour le mémoire.** Une sélection mensuelle fondée sur les positions déjà rendues publiques par un fonds indiciel et les seuls cours passés a dépassé le S&P 500 dividendes réinvestis sur 1997–2024, frais de négociation déduits. La performance se concentre dans la période récente. L’échec sur 1997–2017, les pertes temporaires et la sensibilité à quelques titres ne permettent pas d’établir un avantage durable. La reconstitution des listes réduit le biais de survivance lié au choix des entreprises sans supprimer le risque de sélection des règles après observation des résultats.

## Piste d’audit

Les règles ont été inscrites au dépôt local dans la révision `482243d`, les données contrôlées dans `654871c`, le calcul et les [tests avant lancement](AUDIT.md) figés dans `1773573`. Les sources complètes incluent [les cours historiques des membres](https://github.com/Johnbrick123/sp500-data/releases/tag/snapshot-2026-12), [les dépôts SEC](../dated_spy/filings.csv) et [l’indice de rendement total](https://finance.yahoo.com/quote/%5ESP500TR/history/). Aucune ouverture des séries réservées à la validation.

Une seconde lecture des 47 pièces SEC, dont deux amendements sans changement des rangs, a retrouvé les 450 lignes. Les 672 décisions mensuelles de H47 et H48, les 5 712 rangs et le calendrier des 1 397 mouvements concordent. Les 45 états ont tous servi, le dépôt précédant le premier jour du mois de 1 à 402 jours. Aucune ligne candidate n’a été rejetée pour absence d’historique ou d’appartenance. H47 passe 31 mois sur 336 sans cible. La [réconciliation des soldes](reconciliation.csv) recalcule les 75 257 journées de 20 comptes centraux à partir des ordres et des prix. L’écart maximal est inférieur à un millionième de dollar.

Deux ajustements après le lancement n’ont modifié aucun résultat. La vérification lit les valeurs p comme décimales même lorsqu’elles valent toutes 1. Le symbole de SBC pour l’affichage devient T le [1er décembre 2005](https://www.sec.gov/Archives/edgar/data/1333976/000087562605002021/s487.txt) au lieu du 21 novembre. Aucune décision ne tombe dans l’intervalle et le changement ne touche ni les cours ni l’identité du titre. Le [manifeste](results/manifest.json) conserve les empreintes des programmes au lancement et celles des archives initiales.

[Décisions](results/decisions.csv.gz) · [Transactions](results/trades.csv.gz) · [Comptes quotidiens](results/daily.csv.gz) · [Soldes mensuels](results/monthly.csv.gz) · [Verdicts](results/verdicts.csv)

Depuis la racine du dépôt, ces commandes contrôlent les résultats archivés sans relancer les stratégies. Les deux dernières utilisent aussi les archives locales de données.

```bash
venv/bin/python -I reports/run_public_rotation.py --verify
venv/bin/python -I reports/verify_published_picks.py
venv/bin/python -I reports/reconcile_public_rotation.py
```
