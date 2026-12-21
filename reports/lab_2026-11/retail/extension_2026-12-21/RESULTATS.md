# H51 conserve-t-elle son avance après 2024 ?

**Non sur les 23 mois testés.** Avec 10 000 $ au départ, H51 gagne **1 118,83 $** de janvier 2025 à novembre 2026. Le S&P 500 dividendes réinvestis gagne **2 779,40 $**. Acheter SPY et le conserver avec les mêmes contraintes de compte que H51 rapporte **2 450,84 $**. H51 subit aussi une baisse plus forte que ses deux références.

[Courbe interactive hors ligne](lecture.html) · [Synthèse PDF en deux pages](H51_verification.pdf) · [Protocole avant mesure](PROTOCOLE.md) · [Comptes](results/accounts.csv) · [Contrôles](CONTROLE_AVANT_MESURE.md)

## Le résultat principal

Les trois placements commencent à la clôture du 31 décembre 2024 et se terminent à celle du 30 novembre 2026. La première décision intervient le 2 janvier 2025. Les 479 séances sont incluses. Le critère fixé est le capital final supérieur à celui du S&P 500 Total Return. Battre l’indice chaque année ne fait pas partie du critère.

| Placement | Capital final | Gain net | Rendement cumulé | Baisse maximale |
|---|---:|---:|---:|---:|
| H51 principale | **11 118,83 $** | +1 118,83 $ | +11,19 % | −24,21 % |
| S&P 500 Total Return | **12 779,40 $** | +2 779,40 $ | +27,79 % | −18,75 % |
| SPY acheté et conservé | **12 450,84 $** | +2 450,84 $ | +24,51 % | −17,77 % |

**Le manque à gagner atteint 1 660,57 $ face à l’indice, soit 16,61 points de rendement, et 1 332,01 $ face à SPY.** Les différences sont calculées avant arrondi. Le premier témoin inclut le réinvestissement des dividendes de l’indice sans frais. Le second achète 16 parts de SPY le 3 janvier 2025 puis les revend à l’échéance. Comme H51, il passe ses ordres en actions entières, paie 0,05 % par côté et garde les dividendes hors du budget d’achat. Les montants sont en dollars américains, après frais simulés et avant fiscalité.

H51 bat l’indice **9 mois sur 23**. Sa plus forte baisse va de 12 326,27 $ le 29 octobre 2025 à 9 342,68 $ le 30 mars 2026. La baisse maximale de chaque placement est calculée entre son propre sommet et son creux ultérieur sur les [soldes quotidiens](results/daily.csv.gz).

| Tranche du même compte, sans remise à zéro | H51 | Indice | SPY | Écart cumulé de H51 à l’indice en fin de tranche |
|---|---:|---:|---:|---:|
| Janvier à décembre 2025 | +6,00 % | +17,88 % | +15,51 % | −1 188,04 $ |
| Janvier à novembre 2026 | +4,90 % | +8,41 % | +7,79 % | −1 660,57 $ |

Les taux de la seconde ligne utilisent les capitaux respectifs de fin 2025. Ils se composent avec ceux de la première. Aucun taux annualisé n’est extrapolé.

## Ce qui était inédit

Le [recoupement des dates](dates.json) distingue les documents de sélection et le marché sur lequel le résultat est mesuré.

- **Trois nouveaux rapports SPY pour H51.** Ils déterminent 18 des 23 choix. De janvier à mai 2025, le dernier document disponible reste celui de septembre 2024, déjà archivé lors de l’étude de départ. Le protocole empêche d’utiliser un rapport avant sa publication.
- **23 mois nouveaux pour le rendement de H51.** La règle initiale s’arrêtait à décembre 2024. Les cours de 2024 fournissent l’historique des premières moyennes. Aucun gain antérieur au départ n’est compté.
- **459 séances déjà rencontrées dans les études du projet.** Le [journal de H23](../../remaining/H23/daily.csv) couvre toutes les séances du 2 janvier 2025 au 30 octobre 2026. Le [journal des rendements de H03](../../validation/daily_returns.csv) comporte 458 dates du 2 janvier 2025 au 29 octobre 2026 pour la [validation allant jusqu’au 30 octobre](../../RAPPORT_VALIDATION.md).
- **Les 20 séances de novembre 2026** ne figurent dans aucun de ces deux journaux. Aucun test de performance de novembre n’a été retrouvé avant ce calcul. Les cours des sept lignes concernées figuraient néanmoins dans les [entrées préparatoires de H24](../../../observe_remaining_night.py) pour décembre. Le contrôle a relu uniquement les dates et les identifiants de ces entrées. Le cours de chaque compte H51 provient de la nouvelle collecte.
- **Aucune période entièrement vierge identifiée.** Pour remonter dans le temps, [H47](../../rotation_publique/RESULTATS.md) avait déjà étudié cette famille de sélection sur 1997–2017 et [H53](../../early_rotation/RESULTATS.md) avait évalué les actions américaines jusqu’à fin 1996. Le [premier N-30D SPY retrouvé](../../dated_spy/README.md) a été déposé le 4 mars 1996. La requête de couverture des [enchères SIP](https://docs.alpaca.markets/us/reference/stockauctions-1) de SPY sur 1993–2015 commence seulement le 1ᵉʳ décembre 2015. Les anciennes archives n’offraient donc pas dans ce flux les enchères nécessaires. Les remplacer par un prix ajusté aurait changé la méthode. Décembre 2026 était incomplet à la date du test.

Le 21 décembre 2026, les résultats du marché existaient déjà. La période peut servir à examiner si une règle inchangée tient sur d’autres dates. Elle ne constitue pas un suivi prospectif indépendant. Les cours historiques ont pu être corrigés après coup. L’absence de toute information future dans chaque donnée d’origine ne peut pas être certifiée.

## Un départ séparé en novembre 2026

Le second calcul annoncé avant mesure repart de 10 000 $ sans position à la clôture du 30 octobre 2026. Il utilise un seul signal, le 2 novembre. Il est inclus dans la fenêtre longue et ne constitue pas une seconde réplication indépendante.

| Placement | Capital au 30 novembre | Résultat du mois | Rendement | Baisse maximale |
|---|---:|---:|---:|---:|
| H51 principale | **9 400,34 $** | −599,66 $ | −6,00 % | −11,91 % |
| S&P 500 Total Return | **9 699,84 $** | −300,16 $ | −3,00 % | −10,05 % |
| SPY conservé | **9 733,91 $** | −266,09 $ | −2,66 % | −9,11 % |

**Pourquoi Microsoft ?** Le [portefeuille du 31 mars 2026](https://www.sec.gov/Archives/edgar/data/884394/000119312526247066/0001193125-26-247066-index.htm), déposé le 29 mai, fournit les sept candidats. Le [rapport du 30 septembre](https://www.sec.gov/Archives/edgar/data/884394/000119312526480231/d149828dn30d.htm) est déposé le 27 novembre à 15 h 59 à New York selon son en-tête EDGAR. Il arrive après le signal. Le [classement du 2 novembre](results/decisions.csv) donne +22,61 % sur 126 séances à Microsoft et +22,21 % à Apple. Microsoft est au-dessus de sa moyenne sur 200 clôtures.

À partir du cours de 507,12 $ le 2 novembre, la limite d’achat est fixée à 532,47 $. Le compte commande 18 actions. Le 3 novembre, l’enchère à 520,99 $ reste sous la limite. Après 4,69 $ de frais, il reste 617,49 $ en espèces. La vente du 30 novembre à 487,20 $ dégage 8 765,21 $ nets. Le droit au [dividende de Microsoft](https://news.microsoft.com/source/2026/09/15/microsoft-announces-quarterly-dividend-increase-7/) est acquis le 19 novembre et versé le 10 décembre. La méthode crédite 17,64 $ séparément sans les réinvestir. Au 30 novembre, les **9 400,34 $** de patrimoine incluent donc 9 382,70 $ en espèces et 17,64 $ à recevoir.

**Le compte continu détient déjà 21 actions Microsoft le 30 octobre.** Il conserve la même cible, ne rachète rien et passe de 11 832,28 $ à 11 118,83 $ en novembre, soit −6,03 %. Le retard sur l’indice atteignait déjà 1 342,58 $ le 30 octobre, avant la liquidation prévue en novembre. Ce seul mois n’explique donc pas l’échec du test.

## D’où vient le retard ?

Les [neuf positions](positions.csv) ont donné lieu à 18 ordres exécutés et aucun rejet. Les 453 intervalles investis se répartissent entre six titres. Le journal permet deux lectures distinctes.

**L’argent réellement gagné dans la simulation.** Les ventes rapportent 1 161,18 $ de plus que les achats avant commissions. Les droits à dividendes ajoutent 49,30 $ et les frais retranchent 91,65 $. La somme retrouve 1 118,83 $. Pour le compte SPY, les mêmes postes valent 2 255,52 $, 205,93 $ et 10,61 $. La différence de frais payés représente 81,04 $ des 1 332,01 $ de retard sur SPY. La plus grande partie du manque à gagner vient des variations de prix.

**La contribution de chaque poste à l’écart final avec l’indice.** Le [même calcul que dans l’étude initiale](../../../attribute_retail.py) compare chaque variation journalière des titres au rendement d’une somme identique placée dans l’indice. La trésorerie ne porte pas intérêt. Chaque écart est ensuite valorisé au 30 novembre selon l’évolution de l’indice. Les frais ainsi exprimés diffèrent des commissions effectivement prélevées. Le contrôle réconcilie le cumul avec l’écart observé à chaque date.

| Poste du compte H51 | Contribution à l’écart final |
|---|---:|
| Titres détenus, dividendes compris | −2 808,09 $ |
| Espèces pendant l’attente sans position | +1 555,91 $ |
| Solde en espèces pendant la détention | −302,43 $ |
| Dividendes non réinvestis après détachement | −5,95 $ |
| Frais ramenés à l’échéance | −100,01 $ |
| **Écart total** | **−1 660,57 $** |

- Berkshire Hathaway apporte 125,19 $ de gain net sur sa position, mais sa [contribution relative](contributions.csv) atteint −1 841,41 $ car l’indice progresse davantage pendant cette détention. Les deux positions sur Nvidia contribuent ensemble à hauteur de −1 549,03 $ et celle sur Amazon de −667,33 $. Meta, Microsoft et Alphabet compensent une partie du retard.
- En avril 2025, la vente de Meta le 2 et l’achat de Berkshire le 7 laissent le compte sans action pendant une baisse du marché. Cette attente contribue pour +1 534,81 $ à l’écart final. Cette observation ne permet pas de prédire si attendre davantage serait favorable.
- Le 31 octobre 2025, H51 devance encore l’indice de 314,94 $. En novembre, elle conserve Nvidia et perd 12,04 % tandis que l’indice gagne 0,25 %. Elle finit le mois avec 1 166,80 $ de retard. En avril 2026, le compte investi en Alphabet regagne 31,78 % contre 10,49 % pour l’indice. Ces [variations mensuelles](results/monthly.csv) illustrent le risque d’une seule ligne en portefeuille.

Les contributions décrivent les opérations observées. Retirer un titre du classement modifierait les décisions suivantes. Aucun titre n’a été exclu pour cette vérification.

## Conclusion pour l’article

> La règle principale H51 a dépassé le S&P 500 dividendes réinvestis pendant la période de conception 2018–2024. Appliquée sans réajustement aux 23 mois suivants, elle a produit un rendement cumulé de 11,19 %, contre 27,79 % pour l’indice et 24,51 % pour SPY acheté et conservé avec les mêmes contraintes de compte. Elle échoue au critère de capital final et présente une baisse maximale plus forte. Cette vérification historique n’établit aucun avantage durable de H51. Sa durée et le recoupement avec d’autres études limitent les conclusions sur les performances futures.

La règle reprise est celle qui avait donné [41 172,18 $ en 2018–2024](../LECTURE_H51.md). Le capital de 46 408,91 $ concernait une variante ajoutant une séance de retard. Cette variante n’a pas été testée ici. Le constat sur la nouvelle période laisse intacts le calcul et le verdict archivés de 2018–2024. Toutes les dates examinées ici sont désormais connues de H51. Toute modification guidée par ce résultat créerait un nouveau travail exploratoire. Les risques liés au choix d’une stratégie parmi de nombreux essais sont discutés par [Bailey et coll.](https://www.davidhbailey.com/dhbpapers/backtest-prob.pdf).

[Sources détaillées, intégrité des pièces et reproduction](VERIFICATION.md)
