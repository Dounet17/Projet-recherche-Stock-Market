# Ford en 1998 et le classement du 1er avril 1999

**La scission de Ford révèle un problème de données susceptible de changer une décision de H55.** Les calculs sur le fichier figé se reproduisent. La quantité économique d’actions de la filiale retenue par son fournisseur ne correspond pas au nombre d’actions annoncé par Ford. Au prix de clôture disponible et avec les droits du porteur ordinaire, Ford passe du rang 40 au rang 44, hors de la zone de conservation des positions. Ce cas ne concerne ni H53, qui s’arrête en 1996, ni le démarrage de H55 en 2018.

## Deux montants pour la même opération

Le 7 avril 1998, Ford a distribué sa participation dans Associates First Capital Corporation, alors cotée sous le code AFS. Les prix de l’action Ford à la veille et au détachement sont respectivement de 65,50 et 44,50 USD. Une action de la filiale se négocie à 83,75 USD à la deuxième clôture. Les deux calculs suivants emploient ces mêmes cours nominaux, hors incidence des fractions chez le courtier.

| Élément par action Ford | Archive de H55 | Droit annoncé par Ford, valorisé à la clôture |
|---|---:|---:|
| Actions AFS par action Ford | 0,277731 | 0,262085 |
| Valeur des actions AFS | 23,26 $ | 21,95 $ |
| Valeur Ford et AFS ensemble | 67,76 $ | 66,45 $ |
| Variation depuis 65,50 $ | +3,45034 % | +1,44980 % |

L’[information aux actionnaires de Ford](https://shareholder.ford.com/Information/stock/) et le [rapport trimestriel, note 3](https://d18rn0p25nwr6d.cloudfront.net/CIK-0000037996/a1089079-2f58-491b-b72c-30a1ac8771a8.pdf#page=10) donnent 0,262085. Le paiement de 22,12 USD par action concernait les plans d’épargne des employés américains et utilisait le prix moyen pondéré du 7 avril. Il ne s’additionne pas aux actions distribuées. La part de 33,59 % figurant sur le site de Ford est une allocation de la base fiscale.

La [ligne 205 du fichier du fournisseur](https://github.com/Johnbrick123/sp500-data/blob/25b21604fdd167824c32370070232971c0391de0/spinoffs.csv#L205) décrit 0,277731 comme la quotité **déduite** du rendement attribué au CRSP. Le [calcul de la clôture ajustée](https://github.com/Johnbrick123/sp500-data/blob/25b21604fdd167824c32370070232971c0391de0/compute_adjusted.py#L140-L193) et les prix de H55 retrouvent ce facteur. Il s’agit d’un équivalent numérique. Nous n’avons pas le fichier des événements du CRSP qui permettrait d’expliquer le traitement original. Le [guide de données du CRSP, p. 27 du PDF](https://business-school.exeter.ac.uk/v8media/facultysites/ese/businessschool/documents/database/crsp/Stock_Indices_Data_Descriptions_%28pdf_-_1.Mb%29.pdf#page=27) décrit une valorisation de la distribution à la clôture du jour du détachement.

## Droit du porteur et dates de cotation

Le [journal de H55](../../long_rotation/results/trades.csv.gz) montre un achat le **2 avril 1998**, après la date d’inscription du 12 mars et avant la distribution du 7 avril. Le [rapport annuel de Ford pour 1998](https://d18rn0p25nwr6d.cloudfront.net/CIK-0000037996/4f64d1a8-66bc-4a36-92a5-3df9287e635c.pdf#page=36) ajuste les prix antérieurs au 8 avril pour cette opération. La rupture des cours et le fichier de scissions situent aussi le détachement le 8. La distinction compte pour savoir qui a le droit de recevoir la filiale.

L’[avis de la NASD de 2000, p. 2](https://www.finra.org/sites/default/files/NoticeDocument/p003997.pdf#page=2) illustre la transmission des droits à l’acheteur jusqu’à la date de détachement pour une distribution d’au moins 25 %. Ce document postérieur et général ne prouve pas les modalités de livraison de l’opération Ford au NYSE. Le calcul du porteur suppose une acquisition ordinaire avec le droit attaché. Une confirmation de l’avis d’exécution, du traitement des fractions et de la livraison réelle demanderait des pièces supplémentaires.

### Cotations de la presse contemporaine

Les pages numérisées du *Times-News* de Twin Falls permettent une vérification visuelle de la colonne des derniers prix du NYSE. La date de l’édition est le lendemain de la séance. Les archives sont en noir et blanc et les fractions sont parfois difficiles à déchiffrer. Les prix exacts utilisés pour les calculs viennent des fichiers de marché et de la fiche du fournisseur.

- [8 avril 1998, D-5, page 27 du PDF](https://tfpl.sfo2.digitaloceanspaces.com/Newspapers/Times-News_TN581/PDF/1998_04_08.pdf#page=27). Les lignes de Ford et d’Associates sont compatibles avec les 65 ½ et 84 ⅜ de la veille.
- [9 avril, C-7, page 21](https://tfpl.sfo2.digitaloceanspaces.com/Newspapers/Times-News_TN581/PDF/1998_04_09.pdf#page=21). Ford est coté 44 ½, également visible dans les titres les plus échangés. La ligne abrégée d’Associates, dividende annuel de 0,40, correspond à un prix de l’ordre de 83 dollars. Les fractions concordent avec le passage de 84 ⅜ à 83 ¾, avec une qualité d’impression moindre.
- [10 avril, E-1, page 25](https://tfpl.sfo2.digitaloceanspaces.com/Newspapers/Times-News_TN581/PDF/1998_04_10.pdf#page=25). Les variations du lendemain sont cohérentes avec les cours de la séance précédente. Les [empreintes des trois numéros](presse.sha256) sont conservées sans redistribuer les scans.

## Effet local et conséquence pour la sélection

Le [second calcul en arithmétique décimale](../../../check_ford_distribution.py) utilise les 505 séances du 2 avril 1997 au 1er avril 1999. Il retrouve les 432 admissibles et les 40 premiers scores des trois comptes concernés. La variation de la scission, 257e des 504, figure dans la période de classement. La position de Ford est déjà présente au trimestre précédent.

| Mesure | Valeur |
|---|---:|
| Note du titre dans l’archive, rang 40 | 0,0517204939 |
| Note du titre suivant, rang 41 | 0,0513530138 |
| Note de Ford avec la quotité du porteur et les cours nominaux, rang 44 | 0,0479776188 |
| Même note en faveur de Ford avec une tolérance de 1/16 $ sur les trois prix et de 0,0000005 sur la quotité | 0,0483989488 |

La variation retenue par l’archive équivaut à attribuer un prix de **88,75 $** à l’action AFS en utilisant le droit réel. Pour revenir à égalité avec le concurrent à la frontière, il faudrait environ **88,24 $**. Ces prix sont des équivalences calculées, sans correspondance démontrée avec une cotation. La marge de 1/16 $ mesure uniquement la sensibilité à une lecture imprécise des prix. Ce contrôle laisse le seuil de 40 inchangé.

Les deux vérificateurs partent d’unités légèrement différentes. Le [contrôle de toutes les divergences](variations.csv) revient aux cours nominaux à partir des prix Yahoo et des facteurs d’ajustement, avec leurs décimales d’origine. Cela donne 0,0479776140. Le calcul décimal utilise directement 65,50 et 44,50 USD. L’écart de note est inférieur à cinq milliardièmes et les deux calculs donnent le rang 44.

Au 7 avril 1998, la position du compte démarré en 1997 vaut 740,09 USD sur 13 983,72 USD. La différence de valorisation sur la seule séance du 8 est de **14,81 USD** en faveur du facteur archivé, soit 0,106 % du compte. Elle est de 854,32 USD sur le compte continu, de taille nettement supérieure. Les deux comptes démarrés en 1997 détiennent la même position à cette date. Il n’y a qu’une scission.

Ces montants ne permettent pas de corriger les soldes finaux par soustraction. La variation touche aussi le classement de 1999 et une décision de maintien. La suite des ordres dépend de cette décision. Nous n’avons calculé aucun autre portefeuille. Les trois comptes concernés conservent leurs résultats publiés, avec cette réserve explicite sur leur reproduction économique.

[Valeurs détaillées](ford.json) · [Portée des contrôles](METHODE.md) · [Tous les écarts de classement](RAPPORT.md) · [Pièces de cotation](../cotations/RAPPORT.md)
