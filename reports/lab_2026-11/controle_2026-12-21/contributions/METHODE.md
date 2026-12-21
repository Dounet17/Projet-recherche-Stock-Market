# Mesurer l’origine temporelle de l’écart de H53 et H55

Complément défini après consultation des résultats et des écarts de prix. Ce contrôle porte sur les cinq journaux centraux, sans modifier les règles ni les opérations. Les contributions sont descriptives, sans nouveau test d’admission. L’objectif est de séparer trois questions. Quand l’avance apparaît-elle ? Que représentent les écarts de prix documentés dans la position détenue ? Les soldes se reconstituent-ils à partir des seuls ordres publiés ?

## Reconstitution depuis les mouvements signés

Reconstituer les positions en unités de cours ajusté par cumul des montants d’ordre divisés par les prix des jours correspondants. À chaque retrait sans prix, vérifier la perte et la vente à partir du dernier cours disponible. Contrôler chaque jour les liquidités, la somme des positions et le compte après coûts. Ne résoudre aucun budget, ne générer aucune instruction. Les quantités en unités ajustées servent uniquement à rapprocher les valeurs. Il ne s’agit pas de nombres d’actions négociables.

Pour chaque divergence de la [première liste](../cotations/divergences.csv) et du [complément](../cotations/complement.csv), mesurer le montant de la position de la veille multiplié par la différence de ses facteurs de croissance, en dollars et en fraction du compte à la veille. Conserver cette différence locale, frais et titres antérieurs fixes. Ne pas composer ces différences au fil du temps. Isoler les cas à pièces conditionnelles. Les quatre départs de H55, et H53 avant fin 1996, ne sont pas indépendants.

## Contribution à l’écart final

Pour les années couvertes, noter V le capital net du journal, I le niveau de la référence de l’étude avec dividendes et T la fin de la fenêtre. La contribution de l’année t en dollars finaux est I(T) multiplié par la variation de V/I entre les deux fins d’année. La somme doit retrouver l’écart final V(T) − I(T) puisque les deux montants de départ sont identiques. Décrire aussi les mêmes grandeurs sur les trois segments 1972–1996, 1997–2017 et 2018–2024 quand ils appartiennent au même compte, sans réinitialiser ses positions. Garder à part les vrais départs ultérieurs.

Pour contrôler chaque contribution annuelle, rapprocher la variation du compte avec le produit brut des titres détenus, les décotes sur les sorties, les frais et la variation de l’indice appliquée au capital initial de l’année. Exprimer ces postes à la fin de la fenêtre avec le rapport I(T)/I(t). Les contributions brutes des titres n’enlèvent pas le coût de la comparaison à l’indice. Celui-ci est comptabilisé séparément pour toute l’année, car on ne dispose pas d’une série quotidienne de l’indice avec dividendes avant 1997. Ne pas interpoler d’indice entre deux fins d’année. Ne pas confondre ces écritures avec le solde d’un compte qui aurait supprimé un titre, une année ou des frais.
