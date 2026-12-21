# Les écarts de prix changent-ils les titres ciblés ?

**Une opération sur titre peut changer une décision de H55.** Le 1er avril 1999, Ford occupe la dernière place qui permet de conserver une position. Si la distribution d’Associates First Capital est évaluée avec la quantité annoncée aux porteurs ordinaires et les prix nominaux de clôture, Ford passe du 40e au 44e rang. L’[examen de Ford](FORD.md) explique pourquoi le résultat n’est pas imputable à un simple arrondi. Le même événement apparaît dans trois journaux ayant des dates de départ ou de fin différentes.

La vérification porte sur des variations signalées dans les [positions détenues](../cotations/divergences.csv). Elle tient fixes les autres prix, les règles, les positions précédentes publiées et le calendrier. Les [212 classements](signaux.csv) couvrent 1972 à 2024. Le recalcul initial retrouve les quarante premiers rangs et scores, puis les vingt titres des **536 décisions** issues des cinq comptes. Les 100 classements de H53 figurent aussi au début de H55. Les comptes ont des historiques communs.

## Lecture en deux temps

1. **67 couples titre et date.** Le rapprochement de Grumman en 1994 et 66 différences supérieures à un point de base sur des titres détenus depuis 2016 ont été examinés avant le cas Ford. Ces observations se retrouvent dans 536 fenêtres de titre et de trimestre. Elles concernent 40 dates de classement. Aucune substitution isolée ni conjointe de ces rapports de prix ne change une des vingt lignes ciblées aux dates examinées.
2. **La pièce supplémentaire sur Ford.** Le contrôle documentaire des scissions a ensuite isolé la quotité de Ford. Ses huit fenêtres trimestrielles ne chevauchent aucune des précédentes. Le programme contrôle les empreintes des trois premiers tableaux en faisant abstraction de ce complément. Le [plan](METHODE.md) distingue les deux étapes.

| Journal | Choix archivés | Choix dont les 504 intervalles recouvrent au moins une divergence | Changements de composition conditionnels |
|---|---:|---:|---:|
| H53, 1972–1996 | 100 | 8 | 0 |
| H55, 1972–2024 | 212 | 48 | 1 |
| H55, 1997–2024 | 112 | 40 | 1 |
| H55, 1997–2017 | 84 | 15 | 1 |
| H55, 2018–2024 | 28 | 25 | 0 |

## Du prix au classement

Les 68 variations sont présentes dans 544 fenêtres, dont 272 sur les intervalles d’estimation du bêta, 261 dans la période de classement et 11 sur les 21 dernières séances de contrôle. Pour 37 des 544 cas, le titre n’est pas membre pendant l’intégralité de la fenêtre. Il ne se trouve donc pas dans le classement. Les [observations détaillées](variations.csv) donnent pour chaque variation le rang et la note du titre pour le prix d’origine, après substitution du seul facteur signalé, puis après prise en compte simultanée de tous ceux de la fenêtre.

- **Grumman, 7 mars 1994.** La comparaison à un prix brut n’écarte pas une distribution. Au signal du 4 avril, la variation est la 485e et ne participe pas à la note. Le titre reste au rang 214. Pour les sept autres fenêtres il manque la présence continue dans l’indice. La valorisation du titre réellement détenu en mars reste une question distincte.
- **Intuitive Surgical, 19 et 20 octobre 2016.** Au 2 octobre 2017, ISRG passe du rang 41 au 40 si l’on remplace les variations ensemble. Il n’était pas dans le groupe à maintenir et n’entre pas dans les vingt premiers choix. Au-delà du cas Ford, c’est le seul changement de composition des quarante premiers.
- **Garmin, 7 et 8 décembre 2021.** Les deux variations, de sens contraires, sont dans les 21 séances ignorées au premier trimestre 2022. Au classement d’avril, les contrôles isolés donnent les rangs 443 et 428 tandis que leur prise en compte conjointe laisse Garmin au rang 434. Aucun des autres classements examinés ne l’amène dans les quarante premiers.

Les rapports de prix retenus ensemble modifient au moins un rang à treize dates. Il n’y a pas de correction de rendement à déduire du seul nombre d’écarts. On ne vérifie ici que les variations relevées et certaines concernent un prix hors distributions ou une quantité conditionnelle. Les titres non détenus, les éventuels ajustements rétrospectifs partagés entre les bases et les points sans deuxième source restent des limites.

## Reproduction

Depuis la racine du projet, en présence des archives historiques, exécuter les deux vérifications en lecture seule.

```bash
venv/bin/python -IB reports/check_rank_evidence.py
venv/bin/python -IB reports/check_ford_distribution.py
```

Le [contrôle des rangs](../../../check_rank_evidence.py) ne transmet à aucun trimestre suivant le résultat d’une modification de prix. Le [relevé par compte](choix.csv) utilise les positions antérieures archivées. Les 1 624 vérifications isolées sur ces journaux partagent les mêmes 68 variations. Le [second calcul ciblé](../../../check_ford_distribution.py) ne lit que les prix de la fenêtre de Ford et confirme séparément la décision sensible. Aucune nouvelle hypothèse, simulation d’ordre ou estimation de capital corrigé.

## Pièce complémentaire sur General Dynamics

Le [complément des cotations](../cotations/complement.csv) distingue le 30 mars 1993, après la première publication des relevés. L’écart d’environ 30,64 points de base entre le facteur archivé et le calcul fondé sur la distribution de 20 USD entre dans [huit trimestres](complement_signaux.csv). Dans quatre de ces fenêtres figure également le mouvement de Grumman. Le premier signal du 1er avril 1993 est trop rapproché pour que la variation entre dans la note de General Dynamics. Sa note change aux sept dates suivantes, sans changement de son rang. Les [douze lignes observées](complement_variations.csv) comprennent huit fois General Dynamics et quatre fois Grumman. Les [seize choix de H53 et H55](complement_choix.csv) restent identiques. Il s’agit du même épisode de marché pour les deux journaux.
