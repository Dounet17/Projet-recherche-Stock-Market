# À quelle époque H55 a-t-elle pris son avance ?

**Les années 1972 à 1996 expliquent 86,24 % de l’avance nette du compte de 53 ans.** Sur le compte principal redémarré en 1997, les sept dernières années absorbent 63,19 % de l’avance constituée jusqu’en 2017, mesurée en dollars de fin 2024. Le portefeuille monte encore entre 2018 et 2024, mais le S&P 500 augmente davantage.

Ces constatations se rapportent aux [comptes publiés](../../long_rotation/RESULTATS.md), avec la convention d’exécution en fractions et les cours ajustés d’origine. Elles n’annulent ni les [réserves de financement](../financement/RAPPORT.md), ni les [droits des porteurs lors d’une sortie](../sorties/RAPPORT.md), ni le [problème de la distribution de Ford](../classements/FORD.md). Aucun classement ni montant d’ordre n’a été modifié ici.

## Le même historique avec et sans redémarrage

Chaque contribution est exprimée en dollars du dernier jour du **compte**. Les lignes d’un même compte s’additionnent. Les comptes ont des capitalisations différentes. Les colonnes de hausse donnent les variations cumulées, sans annualisation.

| Compte et tranche | Valeur au début | Valeur à la fin | Hausse du compte | Hausse du S&P 500 | Contribution à l’écart final |
|---|---:|---:|---:|---:|---:|
| H55 continu, 1972–1996 | 10 000 $ | 591 923 $ | +5 819,23 % | +1 792,57 % | +5 338 482 $ |
| Suite, 1997–2017 | 591 923 $ | 4 239 140 $ | +616,16 % | +435,25 % | +2 652 572 $ |
| Suite, 2018–2024 | 4 239 140 $ | 8 699 084 $ | +105,21 % | +147,70 % | −1 801 114 $ |
| **Écart net H55 continu** | | | | | **+6 189 939 $** |
| H55 départ de 1997, 1997–2017 | 10 000 $ | 73 466 $ | +634,66 % | +435,25 % | +49 395,05 $ |
| Suite, 2018–2024 | 73 466 $ | 150 759 $ | +105,21 % | +147,70 % | −31 214,19 $ |
| **Écart net H55 départ de 1997** | | | | | **+18 180,86 $** |

Les montants sont additionnés avant arrondi. Pour la première ligne, les positions restent ouvertes au changement d’année. Le montant est donc légèrement supérieur à celui de H53, qui liquide ses positions le 31 décembre 1996 et termine à 589 080,89 USD. La différence de 2 842,11 USD correspond à la liquidation. De même, le compte redémarré en 1997 et liquidé en 2017 garde 73 392,89 USD.

En redémarrant en espèces en janvier 2018, le portefeuille achète ses vingt lignes sans mémoire des choix passés. Il gagne 103,21 % et termine à **20 320,77 USD**, soit 4 448,87 USD de moins que l’indice. En prenant seulement la fin d’un compte plus ancien, le gain de 105,21 % inclut ses positions et leur priorité de conservation. Il s’agit de deux calculs distincts. [Ventilation des huit tranches](segments.csv)

## Les années qui pèsent le plus

Sur les 25 ans de H53, 1993 apporte 98 317 USD à l’écart final, 1973 en apporte 83 108 et 1980 en apporte 77 727. Ensemble, ces trois années représentent environ 43 % des contributions positives. En sens inverse, 1990 retire 66 826 USD. L’avance nette est de 399 823,60 USD.

Pour H55 redémarrée en 1997, la contribution de 2002 atteint +35 279 USD et celle de 2001 +34 873 USD. En 2006, le retard atteint −40 511 USD en dollars finaux. Plusieurs années ont une contribution absolue plus grande que l’avance nette sur 28 ans. Sur le seul départ de 2018, l’année 2022 apporte +3 807 USD et 2023 retire 2 812 USD. [134 contributions annuelles des cinq comptes](annees.csv)

La contribution d’une année se mesure en soustrayant du capital de fin d’année celui qu’aurait donné la croissance de l’indice appliquée au capital du début de cette année. Cet écart est transporté à la date finale suivant l’indice. Cette écriture n’attribue à une année que la modification de l’avance sur cette année. Les positions restent celles du journal. Retirer une année ou un titre aurait changé la suite du portefeuille.

## Relecture des flux et prix

Le [programme](../../../check_value_contributions.py) part des montants d’ordre signés et des cours ajustés, sans utiliser les classements ni résoudre un budget. Il retrouve les **33 779 soldes** et les **15 845 écritures**, blocages inclus. L’écart maximal sur un solde quotidien est inférieur à 0,000004 USD. Les [cinq contrôles de solde](bilans.csv) comprennent la fin de chaque année et la liquidation. Les unités ajustées servent à calculer la valeur des positions et ne sont pas des nombres de titres à acheter.

Pour chaque année, le gain brut des titres avant décotes et frais est diminué de ces deux postes et de la variation de l’indice sur le capital de départ de l’année. Les quatre postes sont transportés à l’échéance. Le coût de la comparaison au marché est commun à toute l’année, car il n’existe pas ici de rendement total journalier avant 1997. Les montants ramenés à l’échéance ne sont donc pas les frais effectivement débités. La [méthode](METHODE.md) donne les égalités vérifiées.

Les [205 rapprochements de valorisation](ecarts.csv) concernent 69 couples titre et date. La différence est calculée sur la seule position de la veille. Son signe est positif si le facteur archivé donne le montant le plus élevé.

| Compte | Date | Titre | Différence de la séance | En points de base du compte de la veille |
|---|---|---|---:|---:|
| H53 | 30 mars 1993 | General Dynamics | +45,14 $ | +1,51 |
| H53 | 7 mars 1994 | Grumman | +252,16 $ | +6,93 |
| H55, départ de 1997 | 8 avril 1998 | Ford | +14,81 $ | +10,59 |
| H55, départ de 2018 | 7 décembre 2021 | Garmin | +6,65 $ | +4,67 |
| H55, départ de 2018 | 8 décembre 2021 | Garmin | −6,77 $ | −4,62 |

Les pièces de General Dynamics et de Ford reposent sur des droits documentés et des conventions de valorisation. Pour Grumman la contre-observation porte sur les prix seuls. Il serait injustifié de soustraire la somme de ces lignes d’un capital final. En particulier, la [relecture des classements](../classements/RAPPORT.md) a isolé un changement de sélection après la scission de Ford.

La commande `venv/bin/python -IB reports/check_value_contributions.py` vérifie les quatre fichiers avec les archives locales. La commande ne publie ni nouvelle trajectoire ni instruction.
