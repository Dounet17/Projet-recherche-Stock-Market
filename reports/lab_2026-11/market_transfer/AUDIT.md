# H43 · Revue indépendante avant lancement

21 décembre 2026. **Aucun blocage résiduel pour la comparaison historique annoncée.** La revue porte sur le [protocole](PROTOCOLE.md), le [manifeste](sources.json), la [collecte](../../download_market_transfer.py), le [lanceur](../../run_market_transfer.py) et le [moteur de H42](../../../src/country_styles.py) figé au commit `52e6b5b`. Aucun fichier de rendements réels ouvert. Tous les calculs de contrôle emploient des observations fictives.

## Univers, chronologie et témoins

- Les 23 codes de H42 sont absents des 44 pays candidats et des 28 autres codes sans les quatre séries requises. Les 176 adresses et empreintes d’archives nationales sont distinctes. Les effectifs du manifeste séparent désormais la plage source 1991–2024 de la sélection 2004–2024, qui totalise 75 814 lignes. L’empreinte des taux est celle du manifeste H42.
- Le contrôle de 2004 utilise la présence des dix séries chaque mois. À partir de 2005, le taux mensuel en dollars est ajouté une fois. Les trois terciles supérieurs sont ramenés aux poids 50/25/25 au début du mois. La modification des observations fictives à partir de mai 2018 laisse strictement identiques les soldes antérieurs des 17 pays utilisés dans au moins un groupe.
- Le marché local est pondéré sans plafond. Le panier neutre répartit initialement chacune des trois poches à parts égales entre ses terciles, puis laisse dériver leurs poids. Le témoin qui conserve les seuls terciles supérieurs permet d’isoler le rééquilibrage. Il reste descriptif. Les deux passifs principaux doivent être battus simultanément.
- Les cinq [tests synthétiques](../../../tests/test_market_transfer.py) passent. Un contrôle séparé, sur trois pays fictifs et chacun des trois niveaux de coûts, reconstitue les quatre comptes en dollars. La résolution du budget après frais par dichotomie donne un écart relatif maximal inférieur à 2 × 10⁻¹⁴.

## Traitement de la Russie

La première version imputait une vente en juillet 2022 dans le scénario de perte totale. La correction retire ces frais de la valeur de juillet pour ce seul scénario. Sur les quatre comptes fictifs, la ligne russe est désormais valorisée avant vente au 211ᵉ mois et annulée dès août. Le compte conserve son diviseur de 15. Le capital terminal de ce scénario est inchangé par cette correction. Dans l’autre scénario, la dernière valeur après vente demeure fixe en espèces. Les 14 autres pays ne reçoivent aucun réinvestissement.

La vente au dernier mois disponible est une convention rétrospective. [MSCI a annoncé le déclassement du marché russe à une valeur pratiquement nulle au 9 mars 2022](https://ir.msci.com/node/18906), plusieurs mois avant la fin de la série complète. La présence d’un rendement chez le fournisseur ne garantit donc pas la possibilité de vendre ou de rapatrier le produit.

## Test et portée

Les écarts logarithmiques mensuels sont moyennés entre pays avant tirage. Un tirage direct de 49 999 réplications sur les données fictives, pour chacune des longueurs de six, douze et vingt-quatre mois, reproduit les écarts annualisés, les intervalles individuels et les p unilatérales. Le test préserve les chocs communs du même mois. Il mesure le pays moyen parmi les 16 retenus. Le portefeuille international en dollars laisse dériver les poids nationaux et constitue une mesure économique distincte.

Le verdict utilise la plus grande des deux p à douze mois, multipliée par treize et plafonnée à un. Les vérifications autour du seuil confirment les 11 victoires nationales requises, la priorité du résultat économique central, les coûts doubles, les deux décennies avec nouveaux départs et les deux scénarios russes. Une égalité avec un passif ne suffit pas.

Le choix des 16 historiques continus dépend d’informations ultérieures. Le groupe de 2004 réduit cette dépendance, sous réserve de la disponibilité rétrospective des archives. Le [filtre de construction JKP signalé dans H42](../country_styles/AUDIT.md) peut lui-même dépendre des prix futurs. Les 240 mois ne représentent que vingt blocs annuels sans chevauchement. La correction sur treize règles ne supprime ni les effets de sélection ni le recouvrement historique. Une généralisation à des pays inconnus ou à une période future demanderait une autre validation.
