# Vérification indépendante de H40 et H41

**Le calcul central est reproductible. Les verdicts restent H40 en échec et H41 non concluante.** Les deux principales limites portent sur les retraits d’indice réglés par convention et sur des distributions absentes des prix ajustés. Plusieurs omissions pénalisent aussi le panier mensuel. Aucune correction n’a été injectée dans les comptes publiés.

## Reconstitution des comptes

Le [script indépendant](../../verify_historical_members.py) contrôle les empreintes des fichiers locaux puis applique le [protocole](PROTOCOLE.md) sans importer le moteur de l’étude. Il reconstitue les effectifs par entrées et sorties cumulées, inverse l’ordre des colonnes, refait les rangs par titre et conserve des quantités en unités ajustées entre deux ordres. Une dichotomie détermine le montant commun finançable après frais. Les positions bloquées gardent leur dernière marque. Les rendements annuels sont retrouvés par les rapports entre capitaux de décembre, le premier à partir des 10 000 USD avant frais.

| Placement | Capital retrouvé fin 2015 | Croissance annuelle | Appréciation |
|---|---:|---:|---|
| H40 | 304 216,72 | 7,88 % | Derrière les deux indices |
| H41 | 958 439,09 | 10,67 % | Devant les indices mais derrière le panier mensuel |
| S&P 500 avec dividendes | 838 048,37 | 10,34 % | Données annuelles arrondies de Damodaran |
| Marché américain de French | 878 444,75 | 10,46 % | Rendements quotidiens sans frais |
| Tous les admissibles rééquilibrés chaque mois | 1 708 634,25 | 12,10 % | Témoin actif |
| Titres initiaux conservés puis espèces | 447 227,63 | 8,81 % | En moyenne 25,3 % en espèces |

Les 540 paires de dates et leurs effectifs, les 541 niveaux mensuels de chacun des cinq comptes disponibles à cette fréquence, les 45 rendements annuels des six placements et les 1 922 retraits concordent. L’écart maximal entre niveaux mensuels est inférieur à 0,000006 USD. Les statistiques centrales des deux sous-périodes repartant chacune de 10 000 USD concordent également. Les cinq [tests appariés](results/paired.csv) ont été refaits en rééchantillonnant directement les moyennes des blocs circulaires de trois années. Les p conjointes de 0,96712 et 0,42738 donnent respectivement 0,96712 et 0,85476 après Holm. Les autres hypothèses de frais et de décote citées plus bas proviennent des [comptes publiés](results/metrics.csv).

## Décalage entre décision et exécution

Le calendrier couvre 11 607 séances de 1970 à 2015. Les 252 séances requises se terminent la veille de la dernière clôture mensuelle. Le premier classement du 30 décembre 1970 donne 465 titres admissibles et 93 retenus. Le 31 décembre, seuls les coûts d’entrée entament le capital. Aux arbitrages ultérieurs, les anciennes quantités touchent la variation de la séance avant la mise à jour des positions.

| Contrôle aux arbitrages réguliers | H40 | H41 | Panier mensuel |
|---|---:|---:|---:|
| Cibles cumulées | 51 236 | 51 236 | 255 072 |
| Déjà sorties de l’indice au fixing | 9 | 9 | 41 |
| Encore membres, sans cours frais au fixing | 14 | 11 | 22 |
| Positions antérieures bloquées aux arbitrages | 27 | 26 | 70 |
| Ordres avec volume manquant | 43 880 | 37 839 | 164 600 |
| Ordres avec volume nul | 3 | 3 | 22 |

L’écart d’une séance est respecté. Il reste impossible d’établir, à partir de cette archive rétrospective, l’heure à laquelle chaque changement d’indice était public. Le cours final et la possibilité d’exécuter à fractions exactes ne sont pas connus lors de la saisie des ordres. Les volumes, souvent absents dans les séries issues de CRSP, ne permettent pas de vérifier leur faisabilité.

Le panier mensuel détient en moyenne 472 titres admissibles contre 95 pour les règles. Il revient à poids égaux et remplace les sorties. Sa rotation annuelle de 0,86 fois le capital contraste avec 4,43 pour H41 et 8,53 pour H40. **Son avance nette ne démontre aucun avantage du classement.** Hors frais, H41 et le panier mensuel ne sont séparés que de 0,215 % du capital final du panier. Ce petit écart est fragile au regard des conventions de règlement et des distributions manquantes.

## Sorties sans cotation

| Compte | Retraits | Sans cours frais | Dernier cours la veille | Âge maximal en séances | Cours frais ultérieur sous la même étiquette |
|---|---:|---:|---:|---:|---:|
| H40 | 309 | 202 | 114 | 45 | 0 |
| H41 | 297 | 203 | 112 | 45 | 1 |
| Panier mensuel | 916 | 428 | 247 | 125 | 6 |
| Panier initial | 400 | 200 | 57 | 45 | 3 |

Le seul cours ultérieur de la colonne H41 concerne CFIP, retiré le 20 janvier 1972. La prochaine observation date du 3 juin 1985. Elle ne renseigne pas sur le règlement de 1972. L’absence de cotation dans l’extrait peut refléter la fin de couverture du fournisseur. Elle ne suffit pas à estimer une perte ni le délai avant réinvestissement.

Quatre [sorties H41](results/exits.csv) de 2015 correspondent à des rachats en numéraire documentés. Pour chaque ligne, la différence ci-dessous vaut le nombre indicatif d’actions multiplié par l’offre moins 90 % de la dernière clôture. Les dollars sont ceux du jour de règlement supposé, sans frais ni capitalisation ultérieure.

| Acquisition | Dernière clôture | Offre par action | Écart H41 |
|---|---:|---:|---:|
| [PetSmart](https://www.sec.gov/Archives/edgar/data/863157/000119312515087596/d887827dex991.htm) | 82,98 | 83,00 | +1 010,14 |
| [Hospira](https://www.pfizer.com/sites/default/files/investors/HospiraFAQ.pdf#page=1) | 89,95 | 90,00 | +971,96 |
| [Sigma-Aldrich](https://www.sec.gov/Archives/edgar/data/1201187/000009018515000160/exhibita.htm) | 139,76 | 140,00 | +1 024,80 |
| [Altera](https://download.intel.com/newsroom/2021/archive/2015-12-28-press-kits-intel-acquisition-of-altera.pdf#page=1) | 53,96 | 54,00 | +1 042,02 |

La décote de 10 % coûte environ 4 049 USD de trop dans ces quatre cas. D’autres retraits peuvent au contraire avoir une valeur de récupération très inférieure. Sans décote, H41 vaut 1 187 807 USD, toujours derrière le panier mensuel à 1 870 094 USD. Avec perte totale, H41 tombe à 136 655 USD et le panier mensuel à 756 484 USD, tous deux derrière les indices. **Le rang de H41 face aux indices dépend donc du traitement des sorties.** Aucun de ces scénarios ne teste le délai de paiement.

## Continuité des titres et distributions

J’ai recherché, sur les seules positions détenues, les passages entre fournisseurs et les rapports de prix ajustés en dehors de l’intervalle ouvert de 0,5 à 2 utilisé par le protocole. Les 43 étiquettes ayant plusieurs intervalles d’appartenance n’autorisent pas de maintien de position entre deux intervalles séparés.

- H40 et H41 présentent respectivement 3 258 et 3 279 changements de source au cours d’une détention. Aucun ne coïncide avec un tel rapport extrême. Le plus fort effet sur chacun des deux comptes, environ +34 points de base chez Sigma-Aldrich le 22 septembre 2014, coïncide avec [l’annonce de l’offre de Merck](https://www.sec.gov/Archives/edgar/data/1004059/000119312514350296/d794102ddfan14a.htm).
- Le panier mensuel présente 14 864 changements de source et 50 rapports extrêmes, dont huit aux retraits d’indice. Un seul rapport extrême coïncide avec un changement de source. Le 29 septembre 2008, Sovereign passe de 8,37 à 2,33 USD, soit une chute de 72 % [également rapportée dans le dossier déposé à la SEC](https://www.sec.gov/Archives/edgar/data/891478/000095012308018109/y72720b4e424b4.htm). Ces vérifications ponctuelles n’excluent pas un mauvais rattachement plus discret.

**Le seul rapport extrême de H40 et H41 concerne Alberto-Culver, sans changement de fournisseur.** Le 17 novembre 2006, à la sortie d’indice, le titre passe de 52,45 à 21,43 USD. Les clôtures ajustées chutent dans la même proportion. Or [l’opération](https://www.sec.gov/Archives/edgar/data/1368457/000119312506238050/dex991.htm) attribue aussi 25 USD et une action Sally Beauty. Le seul dividende omis représente environ 51 points de base du capital de la veille de chaque règle. Avec [7,86 USD comme première valorisation indicative de Sally Beauty](https://www.wallstreetzen.com/stocks/us/nyse/sbh), l’écart brut atteint 67,35 points de base pour H40, 67,07 pour H41 et 13,35 pour le panier mensuel.

D’autres distributions semblent omises sur le panier mensuel. Les valeurs suivantes donnent l’ordre de grandeur au jour du retrait, avant frais, avec un point de base égal à 0,01 % de la valeur du compte la veille.

| Retrait | Droit par action | Effet indicatif |
|---|---|---:|
| [3Com, le 28 juillet 2000](https://www.sec.gov/Archives/edgar/data/738076/000101287000003768/0002.txt) | 1,484 action Palm à 37,25 USD dans l’archive | +20,84 pb |
| [National Service Industries, le 3 décembre 2001](https://www.sec.gov/Archives/edgar/data/70538/000095014401510027/g73258ex99-1.txt) | Une action Acuity Brands, [juste valeur indicative de 13,80 USD](https://investors.acuityinc.com/static-files/39d7e7f8-d2fc-4ee5-9d81-ab6d3b3f4c12#page=10) | +18,89 pb |
| [Conexant, le 26 juin 2002](https://www.sec.gov/Archives/edgar/data/1069353/000089256903002761/a94750e10vk.htm) | 0,351 action Skyworks à 4,99 USD dans l’archive | Environ +5,75 pb |

Les distributions de [Silicon Graphics en juin 2000](https://www.sec.gov/Archives/edgar/data/802301/000091205700028027/ex-99_1.txt) et de [Dean Foods en mai 2013](https://www.sec.gov/Archives/edgar/data/931336/000119312513227874/d540905dex991.htm) coïncident aussi avec deux sorties à forte baisse. L’extrait ne contient pas les cours de MIPS et WhiteWave nécessaires à une estimation directe.

Les droits identifiés jouent en faveur de plusieurs portefeuilles. Leur ampleur locale ne paraît pas susceptible de combler le retard de H40 sur les indices ni les 43,9 % de retard de H41 sur le panier mensuel au centre. H41 échoue aussi sur 1971–1992 et aux frais doubles. Les effets ne s’additionnent pas directement au capital final. Les dossiers examinés ne certifient pas les autres opérations de l’archive. Aucune stratégie corrigée, nouvelle hypothèse ou autre date d’exécution n’a été testée.

Commande de contrôle sans écriture de résultats `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 venv/bin/python -IB reports/verify_historical_members.py`.
