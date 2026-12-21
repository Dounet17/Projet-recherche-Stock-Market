# H42 · Revue indépendante avant lancement

21 décembre 2026. **Aucun blocage pour la comparaison historique des séries publiées.** Revue du protocole amendé, du manifeste, de la collecte, du moteur et du lanceur. Aucun fichier de rendements réels ouvert. Tous les calculs de cette revue portent sur des données artificielles.

## Rendements et chronologie

Le [site JKP](https://jkpfactors.com/data) décrit les marchés en excès du taux sans risque en USD et identifie `pf=3` comme le tercile supérieur. Le code public [pondère les rendements excédentaires du mois suivant](https://github.com/bkelly-lab/jkp-data/blob/5795c66cb9296da342b1910a8a972808375be196/src/jkp/data/aux_functions.py#L10245-L10247), [date les portefeuilles du mois réalisé](https://github.com/bkelly-lab/jkp-data/blob/5795c66cb9296da342b1910a8a972808375be196/src/jkp/data/aux_functions.py#L10373-L10393) et [calcule le marché excédentaire aux capitalisations antérieures](https://github.com/bkelly-lab/jkp-data/blob/5795c66cb9296da342b1910a8a972808375be196/src/jkp/data/aux_functions.py#L3725-L3744). L’ajout unique de RF mensuel divisé par 100, sans autre décalage, est cohérent. Il reste approximatif car [JKP privilégie T30RET](https://data.jkpfactors.com/documents/Documentation.pdf#page=27).

**Limite signalée et intégrée au protocole.** Le [filtre du fournisseur](https://github.com/bkelly-lab/jkp-data/blob/5795c66cb9296da342b1910a8a972808375be196/src/jkp/data/aux_functions.py#L10777-L10837) exige un rendement futur renseigné avant classement. Il prévoit aussi de borner les rendements extrêmes de Compustat selon des quantiles contemporains de CRSP. La composition des portefeuilles pouvait donc être inconnue à la date d’achat. Les données comptables sont retardées forfaitairement de quatre mois selon la [section 2](https://data.jkpfactors.com/documents/Documentation.pdf#page=8), sans vérification individuelle des publications.

## Contrôles effectués

- Les 22 marchés hors États-Unis correspondent à la [liste de French](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/Data_Library/f-f_5developed.html). Les 92 empreintes d’archives sont distinctes. Les effectifs du manifeste isolent les quatre historiques incomplets prévus. L’empreinte des taux concorde avec le manifeste H34.
- Les 10 tests passent. Sur 408 mois fictifs et 23 pays, contrôle indépendant des quatre comptes d’un pays aux trois niveaux de frais par résolution du budget par dichotomie. Écart relatif maximal inférieur à 4 × 10⁻¹⁴. La moyenne des comptes et les 18 retraits successifs d’un pays sont reproduits.
- Les 49 999 tirages directs pour chacune des trois longueurs de blocs reproduisent les deux écarts annualisés, intervalles et probabilités. Ces tests concernent la moyenne des écarts logarithmiques entre pays. Le compte international conserve les parts initiales et laisse dériver leurs poids. Le verdict applique bien toutes les conditions cumulatives.

## Portée

Le diagnostic des mêmes poches conservées reste essentiel pour isoler l’effet des arbitrages. La sélection des historiques complets, les coûts internes supposés, les périodes déjà vues et le faible nombre de blocs indépendants limitent l’interprétation. La correction sur onze hypothèses laisse subsister ces limites. Le contrôle `--verify` couvre le moteur, le lanceur, les données préparées et les résultats. Le collecteur et les tests relèvent du suivi Git.
