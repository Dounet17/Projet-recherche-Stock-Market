# Rotations, du choix des titres au capital final

Ces dix études ne répondent pas à la même question. **H46 mesure la sensibilité à une liste d’actions**, H47 à H50 changent la façon de constituer le portefeuille et H51 vérifie si les ordres auraient pu être préparés à l’avance. H52 à H55 examinent des années plus anciennes et la continuité d’une règle. Cette relecture garde leurs règles et leurs comptes tels qu’ils ont été publiés.

[Table des dix constats](fiches.csv) · [Plan de vérification](../METHODE.md) · [Comparaisons multiples](../selection/RESULTATS.md) · [Sensibilité statistique](BLOCS.md)

## H46 et les choix de départ

Les [60 000 listes de sept titres](H46.md) conduisent aux mêmes 600 000 soldes à partir des prix journaliers. L’écart entre les fréquences de double succès sur l’univers des 50 et celui des 500 confirme que la méthode dépend de la sélection initiale. La relecture garde à part la [correction de l’unité de BeiGene](../../rotation_univers/CORRECTION.md), qui change un choix de la série renouvelée. L’absence de remplacement des titres sortis préserve ces disparitions dans le calcul. Le prix réellement récupérable et les droits issus des fusions restent une autre question.

## H47 à H50 et la date de publication

La [lecture des états de SPY](../../../verify_published_picks.py) couvre les 45 situations et deux amendements. On retrouve les 450 premières lignes des états, les 5 712 rangs des 672 choix mensuels de H47 et H48 et le calendrier des 1 397 mouvements de leurs comptes centraux complets. Pour H49, le contrôle part des neuf fonds sectoriels. Pour H50, il repart des cours des membres historiques et retire le mouvement lié au marché selon le protocole.

Le [second calcul des comptes](../../../check_public_accounts.py) recoupe les sources et les ordres, sans importer le moteur de rotation. Il vérifie 2 972 lignes de décision sur l’ensemble des périodes et scénarios publiés, 15 846 mouvements, 75 257 soldes journaliers, 28 545 soldes mensuels et 141 fins de compte. Les 93 redémarrages de cinq ans, les 162 exclusions et les douze comparaisons statistiques sont contrôlés séparément. Ces lignes se recouvrent. On ne peut pas les compter comme autant de nouvelles histoires de marché.

Le contrôle retrouve les empreintes antérieures aux deux corrections documentées, le symbole utilisé pour l’affichage de SBC en novembre 2005 et le format de lecture des valeurs p égales à un. Le rapprochement se fait en mémoire sans réécrire les programmes. Les [résultats d’origine](../../rotation_publique/RESULTATS.md) conservent leurs verdicts.

| Règle centrale | Début | Capital fin 2017 | S&P avec dividendes | Capital 2018–2024 | Verdict du protocole |
|---|---:|---:|---:|---:|---|
| H47 | 1997 | 35 851 $ | 53 525 $ | 63 168 $ | Échec |
| H48 | 1997 | 31 212 $ | 53 525 $ | 45 052 $ | Échec |
| H49 | 2000 | 27 579 $ | 25 788 $ | 22 685 $ | Non concluant |
| H50 | 1997 | 78 686 $ | 53 525 $ | 21 626 $ | Non concluant |

Les départs de 2018 reprennent chacun 10 000 USD et ont pour référence 24 769,64 USD. La correction de Holm des tests principaux sur les années antérieures donne 1 dans les quatre cas. H47 à exécution retardée termine 1997–2017 à 33 734 USD. Elle a des fractions de titres, des revenus réinvestis et des règlements différents du compte H51. Ce chiffre donne un point de comparaison historique indirect pour la sélection des titres.

## H51 et l’investisseur sans connaissance du futur

- [Publications, choix et préparation des ordres](../../retail/CHRONOLOGIE.md). Les dépôts sont antérieurs au mois. Les 84 choix sont reproductibles sans les clôtures futures. Les sept lignes peuvent représenter moins de sept émetteurs. Pendant 35 mois, deux classes d’Alphabet figurent dans les sept lignes.
- [Prix et identité des titres](../../retail/PRIX.md). Le retour aux enchères brutes évite de dépendre d’un rapprochement par la clôture quotidienne. Deux valorisations intermédiaires de SPY diffèrent entre archives. Elles n’interviennent dans aucun ordre.
- [Mouvements, règlements et revenus](../../retail/RELECTURE.md). Les 274 opérations des comptes déterministes et les 20 000 parcours aléatoires déjà publiés concordent. Les [distributions et divisions](../../retail/DISTRIBUTIONS.md) sont examinées séparément.
- [Trésorerie réellement mobilisable](../reglements/RAPPORT.md). Les 131 rachats interviennent assez tard pour le règlement estimé des ventes. Sur les 46 408,91 $ en fin de parcours décalé, 42 720,85 $ restent à recevoir au titre de la vente du dernier jour.
- [Ordres réellement proposés](../reglements/OFFRE.md). Les petits lots de clôture étaient accessibles chez certains intermédiaires, avec des restrictions selon la place et l’année. Les quinze premiers ordres de chaque calendrier précèdent l’annonce de leur prise en charge par Alpaca.
- [Comparaison directe avec SPY](../temoins/RAPPORT.md). La variante décalée passe 270 séances consécutives derrière le compte SPY et 324 derrière l’indice. Son avance reste peu concluante face aux deux références.
- [Origine des 21 639,27 USD d’avance sur l’indice](../../retail/AVANCE.md). Pour la variante décalée, les périodes de détention de Nvidia apportent 16 454,93 USD à l’écart final. L’année 2024 apporte 14 382,12 USD. Les deux décompositions portent sur la même somme.
- [Origine des 5 236,73 USD d’avance sur la règle centrale](../../retail/DECALAGE.md). Les trois épisodes les plus favorables au retard représentent ensemble 5 155,15 USD. Deux correspondent à des pertes moins marquées.
- [Incertitude](../selection/RESULTATS.md). La variante n’a pas été déclarée test principal. Même examinée isolément, sa valeur p unilatérale face à l’indice est proche de 0,185 sur les blocs de six mois, avec seulement sept ans d’observations.

La liste initiale fondée sur les documents de l’époque et l’achat après le signal traitent deux sources possibles d’anticipation. La sélection des sept années connues et la préférence accordée au meilleur calendrier après comparaison restent les réserves principales. Aucun passage d’ordre réel n’est attesté.

## H52 à H55 et le prolongement de H53

Le [contrôle des sélections](../../../verify_early_picks.py) retrouve les 1 600 décisions archivées pour les différentes périodes et variantes de H52 et H53. Le [rapprochement comptable](../../../reconcile_early.py) rétablit les comptes et les deux moitiés de H54. Pour H53, 459 titres ont été retenus au fil du temps. Parmi eux 172 sont absents de l’indice à la fin de 1996. Les 2 878 mouvements réalisés et quatre instructions bloquées expliquent les 2 882 lignes du journal central.

Le [prolongement sur 53 ans](../../long_rotation/RELECTURE.md) retrouve H53 au montant de la liquidation près jusqu’à fin 1996. En 1997, le compte qui conserve ses positions n’a pas les mêmes priorités que celui qui redémarre avec 10 000 USD. Le second finit à 150 759,36 USD, le premier ramené à la même base à 146 963,10 USD. Le protocole porte sur le nouveau départ. Sur les quatorze fenêtres décennales commençant de 2002 à 2015, une seule termine devant l’indice. Ces fenêtres ont des années en commun.

Deux limites ont été traitées séparément. Le [décompte des probabilités par blocs](BLOCS.md) confirme le résultat de H53 sur 1972–1996 pour la durée annoncée, sans faire disparaître sa sensibilité à cette durée. La [recherche des droits des porteurs lors des sorties sans cours](../sorties/RAPPORT.md) documente les événements couverts par la convention de décote. Les sommes, titres reçus et jours de règlement ne sont pas tous établis.

Le [contrôle des références historiques](INDICE.md) complète ces deux points. H53 conserve son avantage central dans les huit lectures documentées de l’indice. Après perte intégrale des sorties sans cours, le signe dépend de la référence. Pour H55, le test principal à partir de 1997 reste non concluant.

## Cours, positions et financement

La [relecture des cotations](../cotations/RAPPORT.md) rapproche les positions avec d’autres prix, déclarations du fonds et documents datés. Sur les cas à examiner, le [contrôle des classements](../classements/RAPPORT.md) ne modifie aucune des vingt cibles de H53. Pour H55, les [droits du porteur de Ford](../classements/FORD.md) peuvent faire perdre au titre sa priorité de conservation en avril 1999. La conséquence sur les ordres ultérieurs reste ouverte.

La [décomposition par période](../contributions/RAPPORT.md) retrouve 86,24 % de l’avance nette du compte de 53 ans sur la tranche initiale de 1972 à 1996. L’examen distinct du [financement des achats](../financement/RAPPORT.md) montre que 99 des 100 séances d’achat de H53 nécessitent tout ou partie du produit de ventes simultanées. Sur le compte H55 redémarré en 2018, 258 mouvements sur 846 valent moins d’une action. Ces comptes avec fractions ne démontrent pas qu’un particulier aurait pu passer exactement les mêmes ordres la veille.

## Reproduction en lecture seule

Depuis la racine du dépôt, avec les archives locales de développement et les pages publiées, lancer le groupe de contrôles suivant.

```bash
venv/bin/python -IB reports/control_lab.py rotations
```

Le [bilan des 22 commandes](controles.csv) indique le statut de chaque programme. L’option `--details` rend aussi visibles les sorties détaillées. Les cinq lanceurs d’origine reçoivent exclusivement `--verify`. Les autres programmes recalculent ou comparent des archives existantes. Aucune option de publication et aucun nouveau tirage de portefeuille. Les tableaux de contrôle statistique utilisent les mêmes séquences de nombres que celles du [plan](../METHODE.md).
