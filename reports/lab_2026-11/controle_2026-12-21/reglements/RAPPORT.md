# H51 · Aurait-on pu financer chaque achat ?

**Oui dans le journal simulé.** Les achats restent couverts, frais compris, même au prix plafond fixé la veille. Chaque vente utilisée pour un rachat a atteint sa date de règlement estimée au plus tard le jour de la préparation. Les dividendes ne financent aucun achat. On n’a ni le récépissé d’un courtier, ni la preuve d’une exécution au prix exact du journal.

[274 ordres](ordres.csv) · [77 droits à dividende](droits.csv) · [7 soldes en centimes](soldes.csv) · [Annonces des sociétés](annonces.csv) · [Programme](../../../audit_retail_cash.py) · [Autres vérifications](../rotations/RELECTURE.md)

## Ce que représentent les 46 408,91 dollars

Le 31 décembre 2024, H51 décalée a encore 3 492,19 $ en espèces hors dividendes. Ses **73 actions Meta** sont vendues à 585,51 $ selon l’enchère archivée. Le produit de 42 742,23 $ moins 21,38 $ de frais devient une créance de 42 720,85 $. Les dix distributions antérieures totalisent 195,87 $. Les dates prévues de paiement sont toutes passées. Le relevé du courtier qui confirmerait ces paiements n’existe pas pour cette simulation.

| Compte au 31 décembre | Espèces hors distributions | Dernière vente à recevoir | Dividendes échus | Dividendes à recevoir | Valeur totale | Gain sur 10 000 $ |
|---|---:|---:|---:|---:|---:|---:|
| Règle centrale | 1 143,67 $ | 39 794,77 $ | 233,74 $ | 0,00 $ | 41 172,18 $ | 31 172,18 $ |
| Décalage d’une séance | 3 492,19 $ | 42 720,85 $ | 195,87 $ | 0,00 $ | **46 408,91 $** | **36 408,91 $** |
| SPY du même protocole | 528,81 $ | 20 502,54 $ | 1 406,36 $ | 68,79 $ | 22 506,50 $ | 12 506,50 $ |

La valeur inclut donc des sommes restant à régler. Elle mesure le patrimoine économique simulé avant impôts. Le jour même, **3 688,06 $** de la variante décalée correspondent à des espèces et des droits déjà échus. Les 68,79 $ du témoin SPY correspondent à 35 parts multipliées par 1,965548 $, arrondi au centime. La [ligne de décembre 2024](../../retail/spy_distributions.csv) indique un paiement prévu le 31 janvier suivant. Aucun cours ultérieur n’intervient. L’[indice S&P 500 avec dividendes réinvestis](../../retail/RESULTATS.md) demeure la référence principale à 24 769,64 $.

## Vérification de l’argent disponible

Le programme repart du premier solde de 10 000 $. Il lit les six journaux d’ordres, la série sans dividendes qui réutilise le journal central et les 1 762 lignes par compte, point initial compris. Il décale le crédit de chaque vente jusqu’au règlement estimé. Il débite au contraire les achats dès l’ordre exécuté et met les distributions à part. Il compare chaque soir les positions, les espèces comptables, les droits cumulés, les frais et la valeur au centime. Les scénarios partagent des ordres et des séances.

- Sur 137 ventes, 6 liquident les comptes le dernier jour. Les 131 autres précèdent un nouvel achat. Toutes ces ventes arrivent à règlement avant ou le jour de la préparation. Parmi les 26 de chacune des deux versions principales, **22** arrivent précisément ce jour-là et **4** plus tôt. Une indisponibilité chez le courtier en fin de journée pourrait encore retarder un ordre.
- Le calendrier compte deux jours de règlement pour les 117 ventes antérieures au 28 mai 2024 et un pour les suivantes, selon la [SEC](https://www.sec.gov/exams/educationhelpguidesfaqs/t1-faq). Il part des séances cotées et enlève les jours de fermeture bancaire concernés, notamment les lundis d’octobre et le Veterans Day, avec report du dimanche. Voir [FINRA](https://www.finra.org/sites/default/files/2022-11/Information-Notice-111822.pdf#page=3), [DTCC pour octobre 2024](https://www.dtcc.com/-/media/Files/pdf/2024/9/11/a9492.pdf#page=1), [DTCC pour novembre 2024](https://www.dtcc.com/Globals/PDFs/2024/October/24/a9507#page=1) et le [calendrier de la Réserve fédérale](https://www.federalreserve.gov/aboutthefed/chapter-6-reporting-requirements.htm).
- Cette convention prudente peut retarder le règlement par rapport au calendrier effectif. La Bourse peut fermer un jour où le règlement reste possible, par exemple [le 5 décembre 2018](https://www.finra.org/sites/default/files/notice_doc_file_ref/Regulatory-Notice-18-39.pdf). La dernière vente reste inscrite à recevoir sans inventer de séance après la fin des données.
- Pour chaque détachement on reprend les parts de la veille. Les [16 dates de paiement et taux de sociétés](annonces.csv) sont recoupés avec leurs annonces ou leur historique. Les dates de détachement viennent du cache de l’étude. Les communiqués donnent parfois la seule date d’inscription. Trois dates de paiement Apple et une de Microsoft manquaient dans le cache. Les 28 lignes de SPY viennent de [State Street](../../retail/DISTRIBUTIONS.md). Pour les positions encore ouvertes lors de la division de NVIDIA en juin 2024, on constate bien une multiplication par dix avant le détachement suivant.

## À quel point une exécution était-elle plausible ?

On retrouve par symbole d’époque et date **126 enchères distinctes** pour les 274 lignes. Toutes les quantités sont inférieures au volume échangé et chaque achat est strictement sous sa limite. Le rapport quantité sur volume culmine à 0,01513 % pour la variante décalée, soit 51 actions BRK.B sur 337 146 le 5 avril 2023. La ligne la plus serrée est l’achat de 121 Apple le 9 septembre 2020. Avec 14 344,21 $ en compte, au plafond de 118,46 $ plus frais, il serait resté **3,38 $**. Le cours de 117,32 $ est 0,96 % sous le plafond. La marge au plafond de la règle centrale ne descend pas sous 4,06 $.

Sur les 54 ordres de chaque version principale, 45 portent sur moins de 100 actions. La [documentation du Nasdaq](https://www.nasdaqtrader.com/content/ProductsServices/Trading/Crosses/ccfaqs217.pdf#page=3) décrit le traitement des petits lots. La présence d’un volume supérieur à l’ordre ne garantit ni son routage vers l’enchère, ni sa priorité, ni l’absence d’impact.

Préparer un ordre après la clôture suppose aussi de pouvoir le transmettre à temps. Les règles ont changé sur le [Nasdaq en 2018](https://www.nasdaqtrader.com/TraderNews.aspx?id=ETA2018-82) et sur le [NYSE en 2019](https://www.nyse.com/publicdocs/nyse/markets/nyse/NYSE_MOC_LOC_Cutoff_Time_Change_Go_Live.pdf). La [documentation actuelle d’Alpaca](https://docs.alpaca.markets/us/docs/orders-at-alpaca) décrit les ordres de clôture au marché et à cours limité, des plages de rejet et une mise en attente pour la séance suivante. Cela ne démontre ni l’offre exacte de 2018, ni l’accès d’un particulier dans son pays, ni son heure effective de transmission. L’étude reste une simulation.

## Reproduire le rapprochement

Depuis la racine, avec les fichiers de développement et les sorties archivées, exécuter `venv/bin/python -IB reports/audit_retail_cash.py`. Par défaut le programme vérifie les empreintes des fichiers utilisés et les trois rapprochements sans les réécrire. Les [neuf tests sur un petit compte fictif](../../../../tests/test_audit_retail_cash.py) vérifient entre autres les arrondis, l’identité du bénéficiaire, les changements de délai, les dépassements de budget et les ventes impossibles. Les preuves sur la date des choix figurent dans [la chronologie de H51](../../retail/CHRONOLOGIE.md).
