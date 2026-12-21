# La règle était-elle écrite avant le résultat ?

**Pour H51, la réponse est oui, y compris pour le retard d’une séance.** La première version avait déjà défini ce retard comme un contrôle de sensibilité. Elle excluait le remplacement de la règle centrale par une variante. L’avantage de la sélection de H47 sur 2018–2024 et sa faiblesse sur 1997–2017 étaient déjà connus à la rédaction de H51. Le résultat de 46 408,91 USD ne devient donc pas une confirmation indépendante.

## Trois degrés de documentation

| Pièces trouvées dans le dépôt | Études | Nombre |
|---|---|---:|
| Registre au statut de protocole figé et texte du protocole dans une révision strictement antérieure au premier résultat repéré | H14 à H29 et H32 à H55 | 40 |
| Protocole dans une révision antérieure, inscription au registre après les premiers résultats | H10 à H13 | 4 |
| Texte indiqué au registre et résultat dans la même révision initiale | H01 à H09 | 9 |

Parmi les 40 premières, **34 déclarent s’inspirer de résultats déjà vus**. Une hypothèse peut être écrite avant son propre calcul et rester influencée par les observations dont elle est issue. Parmi les neuf dernières, huit utilisent le rapport lui-même comme document de protocole. Pour H03, le texte du protocole et le tableau des essais de développement apparaissent dans la même révision. Ces observations ne permettent pas de dater un premier essai hors du dépôt.

Le [tableau des 53 études](registre.csv) distingue le premier texte, le statut du registre, la version du document disponible avant le résultat, le premier résultat et le premier fichier numérique repéré. La colonne `premier_resultat` prend le premier des deux repères suivants dans l’ordre des ancêtres Git.

- Une ligne du registre au-delà du statut de protocole figé, avec un champ de résultat renseigné.
- Une archive numérique identifiée pour l’étude, dont le chemin figure dans la dernière colonne. Dans certains cas, une même archive contient plusieurs études.

Le choix du premier repère évite par exemple d’attendre la publication des séries mensuelles de H42 dans `f2eac14`, car le registre donne déjà le verdict dans `c11e316`. Les archives financières sont localisées par leurs noms dans les arbres de fichiers. Le calcul de chronologie ne lit aucun cours, aucune prédiction et aucun fichier de rendement. Les modifications du registre sont examinées sans ouvrir les jeux de validation.

## Les révisions décisives

| Cas | Premier protocole | Dernier texte disponible avant le résultat | Premier résultat repéré | Portée |
|---|---|---|---|---|
| H03 | `f74787e` | — | `f74787e` | Ordre interne inconnu pour cette livraison |
| H11 | `6ea539e` | `ad861d9` | `e33cf8d` | Protocole antérieur à la création du registre |
| H42 | `52e6b5b` | `52e6b5b` | `c11e316` | Comparaison locale sur 18 pays |
| H43 | `87c97ec` | `87c97ec` | `19270d5` | Résultats de H42 déjà publiés |
| H46 | `eb63b45` | `eb63b45` | `31c5ab4` | Résultats de H03 déjà connus |
| H47 à H50 | `482243d` | `1773573` | `be3d2ae` | Contre-épreuve sur les années antérieures à 2018 |
| **H51** | `209b4d3` | `9bf94cc` | `db40e58` | H47 et les deux périodes déjà connues |
| H52 à H54 | `0843ece` | `0211249` | `fb2659b` | Tests historiques, H40 et H41 antérieures |
| H55 | `991c71d` | `8aa9724` | `250866f` | Reprise de H53 et examen des années suivantes |

Dans le [texte de H51](../../retail/PROTOCOLE.md), les trois sensibilités existent dès `209b4d3`. La révision `9bf94cc` précise les distributions du gestionnaire, les conventions d’arrondi et la détection des séances écourtées. Le texte présent à la publication est identique à cette révision. Dans les 44 cas documentés par un texte antérieur, le contenu du chemin de protocole reste identique entre la dernière révision antérieure et celle du premier résultat.

### Changements à retenir

- Pour H15 et H16, le registre donne les résultats dans `c2cf23c`. La révision suivante qui modifie le protocole, `be42eb3`, ajoute des précisions de mise en œuvre et une note de relecture, présentées comme antérieures au calcul. L’ordre des fichiers ne prouve pas l’antériorité de ces précisions.
- Pour H10 et H21 à H23, les documents de protocole sont amendés après les premiers résultats. Pour H04 à H07 et H09, les chemins sont ceux de rapports également modifiés ensuite. La colonne `document_modifie_ensuite` compare le contenu de la révision du premier résultat à celui de fin H55. Elle ne comptabilise pas un changement intermédiaire annulé.
- Pour H14 et H20, le registre précise ultérieurement les dates du champ de validation. Pour H24 et H25, il détaille les dates de conception, et pour H24 celles du suivi. Le [texte commun](../../PROTOCOLE_HYPOTHESES_RESTANTES.md) figurait déjà dans `c2cf23c`. La comparaison porte sur les six champs de protocole listés dans le [vérificateur](../../../audit_preregistration.py). Les changements de statut, rapport et résultat ne font pas partie de cette comparaison.
- La [correction BeiGene](../../rotation_univers/CORRECTION.md) distingue les comptes H46 initiaux des rectifications de l’unité d’une action. Le dépôt ne fournit pas de chronologie interne à une même révision.

## Le programme était-il aussi disponible ?

Pour les **15 groupes de H32 à H55**, les manifestes annoncent 100 empreintes de programmes, de tests et de protocoles. Elles représentent 68 chemins et 69 couples distincts de chemin et de contenu. Pour chacun des groupes, une même révision strictement antérieure au premier résultat contient simultanément tous les fichiers annoncés avec les bonnes empreintes. Le [relevé complet](empreintes.csv) donne cette révision et les comparaisons ultérieures pour chaque fichier.

Deux empreintes diffèrent à la publication des archives numériques de H47 à H50. La première correction force la lecture des valeurs p à virgule dans le contrôle des verdicts. La seconde remplace le 21 novembre 2005 par le 1er décembre pour le changement du symbole SBC en T. Aucun signal ne tombe dans l’intervalle. La [relecture des quatre comptes](../rotations/RELECTURE.md) examine ces deux différences en plus du contrôle des mouvements.

## Ce que les preuves permettent de dire

Le contrôle parcourt les 122 révisions jusqu’à `250866f97a446a52909d8df8d4c768829febb1d6`, dernière publication de H55 avant la revue. Il suit les liens de parenté, y compris les fusions, sans trier par horloge locale ou date déclarée. Les 53 documents du registre sont contrôlés par leur chemin. L’inspection des manifestes porte sur les entrées de code et protocoles qui y figurent.

Git établit un ordre de dépôt dans l’historique disponible. Le dépôt local ne donne pas une preuve d’horodatage par un tiers, du moment où un auteur a consulté les prix, de l’absence de lancements non enregistrés ou du programme réellement exécuté en mémoire. Pour mesurer un avantage à l’avenir, il faut encore figer le choix du compte évalué et son critère avant d’observer la période qui sert à le juger.

Sur une copie qui contient l’historique Git complet, les deux fichiers peuvent être vérifiés sans réseau ni écriture.

```bash
venv/bin/python -IB reports/audit_preregistration.py
venv/bin/python -IB tests/test_audit_preregistration.py
```
