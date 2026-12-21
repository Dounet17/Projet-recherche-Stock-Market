# H45 · La sélection de H42 fonctionne-t-elle aux États-Unis avant 1991 ?

21 décembre 2026. H45 est inscrite dans le [registre](../registre_hypotheses.csv) au commit `a0e097e`. Une règle, une seule simulation sur les données. Le résultat américain de H42 depuis 1991, les transferts géographiques et la difficulté de mise en œuvre de H44 sont connus. Des années antérieures ont déjà servi à d’autres recherches, dont [H40](../historical_members/PROTOCOLE.md). L’essai mesure un transfert temporel rétrospectif. La règle et les données de départ ne dépendent d’aucune performance calculée dans H45.

## Données retenues

Un seul pays, les États-Unis, sur les quarante années civiles de janvier 1951 à décembre 1990. Le [collecteur](../../download_us_transfer.py) enregistre uniquement cette période. La vérification préalable a porté sur les dates, les identifiants, les effectifs, les formats, les empreintes et l’absence de valeurs manquantes. Aucun rendement de portefeuille n’a été calculé. Le [manifeste](sources.json) identifie les archives reçues et les trois fichiers bornés.

1. **Portefeuilles JKP.** Les quatre archives américaines de [Global Factor Data de Jensen, Kelly et Pedersen](https://jkpfactors.com/data) ont les mêmes empreintes complètes que [les archives de H42](../country_styles/sources.json). Les filtres Parquet retiennent 480 mois et dix observations par mois, un marché et neuf terciles. Chacun des trois critères classe les actions en trois groupes. Les [conventions du fournisseur](https://data.jkpfactors.com/documents/Documentation.pdf#page=8) comprennent un plafonnement du poids des grandes sociétés et un retard forfaitaire de quatre mois pour les comptes d’entreprise.
2. **Taux sans risque.** Les dix séries JKP mensuelles sont en excès du taux américain, en dollars et en fraction. Comme dans [H42](../country_styles/PROTOCOLE.md), le calcul ajoute une fois le taux du même mois. Le fichier mensuel [F-F Research Data Factors](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/Data_Library/f-f_factors.html) de Kenneth French fournit les 480 observations de RF en pourcentage, divisées par 100. Il s’agit d’une approximation du taux privilégié par JKP. Les rendements sont datés du mois de réalisation, sans décalage supplémentaire.
3. **Historique S&P.** Le tableau annuel d’[Aswath Damodaran](https://pages.stern.nyu.edu/~adamodar/New_Home_Page/datafile/histretSP.html) donne 40 valeurs en pourcentage, dividendes compris, avec un arrondi à deux décimales de pourcentage. Le S&P 500 moderne a été [lancé le 4 mars 1957](https://www.spglobal.com/en/research-insights/market-insights/celebrating-64-years-of-the-sp-500) après un [indice précurseur de 90 sociétés](https://www.spglobal.com/spdji/en/landing/investment-themes/the-500/). Les années 1951–1956 précèdent ce lancement et 1957 est une année de transition. Un compte indépendant commence donc en 1958, première année civile complète du nouvel indice. Aucun cours mensuel du S&P n’est interpolé.

## Placements et frais

Chaque compte part de 10 000 USD, revenus réinvestis, sans emprunt, vente à découvert, impôt ou conversion de devises. Les parts théoriques sont fractionnables. Le [moteur inchangé de H42](../../../src/country_styles.py) traite les quatre comptes JKP.

- **H45** remet chaque mois 50 % sur le tiers supérieur de la performance passée (`ret_12_1`), 25 % sur le tiers supérieur de la rentabilité d’exploitation sur capitaux propres (`ope_be`) et 25 % sur le tiers supérieur de la valeur comptable rapportée au cours (`be_me`). Les trois séries portent le code `pf=3` et leurs pondérations par capitalisation sont plafonnées (`vw_cap`).
- **Le marché JKP** suit le marché américain pondéré par capitalisation sans plafond (`mkt`, `vw`).
- **Le panier neutre** répartit chaque poche des mêmes proportions 50/25/25 en trois parts égales entre tous ses terciles, puis laisse dériver leurs poids.
- **Les trois poches conservées** achètent les mêmes terciles hauts aux mêmes poids de départ que H45 puis gardent ces parts. Cette comparaison descriptive permet d’isoler l’effet des arbitrages. Les titres composant chaque tercile restent renouvelés par JKP.
- **L’indice S&P** capitalise chaque rendement annuel total sans frais, comme dans H40. Ce témoin gratuit reste identique dans tous les scénarios de frais. Il mesure le résultat d’un indice théorique sur de grandes sociétés, avec un univers différent des portefeuilles JKP.

Le compte JKP finance un coût de 0,10 % du montant de chaque achat et vente, entrée et liquidation comprises. Les changements de poids sont calculés après financement des frais. Les provisions internes annuelles sont de 1 % sur les terciles de performance et de 0,50 % sur les deux familles comptables, réparties géométriquement au fil des mois. Le marché JKP ne paie que les frais externes. Le doublement porte sur ces deux types de coûts. Ces hypothèses reconduisent celles de H42. Elles ne constituent pas une estimation des coûts américains de 1951.

## Périodes, sorties et décision

Le compte principal couvre 1951–1990 aux coûts centraux. Un second compte porte sur les mêmes années avec coûts doubles. Trois autres comptes indépendants, aux coûts centraux, couvrent 1951–1970, 1971–1990 et 1958–1990. Chacun recommence à 10 000 USD et finance sa propre entrée ainsi que sa liquidation. Les soldes mensuels des quatre comptes JKP et les soldes de décembre des cinq placements sont conservés pour la période principale. Le dernier solde inclut la liquidation. Les soldes finaux de toutes les périodes et le taux de croissance composé déduit de ces montants décrivent l’effet économique.

Pour chaque année du compte principal, prendre le logarithme du rapport entre les soldes de décembre successifs, à partir de 10 000 USD pour la première année. Soustraire à celui de H45 le rendement logarithmique du même témoin la même année. Les trois comparaisons principales sont **marché JKP, panier neutre et S&P**. Les trois poches conservées restent un diagnostic.

Rééchantillonner ensemble les 40 années par blocs circulaires de **deux ans**, 49 999 tirages avec remise, générateur NumPy et graine 4545. Chaque tirage est une moyenne d’écarts annuels. Il ne faut donc appliquer aucun facteur douze. La p unilatérale compte les simulations recentrées sur zéro qui atteignent ou dépassent l’écart observé, avec ajout d’une unité au numérateur et au dénominateur. Les intervalles individuels à 95 % utilisent les quantiles 2,5 % et 97,5 % des simulations non recentrées. Les blocs de un et quatre ans mesurent la sensibilité. La p conjointe est le maximum des trois p à deux ans. La multiplier par quatorze pour les règles H32 à H45 et plafonner à un.

1. **Échec** si H45 termine derrière au moins un des trois passifs ou à égalité sur 1951–1990 aux coûts centraux.
2. **Réussite historique** si H45 termine strictement devant les trois passifs dans chacun des cinq comptes, avec une p conjointe corrigée strictement inférieure à 0,05.
3. **Non concluant** dans tous les autres cas. Les verdicts des autres études restent inchangés.

## Limites et contrôle

En 1951, le tercile supérieur de rentabilité descend à huit titres et celui de valeur à treize. Les séries comptables historiques peuvent refléter une disponibilité rétrospective des entreprises. La [procédure JKP](https://github.com/bkelly-lab/jkp-data/blob/5795c66cb9296da342b1910a8a972808375be196/src/jkp/data/aux_functions.py#L10777-L10837) exige un rendement du mois suivant renseigné et prévoit un écrêtage des rendements extrêmes de Compustat. Les observations publiées ne garantissent pas qu’on pouvait construire ces portefeuilles en temps réel. Les données de *Global Factor Data* sont utilisées pour cette recherche non commerciale sous [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). Les transformations sont les nôtres.

Le [lanceur](../../run_us_transfer.py) exige une inscription figée, vérifie les empreintes des trois fichiers et refuse un second lancement. La revue indépendante et les [tests sur données artificielles](../../../tests/test_us_transfer.py) précèdent le premier calcul. Le contrôle ultérieur des empreintes ne relance aucun compte.

```bash
venv/bin/python -IB reports/download_us_transfer.py
venv/bin/python -IB tests/test_us_transfer.py
OPENBLAS_NUM_THREADS=1 venv/bin/python -IB reports/run_us_transfer.py
venv/bin/python -IB reports/run_us_transfer.py --verify
```
