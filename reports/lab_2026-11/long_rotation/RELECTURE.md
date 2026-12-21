# H55 · Rapprochement indépendant après exécution

Le 21 décembre 2026. **Verdict non concluant confirmé.** Le compte principal lancé en 1997 finit au-dessus du S&P 500 dividendes compris. Celui lancé en 2018 finit en retard de **4 448,87 USD** sur 10 000 USD au départ, soit 17,96 % de moins que la valeur finale de l'indice. La condition de continuité du [protocole](PROTOCOLE.md) échoue.

## Contrôle des chiffres

Le [programme indépendant](../../reconcile_long.py) se lance avec `venv/bin/python -IB reports/reconcile_long.py`. Il vérifie les empreintes des 13 entrées, des neuf fichiers de méthode et des onze sorties du [manifeste](results/manifest.json). Il ne modifie aucun fichier et n'importe aucun moteur du projet.

Les 212 classements trimestriels sont recalculés par moindres carrés avec une colonne constante, en inversant l'ordre des identifiants. Le classement retire uniquement la pente multipliée par la variation logarithmique du marché. Les scores publiés des 40 premières lignes concordent à dix décimales. Les 436 décisions sur les quatre fenêtres sont retrouvées en réinitialisant à chaque départ la priorité de conservation des vingt lignes.

Le budget est résolu directement à partir des segments linéaires du coût de rotation, puis les positions sont revalorisées chaque jour par rapports de cours. Les 12 963 écritures, 27 460 lignes quotidiennes et 11 808 observations mensuelles des 36 comptes concordent. Les espèces sont aussi recomptées depuis les seuls montants signés et frais du journal. L'écart maximal sur les soldes mensuels est inférieur à 0,000025 USD. Les 44 redémarrages de dix ans confirment 31 avances sur l'indice. Ces fenêtres se chevauchent.

| Compte central | Solde final en USD | S&P avec dividendes en USD | Frais en USD | Baisse maximale H55 | Années devant l'indice |
|---|---:|---:|---:|---:|---:|
| 1972–2024 continu | 8 699 084,10 | 2 509 144,70 | 523 016,06 | −57,60 % | 30 sur 53 |
| 1997–2024 principal | 150 759,36 | 132 578,50 | 8 005,52 | −57,60 % | 13 sur 28 |
| 1997–2017 | 73 392,89 | 53 524,59 | 5 132,89 | −57,60 % | 11 sur 21 |
| 2018–2024 | 20 320,77 | 24 769,64 | 397,85 | −34,39 % | 2 sur 7 |

## Raccord de 1996 et compte continu

Sur 1992–2015, les deux extractions ont 1 103 intervalles d'appartenance identiques. Les 3 024 474 couples membre et séance concordent, y compris les absences de cours. Les 4 310 071 prix ajustés observés de part et d'autre sont égaux. Les deux extraits proviennent du même fournisseur. Ce rapprochement ne repère pas une éventuelle erreur commune.

Les 100 premières décisions, les 2 863 écritures hors liquidation et les soldes quotidiens jusqu'au 30 décembre 1996 reproduisent H53. Le 31 décembre, **19 lignes restent détenues**, avec 23 501,68 USD en caisse. H55 vaut 591 922,99 USD contre 589 080,89 USD après liquidation de H53. La différence calculée avant arrondi est exactement le coût de la liquidation évitée, 2 842,11 USD.

Au premier choix de 1997, la priorité de conservation modifie deux des vingt cibles par rapport au compte redémarré. Les dernières différences de composition datent d'octobre 1997. Sur 1997–2024, ramener le compte continu à 10 000 USD à la dernière clôture de 1996 donne **146 963,10 USD**, contre **150 759,36 USD** pour le nouveau départ. La baisse de 57,60 % va du 30 janvier 2006 au 9 mars 2009.

## Trois lectures de 2018–2024

- **Départ en espèces.** La première décision intervient le 2 janvier 2018, suivie d'un achat le 3 janvier. Le compte finit à 20 320,77 USD. Il surpasse le S&P sur deux années civiles, 2022 et 2024.
- **Compte existant rebasé.** Les positions héritées fin 2017 participent dès la première séance. En janvier, quinze cibles sur vingt sont communes avec le nouveau départ. En avril, dix-huit le sont. À partir du rééquilibrage du 3 juillet 2018, le rapport des deux comptes reste constant. Le rebasage donne 20 520,87 USD, soit 200,10 USD de plus que le redémarrage.
- **Ordres retardés d'une séance, départ en espèces.** Le solde atteint 20 614,31 USD, soit 293,54 USD de plus qu'au centre. Les deux scénarios comptent 850 transactions. Sur les titres conservés, 19 ajustements changent de sens, car les poids avant rééquilibrage varient avec les prix du nouveau jour d'exécution. Les frais passent de 397,85 à 398,67 USD. Ce décalage n'efface pas le retard sur l'indice.

## Retraits et incertitude

Sur les 6 230 transactions du compte continu, 58 sont des retraits imposés. Douze disposent d'un prix du jour. Les 46 autres donnent lieu à une décote de 10 % sur la dernière marque, pour 289 500,77 USD cumulés aux dates concernées. On distingue ces sorties des 185 observations titre et séance où la valorisation est gelée pendant la détention. Quatre ordres sont bloqués. En 2018–2024, les quatre retraits du compte redémarré sont tous décotés, FOX et FOXA le 20 mars 2019, TSS le 23 septembre 2019 et WRK le 8 juillet 2024. Les décotes totalisent 259,58 USD avant arrondi individuel.

Le scénario de perte intégrale des lignes sans prix de sortie ramène le compte de 1997–2024 à **54 444,10 USD** et le compte continu à **1 015 008,19 USD**, tous deux derrière l'indice. Doubler les coûts ramène aussi le compte principal sous l'indice à 121 594,40 USD. Le témoin équipondéré renouvelé de 1997–2024 atteint 165 629,55 USD. Ces résultats limitent ce que l'on peut attribuer au classement des vingt titres.

La référence enchaîne les pourcentages annuels de Damodaran jusqu'en 1996 et les rapports du S&P 500 Total Return depuis la clôture du 31 décembre 1996. Aucun risque quotidien du S&P n'est imputé à la première période. Les douze tests descriptifs sont recomptés par sommes de blocs circulaires et 49 999 tirages. Sur trois ans par bloc, les valeurs p de 1997–2024 sont de 0,40804 face au S&P et 0,43926 face au marché de French. Sur le compte continu elles valent 0,04804 et 0,05304. Les intervalles bilatéraux incluent zéro et les valeurs corrigées sur 53 inscriptions atteignent toutes 1.

Les cibles de H55 et H50 lancées en 1997 partagent en moyenne 19,29 lignes sur vingt et sont identiques en composition pour 47 des 112 trimestres. Les différences de signal, de niveau de frais et de mémoire des comptes doivent rester explicites. Le contrôle utilise les séries archivées du manifeste, sans nouvelle collecte. Il ne garantit ni l'exactitude économique des prix de sortie, ni l'exécution à poids exacts en actions fractionnées. Les périodes étaient déjà connues lors de la formulation de H55.
