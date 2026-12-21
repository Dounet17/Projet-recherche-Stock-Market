# H51 · Contrôle indépendant des archives

Le 21 décembre 2026, après l'exécution unique du [protocole](PROTOCOLE.md). **Aucun écart comptable au centime.** Le compte central passe de 10 000,00 à **41 172,18 USD** entre la clôture du 29 décembre 2017 et celle du 31 décembre 2024. Le S&P 500 Total Return termine à **24 769,64 USD**. La période a contribué à la conception de la règle. Ce contrôle confirme le calcul historique et laisse le résultat exploratoire.

## Portée de la vérification

Exécuter depuis la racine `venv/bin/python -IB reports/reconcile_retail.py`. Le [vérificateur](../../reconcile_retail.py) lit les archives sans les modifier et sans importer les modules de calcul de H51. Il vérifie les empreintes des neuf entrées, des quatre fichiers de méthode et des huit sorties du [manifeste](results/manifest.json). Il utilise uniquement les cas annoncés et les cours arrêtés au 31 décembre 2024.

Les montants des lignes SPY sont reclassés à partir des états déposés, avec contrôle du jour de publication et de l'ancienneté. Les divisions effectives font croître chronologiquement le nombre de titres représentant une action d'origine. Les scores et les filtres sont recomptés en arithmétique décimale. On retrouve **15 dépôts, 588 scores et 84 choix** à la précision publiée. Les cibles coïncident toutes avec celles de H47, dont 77 mois avec un titre et sept mois en espèces. Le témoin reprenant les choix de H47 effectue donc les mêmes ordres.

La reconstitution suit chaque compte séparément. Elle calcule la quantité maximale avant frais, puis la réduit jusqu'à ce que le coût à la limite, frais inclus, soit couvert. Elle contrôle l'exécution à la clôture, la disponibilité des fonds après une vente, les dividendes, les divisions et la liquidation. Les dates, quantités, prix, limites, tailles disponibles, budgets, frais et flux concordent sur les [274 lignes d'ordres](results/orders.csv). Le cas sans dividendes partage les ordres du compte central. Les sept journaux contiennent 12 334 valorisations quotidiennes et 595 soldes mensuels, départ compris. L'écart maximal sur les comptes est de 0,00 USD. Pour l'indice, l'écart maximal lié à l'écriture des décimales est inférieur à 0,000000001 USD.

## Soldes contrôlés

Tous les montants sont en dollars américains. Les [comptes](results/accounts.csv) déterministes terminent sans titre en portefeuille et sans ordre rejeté.

| Compte | Solde final | Frais | Distributions | Ordres | Baisse maximale |
|---|---:|---:|---:|---:|---:|
| H51 | 41 172,18 | 529,78 | 233,74 | 54 | −41,41 % |
| H51 sans distributions | 40 938,44 | 529,78 | 0,00 | 54 | −41,70 % |
| SPY conservé | 22 506,50 | 15,00 | 1 475,15 | 2 | −31,30 % |
| Cibles de H47 | 41 172,18 | 529,78 | 233,74 | 54 | −41,41 % |
| Coûts renforcés | 40 525,43 | 1 317,42 | 229,48 | 54 | −42,38 % |
| Une séance de retard | 46 408,91 | 526,92 | 195,87 | 54 | −41,73 % |
| Sans Tesla ni Nvidia | 31 016,47 | 457,92 | 396,02 | 56 | −41,41 % |

Le 3 janvier 2018, le témoin achète 35 parts de SPY à 270,47 USD, paie 4,74 USD de frais et conserve **528,81 USD** inutilisés. Il garde ses 28 distributions en dehors du budget. Le compte central bénéficie de neuf détachements et d'une seule division en portefeuille, le 10 juin 2024, lorsque 42 titres Nvidia deviennent 420. Il bat l'indice sur cinq années civiles, en 2019, 2020, 2022, 2023 et 2024.

## Baisse du compte et retard sur l'indice

- **Plus forte baisse de H51.** De 14 319,62 USD le 4 septembre 2018 à 8 389,43 USD le 3 juin 2019, soit −41,41 %. Le précédent sommet est retrouvé le 9 juillet 2020. Pour l'indice, la baisse maximale atteint −33,79 % du 19 février au 23 mars 2020.
- **Plus fort retard sur l'indice.** Le 6 juin 2019, H51 vaut 8 581,71 USD contre 10 944,72 USD. L'écart est de −2 363,01 USD, soit −21,59 % de la valeur de l'indice ramené au même capital initial. La dernière clôture en retrait est le 25 avril 2023.
- **Plus forte avance.** Le 18 juin 2024, H51 vaut 58 611,66 USD contre 22 947,40 USD. Le solde au 31 décembre est inférieur de 29,75 % à ce sommet.

## Enchères et témoins aléatoires

Sur les 29 432 couples titre et séance, huit cours d'enchère manquent et un est hors horaire. Les barres correspondantes ne financent aucune transaction. Trois d'entre elles entrent dans les fenêtres de 200 clôtures de JNJ ou JPM. Aucune ne valorise une position de H51. Pour SPY, celle du 12 août 2019 sert à la valorisation. Les 18 clôtures avancées sont les mêmes avec les huit instruments connus au départ ou avec les treize instruments de l'extrait.

Quatre enchères valides s'écartent de plus de 2 % de la barre. L'écart le plus élevé est celui de Tesla le 18 décembre 2020, à 695,00 USD contre 658,34 USD, soit +5,57 %. Aucun des 54 ordres de H51 n'est exécuté sur une de ces quatre observations. L'achat le plus proche de la limite, Meta le 7 mars 2024, reste 1,67 % en dessous. La plus grande fraction d'une enchère représentée par un ordre central est de 0,0135 %. Ces comparaisons ne garantissent pas qu'un courtier aurait exécuté les ordres au prix retenu.

Les deux matrices PCG64 de graine 5101 ont été régénérées dans l'ordre annoncé. Le vérificateur retrouve les soldes, frais, distributions, nombres d'ordres et rejets des **20 000 parcours**, ainsi que les quantiles et décomptes des [témoins](results/controls.csv). Le premier groupe compte 250 parcours sur 10 000 devant H51 et 2 016 devant l'indice. À mois de ciblage identiques, 1 980 parcours sur 10 000 devancent H51 et 6 255 devancent l'indice. Aucun ex æquo avec H51. Le classement dépend donc du choix du témoin. Il ne constitue pas un test de surperformance future.

Le vérificateur utilise les mêmes archives que le calcul d'origine. Il ne peut déceler une erreur commune aux sources elles-mêmes ni confirmer la disponibilité effective de chaque ordre chez un courtier.
