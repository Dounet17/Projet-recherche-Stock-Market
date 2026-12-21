# H51 · Un particulier pouvait-il envoyer ces ordres de clôture ?

**Les ordres existaient en 2018. L’accès continu à toutes les opérations de H51 avec 10 000 USD reste à démontrer.** TradeStation documentait les petits lots. Chez Interactive Brokers, l’achat isolé de Johnson & Johnson simulé en décembre 2018 se heurte aux restrictions publiées pour le NYSE. Chez Alpaca, la prise en charge annoncée en juillet 2019 arrive après les **15 premiers ordres sur 54** de chacune des deux versions de H51.

Le [contrôle des règlements](RAPPORT.md) confirme le budget dans la simulation. Utiliser les archives d’un fournisseur de données ne suppose pas que ce même fournisseur pouvait recevoir l’ordre à l’époque.

## Les ordres à justifier

Le [protocole](../../retail/PROTOCOLE.md) utilise deux types d’ordres réservés à l’enchère de clôture. L’achat **LOC** (*limit on close*) est plafonné à 105 % du dernier cours brut, arrondi au centime inférieur. H51 exige un prix strictement inférieur à la limite, alors qu’un LOC peut aussi être éligible à l’égalité. La vente **MOC** (*market on close*) liquide la position sans prix plancher. Voir les [définitions de la SEC pour le Nasdaq](https://www.sec.gov/files/rules/sro/nasdaq/2018/34-84454.pdf#page=2).

Les [84 décisions mensuelles](../../retail/CHRONOLOGIE.md) produisent 54 ordres par compte, liquidation comprise. Le tableau vaut pour chacun des [journaux `base` et `delay`](ordres.csv). Dans le [codage Alpaca](https://github.com/alpacahq/alpaca-py/blob/e3e1cddce10cb1de302f851c159c3325f76979b1/alpaca/data/enums.py#L18-L25), T et Q désignent deux libellés Nasdaq, N le NYSE (JNJ et BRK.B ici). Ces codes de données ne prouvent aucun routage client.

| Place et taille | Achats LOC | Ventes MOC | Total |
|---|---:|---:|---:|
| Nasdaq, 1 à 99 actions | 19 | 18 | 37 |
| Nasdaq, plus de 100 avec reliquat | 4 | 5 | 9 |
| NYSE, 1 à 99 actions | 4 | 4 | 8 |
| **Ensemble** | **27** | **27** | **54** |

**45 ordres portent sur moins de 100 actions et 9 sur des lots mixtes**. Les tailles vont de 4 AMZN à 420 ou 430 NVDA. L’unité usuelle de 100 est cohérente avec l’[échantillon SEC de septembre 2019, note 2](https://www.govinfo.gov/content/pkg/FR-2020-03-24/pdf/2020-03760.pdf#page=99). BRK.A figure parmi les exceptions. H51 traite **BRK.B**. Les tailles de lots n’ont pas été vérifiées quotidiennement. Le témoin SPY compte séparément deux ordres de 35 parts sur NYSE **Arca** (P).

## Une préparation le soir laissait-elle assez de temps ?

Chaque date de préparation précède la date d’exécution. Les heures autour de 16 h dans `horodatage_ny` sont celles des enchères. Les journaux ne donnent ni l’envoi au courtier ni l’arrivée sur la place. Les horaires ci-dessous sont ceux de New York, en séance ordinaire.

| Place | Règles d’entrée à la clôture |
|---|---|
| Nasdaq | [Au départ](https://www.sec.gov/files/rules/sro/nasdaq/2018/34-84454.pdf#page=2), MOC avant 15 h 50 et LOC avant 15 h 55 sous conditions dès 15 h 50. Le [29 octobre 2018](https://www.nasdaqtrader.com/TraderNews.aspx?id=ETA2018-82), les limites passent respectivement à 15 h 55 et 15 h 58. Le [4 novembre 2019](https://www.nasdaqtrader.com/TraderNews.aspx?id=ETA2019-66), le gel ordinaire des annulations et modifications revient à 15 h 50. Un LOC tardif peut être refusé ou voir sa limite ajustée. Voir aussi les [règles reproduites en 2020](https://www.sec.gov/files/rules/sro/nasdaq/2020/34-90577-ex5b.pdf#page=126) et le [texte LOC de 2024](https://www.sec.gov/files/rules/sro/nasdaq/2024/34-101620-ex5.pdf#page=4). |
| NYSE | MOC et LOC avant [15 h 45 en 2018](https://www.nyse.com/publicdocs/nyse/markets/nyse/rule-interpretations/2018/NYSE%20Number%2018-03%20Russell%20Reconstitution%20-%20Final.pdf#page=2), puis [15 h 50 à partir du 1ᵉʳ avril 2019](https://www.nyse.com/publicdocs/nyse/markets/nyse/NYSE_MOC_LOC_Cutoff_Time_Change_Go_Live.pdf). Les exceptions tardives pour compenser un déséquilibre publié dépendent du côté de l’ordre. Le [rappel du 18 juin 2024](https://www.nyse.com/publicdocs/nyse/markets/nyse/rule-interpretations/2024/NYSE_RM_24-06_Russell_Reconstitution.pdf#page=2) confirme la règle. |
| NYSE Arca | Les [règles Arca déposées en 2017](https://www.sec.gov/files/rules/sro/nysearca/2017/34-80929-ex5c.pdf#page=34) restreignent les entrées pendant la dernière minute selon le déséquilibre. Les heures du NYSE ne s’étendent pas automatiquement au témoin SPY. |

Une arrivée sur la place en séance, dès 9 h 30 et avant 15 h 45, aurait respecté ces horaires. Le courtier pouvait fixer une limite plus tôt pour traiter et transmettre l’ordre.

## Ce que les offres permettent d’établir

### TradeStation dès 2018

Le [minimum d’ouverture de juin 2017](https://cdn.tradestation.com/uploads/2017/06/Funding-Instructions.pdf#page=1) était de 500 USD au comptant, 2 000 USD avec marge. L’aide TradeStation 9.1 décrit plusieurs voies d’envoi. La présence d’une fiche en ligne ne démontre pas à elle seule qu’une ancienne version de l’application était encore utilisable.

- La [fiche NSDQ du 13 février 2018](https://web.archive.org/web/20180213055411id_/http://help.tradestation.com:80/09_01/tradestationhelp/routes/nsdq_exchange.htm), identique à la [capture du 5 juin 2016](https://web.archive.org/web/20160605124949id_/http://help.tradestation.com:80/09_01/tradestationhelp/routes/nsdq_exchange.htm), mentionne 1 à 30 000 actions, petits lots et lots mixtes compris. La durée `CLO` vise l’enchère de clôture, avec saisie de 9 h 30 à 15 h 50. La fiche indique aussi une restriction aux ordres limités. Elle appuie l’achat LOC et laisse la vente MOC incertaine sur cette route.
- Les fiches [CDRG du 29 octobre](https://web.archive.org/web/20181029172012id_/http://help.tradestation.com:80/09_01/tradestationhelp/routes/cdrg.htm) et [AUTO du 17 novembre 2018](https://web.archive.org/web/20181117034439id_/http://help.tradestation.com:80/09_01/tradestationhelp/routes/auto.htm) couvrent les titres Nasdaq, NYSE et Arca, petits lots et lots mixtes compris. Elles décrivent les ordres au marché et à cours limité, ainsi que la durée `CLO` dès 9 h 30, sans certifier chaque combinaison de taille, type d’ordre et marché. Voir aussi les pages d’origine [CDRG](https://help.tradestation.com/09_01/tradestationhelp/routes/cdrg.htm) et [AUTO](https://help.tradestation.com/09_01/tradestationhelp/routes/auto.htm).

La formule à l’opération du [barème de 2017](https://cdn.tradestation.com/uploads/2017/06/TradeStation-Commission-Schedule.pdf#page=1) prévoyait 5 USD, plus 0,004 USD par action en routage direct. En 2018, les frais simulés sont inférieurs à 5 USD sur 4 des 7 ordres centraux et 6 des 7 ordres décalés. Le [tarif du 30 juin 2024](https://web.archive.org/web/20240630181102id_/https://www.tradestation.com/pricing/) distingue TS Select pour les résidents américains, sans commission de base sur les 10 000 premières actions cotées à partir de 1 USD, et 5 USD par ordre exécuté pour les non-résidents. Le routage direct ajoute alors 0,005 USD par action dans les deux cas.

### Interactive Brokers et les achats isolés

Le [catalogue du 16 août 2018](https://web.archive.org/web/20180816093843id_/https://www.interactivebrokers.com/en/index.php?f=4985) présente MOC et LOC sur actions. La [fiche MOC du 9 octobre](https://web.archive.org/web/20181009165730id_/https://www.interactivebrokers.com/en/index.php?f=599) décrit la mise en attente avant transmission. La [fiche LOC du 25 juin 2024](https://web.archive.org/web/20240625172110id_/https://www1.interactivebrokers.com/en/trading/orders/loc.php) indique encore 15 h 45 pour les marchés NYSE. Elle pourrait refléter une échéance plus stricte du courtier ou une documentation ancienne.

Les instructions [du 12 octobre 2018](https://web.archive.org/web/20181012085742id_/https://www.interactivebrokers.com/en/trading/orders/oddLotOrders.php?ib_entity=llc) et [du 19 février 2019](https://web.archive.org/web/20190219102339id_/https://www.interactivebrokers.com/en/trading/orders/oddLotOrders.php?ib_entity=llc) distinguent **liquider une position** et **viser la clôture du marché**. Pour ouvrir une position en petit lot sur le NYSE, elles admissaient uniquement le panier ou le MOC. Elles excluaient ce routage vers Arca. Les ventes soldant une position existante pouvaient être routées vers davantage de marchés.

- Les LOC isolés de 66 JNJ le 10 décembre 2018 et 43 BRK.B le 8 janvier 2019 ne remplissent pas cette condition. Même constat pour 65 et 42 actions dans la version décalée. Pour les achats NYSE de mars 2019 et de décembre 2022, les deux captures sont antérieures. Elles n’établissent aucune interdiction générale sur le Nasdaq.
- L’achat de 35 SPY le 3 janvier 2018 précède les captures. Il aurait lui aussi posé problème sur Arca si la même restriction s’appliquait déjà. Le [guide BasketTrader du 9 octobre 2018](https://web.archive.org/web/20181009034653id_/https://www.interactivebrokers.com/en/software/tws/usersguidebook/specializedorderentry/baskettrader.htm) décrit un groupe d’ordres sur plusieurs produits. H51 achète une seule ligne à la fois. Aucun regroupement de petits ordres de clients par le courtier n’est attesté.

Le [minimum individuel ordinaire de septembre 2017](https://web.archive.org/web/20170904215659id_/https://www.interactivebrokers.com/en/index.php?f=4969) atteignait exactement 10 000 USD. En octobre 2018, le [tarif fixe](https://web.archive.org/web/20181009094353id_/https://www.interactivebrokers.com/en/index.php?f=1590&p=stocks1) indiquait 0,005 USD par action, minimum 1 USD, et le [barème d’activité](https://web.archive.org/web/20181019010808id_/https://www.interactivebrokers.com/en/index.php?f=4969) un complément mensuel jusqu’à 10 USD de commissions hors exemptions. Les [minimums de compte et frais d’inactivité de juillet 2024](https://web.archive.org/web/20240713022826id_/https://www.interactivebrokers.com/en/accounts/required-minimums.php) étaient nuls pour Pro et Lite.

### Alpaca et Lightspeed à partir de 2019

Alpaca date le [lancement du courtage du 23 octobre 2018](https://alpaca.markets/blog/commission-free-api-stock-algorithmic-trading/). L’[annonce du 18 juillet 2019](https://alpaca.markets/blog/websocket-moc-cors/) ajoute MOC et LOC dans l’API v2. Les sept ordres de 2018 et les huit de janvier à mai 2019 de chaque journal précèdent cette disponibilité, comme l’achat de SPY. Les 39 suivants sont postérieurs.

La [documentation de janvier 2023](https://github.com/alpacahq/alpaca-docs/blob/added33c7c21bd7fbfd10e2b028d5781a9343a26/content/trading/orders.md?plain=1#L428-L433) et le [logiciel client de décembre 2024](https://github.com/alpacahq/alpaca-py/blob/e3e1cddce10cb1de302f851c159c3325f76979b1/alpaca/trading/enums.py#L236-L237) indiquent que les ordres `cls` visent l’enchère de la place principale. **Un envoi immédiat à 16 h aurait été rejeté** selon ces versions, comme toute demande après 15 h 50 et avant 19 h. Après 19 h, l’ordre est mis en attente pour la clôture de la séance suivante. Le reliquat non exécuté est annulé. L’annonce de 2019 ne précise pas les heures de rejet ou de mise en attente. La [section sur les petits lots](https://github.com/alpacahq/alpaca-docs/blob/added33c7c21bd7fbfd10e2b028d5781a9343a26/content/trading/orders.md?plain=1#L500-L506) ne garantit aucune exécution intégrale.

Le [barème d’août 2020](https://forum.alpaca.markets/t/pricing-and-fees/2309/) indique zéro commission sur actions américaines et des frais réglementaires à la vente. La [FAQ datée d’août 2020](https://forum.alpaca.markets/t/getting-started-alpaca-securities-llc/2338) décrit des comptes sur marge, compatibles en principe avec une gestion sans emprunt. Elle affiche une absence de minimum mais peut avoir été modifiée. Pour les clients hors États-Unis, le courtier [annonce le 2 août 2021](https://alpaca.markets/blog/international-us-stock-trading-for-everyone/) qu’il lève alors son seuil de 30 000 USD.

Chez Lightspeed, le [guide daté du 27 mars 2019](https://download.lightspeed.com/On%20Close%20and%20On%20Open%20Guide.pdf#page=1) et le [manuel du logiciel](https://download.lightspeed.com/LS_Manual.pdf#page=92) décrivent les deux ordres sur les deux places. L’[offre du 11 septembre 2019](https://lightspeed.com/about-us/news/lightspeed-offers-a-lower-minimum-funding-requirement-for-lightspeed-trader) admettait certains clients à 10 000 USD jusqu’au 31 octobre et exonérait les nouveaux utilisateurs de frais logiciels pendant trois mois. La promotion ne couvre pas le début de H51.

## Ce qu’on peut conclure des enchères observées

Le [Nasdaq](https://www.sec.gov/files/rules/sro/nasdaq/2020/34-90577-ex5b.pdf#page=133) admet en principe les ordres d’une action entière ou plus. Le [bulletin du NYSE de 2010](https://www.nyse.com/publicdocs/nyse/markets/nyse/rule-interpretations/2010/2010-2.pdf#page=1) vise expressément les petits lots MOC et LOC. Un [dossier SEC de 2022, note 37](https://www.sec.gov/files/rules/sro/nyse/2022/34-95691.pdf#page=12) qualifie d’obsolète l’ancienne obligation du teneur de marché de compléter certains petits lots sans contrepartie. Sa [mention en 2023, note 30](https://www.sec.gov/files/rules/sro/nyse/2023/34-98869.pdf#page=17) ne suffit pas à garantir l’exécution des ordres H51.

Des plafonds d’achat strictement au-dessus des prix observés et des volumes suffisants rendent l’exécution plausible pour un ordre admis. Le [guide StoneX de janvier 2024, page 3](https://www.filesandimages.com/Brand/StoneX/PDF/COMP_Equity_Order_Handling_Protocols_20240118.pdf#page=3) distingue une éventuelle garantie particulière du courtier, l’envoi à l’enchère et l’annulation du solde non servi. H51 suppose l’exécution intégrale au prix observé et facture 5 points de base par côté. Au plafond d’achat, la marge minimale est de [4,06 USD au centre et 3,38 USD avec retard](RAPPORT.md). Des frais fixes pourraient réduire cette marge. Les documents ne prouvent pas l’admissibilité d’un client donné selon son pays de résidence, ni une exécution sans impact sur le prix.

Les dates des captures Internet Archive indiquent quand le texte était visible. Elles ne certifient ni la date d’activation d’une fonction ni son maintien. La vérification se limite aux documents publics et aux journaux publiés. Aucun compte utilisé, aucun ordre envoyé, aucune performance recalculée.
