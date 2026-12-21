# H45 · Revue indépendante avant lancement

21 décembre 2026. **Aucun blocage pour le transfert historique défini au [protocole](PROTOCOLE.md).** J’ai vérifié le registre, les manifestes, le collecteur, le lanceur, le moteur hérité de H42 et les tests. Aucun fichier de rendements réels ouvert. Tous les calculs de contrôle utilisent des séries fictives.

## Calendrier et composition

Les quatre URL et les empreintes des archives JKP concordent avec celles de H42. La collecte isole janvier 1951 à décembre 1990. Le moteur exige dix séries complètes sur 480 mois, les 480 taux et les 40 années S&P. Les [terciles JKP](https://github.com/bkelly-lab/jkp-data/blob/5795c66cb9296da342b1910a8a972808375be196/src/jkp/data/aux_functions.py#L10245-L10247) agrègent les rendements excédentaires, [datés du mois de réalisation](https://github.com/bkelly-lab/jkp-data/blob/5795c66cb9296da342b1910a8a972808375be196/src/jkp/data/aux_functions.py#L10373-L10393). Le [marché](https://github.com/bkelly-lab/jkp-data/blob/5795c66cb9296da342b1910a8a972808375be196/src/jkp/data/aux_functions.py#L3725-L3744) utilise les capitalisations antérieures. L’ajout de RF divisé par 100 une seule fois est cohérent. Il reste approximatif car [JKP privilégie T30RET](https://data.jkpfactors.com/documents/Documentation.pdf#page=27).

[S&P Dow Jones Indices](https://www.spglobal.com/spdji/en/research-insights/index-literacy/the-sp-500-and-the-dow/) distingue le précurseur à 90 titres et le lancement du S&P 500 le 4 mars 1957. La série Damodaran de 1951 à 1957 inclut donc une période antérieure au lancement. Le contrôle 1958–1990 commence à la première année civile complète. Les soldes de décembre sont appariés aux rendements annuels, sans interpolation et sans frais sur l’indice. Son arrondi à deux décimales de pourcentage peut compter en cas d’écart très faible.

## Contrôles synthétiques

- Les dix tests passent, dont la modification des observations futures, les contrôles d’unités, les fenêtres indépendantes et les égalités aux seuils.
- Sur 480 mois artificiels non constants, j’ai reconstitué les positions en dollars et résolu par dichotomie le montant finançable après chaque arbitrage. Les frais externes de 0,10 % par sens et les provisions internes annuelles de 1 % et 0,50 % sont doublés ensemble dans le scénario prévu. L’écart relatif maximal reste inférieur à 5 × 10⁻¹⁴ pour les chemins mensuels et annuels principaux et les 25 soldes finaux. Chaque fenêtre finance son entrée et sa liquidation.
- Par sommation préalable des blocs circulaires de un, deux et quatre ans, j’ai reproduit les neuf moyennes, intervalles à 95 %, nombres de dépassements et valeurs p sur 49 999 tirages par longueur. Les trois comparaisons emploient les mêmes années. Le premier écart part de 10 000 USD. Aucun facteur douze supplémentaire. Le maximum des trois p à deux ans correspond à l’exigence de battre simultanément les trois témoins. Le seuil corrigé sur les quatorze hypothèses H32 à H45 et les cinq conditions économiques sont appliqués.

## Portée du verdict

Le [filtre JKP](https://github.com/bkelly-lab/jkp-data/blob/5795c66cb9296da342b1910a8a972808375be196/src/jkp/data/aux_functions.py#L10777-L10837) exige un rendement du mois suivant renseigné avant le classement et prévoit un écrêtage conditionnel des données Compustat. Le retard comptable forfaitaire, les petits effectifs initiaux et les coûts supposés limitent encore la reproductibilité à la date d’achat. Quarante ans donnent seulement vingt blocs de deux ans par tirage. La variation de la couverture comptable et la dérive des poids peuvent rendre les écarts peu stationnaires. La correction statistique ne résout pas ces limites.

Le verdict porte sur le marché JKP, le panier neutre et l’historique S&P. Publier aussi le solde des trois mêmes poches conservées est essentiel pour distinguer l’effet de leur sélection de celui du rééquilibrage. Même ces poches renouvellent leurs titres en interne.
