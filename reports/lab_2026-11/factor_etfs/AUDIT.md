# H38 · Revue indépendante avant le premier calcul

21 décembre 2026. **Aucun blocage identifié pour le test descriptif prévu.** La revue porte sur le [protocole](PROTOCOL.md), le [manifeste](sources.json), la collecte, la préparation, les comptes, le lancement et les statistiques. Les contrôles de calcul utilisent exclusivement des données artificielles. Aucun cours réel, aucune période réservée et aucun identifiant de connexion n’ont été consultés pour cet audit.

## Chronologie et prix

Le registre précise maintenant que les enchères servent au contrôle de couverture. Les arbitrages reposent sur les quantités détenues et les clôtures brutes de la veille. Les ventes simulées s’arrêtent avant 11 h 15 à New York. Leur produit net effectivement obtenu et les liquidités disponibles déterminent les budgets d’achat. Les transactions suivantes commencent à 11 h 15. L’entrée initiale et la liquidation se déroulent sur des dates distinctes. Les tests de modification des données futures préservent les ordres passés.

Les formulaires de [MTUM](https://www.ishares.com/us/literature/tax-information/form-8937-ishares-msci-usa-momentum-factor-etf-11-4-2026.pdf) et [QUAL](https://www.ishares.com/us/literature/tax-information/form-8937-ishares-msci-usa-quality-factor-etf-11-4-2026.pdf) confirment les divisions par quatre de novembre 2026. La remise à l’échelle des distributions publiées par iShares intervient uniquement dans le contrôle de concordance. Les comptes emploient les montants bruts de l’époque et la date de paiement de l’émetteur.

## Vérifications numériques

- Les 16 tests de `tests/test_factor_etfs.py` passent. Le lanceur interroge le registre avant toute lecture de la base préparée, vérifie ses quatre empreintes et exige un répertoire de résultats inédit.
- Un second essai a simulé en mémoire la chaîne complète sur 1 761 séances fictives, dix fonds et 84 mois, avec des volumes parfois nuls, des ventes partielles et des distributions jusqu’à la dernière séance. Pour les 40 comptes, j’ai reconstitué les parts par cumul des ordres et les soldes en séparant les revenus acquis des sommes encaissables. L’écart maximal sur les espèces et la valeur quotidienne du compte reste inférieur à 2 × 10⁻¹¹ USD. Les limites de participation, le financement, les arrondis en parts entières et la composition des rendements annuels sont respectés.
- Un tirage direct de 1 001 réplications sur six séries fictives reproduit les écarts logarithmiques annualisés, les intervalles et les probabilités unilatérales du moteur pour les blocs de trois, six et douze mois. La décision retient la plus grande des six probabilités à six mois, avec seuil strict de 0,025. Elle vérifie les six avances et la liquidation de tous les comptes aux frais centraux et doubles.

## Limites à conserver dans le bilan

Selon la [documentation d’Alpaca](https://docs.alpaca.markets/us/docs/market-data-faq), certaines transactions peuvent alimenter le volume sans entrer dans le calcul du prix moyen. Une minute de petits lots peut même ne produire aucune barre. Le moteur traite les fenêtres sans barre comme indisponibles. L’obtention du prix moyen agrégé sur toute la fenêtre et le réemploi immédiat des ventes restent des hypothèses.

Le témoin à trois fonds isole le rééquilibrage et la mise en commun des revenus. Les fonds de qualité et de valeur séparés modifient la sélection initiale de H34. Les sept années déjà explorées et la sélection rétrospective des produits limitent ce que H38 peut établir sur la méthode d’origine.
